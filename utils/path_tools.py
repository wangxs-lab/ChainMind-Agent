"""工程根目录与相对路径。"""

import os


def get_project_root() -> str:
    current_dir = os.path.dirname(os.path.abspath(__file__))
    return os.path.dirname(current_dir)


def get_abs_path(relative_path: str) -> str:
    return os.path.join(get_project_root(), relative_path)
