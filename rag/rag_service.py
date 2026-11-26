from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate

from model.factory import get_chat_model
from rag.vector_store import VectorStoreService
from utils.prompt_loader import load_rag_summarize_prompts


class RagSummaryService:
    def __init__(self) -> None:
        self.retriever = VectorStoreService().get_retriever()
        self.chain = PromptTemplate.from_template(load_rag_summarize_prompts()) | get_chat_model() | StrOutputParser()

    def rag_summarize(self, query: str) -> str:
        documents = self.retriever.invoke(query)
        if not documents:
            return "资料不足，无法判定。知识库没有召回到与问题对应的内容。"
        context = "\n".join(
            f"【参考资料{index}】{doc.page_content}" for index, doc in enumerate(documents, start=1)
        )
        return self.chain.invoke({"input": query, "context": context})
