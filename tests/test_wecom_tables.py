from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] /
                       'skills' / 'aigc-runner-inspiration' / 'scripts'))

from restore_wecom_tables import restore_tables


FLATTENED = (
    '**模块**<br>**要回答的问题**<br>**项目例子**<br>'
    '1. **环境**<br>输入是什么？<br>空房图<br>'
    '2. **奖励**<br>结果怎样计分？<br>人工打分<br>'
)


class RestoreTablesTests(unittest.TestCase):
    def test_preserves_each_cell_and_markdown_formatting(self):
        document = '# 笔记\n\n说明\n\n' + FLATTENED + '\n\n结尾\n'
        restored = restore_tables(document)
        self.assertEqual(restored, (
            '# 笔记\n\n说明\n\n'
            '| **模块** | **要回答的问题** | **项目例子** |\n'
            '| --- | --- | --- |\n'
            '| 1. **环境** | 输入是什么？ | 空房图 |\n'
            '| 2. **奖励** | 结果怎样计分？ | 人工打分 |\n\n结尾\n'
        ))

    def test_escapes_pipes_and_preserves_empty_cells(self):
        document = ('**阶段**<br/>**分数**<br/>**说明**<br/>'
                    '**1. 训练**<br/><br/>A | B<br/>')
        self.assertIn('| **1. 训练** |  | A \\| B |', restore_tables(document))

    def test_keeps_paragraphs_and_ambiguous_rows(self):
        for text in ('**甲**<br>**乙**<br>普通换行<br>下一句<br>',
                     FLATTENED.replace('2. **奖励**', '3. **奖励**'),
                     FLATTENED.replace('空房图<br>', '')):
            self.assertEqual(restore_tables(text), text)

    def test_preserves_existing_tables_and_code_samples(self):
        table = '<table><tr><td>甲<br>乙</td></tr></table>'
        markdown = '| A | B |\n| --- | --- |\n| C | D |'
        text = table + '\n\n' + markdown + '\n\n````md\n```\n' + FLATTENED + '\n````\n    ' + FLATTENED
        self.assertEqual(restore_tables(text), text)


if __name__ == '__main__':
    unittest.main()
