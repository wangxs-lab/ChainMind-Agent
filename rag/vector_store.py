import os

from langchain_chroma import Chroma
from langchain_text_splitters import RecursiveCharacterTextSplitter

from model.factory import get_embed_model
from utils.config_handler import chroma_conf
from utils.file_handler import get_file_md5_hex, listdir_with_allowed_type, pdf_loader, txt_loader
from utils.path_tools import get_abs_path


class VectorStoreService:
    def __init__(self) -> None:
        self.vector_store = Chroma(
            collection_name=chroma_conf["collection_name"],
            embedding_function=get_embed_model(),
            persist_directory=get_abs_path(chroma_conf["persist_directory"]),
        )
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=chroma_conf["chunk_size"],
            chunk_overlap=chroma_conf["chunk_overlap"],
            separators=chroma_conf["separators"],
        )

    def get_retriever(self):
        return self.vector_store.as_retriever(search_kwargs={"k": chroma_conf["k"]})

    def load_document(self) -> int:
        md5_path = get_abs_path(chroma_conf["md5_hex_store"])
        known = set()
        if os.path.isfile(md5_path):
            with open(md5_path, "r", encoding="utf-8") as file:
                known = {line.strip() for line in file if line.strip()}

        loaded = 0
        failures = []
        for path in listdir_with_allowed_type(
            get_abs_path(chroma_conf["data_path"]),
            tuple(chroma_conf["allow_knowledge_file_type"]),
        ):
            digest = get_file_md5_hex(path)
            if not digest or digest in known:
                continue
            try:
                suffix = os.path.splitext(path)[1].lower()
                documents = txt_loader(path) if suffix == ".txt" else pdf_loader(path)
                chunks = self.splitter.split_documents(documents)
                if not chunks:
                    continue
                self.vector_store.add_documents(chunks)
                with open(md5_path, "a", encoding="utf-8") as file:
                    file.write(digest + "\n")
                known.add(digest)
                loaded += 1
            except Exception as error:
                failures.append(f"{path}: {error}")
        if failures:
            raise RuntimeError("知识入库失败：" + " | ".join(failures))
        return loaded
