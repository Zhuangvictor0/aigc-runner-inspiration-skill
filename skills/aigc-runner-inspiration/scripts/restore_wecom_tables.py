#!/usr/bin/env python3
"""Restore numbered tables that WeCom flattens into a single Markdown line."""

import argparse
from pathlib import Path
import re
import sys


LINE_BREAK = re.compile(r'<br\s*/?>', re.IGNORECASE)
STRONG = re.compile(r'\*\*(.+)\*\*|__(.+)__')
NUMBER = re.compile(r'([1-9][0-9]*)[.．、)]\s*(.+)')
FENCE = re.compile(r'^ {0,3}(\x60{3,}|~{3,})(.*)$')
PIPE = re.compile(r'(\\*)\|')


def bold_text(value):
    match = STRONG.fullmatch(value)
    return (match[1] or match[2]) if match else None


def row_number(value):
    bold = bold_text(value)
    match = NUMBER.fullmatch(bold or value)
    if match and (bold or bold_text(match[2])):
        return match[1]
    return None


def as_table(line):
    cells = [cell.strip() for cell in LINE_BREAK.split(line)]
    if len(cells) < 4:
        return None
    if not cells[-1]:
        cells.pop()

    boundaries = [(index, number) for index, cell in enumerate(cells)
                  if (number := row_number(cell)) is not None]
    if not boundaries:
        return None
    columns = boundaries[0][0]
    if columns < 2 or len(cells) % columns or not all(map(bold_text, cells[:columns])):
        return None
    rows = len(cells) // columns
    if boundaries != [(index * columns, str(index)) for index in range(1, rows)]:
        return None

    def escape_pipe(match):
        slashes = match[1]
        return slashes + (r'\|' if len(slashes) % 2 == 0 else '|')

    def format_row(row):
        return '| ' + ' | '.join(PIPE.sub(escape_pipe, cell) for cell in row) + ' |'

    return [
        format_row(cells[:columns]),
        format_row(['---'] * columns),
        *(format_row(cells[index:index + columns]) for index in range(columns, len(cells), columns)),
    ]


def restore_tables(markdown):
    lines = markdown.split('\n')
    result = []
    fence = None
    for index, line in enumerate(lines):
        marker = FENCE.match(line)
        if marker:
            run, suffix = marker.groups()
            if fence is None:
                fence = run
            elif run[0] == fence[0] and len(run) >= len(fence) and not suffix.strip():
                fence = None
        table = None if marker or fence or line.startswith(('    ', '\t')) else as_table(line)
        if table is None:
            result.append(line)
            continue
        if result and result[-1].strip():
            result.append('')
        result.extend(table)
        if index + 1 < len(lines) and lines[index + 1].strip():
            result.append('')
    return '\n'.join(result)


def main():
    parser = argparse.ArgumentParser(description='恢复企微 Markdown 导出中带编号的表格。')
    parser.add_argument('document', type=Path, help='企微导出的 UTF-8 Markdown 文件')
    document = parser.parse_args().document.read_text(encoding='utf-8-sig')
    sys.stdout.write(restore_tables(document))


if __name__ == '__main__':
    main()
