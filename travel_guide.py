"""
[6단계] 웹 애플리케이션 — Travel Concierge (Streamlit)
실행: python -m streamlit run travel_guide.py

4단계(도구 호출 에이전트) + 5단계(RAG 문서 검색)를 하나의 웹 채팅 화면으로 묶은 최종 앱입니다.
"""

import html
import os

import streamlit as st

import pdf_export
import retriever
from agent import build_llm, make_title, run_agent
from config import APP_NAME, DATA_DIR
from tools import (add_message, chat_packing, chat_places, create_chat, delete_chat, get_messages,
                   list_chats, rename_chat, set_current_chat)

GREETING = (
    "안녕하세요, 해외여행 전문 AI 가이드입니다.\n\n"
    "목적지 추천부터 일정 설계, 준비물과 경비 관리, 현지 시각과 환율 확인까지 "
    "여행의 처음과 끝을 함께 챙겨 드리겠습니다. "
    "예약 확인서나 가이드북 PDF를 왼쪽에 올려 주시면, 그 내용까지 참고해 안내해 드리죠.\n\n"
    "어디로 떠나실 계획이신가요?"
)

st.set_page_config(page_title=APP_NAME, page_icon="✈️")
st.markdown(
    """<style>
    /* ── 포인트 색: 테라코타 #C0623B 하나만 사용 (바탕은 .streamlit/config.toml) ── */
    .brand { font-size: 2.1rem; font-weight: 700; letter-spacing: -0.03em; line-height: 1.2; margin-top: 8px; }
    .brand-name { color: #C0623B; }
    .subtitle { color: #9A8F84; font-size: 0.95rem; margin: 4px 0 26px; }

    /* ── 사이드바 ── */
    .side-label { font-size: 0.78rem; font-weight: 600; letter-spacing: 0.04em; color: #A08F7D; margin: 20px 0 8px; }
    .chips { display: flex; flex-wrap: wrap; gap: 6px; }
    .chip { border: 1px solid rgba(192, 98, 59, 0.35); background: rgba(192, 98, 59, 0.07); color: #8A4426;
            padding: 4px 11px; border-radius: 999px; font-size: 0.85rem; }
    .pack { font-size: 0.88rem; padding: 2px 0; }
    .pack.done { color: #9a9a9a; text-decoration: line-through; }
    .empty { color: #9a9a9a; font-size: 0.85rem; }

    /* ── 사이드바 대화 목록 ── */
    [class*="st-key-chat_"] button, [class*="st-key-curchat_"] button {
        justify-content: flex-start !important; width: 100%;
        padding: 6px 10px !important; border-radius: 10px !important; min-height: 0 !important;
    }
    [class*="st-key-chat_"] button div, [class*="st-key-chat_"] button span,
    [class*="st-key-curchat_"] button div, [class*="st-key-curchat_"] button span {
        justify-content: flex-start !important; text-align: left !important; min-width: 0; max-width: 100%;
    }
    [class*="st-key-chat_"] button p, [class*="st-key-curchat_"] button p {
        text-align: left; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: 0.9rem;
    }
    [class*="st-key-chat_"] button:hover { background: rgba(45, 42, 38, 0.05) !important; }
    [class*="st-key-curchat_"] button { background: rgba(192, 98, 59, 0.10) !important; }
    [class*="st-key-curchat_"] button p { color: #8A4426; font-weight: 600; }
    .st-key-chatlist { gap: 2px !important; }
    [class*="st-key-row_"] { gap: 0 !important; flex-wrap: nowrap !important; }
    [class*="st-key-row_"] > [class*="st-key-chat_"],
    [class*="st-key-row_"] > [class*="st-key-curchat_"] { flex: 1 1 0 !important; width: auto !important; min-width: 0; }

    /* ⋯ 버튼: 평소엔 숨기고, 마우스를 올린 대화와 지금 대화에서만 보이기 */
    [class*="st-key-menu_"] button {
        border: none !important; background: transparent !important; box-shadow: none !important;
        padding: 2px 8px !important; min-height: 0 !important; color: #8a8a8a;
        opacity: 0; transition: opacity 0.15s;
    }
    [class*="st-key-menu_"] button div[aria-hidden="true"] { display: none; }  /* 펼침 화살표 숨기기 */
    [class*="st-key-row_"]:hover [class*="st-key-menu_"] button,
    [class*="st-key-row_"]:has([class*="st-key-curchat_"]) [class*="st-key-menu_"] button,
    [class*="st-key-menu_"] button[aria-expanded="true"] { opacity: 1; }
    [class*="st-key-menu_"] button:hover { color: #2D2A26; }
    
      /* ⋯ 를 눌렀을 때 뜨는 작은 메뉴 */
    [data-testid="stPopoverBody"] {
        min-width: 0 !important; width: auto !important;
        padding: 4px !important; border-radius: 10px !important;
    }
    [data-testid="stPopoverBody"] [data-testid="stVerticalBlock"] { width: auto !important; gap: 0 !important; }
    [class*="st-key-del_"] button {
        padding: 6px 14px !important; min-height: 0 !important; border-radius: 8px !important;
        font-size: 0.88rem; white-space: nowrap;
    }
    [class*="st-key-del_"] button:hover { background: rgba(192, 57, 43, 0.08) !important; }
    [class*="st-key-del_"] button p { color: #B03A2E; }

    /* ── 채팅: 내 메시지만 오른쪽 말풍선, AI 답변은 말풍선 없이 ── */
    .row-user { display: flex; justify-content: flex-end; margin: 18px 0 14px; }
    .bubble-user {
        background: #F0E9DF;
        padding: 10px 16px; border-radius: 18px;
        max-width: 75%; line-height: 1.6; word-break: break-word;
    }
    [class*="st-key-msg_"] { margin-bottom: 8px; line-height: 1.7; }

    /* ── 메시지 입력창: 타원형 + 투명 배경 ── */
    [data-testid="stChatInput"] > div {
        border-radius: 28px !important;              /* 한 줄일 때 타원형 */
        background: transparent !important;          /* 투명 */
        border: 1px solid rgba(45, 42, 38, 0.18) !important;
        padding-left: 16px;
        box-shadow: none !important;
    }
    [data-testid="stChatInput"] > div:focus-within {
        border-color: #C0623B !important;            /* 입력 중일 때만 포인트 색 */
    }
    [data-testid="stChatInputSubmitButton"] { border-radius: 50% !important; }

    /* 답변을 기다리는 동안 보이는 '...' 애니메이션 */
    .typing { display: inline-flex; gap: 5px; padding: 8px 2px; }
    .typing span { width: 7px; height: 7px; border-radius: 50%; background: #C0623B;
                   animation: blink 1.2s infinite ease-in-out; }
    .typing span:nth-child(2) { animation-delay: 0.2s; }
    .typing span:nth-child(3) { animation-delay: 0.4s; }
    @keyframes blink { 0%, 80%, 100% { opacity: 0.25; } 40% { opacity: 1; } }
    </style>""",
    unsafe_allow_html=True,
)
st.markdown(
    '<div class="brand"><span class="brand-name">Travel</span> Concierge</div>'
    '<div class="subtitle">당신의 해외여행을 설계하고 챙기는 AI 가이드</div>',
    unsafe_allow_html=True,
)

if not os.getenv("GOOGLE_API_KEY"):
    st.error(".env 파일에 GOOGLE_API_KEY가 없습니다. 키를 넣고 다시 실행해 주세요.")
    st.stop()


@st.cache_resource
def get_llm():
    return build_llm()


def side_label(text: str):
    st.markdown(f'<div class="side-label">{text}</div>', unsafe_allow_html=True)


def place_chips(chat_id) -> str:
    """이 대화의 일정에서 장소 이름만 (날짜·시간·메모 없이)"""
    names = chat_places(chat_id) if chat_id else []
    if not names:
        return '<div class="empty">아직 정한 곳이 없습니다</div>'
    return '<div class="chips">' + "".join(
        f'<span class="chip">{html.escape(n)}</span>' for n in names) + "</div>"


def packing_list(chat_id) -> str:
    rows = chat_packing(chat_id) if chat_id else []
    if not rows:
        return '<div class="empty">준비물이 없습니다</div>'
    return "".join(
        f'<div class="pack{" done" if r["packed"] else ""}">{"✓" if r["packed"] else "·"} '
        f'{html.escape(r["item"])}</div>' for r in rows)


# ── 지금 보고 있는 대화 (None이면 새 대화) ──
if "chat_id" not in st.session_state:
    st.session_state.chat_id = None          # 앱을 열면 새 대화로 시작
chats = list_chats()
if st.session_state.chat_id not in {c["id"] for c in chats}:
    st.session_state.chat_id = None          # 지워진 대화면 새 대화로
chat_id = st.session_state.chat_id
set_current_chat(chat_id or 0)               # AI 도구가 이 대화의 일정·준비물을 쓰도록


# ── 사이드바: 새 대화, 대화 기록, (선택한 대화의) 방문할 곳·준비물·PDF, 여행 문서 ──
with st.sidebar:
    if st.button("＋  새 대화", key="new_chat", use_container_width=True):
        st.session_state.chat_id = None
        st.rerun()

    side_label("대화 기록")
    if not chats:
        st.markdown('<div class="empty">아직 대화가 없습니다</div>', unsafe_allow_html=True)
    with st.container(key="chatlist"):
        for c in chats:
            is_current = c["id"] == chat_id
            with st.container(key=f"row_{c['id']}", horizontal=True, gap="small",
                              vertical_alignment="center"):
                # 대화 주제 (누르면 그 대화 열기)
                key = f"curchat_{c['id']}" if is_current else f"chat_{c['id']}"
                if st.button(c["title"], key=key, type="tertiary", width="stretch"):
                    st.session_state.chat_id = c["id"]
                    st.rerun()
                # ⋯ 메뉴 (누르면 바로 삭제)
                with st.container(key=f"menu_{c['id']}", width="content"):
                    with st.popover("⋯"):
                        if st.button("🗑  삭제", key=f"del_{c['id']}", type="tertiary"):
                            delete_chat(c["id"])
                            if is_current:
                                st.session_state.chat_id = None
                            st.rerun()

    side_label("방문할 곳")
    st.markdown(place_chips(chat_id), unsafe_allow_html=True)
    side_label("준비물")
    st.markdown(packing_list(chat_id), unsafe_allow_html=True)

    # 이 대화에서 만든 PDF 일정표 내려받기
    exports = pdf_export.list_exports(chat_id) if chat_id else []
    if exports:
        side_label("PDF 일정표")
        for i, p in enumerate(exports):
            st.download_button(
                label="⬇  " + p.stem.rsplit("_", 2)[0].replace("_", " "),  # 날짜·시각 꼬리표 빼고 제목만
                type="primary" if i == 0 else "secondary",  # 가장 최근 것만 포인트 색
                data=p.read_bytes(),
                file_name=p.name,
                mime="application/pdf",
                key=f"dl_{chat_id}_{p.name}",
            )

    side_label("여행 문서 (모든 대화 공통)")
    uploaded = st.file_uploader("예약 확인서·가이드북 PDF", type="pdf")
    if uploaded is not None and not retriever.is_indexed(uploaded.name):
        DATA_DIR.mkdir(exist_ok=True)
        path = DATA_DIR / uploaded.name
        path.write_bytes(uploaded.getbuffer())
        with st.spinner("문서를 읽고 정리하는 중입니다..."):
            n = retriever.add_pdf(path)
        st.success(f"{uploaded.name} 저장 완료 ({n}개 조각)")
    for name in retriever.list_indexed():
        st.caption(f"✔ {name}")



# ── 채팅 화면 ──
def show_user(text: str):
    """내 메시지: 오른쪽 말풍선"""
    safe = html.escape(text).replace("\n", "<br>")
    st.markdown(f'<div class="row-user"><div class="bubble-user">{safe}</div></div>',
                unsafe_allow_html=True)


def show_assistant(text: str, key: str):
    """AI 답변: 말풍선 없이 그대로 (굵게, 목록 같은 마크다운 표시)"""
    with st.container(key=f"msg_{key}"):
        st.markdown(text)


history = get_messages(chat_id) if chat_id else []

show_assistant(GREETING, "greeting")
for i, h in enumerate(history):
    if h["role"] == "user":
        show_user(h["content"])
    else:
        show_assistant(h["content"], str(i))

if user_input := st.chat_input("메시지를 입력하세요"):
    is_new = chat_id is None
    if is_new:                                   # 첫 메시지를 보내는 순간 대화를 만든다
        chat_id = create_chat("새 대화")
        st.session_state.chat_id = chat_id
        set_current_chat(chat_id)

    show_user(user_input)
    typing = st.empty()  # 답변이 올 때까지 '...' 표시
    typing.markdown(
        '<div class="typing"><span></span><span></span><span></span></div>',
        unsafe_allow_html=True,
    )
    try:
        answer = run_agent(get_llm(), history, user_input)
    except Exception as e:
        answer = f"죄송합니다, 처리 중 문제가 생겼습니다: {e}"

    add_message(chat_id, "user", user_input)          # 대화 내용 저장 → 다시 열어도 그대로
    add_message(chat_id, "assistant", answer)
    if is_new:
        rename_chat(chat_id, make_title(user_input))  # 첫 메시지로 대화 주제 짓기
    typing.empty()
    st.rerun()
