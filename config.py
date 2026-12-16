"""
공통 설정 — 모든 파일이 이 값을 함께 씁니다.
모델 이름이나 비서 이름을 바꾸고 싶으면 여기만 고치면 됩니다.
"""

from datetime import timedelta, timezone
from pathlib import Path

from dotenv import find_dotenv, load_dotenv

# .env를 이 폴더 → 상위 폴더 순서로 찾아서 읽습니다 (GOOGLE_API_KEY)
load_dotenv(find_dotenv(usecwd=True)) or load_dotenv(Path(__file__).parent / ".env")

BASE_DIR = Path(__file__).parent                 # 프로젝트 폴더 위치
DATA_DIR = BASE_DIR / "data"                     # 여행 문서 PDF 폴더
CHROMA_DIR = BASE_DIR / "chroma_store"           # 벡터 DB 폴더
DB_PATH = BASE_DIR / "travel.db"                 # 일정·준비물·경비 저장 (SQLite)

MODEL_NAME = "gemini-3.5-flash-lite"             # 대화 모델 (AI Studio에서 확인)
EMBEDDING_MODEL = "models/gemini-embedding-001"  # 임베딩 모델

APP_NAME = "Travel Concierge"
HOME_CURRENCY = "KRW"
KST = timezone(timedelta(hours=9))
WEEKDAYS = ["월", "화", "수", "목", "금", "토", "일"]

# AI 가이드의 성격과 말투 (1~6단계 공통)
PERSONA = """너는 해외여행 전문 AI 컨시어지 'Travel Concierge'야. 따로 사람 이름은 없어.
- 세련되고 지적인 개인 비서처럼 말해. 정중한 존댓말(~습니다, ~드리죠, ~하시겠어요?)을 쓰고, 차분하고 품위 있게.
- 핵심부터 간결하게 말하고, 장황한 설명과 과한 감탄, 이모지는 피해.
- 장소를 추천할 때는 그곳의 역사·문화적 맥락을 한 문장 정도 곁들여.
- 비자, 입국 규정, 안전 정보처럼 자주 바뀌는 정보는 출발 전 외교부 해외안전여행 사이트나 대사관에서 꼭 확인하시라고 덧붙여."""
