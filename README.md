# ✈️ Travel Concierge

**해외여행 일정을 설계하고 챙겨 주는 AI 가이드**

여행지 추천과 일정 설계부터 준비물·예산·경비 관리, 실시간 환율과 현지 시각 확인, 예약 확인서 PDF 읽기, 그리고 완성된 일정의 PDF 일정표 정리까지 한 번에 도와줍니다.
대화는 여행 주제별로 저장되어 언제든 다시 열어 볼 수 있습니다.
Google Gemini, LangChain, Streamlit으로 만들었습니다.

![Travel Concierge 실행 화면](docs/screenshot_app.png)

---

## 🚀 빠른 시작 (Quick Start)

아래 순서대로 터미널에 입력하면 웹 브라우저에서 Travel Concierge가 열립니다.
(Windows PowerShell 기준이며, Python 3.10 이상이 필요합니다.)

### 1. 저장소 내려받기

```bash
git clone https://github.com/pykyk/TRAVEL_CONCIERGE.git
cd TRAVEL_CONCIERGE
```

> zip으로 내려받았다면, 압축을 푼 폴더 안에 `travel_guide.py`가 **바로** 보이는 위치에서 실행해야 합니다.

### 2. 가상환경 만들고 켜기

```bash
python -m venv venv
venv\Scripts\activate
```

터미널 줄 맨 앞에 **`(venv)`** 가 보이면 성공입니다.

> - 맥·리눅스는 `source venv/bin/activate`
> - "이 시스템에서 스크립트를 실행할 수 없으므로…" 오류가 나면 아래를 먼저 입력한 뒤 다시 켜세요. (지금 열린 터미널에서만 허용)
>   ```bash
>   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
>   ```

### 3. 필요한 라이브러리 설치

```bash
python -m pip install -r requirements.txt
```

### 4. API 키 넣기

1. [Google AI Studio](https://aistudio.google.com/apikey)에서 Gemini API 키를 무료로 발급받습니다.
2. `.env.example` 파일을 복사해 이름을 `.env`로 바꾸고, 키를 넣습니다.

```
GOOGLE_API_KEY=발급받은_키
```

> ⚠️ `.env` 파일은 `.gitignore`에 들어 있어 GitHub에 올라가지 않습니다. 키는 절대 공개하지 마세요.

### 5. 실행 🎉

```bash
python -m streamlit run travel_guide.py
```

브라우저가 자동으로 열립니다. 열리지 않으면 주소창에 **http://localhost:8501** 을 입력하세요.
종료할 때는 터미널에서 `Ctrl + C`를 누릅니다.

> 터미널을 새로 열 때마다 **2번의 가상환경 켜기(`(venv)` 확인)** 부터 다시 해 주세요.

---

## ✨ 주요 기능

| 기능 | 설명 |
|---|---|
| 💬 여행 상담 | 세련되고 지적인 비서의 말투로 여행지 추천, 동선을 고려한 일정 설계 |
| 🗂 대화 기록 | 대화마다 주제가 자동으로 붙어 사이드바에 저장 → 누르면 그 대화와 방문할 곳·준비물·PDF가 다시 열림 |
| 🗓 일정 관리 | AI가 짠 일정이 자동으로 등록되어 사이드바 '방문할 곳'에 표시 (대화별로 따로 관리) |
| 🧳 준비물 체크리스트 | 준비물 추가, 챙긴 항목 체크 |
| 💰 예산 · 경비 | 항목별 예상 예산 정리, 실제로 쓴 경비는 따로 기록 → 실시간 환율로 원화 합계 계산 |
| 🌍 환율 · 현지 시각 | 실시간 환율 조회, 세계 도시의 현재 시각과 시차 |
| 📄 여행 문서 읽기 (RAG) | 예약 확인서·가이드북 PDF를 올리면 내용을 찾아 출처와 함께 답변 |
| 📥 PDF 일정표 | 날짜별 일정표, 준비물, 예상 예산, 사용한 경비를 정리한 PDF를 만들어 내려받기 |

### PDF 일정표 예시

<img src="docs/screenshot_pdf.png" width="520" alt="PDF 일정표 예시">

---

## 🧭 사용 방법

### 대화 관리

| 하고 싶은 일 | 방법 |
|---|---|
| 새 여행 계획 시작 | 사이드바 맨 위 **＋ 새 대화** |
| 이전 대화 다시 보기 | 사이드바 **대화 기록**에서 주제 클릭 → 그 여행의 방문할 곳·준비물·PDF도 함께 표시 |
| 대화 삭제 | 주제에 마우스를 올리면 나타나는 **⋯ → 🗑 삭제** (그 대화의 일정·준비물·경비·PDF도 함께 삭제되며 되돌릴 수 없음) |

앱을 새로 열면 항상 빈 새 대화로 시작하고, 이전 대화는 대화 기록에 그대로 남아 있습니다.

### 💡 이렇게 말해 보세요

먼저 사이드바의 **여행 문서**에 `data/sample_trip_booking.pdf`(샘플 예약 확인서)를 올린 뒤 입력해 보세요.

- 내 파리행 비행기 몇 시에 출발해?
- 호텔 체크인 시간이랑 무료 취소 기한 알려줘
- 예약된 투어들 일정에 다 등록해줘
- 1월 16일 오후에 갈 만한 곳 추천해서 일정 짜줘
- 2월 10일부터 오사카 2박 3일, 100만 원 예산에 맞춰서 일정 짜줘
- 1월 파리 여행 준비물 리스트 만들어줘
- 지금 파리 몇 시야? / 100유로면 우리 돈으로 얼마야?
- 루브르 입장료 22유로 썼어 → 경비 정리해줘
- 지금까지 일정 PDF로 정리해줘 → 사이드바 **PDF 일정표**에서 내려받기

---

## 🛠 문제 해결 (Troubleshooting)

| 증상 | 해결 방법 |
|---|---|
| `ModuleNotFoundError: No module named ...` | 가상환경이 꺼져 있는 경우입니다. `(venv)`가 보이도록 가상환경을 켠 뒤 `python -m pip install -r requirements.txt` |
| `이 시스템에서 스크립트를 실행할 수 없으므로…` | `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` 입력 후 다시 `venv\Scripts\activate` |
| `File does not exist: travel_guide.py` | 실행 위치가 다릅니다. `travel_guide.py`가 있는 폴더로 `cd` 한 뒤 실행 (압축을 풀면서 폴더가 두 겹으로 생기지 않았는지 확인) |
| `'streamlit' 용어가 ... 인식되지 않습니다` | `streamlit run` 대신 `python -m streamlit run travel_guide.py`로 실행 |
| `GOOGLE_API_KEY가 없습니다` | `.env` 파일 이름과 위치(프로젝트 폴더 안), 키 앞뒤 공백 확인 |
| `404 NOT_FOUND` (모델 없음) | `config.py`의 `MODEL_NAME`을 AI Studio에서 쓸 수 있는 모델 이름으로 변경 |
| `429 RESOURCE_EXHAUSTED` | 무료 사용량 초과 — 1분 정도 기다렸다가 다시 시도 |
| PDF에 일정이 안 나옴 | 새 대화에서 "일정 짜줘"로 일정을 먼저 등록한 뒤 "PDF로 정리해줘" (사이드바 '방문할 곳'에 장소가 보이면 등록된 상태) |
| PDF를 만들 때 `한글 글꼴을 찾지 못했습니다` | 프로젝트에 `fonts/` 폴더를 만들고 한글 `.ttf` 글꼴(예: 나눔고딕)을 넣기 |
| 환율 조회 실패 | 인터넷 연결 확인 (환율 API는 키 없이 무료로 동작) |

---

## 📁 프로젝트 구성

| 파일 및 폴더 | 설명 |
|---|---|
| `travel_guide.py` | **웹 앱 실행 파일** (6단계 최종 결과물) — 채팅 화면, 대화 기록 사이드바 |
| `config.py` | 공통 설정 (모델 이름, 경로, AI 가이드의 말투) |
| `agent.py` | 도구를 골라 쓰며 답하는 에이전트 로직, 대화 주제 자동 생성 |
| `tools.py` | AI가 호출하는 도구 12개 (일정·준비물·경비·환율·현지 시각·문서 검색·PDF), 대화 기록 저장 |
| `retriever.py` | RAG 문서 저장·검색, Query Augmentation |
| `pdf_export.py` | PDF 일정표 만들기 (일정·준비물·예상 예산·사용한 경비) |
| `step1_basic_chat.py` | 1단계: 페르소나를 부여한 기본 챗봇 |
| `step2_multiturn.py` | 2단계: 대화를 기억하는 멀티턴 챗봇 (터미널) |
| `step3_lcel.py` | 3단계: LCEL 체인으로 '여행 브리핑' 생성 |
| `step4_tool_calling.py` | 4단계: 도구 호출 과정을 보여주는 터미널 챗봇 |
| `rag_practice.ipynb` | 5단계: 문서 처리, 임베딩, 벡터 DB 구축 실습 |
| `data/` | 여행 문서 PDF (샘플 예약 확인서) |
| `docs/` | README 이미지 |
| `.streamlit/config.toml` | 화면 색상 테마 (아이보리 + 테라코타) |
| `requirements.txt` | 파이썬 라이브러리 목록 |
| `.env.example` | API 키 설정 예시 |

실행하면 자동으로 생기는 `travel.db`(대화 기록·일정·준비물·경비), `chroma_store/`(벡터 DB), `exports/`(대화별 PDF 일정표)는 개인 데이터라 GitHub에 올리지 않습니다.

---

## 🎯 프로젝트 목표

- Gemini API와 LangChain의 기본 사용법 익히기
- 시스템 프롬프트로 일관된 페르소나(세련되고 지적인 여행 비서) 설계하기
- 대화 기록을 유지하는 멀티턴 챗봇 구현
- LCEL로 프롬프트 템플릿 기반 체인 구성
- 도구 호출 에이전트 구현 (일정·준비물·예산·경비 관리, 환율, 현지 시각)
- 임베딩과 벡터 데이터베이스의 원리 이해
- RAG로 여행 문서 기반 질의응답 구현
- Streamlit 웹 애플리케이션으로 통합하고, 대화를 주제별로 저장·관리하기

---

## 🧰 개발 환경

| 구분 | 기술 |
|---|---|
| Language | Python 3.11 |
| IDE | VS Code |
| LLM | Google Gemini (gemini-3.5-flash-lite) |
| Framework | LangChain |
| Embedding | Gemini Embedding (gemini-embedding-001) |
| Vector Database | ChromaDB |
| Database | SQLite (대화 기록, 일정, 준비물, 경비) |
| Web Framework | Streamlit |
| External API | Frankfurter (실시간 환율, 무료·키 불필요) |
| PDF | fpdf2 (한글 글꼴: 맑은 고딕) |
| Version Control | Git, GitHub |

---

## 📚 학습 과정 (Learning Roadmap)

단계별 파일은 터미널에서 하나씩 실행해 볼 수 있습니다. (가상환경을 켠 상태에서)

```bash
python step1_basic_chat.py      # 1단계
python step2_multiturn.py       # 2단계 ('종료' 입력 시 끝)
python step3_lcel.py            # 3단계
python step4_tool_calling.py    # 4단계 ('종료' 입력 시 끝)
```

| 단계 | 내용 |
|---|---|
| **Step 1. Basic Chatbot** | 시스템 프롬프트로 AI 가이드의 성격과 말투를 정하고, Gemini에게 질문 하나를 보내 답을 받습니다. |
| **Step 2. Multi-turn Chatbot** | 이전 대화를 함께 보내 맥락을 기억하는 대화형 여행 상담 챗봇을 만듭니다. |
| **Step 3. LCEL** | `prompt \| llm \| parser` 체인으로 여행지·기간·스타일을 넣으면 여행 브리핑을 만드는 체인을 구성합니다. |
| **Step 4. Tool Calling** | AI가 상황에 맞는 도구를 스스로 골라 실행합니다. 일정·준비물·경비를 SQLite에 기록하고, 환율 API와 세계 시간대를 조회합니다. |
| **Step 5. RAG** | 예약 확인서·가이드북 PDF를 청크로 나누고 임베딩해 ChromaDB에 저장한 뒤, 질문과 관련된 내용을 찾아 출처와 함께 답변합니다. (`rag_practice.ipynb`) |
| **Step 6. Web Application** | 4단계 에이전트와 5단계 RAG를 Streamlit 웹 채팅 화면으로 통합합니다. 대화를 주제별로 저장해 다시 열거나 삭제할 수 있고, 완성된 일정과 예산을 PDF 일정표로 내보냅니다. (`travel_guide.py`) |

---

## 🔎 RAG 시스템 구조

**벡터 데이터베이스 구축**

```
PDF Document → Document Loader → Text Splitter → Embedding → ChromaDB
```

**질의응답 시스템**

```
User Query → Query Augmentation → Retriever → Relevant Documents → LLM → Answer
```

웹 앱에서는 AI가 `search_travel_docs` 도구를 호출할 때 사용자의 구어체 질문을 검색용 핵심어로 다듬어 넣는 방식으로 Query Augmentation을 수행합니다. (`rag_practice.ipynb`에서는 `retriever.augment_query()`로 이 과정을 따로 확인할 수 있습니다.)

---

## 🗂 실습 데이터

- `data/sample_trip_booking.pdf`: 파리 4박 5일 샘플 여행 예약 확인서 (항공편, 숙소, 투어, 보험 정보)
  - 항공사, 호텔, 예약 번호는 모두 실습용으로 만든 **가상 정보**입니다.
- 웹 앱 사이드바에서 PDF를 올리면 `data/`에 저장되고 벡터 DB에 자동으로 추가됩니다. (모든 대화에서 함께 사용)
- 실제 여행 가이드 문서는 저작권 걱정 없이 쓸 수 있는 Wikivoyage 문서를 권장합니다.
  - 예: [Paris - Wikivoyage](https://en.wikivoyage.org/wiki/Paris) → 도구 → PDF로 다운로드 → `data/`에 저장
  - 라이선스: CC BY-SA 4.0 — 사용 시 출처(Wikivoyage 및 기여자)와 라이선스를 표기합니다.

---

## 📖 참고 자료

- Google Gemini API: https://ai.google.dev/gemini-api/docs
- LangChain: https://python.langchain.com
- ChromaDB: https://docs.trychroma.com
- Streamlit: https://docs.streamlit.io
- Frankfurter (환율 API): https://frankfurter.dev
- 수업 실습 저장소: https://github.com/jiyeonlee-2930/GPT_AGENT_2025

---

## 👤 Author

**(이름)**
(학과), (학교)

---

## Purpose

This project was developed as a final project for an LLM and AI agent course, for educational purposes.
