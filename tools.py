"""
[4단계] 도구 모음 — AI가 직접 호출하는 함수들 (Tool Calling)

- 일정:   add_plan / list_plans / delete_plan
- 준비물: add_packing_items / list_packing / check_packing_item
- 경비:   add_expense / expense_summary
- 정보:   get_exchange_rate (실시간 환율) / get_local_time (현지 시각)
- 문서:   search_travel_docs (5단계 RAG 검색)
- 정리:   export_trip_pdf (PDF 일정표)

각 함수의 docstring(설명)이 AI에게 '언제, 어떻게 쓰는지' 알려주는 설명서 역할을 합니다.
일정·준비물·경비는 '대화(chat)'별로 따로 저장됩니다. 지금 어떤 대화인지는 set_current_chat()으로 정합니다.
"""

import json
import sqlite3
import urllib.request
from contextvars import ContextVar
from datetime import datetime

from langchain_core.tools import tool
from pydantic import BaseModel, Field

import retriever
from config import DB_PATH, HOME_CURRENCY, KST, WEEKDAYS


# ─────────────────────────────────────────────
# 1. 저장소 (SQLite)
# ─────────────────────────────────────────────
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _now() -> str:
    return datetime.now(KST).isoformat(timespec="seconds")


def _add_column(conn, table: str, column: str, decl: str):
    """예전 travel.db에 없는 열을 추가한다 (이미 있으면 그대로)."""
    cols = [r["name"] for r in conn.execute(f"PRAGMA table_info({table})")]
    if column not in cols:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {decl}")


def init_db():
    with get_conn() as conn:
        # 대화 목록과 대화 내용
        conn.execute(
            """CREATE TABLE IF NOT EXISTS chats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,     -- 대화 주제 (예: 파리 4박 5일 미술관 여행)
                created TEXT,
                updated TEXT
            )"""
        )
        conn.execute(
            """CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chat_id INTEGER NOT NULL,
                role TEXT NOT NULL,      -- user / assistant
                content TEXT NOT NULL,
                created TEXT
            )"""
        )
        conn.execute(
            """CREATE TABLE IF NOT EXISTS plans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,      -- YYYY-MM-DD (현지 날짜)
                time TEXT,               -- HH:MM (현지 시각)
                title TEXT NOT NULL,
                place TEXT,
                memo TEXT
            )"""
        )
        conn.execute(
            """CREATE TABLE IF NOT EXISTS packing (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item TEXT NOT NULL,
                category TEXT DEFAULT '기타',
                packed INTEGER DEFAULT 0
            )"""
        )
        conn.execute(
            """CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                amount REAL NOT NULL,
                currency TEXT NOT NULL,  -- USD, EUR, JPY ...
                category TEXT DEFAULT '기타',
                memo TEXT,
                created TEXT
            )"""
        )
        # 일정·준비물·경비가 어느 대화 것인지 표시하는 열
        for table in ("plans", "packing", "expenses"):
            _add_column(conn, table, "chat_id", "INTEGER DEFAULT 0")

        # 대화 기능이 생기기 전에 저장된 기록은 '이전 여행 기록' 대화로 모아 둔다
        orphan = sum(
            conn.execute(f"SELECT COUNT(*) FROM {t} WHERE chat_id IS NULL OR chat_id = 0").fetchone()[0]
            for t in ("plans", "packing", "expenses")
        )
        if orphan:
            cur = conn.execute(
                "INSERT INTO chats (title, created, updated) VALUES (?, ?, ?)",
                ("이전 여행 기록", _now(), _now()),
            )
            for t in ("plans", "packing", "expenses"):
                conn.execute(f"UPDATE {t} SET chat_id = ? WHERE chat_id IS NULL OR chat_id = 0",
                             (cur.lastrowid,))


# ─────────────────────────────────────────────
# 2. 대화(chat) 관리
# ─────────────────────────────────────────────
_current_chat: ContextVar[int] = ContextVar("current_chat", default=0)


def set_current_chat(chat_id: int):
    """도구들이 이 대화의 일정·준비물·경비를 읽고 쓰도록 정한다."""
    _current_chat.set(chat_id)


def current_chat() -> int:
    return _current_chat.get()


def create_chat(title: str = "새 대화") -> int:
    with get_conn() as conn:
        cur = conn.execute("INSERT INTO chats (title, created, updated) VALUES (?, ?, ?)",
                           (title, _now(), _now()))
    return cur.lastrowid


def list_chats() -> list[dict]:
    """최근에 대화한 순서대로"""
    with get_conn() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM chats ORDER BY updated DESC, id DESC")]


def rename_chat(chat_id: int, title: str):
    with get_conn() as conn:
        conn.execute("UPDATE chats SET title = ? WHERE id = ?", (title, chat_id))


def delete_chat(chat_id: int):
    """대화와 그 대화의 메시지·일정·준비물·경비·PDF를 모두 지운다."""
    import shutil
    import pdf_export

    with get_conn() as conn:
        for t in ("messages", "plans", "packing", "expenses"):
            conn.execute(f"DELETE FROM {t} WHERE chat_id = ?", (chat_id,))
        conn.execute("DELETE FROM chats WHERE id = ?", (chat_id,))
    shutil.rmtree(pdf_export.chat_export_dir(chat_id), ignore_errors=True)


def add_message(chat_id: int, role: str, content: str):
    with get_conn() as conn:
        conn.execute("INSERT INTO messages (chat_id, role, content, created) VALUES (?, ?, ?, ?)",
                     (chat_id, role, content, _now()))
        conn.execute("UPDATE chats SET updated = ? WHERE id = ?", (_now(), chat_id))


def get_messages(chat_id: int) -> list[dict]:
    with get_conn() as conn:
        return [{"role": r["role"], "content": r["content"]} for r in conn.execute(
            "SELECT role, content FROM messages WHERE chat_id = ? ORDER BY id", (chat_id,))]


def chat_places(chat_id: int) -> list[str]:
    """이 대화의 일정에서 장소 이름만 (중복 없이, 날짜·시간순)"""
    with get_conn() as conn:
        rows = conn.execute("SELECT title FROM plans WHERE chat_id = ? ORDER BY date, time",
                            (chat_id,)).fetchall()
    return list(dict.fromkeys(r["title"] for r in rows))


def chat_packing(chat_id: int) -> list[dict]:
    with get_conn() as conn:
        return [dict(r) for r in conn.execute(
            "SELECT item, packed FROM packing WHERE chat_id = ? ORDER BY packed, id", (chat_id,))]


def _fmt_plan(p) -> str:
    t = f" {p['time']}" if p["time"] else ""
    place = f" @ {p['place']}" if p["place"] else ""
    memo = f" (메모: {p['memo']})" if p["memo"] else ""
    return f"[{p['id']}] {p['date']}{t} {p['title']}{place}{memo}"


def fetch_rate(base: str, quote: str) -> float:
    """무료 환율 API(Frankfurter, 키 필요 없음)에서 최신 환율을 가져온다."""
    base, quote = base.upper(), quote.upper()
    if base == quote:
        return 1.0
    url = f"https://api.frankfurter.dev/v2/rates?base={base}&quotes={quote}"
    req = urllib.request.Request(url, headers={"User-Agent": "travel-guide-app"})
    with urllib.request.urlopen(req, timeout=10) as r:
        data = json.loads(r.read().decode())
    if isinstance(data, list):
        for row in data:
            if row.get("quote", "").upper() == quote:
                return float(row["rate"])
    elif isinstance(data, dict) and "rates" in data:
        return float(data["rates"][quote])
    raise ValueError(f"{base}→{quote} 환율을 찾지 못했습니다.")


# ─────────────────────────────────────────────
# 3. AI가 호출할 도구들 (docstring이 AI에게 주는 설명서) — 모두 '지금 대화' 기준
# ─────────────────────────────────────────────
@tool
def add_plan(date: str, title: str, time: str = "", place: str = "", memo: str = "") -> str:
    """여행 일정을 추가한다. date는 YYYY-MM-DD, time은 24시간제 HH:MM(현지 시각 기준).
    place에는 장소나 주소, memo에는 예약 번호나 팁 등을 넣는다."""
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO plans (date, time, title, place, memo, chat_id) VALUES (?, ?, ?, ?, ?, ?)",
            (date, time, title, place, memo, current_chat()),
        )
    return f"일정을 추가했습니다: [{cur.lastrowid}] {date} {time} {title}"


@tool
def list_plans(start_date: str = "", end_date: str = "") -> str:
    """여행 일정을 날짜·시간순으로 보여준다. 날짜를 비우면 전체 일정을 보여준다(YYYY-MM-DD)."""
    sql, args = "SELECT * FROM plans WHERE chat_id = ?", [current_chat()]
    if start_date and end_date:
        sql += " AND date BETWEEN ? AND ?"
        args += [start_date, end_date]
    sql += " ORDER BY date, time"
    with get_conn() as conn:
        rows = conn.execute(sql, args).fetchall()
    return "\n".join(_fmt_plan(p) for p in rows) if rows else "등록된 여행 일정이 없습니다."


@tool
def delete_plan(plan_id: int) -> str:
    """일정 번호(id)로 여행 일정을 삭제한다. 번호를 모르면 먼저 list_plans로 찾는다."""
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM plans WHERE id = ? AND chat_id = ?", (plan_id, current_chat()))
    return "일정을 삭제했습니다." if cur.rowcount else f"{plan_id}번 일정을 찾지 못했습니다."


@tool
def add_packing_items(items: list[str], category: str = "기타") -> str:
    """준비물 체크리스트에 여러 항목을 한 번에 추가한다.
    category 예: 서류, 전자기기, 의류, 세면·의약품, 기타."""
    with get_conn() as conn:
        for it in items:
            conn.execute("INSERT INTO packing (item, category, chat_id) VALUES (?, ?, ?)",
                         (it, category, current_chat()))
    return f"준비물 {len(items)}개를 '{category}'에 추가했습니다: " + ", ".join(items)


@tool
def list_packing(only_unpacked: bool = False) -> str:
    """준비물 체크리스트를 분류별로 보여준다. 아직 안 챙긴 것만 보려면 only_unpacked=True."""
    sql = "SELECT * FROM packing WHERE chat_id = ?" + (" AND packed = 0" if only_unpacked else "")
    sql += " ORDER BY category, id"
    with get_conn() as conn:
        rows = conn.execute(sql, (current_chat(),)).fetchall()
    if not rows:
        return "준비물 목록이 비어 있습니다."
    return "\n".join(
        f"[{r['id']}] {'✅' if r['packed'] else '⬜'} ({r['category']}) {r['item']}" for r in rows
    )


@tool
def check_packing_item(item_id: int) -> str:
    """준비물 번호(id)를 '챙김'으로 표시한다. 번호를 모르면 먼저 list_packing으로 찾는다."""
    with get_conn() as conn:
        cur = conn.execute("UPDATE packing SET packed = 1 WHERE id = ? AND chat_id = ?",
                           (item_id, current_chat()))
    return "챙김으로 표시했습니다." if cur.rowcount else f"{item_id}번 준비물을 찾지 못했습니다."


@tool
def add_expense(amount: float, currency: str, category: str = "기타", memo: str = "") -> str:
    """실제로 쓴 여행 경비를 기록한다. (예상 예산은 여기에 넣지 말고 export_trip_pdf의 budget에 넣는다) currency는 USD, EUR, JPY, KRW 같은 3글자 통화 코드.
    category 예: 항공, 숙소, 식비, 교통, 관광, 쇼핑, 기타."""
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO expenses (amount, currency, category, memo, created, chat_id) VALUES (?, ?, ?, ?, ?, ?)",
            (amount, currency.upper(), category, memo, _now(), current_chat()),
        )
    return f"경비를 기록했습니다: {amount:,.2f} {currency.upper()} ({category}) {memo}"


@tool
def expense_summary() -> str:
    """지금까지 기록한 여행 경비를 분류별로 합산하고, 최신 환율로 원화(KRW) 합계를 계산한다."""
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT category, currency, SUM(amount) AS total FROM expenses WHERE chat_id = ? "
            "GROUP BY category, currency", (current_chat(),)
        ).fetchall()
    if not rows:
        return "기록된 경비가 없습니다."
    lines, grand, failed = [], 0.0, []
    for r in rows:
        try:
            krw = r["total"] * fetch_rate(r["currency"], HOME_CURRENCY)
            grand += krw
            lines.append(f"- {r['category']}: {r['total']:,.2f} {r['currency']} ≈ {krw:,.0f}원")
        except Exception:
            failed.append(r["currency"])
            lines.append(f"- {r['category']}: {r['total']:,.2f} {r['currency']} (환율 조회 실패)")
    result = "\n".join(lines) + f"\n합계(환산 가능한 항목): 약 {grand:,.0f}원"
    if failed:
        result += f"\n※ {', '.join(set(failed))} 환율은 가져오지 못했습니다."
    return result


@tool
def get_exchange_rate(base: str, quote: str = "KRW", amount: float = 1.0) -> str:
    """실시간 환율을 조회한다. base와 quote는 3글자 통화 코드(USD, EUR, JPY, GBP, KRW 등).
    amount를 주면 그 금액을 환산한다. 예: 100 USD가 몇 원인지 → base='USD', quote='KRW', amount=100."""
    try:
        rate = fetch_rate(base, quote)
    except Exception as e:
        return f"환율을 가져오지 못했습니다 (인터넷 연결 또는 통화 코드 확인 필요): {e}"
    return (
        f"1 {base.upper()} = {rate:,.4f} {quote.upper()}\n"
        f"{amount:,.2f} {base.upper()} ≈ {amount * rate:,.2f} {quote.upper()}"
    )


@tool
def get_local_time(tz_name: str) -> str:
    """세계 도시의 현재 현지 시각과 한국과의 시차를 알려준다.
    tz_name은 IANA 시간대 이름(예: Europe/Paris, America/New_York, Asia/Tokyo, Australia/Sydney)."""
    try:
        from zoneinfo import ZoneInfo
        local = datetime.now(ZoneInfo(tz_name))
    except Exception:
        return f"'{tz_name}' 시간대를 찾지 못했습니다. (윈도우라면 pip install tzdata 필요)"
    korea = datetime.now(KST)
    diff = (local.utcoffset() - korea.utcoffset()).total_seconds() / 3600
    sign = "빠릅니다" if diff > 0 else "느립니다"
    gap = "같은 시간대입니다" if diff == 0 else f"한국보다 {abs(diff):g}시간 {sign}"
    return f"{tz_name} 현재 시각: {local:%Y-%m-%d %H:%M} ({WEEKDAYS[local.weekday()]}) / {gap}"


@tool
def search_travel_docs(query: str) -> str:
    """사용자가 업로드한 여행 문서(예약 확인서, 항공권, 호텔 바우처, 가이드북, 여행 정보 PDF)에서
    질문과 관련된 내용을 찾는다. 항공편 시각, 호텔 체크인, 예약 번호, 투어 집합 장소처럼
    '내 예약'이나 '문서'에 있을 만한 것을 물으면 반드시 이 도구를 먼저 쓴다."""
    return retriever.search(query)


class BudgetItem(BaseModel):
    """예상 예산 한 줄"""
    item: str = Field(description="항목 (예: 항공권, 숙소 4박, 식비, 교통, 입장료)")
    amount: float = Field(description="예상 금액")
    currency: str = Field(default="KRW", description="3글자 통화 코드 (KRW, EUR, USD 등)")


@tool
def export_trip_pdf(title: str, note: str = "", budget: list[BudgetItem] | None = None,
                    start_date: str = "", end_date: str = "") -> str:
    """이 대화에 등록한 여행 일정·준비물·예상 예산·사용한 경비를 PDF 일정표로 만든다.
    사용자가 'PDF로 정리해줘', '일정표 뽑아줘', '저장해줘'라고 하면 사용한다.
    반드시 일정을 add_plan으로 먼저 등록한 뒤에 호출한다 (등록된 일정이 없으면 PDF를 만들지 않는다).
    title: PDF 제목 (예: '파리 4박 5일 여행 일정')
    note: PDF 맨 위에 넣을 짧은 여행 요약이나 팁 (3~4문장, 선택)
    budget: 예산을 짰다면 항목별 예상 금액 목록 (예: 항공권 120만 원, 숙소 4박 80만 원). 없으면 비움.
    start_date, end_date: 특정 기간만 넣고 싶을 때 (YYYY-MM-DD, 비우면 전체)"""
    import pdf_export  # 필요할 때만 불러옴

    chat = current_chat()
    sql, args = "SELECT * FROM plans WHERE chat_id = ?", [chat]
    if start_date and end_date:
        sql += " AND date BETWEEN ? AND ?"
        args += [start_date, end_date]
    with get_conn() as conn:
        plans = [dict(r) for r in conn.execute(sql, args)]
        packing = [dict(r) for r in conn.execute("SELECT * FROM packing WHERE chat_id = ?", (chat,))]
        exp_rows = conn.execute(
            "SELECT category, currency, SUM(amount) AS amount FROM expenses WHERE chat_id = ? "
            "GROUP BY category, currency", (chat,)
        ).fetchall()

    # 일정이 하나도 없으면 PDF를 만들지 않고, AI에게 먼저 등록하라고 알려 준다
    if not plans:
        return ("PDF를 만들지 않았습니다: 이 대화에 등록된 일정이 0개입니다. "
                "대화에서 제안한 일정을 add_plan으로 날짜·시간·장소와 함께 모두 등록한 뒤, "
                "export_trip_pdf를 다시 호출하세요. 여행 날짜를 모르면 사용자에게 먼저 물어보세요.")

    def to_krw(amount, currency):
        try:
            return amount * fetch_rate(currency, HOME_CURRENCY)
        except Exception:
            return None

    expenses = [{"category": r["category"], "currency": r["currency"], "amount": r["amount"],
                 "krw": to_krw(r["amount"], r["currency"])} for r in exp_rows]
    budget_rows = []
    for b in budget or []:
        b = b if isinstance(b, dict) else b.model_dump()
        cur = (b.get("currency") or "KRW").upper()
        budget_rows.append({"item": b["item"], "amount": float(b["amount"]), "currency": cur,
                            "krw": to_krw(float(b["amount"]), cur)})

    try:
        path = pdf_export.build_trip_pdf(title, plans, packing, expenses, note,
                                         chat_id=chat, budget=budget_rows)
    except Exception as e:
        return f"PDF를 만들지 못했습니다: {e}"
    return (f"PDF를 만들었습니다: {path.name} (일정 {len(plans)}개, 준비물 {len(packing)}개, "
            f"예산 {len(budget_rows)}항목, 사용한 경비 {len(expenses)}건). "
            "화면 왼쪽 'PDF 일정표'에서 내려받을 수 있다고 안내하세요.")


TOOLS = [
    add_plan, list_plans, delete_plan,
    add_packing_items, list_packing, check_packing_item,
    add_expense, expense_summary,
    get_exchange_rate, get_local_time,
    search_travel_docs,
    export_trip_pdf,
]
TOOL_MAP = {t.name: t for t in TOOLS}


init_db()  # 처음 불러올 때 표를 만들어 둔다
