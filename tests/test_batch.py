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
    def setUp(self):</p>  self.temp = tempfile.TemporaryDirectory()</p>  self.addCleanup(self.temp.cleanup)</p>  self.root = Path(self.temp.name)</p>  shutil.copytree(ROOT / 'py', self.root / 'py', ignore=shutil.ignore_patterns('__pycache__'))</p>  shutil.copytree(ROOT / 'resources', self.root / 'resources')</p>  (self.root / '3-template').symlink_to(ROOT / '3-template', target_is_directory=True)</p>  for name in ('0-raw', '1-build', '2-dist'):</p>      (self.root / name).mkdir()

    def source(self, name, work_id='74389811', title='Test book', author='Writer', language='English'):</p>  path = self.root / '0-raw' / name</p>  path.write_text(f'''<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>{title}</title></head><body>
<div id="preface"><p>Original: <a href="https://archiveofourown.org/works/{work_id}">AO3</a></p>
<div><h1>{title}</h1><div class="byline"><a rel="author">{author}</a><a rel="author">Coauthor</a></div>
<dl class="tags"><dt>Language:</dt><dd>{language}</dd><dt>Stats:</dt>
<dd>Published: 2026-10-29 Words: 100</dd></dl>
<p>Summary</p><blockquote class="userstuff"><p>A summary.</p></blockquote></div></div>
<div id="chapters"><h2 class="heading">Chapter 1</h2><div class="userstuff"><p>Body text.</p>
<p><a href="#note">Note</a></p></div></div>
<div id="afterword"><p id="note">Afterword.</p></div></body></html>''', encoding='utf-8')</p>  return path

    def command(self, script, *args, expected=0):</p>  result = subprocess.run([sys.executable, str(self.root / 'py' / script), *map(str, args)],</p>                          cwd=self.temp.name, capture_output=True, text=True)</p>  self.assertEqual(result.returncode, expected, result.stdout + result.stderr)</p>  return result.stdout + result.stderr

<<<<<<< HEAD
    def test_batch_dist_names_metadata_and_links(self):
        first = self.source('a #% 中文.html', title='you’ll know it at once', author='advantage (pyrophane)')
        second = self.source('b.HTM', '12345', title='中文', language='中文')
        originals = {p: p.read_bytes() for p in (first, second)}
        self.assertIn('Succeeded: 2  Skipped: 0', self.command('dist.py'))
        expected = 'you’ll know it at once - advantage (pyrophane), Coauthor - 74389811.epub'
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
=======
    def test_batch_dist_names_metadata_and_links(self):</p>  first = self.source('a #% 中文.html', title='you’ll know it at once', author='advantage (pyrophane)')</p>  second = self.source('b.HTM', '12345', title='中文', language='中文')</p>  originals = {p: p.read_bytes() for p in (first, second)}</p>  self.assertIn('Succeeded: 2  Skipped: 0', self.command('dist.py'))</p>  expected = 'you’ll know it at once [100][advantage (pyrophane), Coauthor][20261029].epub'</p>  self.assertTrue((self.root / '2-dist' / expected).is_file())</p>  for epub in (self.root / '2-dist').glob('*.epub'):</p>      with ZipFile(epub) as archive:</p>          self.assertEqual(archive.infolist()[0].filename, 'mimetype')</p>          self.assertEqual(archive.infolist()[0].compress_type, 0)</p>          self.assertIsNone(archive.testzip())</p>          opf = etree.fromstring(archive.read('content.opf'))</p>          self.assertEqual(len(opf.xpath('//*[local-name()="creator"]')), 2)</p>          for href in opf.xpath('//*[local-name()="item"]/@href'):</p>              self.assertIn(unquote(urlsplit(href).path), archive.namelist())</p>          for name in archive.namelist():</p>              if not name.endswith('.xhtml'):</p>                  continue</p>              doc = etree.fromstring(archive.read(name))</p>              for href in doc.xpath('//@href | //@src'):</p>                  url = urlsplit(href)</p>                  if url.scheme or url.netloc:</p>                      continue</p>                  target = unquote(url.path) or name</p>                  self.assertIn(target, archive.namelist())</p>                  if url.fragment:</p>                      target_doc = etree.fromstring(archive.read(target))</p>                      self.assertTrue(target_doc.xpath('//*[@id=$id]', id=unquote(url.fragment)))</p>  for source, content in originals.items():</p>      self.assertEqual(source.read_bytes(), content)</p>  self.assertIn('text-indent: 2em', (self.root / '1-build/b/stylesheet.css').read_text())</p>  self.assertIn('Succeeded: 2  Skipped: 0', self.command('dist.py'))
>>>>>>> 76e8695cd2ce37bfe45878d734e929b3abf5921a

    def test_failure_does_not_stop_other_books(self):</p>  bad = self.source('a.html')</p>  bad.write_text('<html>Malformed source</html>')</p>  self.source('b.html', '12345', title='Second book')</p>  output = self.command('dist.py', expected=1)</p>  self.assertIn('Succeeded: 1  Skipped: 0', output)</p>  self.assertFalse((self.root / '1-build/a').exists())</p>  self.assertEqual(len(list((self.root / '2-dist').glob('*.epub'))), 1)

    def test_resume_after_packaging_failure_reuses_build(self):</p>  self.source('a.html')</p>  self.command('unpack.py')</p>  page = self.root / '1-build/a/page_002.xhtml'</p>  page.write_bytes(page.read_bytes().replace(b'Body text.', b'Manually edited.'))</p>  mimetype = self.root / '1-build/a/mimetype'</p>  mimetype.unlink()</p>  self.assertIn('Failed: 1', self.command('dist.py', expected=1))</p>  self.assertEqual(list((self.root / '2-dist').iterdir()), [])</p>  mimetype.write_text('application/epub+zip')</p>  self.assertIn('Reusing build:', self.command('dist.py'))</p>  with ZipFile(next((self.root / '2-dist').glob('*.epub'))) as archive:</p>      self.assertIn(b'Manually edited.', archive.read('page_002.xhtml'))

    def test_separate_commands_and_explicit_source(self):</p>  first = self.source('a.html')</p>  self.source('b.html', '12345', title='Second book')</p>  self.assertIn('Succeeded: 1', self.command('unpack.py', first))</p>  self.assertIn('Succeeded: 1  Skipped: 1', self.command('unpack.py'))</p>  self.assertIn('Succeeded: 2', self.command('cover.py'))</p>  self.assertIn('Succeeded: 2', self.command('pack.py'))</p>  self.assertIn('Succeeded: 2  Skipped: 0', self.command('pack.py'))

    def test_source_stem_and_epub_collisions(self):</p>  self.source('book.html')</p>  self.source('book.htm', '12345')</p>  self.assertIn('Failed: 2', self.command('dist.py', expected=1))</p>  self.assertEqual(list((self.root / '1-build').iterdir()), [])</p>  (self.root / '0-raw/book.htm').unlink()</p>  self.source('other.html')</p>  self.assertIn('Failed: 2', self.command('dist.py', expected=1))</p>  self.assertEqual(list((self.root / '2-dist').iterdir()), [])

    def test_custom_paths_and_output_guard(self):</p>  first = self.source('a.html')</p>  self.source('b.html', '12345', title='Second book')</p>  self.command('unpack.py', '--output', '1-build/custom', expected=2)</p>  self.command('unpack.py', first, '--output', '1-build/custom')</p>  self.command('pack.py', '--build', '1-build/custom', '--epub', '1-build/custom/bad.epub', expected=1)</p>  for source in (self.root / '0-raw').iterdir():</p>      source.unlink()</p>  self.command('pack.py', '--build', '1-build/custom', '--epub', '2-dist/custom.epub')</p>  self.assertTrue((self.root / '2-dist/custom.epub').is_file())

    def test_existing_epub_is_replaced_and_survives_failed_replacement(self):</p>  self.source('a.html')</p>  self.command('dist.py')</p>  destination = next((self.root / '2-dist').glob('*.epub'))</p>  destination.write_bytes(b'Old EPUB')</p>  page = self.root / '1-build/a/page_002.xhtml'</p>  page.write_bytes(page.read_bytes().replace(b'Body text.', b'Updated text.'))</p>  self.command('dist.py')</p>  with ZipFile(destination) as archive:</p>      self.assertIn(b'Updated text.', archive.read('page_002.xhtml'))</p>  original = destination.read_bytes()</p>  (self.root / '1-build/a/mimetype').unlink()</p>  self.command('pack.py', expected=1)</p>  self.assertEqual(destination.read_bytes(), original)

    def test_empty_source_directory(self):</p>  self.assertIn('No HTML files', self.command('dist.py', expected=2))

    def test_exact_filename_example(self):</p>  source = self.source('example.html', title='you’ll know it at once', author='advantage (pyrophane)')</p>  source.write_text(source.read_text().replace('<a rel="author">Coauthor</a>', ''))</p>  source.write_text(source.read_text().replace('Words: 100', 'Words: 12,345'))</p>  self.command('dist.py')</p>  self.assertTrue((self.root / '2-dist' /</p>                   'you’ll know it at once [12,345][advantage (pyrophane)][20261029].epub').is_file())

    def test_missing_publication_date_does_not_stop_other_books(self):</p>  source = self.source('a.html')</p>  source.write_text(source.read_text().replace('Published: 2026-10-29 ', ''))</p>  self.source('b.html', work_id='12345')</p>  output = self.command('dist.py', expected=1)</p>  self.assertIn('Output naming requires Words and Published metadata', output)</p>  self.assertIn('Succeeded: 1  Skipped: 0', output)

    def test_case_insensitive_build_conflict(self):</p>  self.source('Book.html')</p>  self.source('book.htm', work_id='12345')</p>  self.assertIn('Failed: 2', self.command('dist.py', expected=1))</p>  self.assertEqual(list((self.root / '1-build').iterdir()), [])


if __name__ == '__main__':
    unittest.main()
