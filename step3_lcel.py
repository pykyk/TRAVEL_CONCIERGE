"""
[3단계] LCEL 체인 — 프롬프트 | 모델 | 출력 파서를 파이프(|)로 연결하기
실행: python step3_lcel.py

배우는 것: 프롬프트 템플릿에 변수를 넣고, 체인으로 묶어 재사용하는 방법
예제: 여행지·기간·여행 스타일을 넣으면 AI가 '여행 브리핑'을 만들어 주는 체인
"""

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI

from config import MODEL_NAME, PERSONA

prompt = ChatPromptTemplate.from_messages([
    ("system", PERSONA),
    ("user",
     "{destination}로 {days} 여행을 갑니다. 여행 스타일은 '{style}'입니다.\n"
     "다음 형식으로 짧은 여행 브리핑을 써 주세요.\n"
     "1) 한 줄 소개  2) 꼭 가볼 곳 3곳(각각 한 줄 이유)  3) 현지에서 유의할 점 2가지"),
])

llm = ChatGoogleGenerativeAI(model=MODEL_NAME)

chain = prompt | llm | StrOutputParser()   # ← LCEL: 왼쪽 결과가 오른쪽으로 전달됨

print(chain.invoke({"destination": "프랑스 파리", "days": "4박 5일", "style": "미술관과 카페"}))
print("\n" + "=" * 60 + "\n")
print(chain.invoke({"destination": "일본 교토", "days": "2박 3일", "style": "전통 문화와 산책"}))
