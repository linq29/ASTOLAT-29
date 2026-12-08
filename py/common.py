"""Shared project paths, source selection, and output naming."""
from pathlib import Path
from datetime import date
import re
from lxml import html

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def project_path(value):
    path = Path(value)
    return path if path.is_absolute() else PROJECT_ROOT / path


def select_source(value, parser):
    if value is not None:
        return project_path(value)
    sources = sorted(p for p in (PROJECT_ROOT / '0-raw').iterdir()
                     if p.is_file() and p.suffix.lower() in ('.html', '.htm'))
    if len(sources) != 1:
        parser.error(f'Expected exactly one HTML file in 0-raw; found {len(sources)}.')
    return sources[0]


def epub_filename(source):
    """Name the final EPUB using AO3 title, word count, byline, and publication date."""
    with Path(source).open('rb') as stream:
        doc = html.parse(stream)
    meta = doc.xpath('//*[@id="preface"]/div')[0]
    title = ' '.join(meta.xpath('./h1')[0].text_content().split())
    authors = meta.xpath('./div[contains(concat(" ", normalize-space(@class), " "), " byline ")]//*[@rel="author"]')
    if not authors:
        raise ValueError('Missing author byline')
    author = ', '.join(' '.join(a.text_content().split()) for a in authors)
    stats = meta.xpath('./dl[contains(concat(" ", normalize-space(@class), " "), " tags ")]/dd[last()]')[0].text_content()
    words = re.search(r'Words:\s*([\d,]+)', stats)
    published = re.search(r'Published:\s*(\d{4}-\d{2}-\d{2})', stats)
    if not words or not published:
        raise ValueError('Output naming requires Words and Published metadata')
    publication_date = date.fromisoformat(published.group(1)).strftime('%Y%m%d')
    # Replace characters that cannot be used in portable filenames.
    def safe_part(value):
        return re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', value).rstrip(' .')
    return f'{safe_part(title)} [{int(words.group(1).replace(",", "")):,}][{safe_part(author)}][{publication_date}].epub'

