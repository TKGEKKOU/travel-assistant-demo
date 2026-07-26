import os
import re
from pathlib import Path
from typing import Optional

import numpy as np
from langchain_core.tools import tool
from zai import ZhipuAiClient

basic_dir = Path(__file__).resolve().parent.parent

with open(f"{basic_dir}/order_faq.md", encoding="utf8") as f:
    faq_text = f.read()

docs = [{"page_content": txt} for txt in re.split(r"(?=\n##)", faq_text)]


def get_zhipu_client() -> Optional[ZhipuAiClient]:
    api_key = os.getenv("ZHIPU_API_KEY")
    if not api_key:
        return None
    return ZhipuAiClient(api_key=api_key)


class ZhipuEmbeddings:
    """智谱 Embedding-3 封装类（兼容原接口）"""

    def __init__(self, model="embedding-3", dimensions=512):
        self.model = model
        self.dimensions = dimensions

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        client = get_zhipu_client()
        if client is None:
            raise RuntimeError("ZHIPU_API_KEY is not configured")
        response = client.embeddings.create(
            model=self.model,
            input=texts[:64],
            dimensions=self.dimensions,
        )
        return [item.embedding for item in response.data]

    def embed_query(self, text: str) -> list[float]:
        client = get_zhipu_client()
        if client is None:
            raise RuntimeError("ZHIPU_API_KEY is not configured")
        response = client.embeddings.create(
            model=self.model,
            input=[text],
            dimensions=self.dimensions,
        )
        return response.data[0].embedding


embeddings_model = ZhipuEmbeddings(model="embedding-3", dimensions=512)


class VectorStoreRetriever:
    def __init__(self, docs: list, vectors: list):
        self._arr = np.array(vectors)
        self._docs = docs

    @classmethod
    def from_docs(cls, docs):
        embeddings = embeddings_model.embed_documents([doc["page_content"] for doc in docs])
        return cls(docs, embeddings)

    def query(self, query: str, k: int = 5) -> list[dict]:
        embed = embeddings_model.embed_query(query)
        scores = np.array(embed) @ self._arr.T
        top_k_idx = np.argpartition(scores, -k)[-k:]
        top_k_idx_sorted = top_k_idx[np.argsort(-scores[top_k_idx])]
        return [{**self._docs[idx], "similarity": scores[idx]} for idx in top_k_idx_sorted]


retriever: Optional[VectorStoreRetriever] = None


def get_retriever() -> Optional[VectorStoreRetriever]:
    """Create the vector retriever lazily so app startup does not require network access."""
    global retriever
    if retriever is None:
        try:
            retriever = VectorStoreRetriever.from_docs(docs)
        except Exception:
            return None
    return retriever


def fallback_policy_search(query: str, k: int = 2) -> list[dict]:
    """Local text fallback used when the embedding service is unavailable."""
    normalized_query = query.lower()
    query_terms = [term for term in re.split(r"\s+", normalized_query) if term]

    scored_docs = []
    for doc in docs:
        content = doc["page_content"]
        normalized_content = content.lower()
        score = 0
        if normalized_query and normalized_query in normalized_content:
            score += len(normalized_query) * 2
        score += sum(normalized_content.count(term) * len(term) for term in query_terms)
        if not query_terms:
            score += sum(1 for char in normalized_query if char in normalized_content)
        scored_docs.append((score, doc))

    scored_docs.sort(key=lambda item: item[0], reverse=True)
    matches = [doc for score, doc in scored_docs if score > 0]
    return matches[:k] or docs[:k]


@tool
def lookup_policy(query: str) -> str:
    """查询公司政策，检查某些选项是否允许。"""
    active_retriever = get_retriever()
    result_docs = active_retriever.query(query, k=2) if active_retriever else fallback_policy_search(query, k=2)
    return "\n\n".join([doc["page_content"] for doc in result_docs])


if __name__ == "__main__":
    print(lookup_policy("怎么才能退票呢？"))
