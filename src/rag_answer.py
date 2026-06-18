from __future__ import annotations

import os

from google import genai

from src.search_engine import SearchResult


DEFAULT_GEMINI_MODEL = "gemini-3.5-flash"


def get_gemini_api_key(manual_api_key: str | None = None) -> str | None:
    if manual_api_key and manual_api_key.strip():
        return manual_api_key.strip()

    return (
        os.getenv("GEMINI_API_KEY")
        or os.getenv("GOOGLE_API_KEY")
        or os.getenv("GOOGLE_GENAI_API_KEY")
    )


def get_api_key_status(api_key: str | None) -> tuple[bool, str]:
    if api_key:
        return True, "Gemini API 키가 설정되어 있습니다. 검색 결과 기반 답변 생성을 사용할 수 있습니다."
    return False, "API 키가 없어 자동 답변 생성은 건너뜁니다. 검색 결과는 계속 사용할 수 있습니다."


def test_gemini_connection(api_key: str, model: str = DEFAULT_GEMINI_MODEL) -> str:
    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model=model,
        contents="간단히 '연결 성공'이라고만 답하세요.",
    )
    return response.text or "연결 성공"


def generate_rag_answer(
    question: str,
    results: list[SearchResult],
    api_key: str,
    model: str = DEFAULT_GEMINI_MODEL,
) -> str:
    context = build_context(results)
    prompt = f"""당신은 사내문서 기반 RAG 챗봇입니다.
아래 '문서 검색 결과'에 있는 내용만 근거로 한국어로 답변하세요.
근거가 부족하면 모른다고 말하고, 추측으로 답하지 마세요.

질문:
{question}

문서 검색 결과:
{context}

답변 형식:
- 먼저 핵심 답변을 간단히 작성
- 필요한 경우 근거 문서명을 함께 언급
"""

    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(model=model, contents=prompt)
    return response.text or "Gemini가 빈 응답을 반환했습니다."


def build_context(results: list[SearchResult]) -> str:
    context_blocks = []
    for result in results:
        chunk = result.chunk
        location = chunk.file_name
        if chunk.page_number is not None:
            location += f" / {chunk.page_number}쪽"
        context_blocks.append(f"[{location}]\n{chunk.text}")
    return "\n\n".join(context_blocks)
