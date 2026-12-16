"""
[5단계] RAG — 여행 문서 검색기
(rag_practice.ipynb에서 만든 벡터 DB를 앱에서 불러와 검색하는 역할)

벡터 DB 구축: PDF → Document Loader → Text Splitter → Embedding → ChromaDB
질의응답:     질문 → (Query Augmentation) → Retriever → 관련 문서 → LLM → 답변
"""

import time
from functools import lru_cache
from pathlib import Path

from langchain_chroma import Chroma
from langchain_community.document_loaders import PyMuPDFLoader
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

from config import CHROMA_DIR, DATA_DIR, EMBEDDING_MODEL, MODEL_NAME

COLLECTION = "travel_documents"


@lru_cache(maxsize=1)
def get_store() -> Chroma:
    """벡터 DB를 한 번만 열어 두고 계속 재사용한다."""
    return Chroma(
        collection_name=COLLECTION,
        embedding_function=GoogleGenerativeAIEmbeddings(model=EMBEDDING_MODEL),
        persist_directory=str(CHROMA_DIR),
    )


def is_indexed(filename: str) -> bool:
    """이미 벡터 DB에 넣은 파일인지 확인 (중복 저장 방지)."""
    return bool(get_store().get(where={"filename": filename}, limit=1)["ids"])


def list_indexed() -> list[str]:
    """벡터 DB에 들어 있는 파일 이름 목록."""
    metas = get_store().get(include=["metadatas"])["metadatas"]
    return sorted({m["filename"] for m in metas if m and m.get("filename")})


def load_and_split(path: str | Path):
    """① Document Loader + ② Text Splitter: PDF를 읽어 청크로 나눈다."""
    path = Path(path)
    pages = PyMuPDFLoader(str(path)).load()
    for p in pages:
        p.metadata["filename"] = path.name
    splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=150)
    return splitter.split_documents(pages)


def add_pdf(path: str | Path) -> int:
    """③ Embedding + ④ ChromaDB 저장. 무료 사용량 제한(429)을 피하려고 나눠서 넣는다."""
    chunks = load_and_split(path)
    store = get_store()
    for i in range(0, len(chunks), 50):
        batch = chunks[i:i + 50]
        for _ in range(5):
            try:
                store.add_documents(batch)
                break
            except Exception as e:
                if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                    print("사용량 제한, 60초 대기 후 재시도...")
                    time.sleep(60)
                else:
                    raise
    return len(chunks)


def build_from_folder(folder: str | Path = DATA_DIR) -> None:
    """data 폴더의 PDF 중 아직 안 넣은 것만 벡터 DB에 넣는다."""
    for pdf in sorted(Path(folder).glob("*.pdf")):
        if is_indexed(pdf.name):
            print(f"이미 저장됨: {pdf.name}")
        else:
            print(f"저장 완료: {pdf.name} ({add_pdf(pdf)}개 청크)")


def augment_query(question: str) -> str:
    """Query Augmentation: 사용자의 구어체 질문을 검색에 유리한 키워드 문장으로 바꾼다.
    (앱에서는 AI가 도구를 부를 때 검색어를 직접 다듬어 넣으므로 이 역할을 대신한다)"""
    llm = ChatGoogleGenerativeAI(model=MODEL_NAME)
    msg = llm.invoke(
        "다음 여행 관련 질문을 문서 검색용 핵심 키워드 문장 하나로 바꿔. 설명 없이 결과만 출력.\n"
        f"질문: {question}"
    )
    return msg.text.strip()


def search(query: str, k: int = 4) -> str:
    """Retriever: 질문과 가장 가까운 청크 k개를 '출처 + 내용' 글로 돌려준다."""
    if not list_indexed():
        return "아직 저장된 여행 문서가 없습니다. 사이드바에서 PDF를 올려 달라고 안내하세요."
    docs = get_store().similarity_search(query, k=k)
    return "\n\n---\n\n".join(
        f"[출처: {d.metadata.get('filename')} {d.metadata.get('page', 0) + 1}쪽]\n{d.page_content}"
        for d in docs
    )
