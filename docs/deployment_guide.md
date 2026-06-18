# GitHub 및 Streamlit 배포 가이드

## 1. GitHub 업로드 전 확인

GitHub에 올리기 전에 다음 파일이 포함되지 않았는지 확인한다.

- `.env`
- `.streamlit/secrets.toml`
- 사내 원본문서
- 개인정보가 포함된 테스트 파일

현재 `.gitignore`에는 위 파일이 Git에 올라가지 않도록 기본 설정이 들어 있다.

## 2. GitHub 업로드 기본 순서

```powershell
git init
git add .
git commit -m "Initial Streamlit RAG chatbot"
git branch -M main
git remote add origin <GitHub 저장소 주소>
git push -u origin main
```

이미 Git 저장소가 있다면 `git init`과 `git remote add`는 상황에 맞게 생략한다.

## 3. Streamlit Community Cloud 배포

1. GitHub에 프로젝트를 업로드한다.
2. Streamlit Community Cloud에 로그인한다.
3. 새 앱을 만든다.
4. GitHub 저장소를 선택한다.
5. 메인 파일을 `app.py`로 지정한다.
6. 배포를 실행한다.

## 4. Streamlit secrets 설정

API 키 없이 검색만 사용할 경우 secrets 설정은 필요 없다.

Gemini 기반 답변 생성을 사용할 경우 Streamlit 앱 설정의 secrets에 다음 값을 추가한다.

```toml
GEMINI_API_KEY = "your_gemini_api_key_here"
```

## 5. 운영 시 주의사항

사내문서를 다루는 경우 배포 위치와 문서 처리 정책을 먼저 확인해야 한다.

- 외부 Streamlit Cloud에 사내문서를 업로드해도 되는지 확인한다.
- 민감 문서는 GitHub에 절대 올리지 않는다.
- Gemini 답변 생성을 사용할 경우 검색된 문서 내용이 Gemini API로 전송되는지 검토한다.
- 사용자가 업로드한 파일을 서버에 저장할지, 세션에서만 처리할지 정책을 정한다.
