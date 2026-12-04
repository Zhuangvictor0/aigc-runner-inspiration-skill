#!/usr/bin/env python3
"""Publish an ordered Team Inspirations document using a Runner account."""

import argparse
import getpass
from ipaddress import ip_address
import json
import mimetypes
import os
from pathlib import Path
import re
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from uuid import uuid4


API = '/api/runner/inspirations'
LOGIN = '/api/community/auth/login'
IDENTIFIER = re.compile(r'[0-9a-f]{32}')
BEARER_TOKEN = re.compile(r'[A-Za-z0-9._~+/-]+=*')
DEFAULT_CREDENTIAL_NAME = '聚合平台账号密码与鉴权名称.txt'
CONFIG_KEYS = {
    'runner-url': 'url', 'runner 地址': 'url', 'runner地址': 'url',
    'username': 'username', '账号': 'username', '聚合平台账号': 'username',
    'password': 'password', '密码': 'password', '聚合平台密码': 'password',
    'allow-http': 'allow_http',
}


def local_credentials(path, *, required):
    try:
        with path.open(encoding='utf-8-sig') as source:
            raw = source.read(16385)
    except FileNotFoundError:
        if not required:
            return {}
        raise ValueError('未找到指定的本地凭据文件，请检查 --credentials 或 AGGREGATE_CREDENTIAL_FILE。') from None
    except (OSError, UnicodeError):
        raise ValueError('无法读取本地凭据文件，请确认它是可读的 UTF-8 文本。') from None
    if len(raw) > 16384:
        raise ValueError('本地凭据文件过长，请使用仓库提供的少量配置行。')
    result = {}
    for line in raw.split('\n'):
        fields = re.split(r'[:：=]', line, maxsplit=1)
        if len(fields) != 2 or (key := CONFIG_KEYS.get(fields[0].strip().casefold())) is None:
            continue
        if key in result:
            raise ValueError('本地凭据文件有重复的配置项，请保留其中一个。')
        value = fields[1].removeprefix(' ') if key == 'password' else fields[1].strip()
        result[key] = value
    return result


def runner_url(value):
    failure = '请填写 Runner 网站根地址，例如 https://runner.example.com。'
    if not value or any(character.isspace() or ord(character) < 32 for character in value) or '\\' in value:
        raise ValueError(failure)
    try:
        parsed = urlsplit(value)
        port = parsed.port
    except ValueError:
        raise ValueError(failure) from None
    if (parsed.scheme not in {'http', 'https'} or not parsed.hostname or '%' in parsed.hostname
            or parsed.username is not None or parsed.password is not None
            or parsed.path.rstrip('/') or parsed.query or parsed.fragment):
        raise ValueError(failure)
    hostname = parsed.hostname
    hostname_and_port = f'[{hostname}]' if ':' in hostname else hostname
    default = 443 if parsed.scheme == 'https' else 80
    if port is not None and port != default:
        hostname_and_port += f':{port}'
    return f'{parsed.scheme}://{hostname_and_port}'


def loopback(hostname):
    if hostname == 'localhost':
        return True
    try:
        return ip_address(hostname).is_loopback
    except ValueError:
        return False


def runner_from_options(args):
    explicit_path = args.credentials or os.environ.get('AGGREGATE_CREDENTIAL_FILE')
    path = Path(explicit_path).expanduser() if explicit_path else Path.home() / 'Downloads' / DEFAULT_CREDENTIAL_NAME
    url = args.url or os.environ.get('RUNNER_INSPIRATION_URL')
    username = os.environ.get('RUNNER_INSPIRATION_USER')
    password = os.environ.get('RUNNER_INSPIRATION_PASSWORD')
    token = os.environ.get('RUNNER_INSPIRATION_TOKEN')
    needs_local = explicit_path or not url or (not token and not (username and password))
    values = local_credentials(path, required=bool(explicit_path)) if needs_local else {}
    configured_url = values.get('url')
    url = runner_url(url or configured_url)
    allow_http = values.get('allow_http', '').casefold()
    if allow_http not in {'', 'true', 'false'}:
        raise ValueError('本地凭据文件的 allow-http 请填写 true 或 false。')
    parsed = urlsplit(url)
    allow_configured_http = allow_http == 'true' and configured_url and url == runner_url(configured_url)
    if (parsed.scheme == 'http' and not loopback(parsed.hostname)
            and not (args.allow_insecure_http or allow_configured_http)):
        raise ValueError('使用非本机 HTTP 时，请在凭据文件中配置对应的 runner-url 和 allow-http: true，或显式传入 --allow-insecure-http。')
    if not token:
        local_username = values.get('username')
        local_password = values.get('password') if not username or username == local_username else None
        using_local = (not username and local_username) or (not password and local_password)
        if using_local and configured_url and url != runner_url(configured_url):
            raise ValueError('本地凭据绑定到另一个 Runner 地址。请检查本地文件，或为当前 Runner 指定凭据文件。')
        username = username or local_username
        password = password or local_password
        if username and not password and sys.stdin.isatty():
            password = getpass.getpass('聚合平台密码：')
        if not username or not password:
            raise ValueError('请在本地凭据文件中填写 username 和 password，或设置 Runner 授权环境变量。')
    return Runner(url, username, password, token, path)


class NoRedirects(HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, newurl):
        return None


class Runner:
    def __init__(self, url, username, password, token, credential_path):
        self.url = url
        self.credential_path = credential_path
        self.opener = build_opener(NoRedirects())
        self.token = token
        self.username = username
        self.password = password
        if not self.token:
            credentials = self.json('POST', LOGIN, {'username': username, 'password': password})
            self.token = credentials.get('token') if isinstance(credentials, dict) else None
        if not isinstance(self.token, str) or not BEARER_TOKEN.fullmatch(self.token):
            raise ValueError('Runner 会话无效，请重新登录或检查授权环境变量。')

    def request(self, method, path, data=None, headers=None):
        outgoing = {'Accept': 'application/json', 'X-Runner-Client': 'aigc-runner', **(headers or {})}
        if self.token:
            outgoing['Authorization'] = 'Bearer ' + self.token
        request = Request(self.url + path, data=data, headers=outgoing, method=method)
        try:
            with self.opener.open(request, timeout=180) as response:
                return json.load(response)
        except HTTPError as error:
            with error:
                if path == LOGIN:
                    raise ValueError(f'Runner 登录失败（HTTP {error.code}）。请检查地址、账号和密码。') from None
                try:
                    detail = json.load(error).get('detail')
                except (ValueError, AttributeError):
                    detail = ''
            if not isinstance(detail, str):
                detail = ''
            for secret in (self.password, self.token, self.username):
                if secret:
                    detail = detail.replace(secret, '[已隐去]')
            raise ValueError(f'Runner 返回 HTTP {error.code}。{detail}') from None

    def json(self, method, path, body=None):
        data = json.dumps(body, ensure_ascii=False).encode('utf-8') if body is not None else None
        return self.request(method, path, data, {'Content-Type': 'application/json'} if data else None)

    def upload(self, path):
        self.check_shareable(path)
        content_type = mimetypes.guess_type(path.name)[0] or 'application/octet-stream'
        with path.open('rb') as source:
            size = os.fstat(source.fileno()).st_size
            payload = self.request('POST', API + '/media?' + urlencode({'name': path.name}), source,
                                   {'Content-Type': content_type, 'Content-Length': str(size)})
        return payload['media']

    def check_shareable(self, path):
        if path.resolve() == self.credential_path.resolve() or path.name == DEFAULT_CREDENTIAL_NAME:
            raise ValueError('本地凭据文件不能作为灵感素材。')

    def link(self, identifier):
        if not isinstance(identifier, str) or not IDENTIFIER.fullmatch(identifier):
            raise ValueError('Runner 返回的灵感编号无效。')
        return self.url + '/?' + urlencode({'section': 'inspirations', 'entry': identifier})


def load_document(path):
    with path.open(encoding='utf-8') as source:
        manifest = json.load(source)
    if not isinstance(manifest, dict) or not isinstance(manifest.get('blocks'), list):
        raise ValueError('内容文件需要是包含 blocks 数组的 JSON 对象。')
    return manifest


def prepare_document(manifest, directory, runner, *, updating):
    directory = directory.resolve()
    document = {key: manifest[key] for key in ('title', 'summary', 'coverId', 'coauthorIds') if key in manifest}
    if isinstance(manifest.get('cover'), dict) and 'coverId' not in document:
        document['coverId'] = manifest['cover'].get('id')
    if updating:
        if type(manifest.get('revision')) is not int:
            raise ValueError('更新需要 revision。请先读取灵感详情，再在导出的 JSON 上修改。')
        document['revision'] = manifest['revision']
    else:
        document['clientRequestId'] = manifest.get('clientRequestId', uuid4().hex)
        if not isinstance(document['clientRequestId'], str) or not IDENTIFIER.fullmatch(document['clientRequestId']):
            raise ValueError('clientRequestId 必须是 32 位小写十六进制字符。')
    uploaded = {}

    def source_path(filename):
        if not isinstance(filename, str) or not filename or Path(filename).is_absolute():
            raise ValueError('素材文件需要使用内容 JSON 目录下的相对路径。')
        path = (directory / filename).resolve()
        if not path.is_relative_to(directory) or not path.is_file():
            raise ValueError('素材需要是内容 JSON 目录下的普通文件。')
        runner.check_shareable(path)
        return path

    def upload(filename):
        path = source_path(filename)
        if path not in uploaded:
            uploaded[path] = runner.upload(path)
        return uploaded[path]['id']

    def read_scene(filename):
        with source_path(filename).open('rb') as source:
            raw = source.read(96001)
        if len(raw) > 96000 or len(text := raw.decode('utf-8')) > 24000:
            raise ValueError('Three.js 源码最多 24,000 字符。')
        return text

    def read_rich_text(filename):
        limit = 192 * 1024
        with source_path(filename).open('rb') as source:
            raw = source.read(limit + 1)
        if len(raw) > limit:
            raise ValueError('富文本文件最多 192 KiB。')
        return raw.decode('utf-8')

    document['blocks'] = []
    for block in manifest['blocks']:
        if not isinstance(block, dict) or block.get('type') not in {'text', 'richText', 'image', 'video', 'three'}:
            raise ValueError('每个内容块都需要 text、richText、image、video 或 three 类型。')
        kind = block['type']
        selected = {key: block[key] for key in ('type', 'caption') if key in block}
        if kind == 'text':
            selected.pop('caption', None)
            selected['text'] = block.get('text', '')
        elif kind == 'richText':
            selected.pop('caption', None)
            selected['html'] = read_rich_text(block['file']) if block.get('file') else block.get('html', '')
        elif kind in {'image', 'video'}:
            selected['mediaId'] = upload(block['file']) if block.get('file') else block.get('mediaId')
        else:
            selected['source'] = read_scene(block['file']) if block.get('file') else block.get('source', '')
        document['blocks'].append(selected)
    if manifest.get('coverFile'):
        document['coverId'] = upload(manifest['coverFile'])
    return document


def inspiration_id(value):
    if not IDENTIFIER.fullmatch(value):
        raise argparse.ArgumentTypeError('灵感编号必须是 32 位小写十六进制字符。')
    return value


def main():
    parser = argparse.ArgumentParser(description='使用聚合平台账号读取、发布或更新团队灵感。')
    parser.add_argument('--url', help='Runner 网站根地址')
    parser.add_argument('--credentials', type=Path, help='本地凭据文件路径')
    parser.add_argument('--allow-insecure-http', action='store_true', help='允许连接用户确认的内部 HTTP Runner')
    commands = parser.add_subparsers(dest='command', required=True)
    listing = commands.add_parser('list', help='显示一页灵感')
    listing.add_argument('--sort', choices=('recent', 'score', 'comments'), default='recent')
    listing.add_argument('--query', help='搜索灵感标题、简介和正文')
    listing.add_argument('--cursor')
    commands.add_parser('get', help='导出可编辑的灵感 JSON').add_argument('id', type=inspiration_id)
    commands.add_parser('create', help='发布新灵感').add_argument('document', type=Path)
    updating = commands.add_parser('update', help='更新有编辑权限的灵感')
    updating.add_argument('id', type=inspiration_id)
    updating.add_argument('document', type=Path)
    cover = commands.add_parser('cover', help='单独更换或重置卡片封面')
    cover.add_argument('id', type=inspiration_id)
    cover_source = cover.add_mutually_exclusive_group(required=True)
    cover_source.add_argument('--file', type=Path, help='用于封面的本地图片')
    cover_source.add_argument('--automatic', action='store_true', help='恢复自动封面')
    args = parser.parse_args()
    try:
        runner = runner_from_options(args)
        if args.command == 'list':
            query = {'sort': args.sort, 'limit': 24}
            if args.query:
                query['q'] = args.query
            if args.cursor:
                query['cursor'] = args.cursor
            result = runner.json('GET', API + '?' + urlencode(query))
        elif args.command == 'get':
            result = runner.json('GET', f'{API}/{args.id}')['item']
        elif args.command == 'cover':
            path = f'{API}/{args.id}'
            item = runner.json('GET', path)['item']
            if not item['canEdit']:
                raise ValueError('只有发布人或全站管理员可以修改封面。')
            cover_id = runner.upload(args.file)['id'] if args.file else None
            result = runner.json('PUT', path + '/cover', {'coverId': cover_id, 'revision': item['revision']})['item']
        else:
            update = args.command == 'update'
            manifest = load_document(args.document)
            body = prepare_document(manifest, args.document.parent, runner, updating=update)
            if update:
                result = runner.json('PUT', f'{API}/{args.id}', body)['item']
            else:
                try:
                    result = runner.json('POST', API, body)['item']
                except (URLError, TimeoutError, ConnectionError):
                    result = runner.json('POST', API, body)['item']
        if args.command != 'list':
            result = {**result, 'openUrl': runner.link(result['id'])}
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, URLError, KeyError, TypeError) as error:
        print(str(error), file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
