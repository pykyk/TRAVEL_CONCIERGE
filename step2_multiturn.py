"""
[2단계] 멀티턴 챗봇 — 이전 대화를 기억하며 이어서 대화하기
실행: python step2_multiturn.py   (끝내려면 '종료' 입력)

배우는 것: 대화 기록(history)을 매번 함께 보내서 맥락을 유지하는 방법
"""

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from config import MODEL_NAME, PERSONA

llm = ChatGoogleGenerativeAI(model=MODEL_NAME)
history = [SystemMessage(PERSONA)]

print("AI: 안녕하세요, 해외여행 전문 AI 가이드입니다. 어디로 떠나실 계획이신가요?")

while True:
    user_input = input("나: ").strip()
    if user_input in ("종료", "exit", "quit"):
        print("AI: 즐거운 여행 되시길 바랍니다.")
        break
    if not user_input:
        continue

    history.append(HumanMessage(user_input))
    answer = llm.invoke(history)
    history.append(AIMessage(answer.text))   # AI의 답도 기록에 추가 → 다음 질문 때 기억함

    print(f"AI: {answer.text}\n")
