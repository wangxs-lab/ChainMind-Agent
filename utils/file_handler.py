"""知识文件读取。仅在重建向量库时依赖文档加载器。"""

import hashlib
import os


def get_file_md5_hex(filepath: str) -> str | None:
    if not os.path.isfile(filepath):
        return None
    digest = hashlib.md5()
    with open(filepath, "rb") as file:
        for chunk in iter(lambda: file.read(4096), b""):
            digest.update(chunk)
    return digest.hexdigest()


def listdir_with_allowed_type(path: str, allowed_types: tuple[str, ...]) -> tuple[str, ...]:
    if not os.path.isdir(path):
        return ()
    suffixes = tuple(
        item.lower() if item.startswith(".") else f".{item.lower()}" for item in allowed_types
    )
    files = []
    for name in os.listdir(path):
        file_path = os.path.join(path, name)
        if os.path.isfile(file_path) and name.lower().endswith(suffixes):
            files.append(file_path)
    return tuple(sorted(files))


def txt_loader(filepath: str):
    from langchain_community.document_loaders import TextLoader

    return TextLoader(filepath, encoding="utf-8").load()


def pdf_loader(filepath: str):
    from langchain_community.document_loaders import PyPDFLoader

    return PyPDFLoader(filepath).load()
