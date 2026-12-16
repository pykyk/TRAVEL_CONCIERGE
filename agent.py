"""
[4단계] 에이전트 — AI가 도구를 골라 쓰며 답하는 핵심 로직
(step4_tool_calling.py와 travel_guide.py가 함께 사용)

흐름: 질문 → AI가 필요한 도구 선택 → 도구 실행 → 결과를 AI에게 전달 → (반복) → 최종 답변
"""

from datetime import datetime

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from config import KST, MODEL_NAME, PERSONA, WEEKDAYS
from tools import TOOL_MAP, TOOLS


def system_prompt() -> str:
    now = datetime.now(KST)
    return f"""{PERSONA}
- 사용자의 취향(예산, 여행 스타일, 동행)을 모르면 추천 전에 한두 가지만 세련되게 여쭤봐.
- 답변 끝에는 다음에 도와드릴 수 있는 일을 하나 제안해. (예: "일정표에 넣어 드릴까요?")

지금은 한국 시간으로 {now:%Y-%m-%d} ({WEEKDAYS[now.weekday()]}요일) {now:%H:%M}이야.

[도구 사용 규칙]
- 일정, 준비물, 경비를 기록하거나 조회할 때는 반드시 도구를 써. 도구 결과에 없는 내용을 지어내지 마.
- 환율과 현지 시각은 추측하지 말고 get_exchange_rate, get_local_time으로 확인해.
- 항공편, 호텔, 예약 번호 등 사용자의 예약 정보는 search_travel_docs로 찾고, 답할 때 출처(파일명, 쪽)를 밝혀.
  search_travel_docs의 query에는 사용자 말을 그대로 넣지 말고 검색하기 좋은 핵심어로 다듬어 넣어.
  문서에서 못 찾으면 못 찾았다고 솔직히 말해.
- '내일', '다음 주 금요일' 같은 표현은 위 날짜를 기준으로 YYYY-MM-DD로 바꿔.
- 일정을 짜 달라고 하면 하루 3~4곳으로 동선을 고려해 짜고, 답하는 것과 동시에 모든 일정을 add_plan으로 등록해
  (날짜·시간·장소 포함). 여행 날짜를 모르면 짜기 전에 출발일과 기간을 먼저 여쭤봐.
- 예산을 물으면 항목별 예상 금액(항공, 숙소, 식비, 교통, 입장료 등)과 합계를 답변에 정리해.
  예상 예산은 add_expense로 기록하지 마. add_expense는 사용자가 '실제로 쓴 돈'을 말할 때만 써.
- 일정 등록을 마치면 "PDF 일정표로 정리해 드릴까요?"라고 제안해. PDF를 만들 때는
  ① list_plans로 일정이 등록돼 있는지 확인하고, 대화에서 제안만 하고 등록 안 한 일정이 있으면 add_plan으로 먼저 등록한 뒤
  ② export_trip_pdf를 호출해. 이 대화에서 예산을 짰다면 budget에 항목별 금액을 넣고,
  note에는 여행의 흐름과 핵심 팁을 3~4문장으로 세련되게 요약해 넣어."""


def build_llm():
    return ChatGoogleGenerativeAI(model=MODEL_NAME).bind_tools(TOOLS)


def make_title(first_message: str) -> str:
    """대화의 첫 메시지를 보고 사이드바에 보일 짧은 주제를 만든다 (예: '파리 4박 5일 미술관 여행')."""
    fallback = first_message.strip().replace("\n", " ")
    fallback = fallback[:18] + ("…" if len(fallback) > 18 else "")
    try:
        msg = ChatGoogleGenerativeAI(model=MODEL_NAME).invoke(
            "다음은 여행 상담의 첫 메시지야. 이 대화의 주제를 15자 이내의 한국어 명사구로 지어 줘. "
            "따옴표, 마침표, 설명 없이 제목만 출력해.\n"
            f"메시지: {first_message}"
        )
        title = text_of(msg).strip().strip('"\'「」.').splitlines()[0].strip()
        return title[:25] if title else fallback
    except Exception:
        return fallback


def text_of(msg) -> str:
    """Gemini 응답이 조각 목록으로 올 때도 글자만 뽑아낸다."""
    content = msg.content
    if isinstance(content, str):
        return content
    return "".join(p.get("text", "") for p in content if isinstance(p, dict))


def run_agent(llm_with_tools, history: list[dict], user_input: str, verbose: bool = False) -> str:
    """history: [{"role": "user"|"assistant", "content": "..."}] 형태의 이전 대화"""
    messages = [SystemMessage(system_prompt())]
    for h in history:
        messages.append((HumanMessage if h["role"] == "user" else AIMessage)(h["content"]))
    messages.append(HumanMessage(user_input))

    for _ in range(12):   # 일정 여러 개 등록 → PDF까지 한 번에 할 수 있도록 넉넉히
        ai = llm_with_tools.invoke(messages)
        messages.append(ai)
        if not ai.tool_calls:            # 더 부를 도구가 없으면 최종 답변
            return text_of(ai)
        for call in ai.tool_calls:       # AI가 고른 도구를 실제로 실행
            fn = TOOL_MAP.get(call["name"])
            try:
                result = fn.invoke(call["args"]) if fn else f"알 수 없는 도구: {call['name']}"
            except Exception as e:
                result = f"도구 실행 중 오류: {e}"
            if verbose:
                print(f"  🔧 {call['name']}({call['args']})\n     → {str(result)[:120]}")
            messages.append(ToolMessage(content=str(result), tool_call_id=call["id"]))
    return "요청이 다소 복잡하군요. 조금 나누어 말씀해 주시겠어요?"
