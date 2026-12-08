"""Exercise batch CLI behavior in an isolated project with synthetic AO3 downloads."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import unquote, urlsplit
from zipfile import ZipFile

from lxml import etree

ROOT = Path(__file__).resolve().parents[1]


class BatchConversionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        shutil.copytree(ROOT / 'py', self.root / 'py', ignore=shutil.ignore_patterns('__pycache__'))
        shutil.copytree(ROOT / 'resources', self.root / 'resources')
        (self.root / '3-template').symlink_to(ROOT / '3-template', target_is_directory=True)
        for name in ('0-raw', '1-build', '2-dist'):
            (self.root / name).mkdir()

    def source(self, name, work_id='74389811', title='Test book', author='Writer', language='English'):
        path = self.root / '0-raw' / name
        path.write_text(f'''<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>{title}</title></head><body>
<div id="preface"><p>Original: <a href="https://archiveofourown.org/works/{work_id}">AO3</a></p>
<div><h1>{title}</h1><div class="byline"><a rel="author">{author}</a><a rel="author">Coauthor</a></div>
<dl class="tags"><dt>Language:</dt><dd>{language}</dd><dt>Stats:</dt>
<dd>Published: 2026-10-29 Words: 100</dd></dl>
<p>Summary</p><blockquote class="userstuff"><p>A summary.</p></blockquote></div></div>
<div id="chapters"><h2 class="heading">Chapter 1</h2><div class="userstuff"><p>Body text.</p>
<p><a href="#note">Note</a></p></div></div>
<div id="afterword"><p id="note">Afterword.</p></div></body></html>''', encoding='utf-8')
        return path

    def command(self, script, *args, expected=0):
        result = subprocess.run([sys.executable, str(self.root / 'py' / script), *map(str, args)],
                                cwd=self.temp.name, capture_output=True, text=True)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def test_batch_dist_names_metadata_and_links(self):
        first = self.source('a #% 中文.html', title='you’ll know it at once', author='advantage (pyrophane)')
        second = self.source('b.HTM', '12345', title='中文', language='中文')
        originals = {p: p.read_bytes() for p in (first, second)}
        self.assertIn('Succeeded: 2  Skipped: 0', self.command('dist.py'))
        expected = 'you’ll know it at once [100][advantage (pyrophane), Coauthor][20261029].epub'
        self.assertTrue((self.root / '2-dist' / expected).is_file())
        for epub in (self.root / '2-dist').glob('*.epub'):
            with ZipFile(epub) as archive:
                self.assertEqual(archive.infolist()[0].filename, 'mimetype')
                self.assertEqual(archive.infolist()[0].compress_type, 0)
                self.assertIsNone(archive.testzip())
                opf = etree.fromstring(archive.read('content.opf'))
                self.assertEqual(len(opf.xpath('//*[local-name()="creator"]')), 2)
                for href in opf.xpath('//*[local-name()="item"]/@href'):
                    self.assertIn(unquote(urlsplit(href).path), archive.namelist())
                for name in archive.namelist():
                    if not name.endswith('.xhtml'):
                        continue
                    doc = etree.fromstring(archive.read(name))
                    for href in doc.xpath('//@href | //@src'):
                        url = urlsplit(href)
                        if url.scheme or url.netloc:
                            continue
                        target = unquote(url.path) or name
                        self.assertIn(target, archive.namelist())
                        if url.fragment:
                            target_doc = etree.fromstring(archive.read(target))
                            self.assertTrue(target_doc.xpath('//*[@id=$id]', id=unquote(url.fragment)))
        for source, content in originals.items():
            self.assertEqual(source.read_bytes(), content)
        chinese_css = (self.root / '1-build/b/stylesheet.css').read_text()
        self.assertEqual(chinese_css.count('.userstuff2 .calibre7'), 1)
        self.assertIn('.userstuff2 .calibre7 {\n  margin: 0;\n  padding: 0;\n  text-indent: 2em;\n}', chinese_css)
        english_css = (self.root / '1-build' / first.stem / 'stylesheet.css').read_text()
        self.assertEqual(english_css.count('.userstuff2 .calibre7'), 1)
        self.assertIn('text-indent: 1.5em;', english_css)
        self.assertIn('Succeeded: 2  Skipped: 0', self.command('dist.py'))

    def test_failure_does_not_stop_other_books(self):
        bad = self.source('a.html')
        bad.write_text('<html>Malformed source</html>')
        self.source('b.html', '12345', title='Second book')
        output = self.command('dist.py', expected=1)
        self.assertIn('Succeeded: 1  Skipped: 0', output)
        self.assertFalse((self.root / '1-build/a').exists())
        self.assertEqual(len(list((self.root / '2-dist').glob('*.epub'))), 1)

    def test_resume_after_packaging_failure_reuses_build(self):
        self.source('a.html')
        self.command('unpack.py')
        page = self.root / '1-build/a/page_002.xhtml'
        page.write_bytes(page.read_bytes().replace(b'Body text.', b'Manually edited.'))
        mimetype = self.root / '1-build/a/mimetype'
        mimetype.unlink()
        self.assertIn('Failed: 1', self.command('dist.py', expected=1))
        self.assertEqual(list((self.root / '2-dist').iterdir()), [])
        mimetype.write_text('application/epub+zip')
        self.assertIn('Reusing build:', self.command('dist.py'))
        with ZipFile(next((self.root / '2-dist').glob('*.epub'))) as archive:
            self.assertIn(b'Manually edited.', archive.read('page_002.xhtml'))

    def test_separate_commands_and_explicit_source(self):
        first = self.source('a.html')
        self.source('b.html', '12345', title='Second book')
        self.assertIn('Succeeded: 1', self.command('unpack.py', first))
        self.assertIn('Succeeded: 1  Skipped: 1', self.command('unpack.py'))
        self.assertIn('Succeeded: 2', self.command('cover.py'))
        self.assertIn('Succeeded: 2', self.command('pack.py'))
        self.assertIn('Succeeded: 2  Skipped: 0', self.command('pack.py'))

    def test_source_stem_and_epub_collisions(self):
        self.source('book.html')
        self.source('book.htm', '12345')
        self.assertIn('Failed: 2', self.command('dist.py', expected=1))
        self.assertEqual(list((self.root / '1-build').iterdir()), [])
        (self.root / '0-raw/book.htm').unlink()
        self.source('other.html')
        self.assertIn('Failed: 2', self.command('dist.py', expected=1))
        self.assertEqual(list((self.root / '2-dist').iterdir()), [])

    def test_custom_paths_and_output_guard(self):
        first = self.source('a.html')
        self.source('b.html', '12345', title='Second book')
        self.command('unpack.py', '--output', '1-build/custom', expected=2)
        self.command('unpack.py', first, '--output', '1-build/custom')
        self.command('pack.py', '--build', '1-build/custom', '--epub', '1-build/custom/bad.epub', expected=1)
        for source in (self.root / '0-raw').iterdir():
            source.unlink()
        self.command('pack.py', '--build', '1-build/custom', '--epub', '2-dist/custom.epub')
        self.assertTrue((self.root / '2-dist/custom.epub').is_file())

    def test_existing_epub_is_replaced_and_survives_failed_replacement(self):
        self.source('a.html')
        self.command('dist.py')
        destination = next((self.root / '2-dist').glob('*.epub'))
        destination.write_bytes(b'Old EPUB')
        page = self.root / '1-build/a/page_002.xhtml'
        page.write_bytes(page.read_bytes().replace(b'Body text.', b'Updated text.'))
        self.command('dist.py')
        with ZipFile(destination) as archive:
            self.assertIn(b'Updated text.', archive.read('page_002.xhtml'))
        original = destination.read_bytes()
        (self.root / '1-build/a/mimetype').unlink()
        self.command('pack.py', expected=1)
        self.assertEqual(destination.read_bytes(), original)

    def test_make_commands_in_isolated_project(self):
        shutil.copy2(ROOT / 'Makefile', self.root / 'Makefile')
        self.source('english.html', title='English book')
        self.source('chinese.html', '12345', title='中文', language='中文')
        for target in ('help', 'unpack', 'cover', 'pack', 'dist'):
            result = subprocess.run(['make', target, f'PYTHON={sys.executable}'],
                                    cwd=self.root, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        outputs = {p.name: p.read_bytes() for p in (self.root / '2-dist').glob('*.epub')}
        self.assertEqual(len(outputs), 2)
        result = subprocess.run(['make', 'reset', f'PYTHON={sys.executable}'],
                                cwd=self.root, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(outputs, {p.name: p.read_bytes() for p in (self.root / '2-dist').glob('*.epub')})
        for name in ('0-raw', '1-build'):
            self.assertEqual([p.name for p in (self.root / name).iterdir()], ['.gitkeep'])

    def test_empty_source_directory(self):
        self.assertIn('No HTML files', self.command('dist.py', expected=2))

    def test_exact_filename_example(self):
        source = self.source('example.html', title='you’ll know it at once', author='advantage (pyrophane)')
        source.write_text(source.read_text().replace('<a rel="author">Coauthor</a>', ''))
        source.write_text(source.read_text().replace('Words: 100', 'Words: 12,345'))
        self.command('dist.py')
        self.assertTrue((self.root / '2-dist' /
                         'you’ll know it at once [12,345][advantage (pyrophane)][20261029].epub').is_file())

    def test_missing_publication_date_does_not_stop_other_books(self):
        source = self.source('a.html')
        source.write_text(source.read_text().replace('Published: 2026-10-29 ', ''))
        self.source('b.html', work_id='12345')
        output = self.command('dist.py', expected=1)
        self.assertIn('Output naming requires Words and Published metadata', output)
        self.assertIn('Succeeded: 1  Skipped: 0', output)

    def test_case_insensitive_build_conflict(self):
        self.source('Book.html')
        self.source('book.htm', work_id='12345')
        self.assertIn('Failed: 2', self.command('dist.py', expected=1))
        self.assertEqual(list((self.root / '1-build').iterdir()), [])


if __name__ == '__main__':
    unittest.main()
