"""Shared project paths, batch processing, and output naming."""
from collections import Counter
from datetime import date
from pathlib import Path
import re
import unicodedata

from lxml import html

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def project_path(value):
    path = Path(value)
    return path if path.is_absolute() else PROJECT_ROOT / path


def select_sources(value, parser):
    if value is not None:
        return [project_path(value)]
    sources = sorted(p for p in (PROJECT_ROOT / '0-raw').iterdir()
                     if p.is_file() and p.suffix.lower() in ('.html', '.htm'))
    if not sources:
        parser.error('No HTML files found in 0-raw.')
    return sources


def require_single_output(sources, parser, *options):
    if len(sources) > 1 and any(option is not None for option in options):
        parser.error('Custom output paths require an explicit source or exactly one HTML file.')


def run_batch(sources, targets, operation):
    """Check output collisions first, then process each book independently."""
    def path_key(path):
        # Detect conflicts on case-insensitive filesystems as well.
        return unicodedata.normalize('NFC', str(path)).casefold()

    jobs = []
    failed = 0
    for source in sources:
        try:
            paths = tuple(project_path(p).resolve() for p in targets(source))
            jobs.append((source, paths))
        except Exception as error:
            print(f'FAILED {source.name}: {error}')
            failed += 1
    counts = Counter(path_key(path) for _, paths in jobs for path in paths)
    succeeded = skipped = 0
    for source, paths in jobs:
        if any(counts[path_key(path)] > 1 for path in paths):
            print(f'FAILED {source.name}: Output path conflicts with another source')
            failed += 1
            continue
        try:
            if operation(source, paths) is False:
                skipped += 1
                print(f'SKIPPED {source.name}: Output already exists')
            else:
                succeeded += 1
                print(f'OK {source.name}')
        except Exception as error:
            print(f'FAILED {source.name}: {error}')
            failed += 1
    print('=============================')
    print('Conversion Finished! :)')
    print(f'Succeeded: {succeeded}  Skipped: {skipped}')
    if failed:
        print(f'Failed: {failed}')
    print('=============================')
    return 1 if failed else 0


def epub_filename(source):
    """Name an EPUB using its title, word count, authors, and publication date."""
    with Path(source).open('rb') as stream:
        doc = html.parse(stream)
    meta = doc.xpath('//*[@id="preface"]/div')[0]
    title = ' '.join(meta.xpath('./h1')[0].text_content().split())
    authors = meta.xpath('./div[contains(concat(" ", normalize-space(@class), " "), " byline ")]//*[@rel="author"]')
    if not authors:
        raise ValueError('Missing author byline')
    author = ', '.join(' '.join(a.text_content().split()) for a in authors)
    stats = ' '.join(meta.xpath(
        './dl[contains(concat(" ", normalize-space(@class), " "), " tags ")]//text()'
    ))
    words = re.search(r'\bWords:\s*([0-9]+(?:,[0-9]{3})*)\b', stats)
    published = re.search(r'\bPublished:\s*(\d{4}-\d{2}-\d{2})\b', stats)
    if not words or not published:
        raise ValueError('Output naming requires Words and Published metadata')
    word_count = format(int(words.group(1).replace(',', '')), ',')
    publication_date = date.fromisoformat(published.group(1)).strftime('%Y%m%d')

    def safe_part(value):
        return re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', value).rstrip(' .')

    return f'{safe_part(title)} [{word_count}][{safe_part(author)}][{publication_date}].epub'
