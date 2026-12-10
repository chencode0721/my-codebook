import tempfile
import unittest
from pathlib import Path
from generate import checksum, entries, assemble, plain


class GeneratorTests(unittest.TestCase):
    def test_hash(self):
        self.assertEqual(checksum('int x;\r\n'), checksum('int x;\n'))
        self.assertNotEqual(checksum('int x;'), checksum('int  x;'))

    def test_auto_scan_and_index(self):
        with tempfile.TemporaryDirectory() as temp:
            notes = Path(temp)
            folder = notes / '01_Basic'
            folder.mkdir()
            (folder / '02_Example.cpp').write_text('int x = 1;\n', encoding='utf-8')
            (folder / '01_Note.md').write_text('---\nproblems: [UVA 100, CF 1A]\n---\n# 中文筆記\n\n```cpp\nint y;\n```\n', encoding='utf-8')
            (folder / 'README.md').write_text('ignore', encoding='utf-8')
            files = list(entries(notes))[0][1]
            self.assertEqual([p.name for p in files], ['01_Note.md', '02_Example.cpp'])
            doc, count = assemble(notes, {'show_hash': True})
            self.assertEqual(count, 2)
            headings = [b for b in doc['blocks'] if b['t'] == 'Header']
            self.assertEqual(len(headings), 4)
            self.assertEqual(headings[-1]['c'][1][0], 'problem-index')
            hashes = [b for b in doc['blocks'] if b['t'] == 'RawBlock' and 'SHA256:' in b['c'][1]]
            self.assertEqual(len(hashes), 2)
            self.assertTrue(any('CF 1A' in plain(b) for b in doc['blocks']))


if __name__ == '__main__':
    unittest.main()
