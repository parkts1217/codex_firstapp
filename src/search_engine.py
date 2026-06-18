from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from google import genai
from google.genai import types
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from src.text_splitter import TextChunk


DEFAULT_EMBEDDING_MODEL = "gemini-embedding-001"


@dataclass(frozen=True)
class SearchResult:
    chunk: TextChunk
    score: float
    search_type: str = "tfidf"


class LocalSearchEngine:
    def __init__(self, chunks: list[TextChunk]) -> None:
        if not chunks:
            raise ValueError("검색 인덱스를 만들 문서 조각이 없습니다.")

        self._chunks = chunks
        self._vectorizer = TfidfVectorizer(
            analyzer="char_wb",
            ngram_range=(2, 5),
            min_df=1,
            lowercase=True,
        )
        self._matrix = self._vectorizer.fit_transform(chunk.text for chunk in chunks)

    def search(self, query: str, top_k: int = 5) -> list[SearchResult]:
        clean_query = query.strip()
        if not clean_query:
            return []

        query_vector = self._vectorizer.transform([clean_query])
        scores = cosine_similarity(query_vector, self._matrix).flatten()
        ranked_indexes = scores.argsort()[::-1][:top_k]

        results: list[SearchResult] = []
        for index in ranked_indexes:
            score = float(scores[index])
            if score <= 0:
                continue
            results.append(SearchResult(chunk=self._chunks[index], score=score, search_type="tfidf"))

        return results


class GeminiVectorSearchEngine:
    def __init__(
        self,
        chunks: list[TextChunk],
        api_key: str,
        embedding_model: str = DEFAULT_EMBEDDING_MODEL,
    ) -> None:
        if not chunks:
            raise ValueError("검색 인덱스를 만들 문서 조각이 없습니다.")
        if not api_key:
            raise ValueError("Gemini 임베딩 검색에는 API 키가 필요합니다.")

        self._chunks = chunks
        self._embedding_model = embedding_model
        self._client = genai.Client(api_key=api_key)
        self._matrix = self._embed_documents(chunks)

    def search(self, query: str, top_k: int = 5) -> list[SearchResult]:
        clean_query = query.strip()
        if not clean_query:
            return []

        query_vector = self._embed_query(clean_query)
        scores = cosine_similarity(query_vector.reshape(1, -1), self._matrix).flatten()
        ranked_indexes = scores.argsort()[::-1][:top_k]

        results: list[SearchResult] = []
        for index in ranked_indexes:
            score = float(scores[index])
            if score <= 0:
                continue
            results.append(SearchResult(chunk=self._chunks[index], score=score, search_type="vector"))

        return results

    def _embed_documents(self, chunks: list[TextChunk]) -> np.ndarray:
        response = self._client.models.embed_content(
            model=self._embedding_model,
            contents=[chunk.text for chunk in chunks],
            config=types.EmbedContentConfig(task_type="RETRIEVAL_DOCUMENT"),
        )
        vectors = [_extract_embedding_values(embedding) for embedding in response.embeddings or []]
        if len(vectors) != len(chunks):
            raise RuntimeError("문서 임베딩 개수가 문서 조각 개수와 일치하지 않습니다.")
        return _normalize_matrix(np.array(vectors, dtype=np.float32))

    def _embed_query(self, query: str) -> np.ndarray:
        response = self._client.models.embed_content(
            model=self._embedding_model,
            contents=query,
            config=types.EmbedContentConfig(task_type="RETRIEVAL_QUERY"),
        )
        embeddings = response.embeddings or []
        if not embeddings:
            raise RuntimeError("질문 임베딩을 생성하지 못했습니다.")
        return _normalize_vector(np.array(_extract_embedding_values(embeddings[0]), dtype=np.float32))


def _extract_embedding_values(embedding: types.ContentEmbedding) -> list[float]:
    values = getattr(embedding, "values", None)
    if values is None and isinstance(embedding, dict):
        values = embedding.get("values")
    if not values:
        raise RuntimeError("Gemini 임베딩 응답에 벡터 값이 없습니다.")
    return list(values)


def _normalize_matrix(matrix: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return matrix / norms


def _normalize_vector(vector: np.ndarray) -> np.ndarray:
    norm = np.linalg.norm(vector)
    if norm == 0:
        return vector
    return vector / norm
