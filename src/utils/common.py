from pathlib import Path
from typing import Union


def get_project_root():
    """
    Returns the absolute path of the root project directory.
    """
    return Path(__file__).parent.parent.parent.resolve()

def get_absolute_path(path: Union[str, Path]) -> Path:
    """
    Returns the absolute path of the given path.
    """
    path = Path(path)
    if path.is_absolute():
        return path
    return get_project_root() / path

def create_path_and_empty_file(file_path: Path):
    """
    Given a path, create all parent folders and the empty file itself, only if they do not exist.
    """
    file_path = Path(file_path)
    if not file_path.parent.exists():
        file_path.parent.mkdir(parents=True, exist_ok=True)
    if not file_path.exists():
        file_path.touch()
