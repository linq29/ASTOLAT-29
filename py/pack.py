"""Package an existing EPUB build without converting the source again."""
from pathlib import Path
import argparse
import tempfile
from zipfile import ZipFile, ZIP_STORED, ZIP_DEFLATED

from common import project_path, select_source, epub_filename


def package_epub(build, destination):
    """Create an archive outside the build, then publish it without overwriting."""
    build, destination = project_path(build).resolve(), project_path(destination).resolve()
    if destination.is_relative_to(build):
        raise ValueError('EPUB destination must be outside the build directory')
    if destination.exists():
        raise FileExistsError(f'EPUB already exists: {destination}')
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
        # An exclusive hard link publishes only the completed archive.
        destination.hardlink_to(archive_path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, nargs='?', help='HTML used for the default build path and EPUB filename')
    parser.add_argument('--build', type=Path, help='Existing build directory (default: 1-build/<source stem>)')
    parser.add_argument('--epub', type=Path, help='EPUB destination (default: metadata-based filename in 2-dist)')
    args = parser.parse_args()
    source = None
    if args.source is not None or args.build is None or args.epub is None:
        source = select_source(args.source, parser)
    build = project_path(args.build or Path('1-build') / source.stem)
    destination = project_path(args.epub or Path('2-dist') / epub_filename(source))
    try:
        package_epub(build, destination)
    except (ValueError, FileExistsError) as error:
        parser.error(str(error))
    print(f'EPUB: {destination}')


if __name__ == '__main__':
    main()
