"""读取 YAML 配置。"""

import yaml

from utils.path_tools import get_abs_path


def _load(relative_path: str) -> dict:
    with open(get_abs_path(relative_path), "r", encoding="utf-8") as file:
        return yaml.safe_load(file)


rag_conf = _load("config/rag.yml")
chroma_conf = _load("config/chroma.yml")
prompts_conf = _load("config/prompts.yml")
agent_conf = _load("config/agent.yml")
