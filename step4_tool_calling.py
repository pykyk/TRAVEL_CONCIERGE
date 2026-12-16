"""
[4단계] 도구 호출 챗봇 (터미널 버전) — 화면 없이 도구 호출이 어떻게 일어나는지 확인
실행: python step4_tool_calling.py   (끝내려면 '종료' 입력)

배우는 것: bind_tools로 도구 연결, AI가 고른 도구를 실행하고 결과를 돌려주는 반복 구조
🔧 표시로 AI가 어떤 도구를 어떤 값으로 불렀는지 보여줍니다.

해볼 말: '지금 파리 몇 시야?', '100유로면 몇 원이야?',
        '1월 16일 9시 반에 루브르 일정 넣어줘', '여권이랑 유심 준비물에 추가해줘'
"""

from agent import build_llm, run_agent
from tools import create_chat, set_current_chat

llm = build_llm()
history = []

# 터미널 대화도 하나의 '대화'로 저장 → 웹 앱의 대화 기록에서도 보입니다
chat_id = create_chat("터미널 대화")
set_current_chat(chat_id)

print("AI: 안녕하세요, 해외여행 전문 AI 가이드입니다. 무엇을 도와드릴까요?")

while True:
    user_input = input("나: ").strip()
    if user_input in ("종료", "exit", "quit"):
        break
    if not user_input:
        continue
    answer = run_agent(llm, history, user_input, verbose=True)
    print(f"AI: {answer}\n")
    history += [{"role": "user", "content": user_input}, {"role": "assistant", "content": answer}]
