"""
[1단계] 기본 챗봇 — AI 가이드에게 질문 하나 하기
실행: python step1_basic_chat.py

배우는 것: Gemini 모델 연결, system 메시지로 역할(페르소나) 부여
"""

from langchain_google_genai import ChatGoogleGenerativeAI

from config import MODEL_NAME, PERSONA

llm = ChatGoogleGenerativeAI(model=MODEL_NAME)

response = llm.invoke([
    ("system", PERSONA),
    ("user", "겨울에 처음 유럽 여행을 간다면 어느 도시를 추천하시겠어요?"),
])

print(response.text)
