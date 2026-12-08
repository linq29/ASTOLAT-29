"""Unpack and package every AO3 HTML download, one book at a time."""
from pathlib import Path
import argparse

from common import epub_filename, run_batch, select_sources
from pack import pack_book
from unpack import unpack_book


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, nargs='?', help='HTML path; defaults to all HTML files in 0-raw')
    args = parser.parse_args()
    sources = select_sources(args.source, parser)

    def distribute(source, paths):
        build, destination = paths
        if build.exists():
            print(f'Reusing build: {build}')
        else:
            unpack_book(source, Path('resources/css'), build)
        return pack_book(build, destination)

    return run_batch(
        sources,
        lambda source: [Path('1-build') / source.stem,
                        Path('2-dist') / epub_filename(source)],
        distribute,
    )


if __name__ == '__main__':
    raise SystemExit(main())
