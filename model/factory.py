"""按需创建聊天模型和嵌入模型。导入本模块不会访问网络。"""

import os

from dotenv import load_dotenv

from utils.config_handler import rag_conf
from utils.path_tools import get_project_root

load_dotenv(os.path.join(get_project_root(), ".env"), override=False)


def get_api_key() -> str:
    api_key = (os.getenv("DASHSCOPE_API_KEY") or os.getenv("OPENAI_API_KEY") or "").strip()
    if not api_key:
        env_path = os.path.join(get_project_root(), ".env")
        raise RuntimeError(
            "缺少模型 API Key。请把 .env.example 复制为 .env，并填写 DASHSCOPE_API_KEY。"
            f"当前查找文件：{env_path}。也可改用 OPENAI_API_KEY。"
        )
    return api_key


def get_chat_model():
    from langchain_openai import ChatOpenAI

    return ChatOpenAI(
        model=rag_conf["chat_model_name"],
        api_key=get_api_key(),
        base_url=rag_conf["base_url"],
    )


def get_embed_model():
    from langchain_community.embeddings import DashScopeEmbeddings

    api_key = get_api_key()
    os.environ.setdefault("DASHSCOPE_API_KEY", api_key)
    return DashScopeEmbeddings(
        model=rag_conf["embedding_model_name"],
        dashscope_api_key=api_key,
    )
