from __future__ import annotations

import streamlit as st
from dotenv import load_dotenv

from src.document_loader import is_supported_file, load_uploaded_file
from src.rag_answer import (
    DEFAULT_GEMINI_MODEL,
    generate_rag_answer,
    get_api_key_status,
    get_gemini_api_key,
    test_gemini_connection,
)
from src.search_engine import DEFAULT_EMBEDDING_MODEL, GeminiVectorSearchEngine, LocalSearchEngine
from src.text_splitter import split_documents


load_dotenv()


st.set_page_config(
    page_title="사내문서 RAG 챗봇",
    page_icon="📄",
    layout="wide",
)


def main() -> None:
    st.title("사내문서 RAG 챗봇")
    st.caption("키워드 검색과 Gemini 임베딩 기반 벡터 검색을 선택해 업로드 문서에서 근거를 찾습니다.")

    with st.sidebar:
        st.header("문서 업로드")
        uploaded_files = st.file_uploader(
            "검색할 문서를 업로드하세요.",
            type=["txt", "md", "pdf"],
            accept_multiple_files=True,
        )

        top_k = st.slider("검색 결과 개수", min_value=1, max_value=10, value=5)
        chunk_size = st.slider("문서 조각 크기", min_value=400, max_value=1600, value=900, step=100)
        chunk_overlap = st.slider("문서 조각 겹침", min_value=0, max_value=400, value=150, step=50)
        search_mode = st.radio(
            "검색 방식",
            options=["vector", "tfidf"],
            format_func=lambda value: "벡터 검색(Gemini 임베딩)" if value == "vector" else "로컬 키워드 검색(TF-IDF)",
            help="벡터 검색은 의미가 비슷한 문장을 찾는 데 유리하며 Gemini API 키가 필요합니다.",
        )

        st.divider()
        st.header("Gemini 설정")
        manual_api_key = st.text_input(
            "Gemini API 키",
            type="password",
            help="입력하지 않으면 .env 또는 Streamlit secrets의 GEMINI_API_KEY 값을 사용합니다.",
        )
        model = st.text_input("Gemini 모델", value=DEFAULT_GEMINI_MODEL)
        embedding_model = st.text_input("Gemini 임베딩 모델", value=DEFAULT_EMBEDDING_MODEL)
        gemini_api_key = get_gemini_api_key(manual_api_key) or _get_secret_api_key()

        has_api_key, api_key_message = get_api_key_status(gemini_api_key)
        if has_api_key:
            st.success(api_key_message)
            if st.button("Gemini 연결 테스트"):
                try:
                    with st.spinner("Gemini에 연결하는 중입니다..."):
                        test_message = test_gemini_connection(gemini_api_key, model=model)
                    st.success(test_message)
                except Exception as exc:
                    st.error(f"Gemini 연결 실패: {exc}")
        else:
            st.info(api_key_message)

    pages, load_errors = _load_files(uploaded_files or [])
    chunks = split_documents(pages, chunk_size=chunk_size, chunk_overlap=chunk_overlap) if pages else []

    _render_document_status(uploaded_files or [], pages, chunks, load_errors)

    question = st.chat_input("문서에 대해 질문하세요.")
    if question:
        st.chat_message("user").write(question)

        if not chunks:
            st.chat_message("assistant").warning("먼저 문서를 업로드해 주세요.")
            return

        results, active_search_mode, search_warning = _search_documents(
            chunks=chunks,
            question=question,
            top_k=top_k,
            search_mode=search_mode,
            api_key=gemini_api_key,
            embedding_model=embedding_model,
        )

        with st.chat_message("assistant"):
            if not results:
                st.warning("관련 검색 결과를 찾지 못했습니다. 질문 표현을 바꿔보세요.")
                return

            st.subheader("검색 결과")
            if search_warning:
                st.warning(search_warning)
            if active_search_mode == "vector":
                st.write("아래 내용은 Gemini 임베딩 벡터 유사도로 찾은 관련 문서 조각입니다.")
            else:
                st.write("아래 내용은 로컬 TF-IDF 검색으로 찾은 관련 문서 조각입니다.")

            for rank, result in enumerate(results, start=1):
                chunk = result.chunk
                location = chunk.file_name
                if chunk.page_number is not None:
                    location += f" / {chunk.page_number}쪽"
                location += f" / 조각 {chunk.chunk_index}"

                search_label = "벡터" if result.search_type == "vector" else "TF-IDF"
                with st.expander(f"{rank}. {location} · {search_label} 관련도 {result.score:.3f}", expanded=rank == 1):
                    st.write(chunk.text)

            if gemini_api_key:
                st.subheader("Gemini 답변")
                try:
                    with st.spinner("검색 결과를 근거로 답변을 생성하는 중입니다..."):
                        answer = generate_rag_answer(
                            question=question,
                            results=results,
                            api_key=gemini_api_key,
                            model=model,
                        )
                    st.write(answer)
                except Exception as exc:
                    st.error(f"Gemini 답변 생성 실패: {exc}")
                    st.info("그래도 위 검색 결과는 정상적으로 사용할 수 있습니다.")
            else:
                st.info("현재 Gemini API 키가 없어 자동 답변 생성은 생략했습니다. 대신 위 검색 결과를 근거 자료로 확인하세요.")


def _load_files(uploaded_files: list) -> tuple[list, list[str]]:
    pages = []
    errors: list[str] = []

    for uploaded_file in uploaded_files:
        if not is_supported_file(uploaded_file.name):
            errors.append(f"{uploaded_file.name}: 지원하지 않는 파일 형식입니다.")
            continue

        try:
            pages.extend(load_uploaded_file(uploaded_file.name, uploaded_file.getvalue()))
        except Exception as exc:
            errors.append(f"{uploaded_file.name}: {exc}")

    return pages, errors


def _get_secret_api_key() -> str | None:
    for key_name in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "GOOGLE_GENAI_API_KEY"):
        try:
            value = st.secrets.get(key_name)
        except Exception:
            value = None

        if value:
            return str(value)

    return None


def _search_documents(
    chunks: list,
    question: str,
    top_k: int,
    search_mode: str,
    api_key: str | None,
    embedding_model: str,
) -> tuple[list, str, str | None]:
    if search_mode == "vector":
        if not api_key:
            fallback = LocalSearchEngine(chunks)
            return (
                fallback.search(question, top_k=top_k),
                "tfidf",
                "Gemini API 키가 없어 벡터 검색 대신 로컬 TF-IDF 검색을 사용했습니다.",
            )

        try:
            vector_engine = GeminiVectorSearchEngine(
                chunks=chunks,
                api_key=api_key,
                embedding_model=embedding_model,
            )
            return vector_engine.search(question, top_k=top_k), "vector", None
        except Exception as exc:
            fallback = LocalSearchEngine(chunks)
            return (
                fallback.search(question, top_k=top_k),
                "tfidf",
                f"벡터 검색에 실패해 로컬 TF-IDF 검색으로 전환했습니다: {exc}",
            )

    engine = LocalSearchEngine(chunks)
    return engine.search(question, top_k=top_k), "tfidf", None


def _render_document_status(uploaded_files: list, pages: list, chunks: list, load_errors: list[str]) -> None:
    left, right = st.columns([1, 2])

    with left:
        st.metric("업로드 파일", len(uploaded_files))
        st.metric("읽은 페이지/문서", len(pages))
        st.metric("검색 조각", len(chunks))

    with right:
        if not uploaded_files:
            st.info("왼쪽 사이드바에서 `.txt`, `.md`, `.pdf` 문서를 업로드하세요.")
        elif chunks:
            st.success("문서 검색 준비가 완료되었습니다. 아래 입력창에 질문을 입력하세요.")
        else:
            st.warning("문서를 읽었지만 검색할 텍스트를 찾지 못했습니다.")

        for error in load_errors:
            st.error(error)

    if pages:
        with st.expander("추출된 문서 미리보기"):
            for page in pages[:5]:
                label = page.file_name
                if page.page_number is not None:
                    label += f" / {page.page_number}쪽"
                st.markdown(f"**{label}**")
                st.text(page.text[:700])


if __name__ == "__main__":
    main()
