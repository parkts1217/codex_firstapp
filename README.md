# Streamlit 사내문서 RAG 챗봇

업로드한 사내문서에서 질문과 관련 있는 내용을 찾아 보여주는 Streamlit 앱입니다.

Gemini API 키가 있으면 임베딩 기반 벡터 검색과 답변 생성을 사용할 수 있고, 키가 없으면 TF-IDF 기반 로컬 검색으로 동작합니다.

## 지원 기능

- `.txt`, `.md`, `.pdf` 문서 업로드
- 업로드 문서 텍스트 추출
- 문서 조각 분할
- 질문 입력
- Gemini 임베딩 기반 벡터 검색
- API 키가 없거나 벡터 검색이 실패할 때 TF-IDF 로컬 검색으로 자동 전환
- Gemini API 키가 있을 때 검색 결과 기반 답변 생성
- GitHub와 Streamlit 배포를 고려한 기본 구조

## 로컬 실행 방법

PowerShell에서 아래 명령을 실행하세요.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

브라우저가 열리면 왼쪽 사이드바에서 문서를 업로드하고, 아래 질문 입력창에 질문을 입력하면 됩니다.

## Gemini API 키

API 키가 없어도 검색 결과는 볼 수 있습니다.

벡터 검색과 답변 생성까지 사용하려면 앱 왼쪽 사이드바의 `Gemini API 키` 입력칸에 키를 입력하세요.

로컬에서 매번 입력하지 않으려면 `.env` 파일에 다음 값을 설정할 수 있습니다.

```text
GEMINI_API_KEY=your_gemini_api_key_here
```

`.env`와 `.streamlit/secrets.toml`은 GitHub에 올리면 안 됩니다.

키를 입력한 뒤 `Gemini 연결 테스트` 버튼을 눌러 연결 상태를 확인할 수 있습니다.

## 검색 방식

사이드바에서 검색 방식을 선택할 수 있습니다.

- `벡터 검색(Gemini 임베딩)`: 문서와 질문을 임베딩 벡터로 변환해 의미 유사도 기준으로 검색합니다. Gemini API 키가 필요합니다.
- `로컬 키워드 검색(TF-IDF)`: API 키 없이 로컬에서 키워드/문자 유사도 기준으로 검색합니다.

벡터 검색을 선택했더라도 API 키가 없거나 임베딩 생성에 실패하면 앱은 자동으로 TF-IDF 검색으로 전환합니다.

## 문서

- 개발 계획: `docs/development_plan.md`
- 사용 방법: `docs/usage_guide.md`
- 배포 방법: `docs/deployment_guide.md`
- 수정 이력: `docs/change_history.md`
