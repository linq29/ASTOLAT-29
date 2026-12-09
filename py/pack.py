"""Package an existing EPUB build without converting the source again."""
from pathlib import Path
import argparse
import tempfile
import unicodedata
from zipfile import ZipFile, ZIP_STORED, ZIP_DEFLATED

from common import PROJECT_ROOT, project_path, select_sources, require_single_output, run_batch, epub_filename


def package_epub(build, destination):
    """Create a complete archive, then atomically replace the destination."""
    build, destination = project_path(build).resolve(), project_path(destination).resolve()
    if destination.is_relative_to(build):
        raise ValueError('EPUB destination must be outside the build directory')
    for name in ('mimetype', 'META-INF/container.xml', 'content.opf'):
        if not (build / name).is_file():
            raise ValueError(f'Missing required build file: {name}')
    destination.parent.mkdir(parents=True, exist_ok=True)
    # Stage outside the build so the archive cannot include itself.
    with tempfile.TemporaryDirectory(prefix='.epub-', dir=destination.parent) as staging:
        archive_path = Path(staging) / 'book.epub'
        with ZipFile(archive_path, 'x') as archive:
            archive.write(build / 'mimetype', 'mimetype', compress_type=ZIP_STORED)
            for path in sorted(build.rglob('*')):
                if path.is_file() and path != build / 'mimetype':
                    archive.write(path, path.relative_to(build).as_posix(), compress_type=ZIP_DEFLATED)
        # Keep the old EPUB intact until the replacement is complete.
        archive_path.replace(destination)


def pack_book(build, destination):
    package_epub(build, destination)
    print(f'EPUB: {destination}')
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, nargs='?', help='HTML path; defaults to all HTML files in 0-raw')
    parser.add_argument('--build', type=Path, help='Existing build directory for one source')
    parser.add_argument('--epub', type=Path, help='EPUB destination for one source')
    args = parser.parse_args()
    if args.source is None and args.build is not None and args.epub is not None:
        # Explicit build and destination do not require the original HTML.
        sources = [project_path(args.build)]
    else:
        sources = select_sources(args.source, parser)
    require_single_output(sources, parser, args.build, args.epub)
    destination_dir = PROJECT_ROOT / '2-dist'

    def name_key(name):
        return unicodedata.normalize('NFC', name).casefold()

    existing = {}
    if destination_dir.is_dir():
        existing = {name_key(path.name): path for path in destination_dir.iterdir()}
    reserved = set(existing)

    def targets(source):
        build = args.build or Path('1-build') / source.stem
        if args.epub is not None:
            return [build, args.epub]

        name = epub_filename(source)
        if name_key(name) in reserved:
            while True:
                print(f'\n=============================\n{name}\nOverwrite? [Y/N]\n=============================', flush=True)
                try:
                    answer = input().strip().upper()
                except EOFError:
                    raise ValueError('No overwrite response received') from None
                if answer == 'Y':
                    return [build, existing.get(name_key(name), destination_dir / name)]
                if answer == 'N':
                    break
                print('Please enter Y or N.')

        number = 0
        while name_key(name) in reserved:
            number += 1
            suffix = f' {number}'
            base = Path(epub_filename(source, max_bytes=180 - len(suffix)))
            name = f'{base.stem}{suffix}{base.suffix}'
        reserved.add(name_key(name))
        return [build, destination_dir / name]

    return run_batch(
        sources,
        targets,
        lambda source, paths: pack_book(*paths),
    )


if __name__ == '__main__':
    raise SystemExit(main())
