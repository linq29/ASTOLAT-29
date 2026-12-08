"""Clear source and build folders, preserving .gitkeep files and distribution files."""
from pathlib import Path
import shutil

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RESET_FOLDERS = ('0-raw', '1-build')


def reset():
    folders = [PROJECT_ROOT / name for name in RESET_FOLDERS]
    # Validate all targets before deleting anything.
    # Never follow a linked folder.
    for folder in folders:
        if folder.is_symlink() or (folder.exists() and not folder.is_dir()):
            raise ValueError(f'Reset target must be a real directory: {folder}')
    for folder in folders:
        folder.mkdir(exist_ok=True)
        for item in folder.iterdir():
            if item.name == '.gitkeep' and item.is_file() and not item.is_symlink():
                continue
            if item.is_symlink() or not item.is_dir():
                item.unlink()
            else:
                shutil.rmtree(item)
        (folder / '.gitkeep').touch(exist_ok=True)
        print(f'Cleared {folder.name}/')


if __name__ == '__main__':
    reset()
