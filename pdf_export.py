"""
[6단계 확장] 여행 일정표 PDF 만들기
AI가 등록한 일정·준비물·경비를 보기 좋은 PDF 한 장(또는 여러 장)으로 정리합니다.

한글 글꼴: 아래 순서로 찾아서 PDF에 넣습니다.
  1) 프로젝트의 fonts/ 폴더에 넣은 .ttf/.otf 파일
  2) 윈도우 기본 글꼴 '맑은 고딕' (C:/Windows/Fonts/malgun.ttf)
  3) 맥·리눅스의 기본 한글 글꼴
"""

import re
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path

from fpdf import FPDF
from fpdf.fonts import FontFace

from config import APP_NAME, BASE_DIR, KST, WEEKDAYS

EXPORT_DIR = BASE_DIR / "exports"

ACCENT = (192, 98, 59)    # 포인트 색 — 섹션 제목에만 사용 (앱과 같은 테라코타)
TEXT = (34, 34, 34)       # 본문 글자
LINE = (215, 215, 215)    # 표 가로줄 (연한 회색)
GRAY = (130, 130, 130)

REGULAR_CANDIDATES = [
    "C:/Windows/Fonts/malgun.ttf",
    "/System/Library/Fonts/Supplemental/AppleGothic.ttf",
    "/usr/share/fonts/truetype/nanum/NanumGothic.ttf",
]
BOLD_CANDIDATES = [
    "C:/Windows/Fonts/malgunbd.ttf",
    "/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf",
]


def _find_fonts() -> tuple[str, str]:
    """(보통 글꼴, 굵은 글꼴) 경로를 찾는다. 굵은 글꼴이 없으면 보통 글꼴을 같이 쓴다."""
    custom = sorted((BASE_DIR / "fonts").glob("*.[to]tf")) if (BASE_DIR / "fonts").exists() else []
    regular = str(custom[0]) if custom else next((p for p in REGULAR_CANDIDATES if Path(p).exists()), None)
    if not regular:
        raise FileNotFoundError(
            "한글 글꼴을 찾지 못했습니다. 프로젝트에 fonts 폴더를 만들고 "
            "한글 .ttf 글꼴(예: 나눔고딕)을 넣어 주세요."
        )
    bold = str(custom[1]) if len(custom) > 1 else next((p for p in BOLD_CANDIDATES if Path(p).exists()), regular)
    return regular, bold


def _weekday(d: str) -> str:
    try:
        return WEEKDAYS[date.fromisoformat(d).weekday()]
    except ValueError:
        return ""


class TripPDF(FPDF):
    def header(self):
        self.set_font("KR", "", 8)
        self.set_text_color(*GRAY)
        self.cell(0, 5, APP_NAME.upper(), new_x="LMARGIN", new_y="NEXT")
        self.ln(2)

    def footer(self):
        self.set_y(-12)
        self.set_font("KR", "", 8)
        self.set_text_color(*GRAY)
        self.cell(0, 5, f"{APP_NAME}  ·  {self.page_no()} / {{nb}}", align="C")

    def section(self, title: str):
        self.ln(4)
        self.set_font("KR", "B", 13)
        self.set_text_color(*ACCENT)
        self.cell(0, 8, title, new_x="LMARGIN", new_y="NEXT")
        self.set_draw_color(*ACCENT)
        self.set_line_width(0.5)
        self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())
        self.ln(3)
        self.set_text_color(*TEXT)
        self.set_draw_color(*LINE)   # 표는 연한 회색 가로줄만
        self.set_line_width(0.2)


def build_trip_pdf(title: str, plans: list, packing: list, expenses: list, note: str = "",
                   chat_id: int = 0, budget: list | None = None) -> Path:
    """
    plans:    [{"date","time","title","place","memo"}, ...]
    packing:  [{"item","category","packed"}, ...]
    expenses: [{"category","amount","currency","krw"(없으면 None)}, ...]
    note:     AI가 덧붙이는 여행 요약·팁 (선택)
    chat_id:  어느 대화의 일정표인지 (exports/chat_번호/ 폴더에 저장)
    budget:   예상 예산 [{"item","amount","currency","krw"}, ...] (선택)
    반환값: 만들어진 PDF 파일 경로
    """
    regular, bold = _find_fonts()
    pdf = TripPDF(format="A4")
    pdf.set_margins(16, 14, 16)
    pdf.set_auto_page_break(True, margin=16)
    pdf.add_font("KR", "", regular)
    pdf.add_font("KR", "B", bold)
    pdf.add_page()

    # ── 제목 ──
    pdf.set_font("KR", "B", 20)
    pdf.set_text_color(20, 20, 20)
    pdf.multi_cell(0, 10, title, new_x="LMARGIN", new_y="NEXT")
    dates = sorted(p["date"] for p in plans)
    period = f"{dates[0]} ~ {dates[-1]}" if dates else "일정 미정"
    pdf.set_font("KR", "", 9.5)
    pdf.set_text_color(*GRAY)
    pdf.cell(0, 6, f"여행 기간 {period}   |   작성일 {datetime.now(KST):%Y-%m-%d}",
             new_x="LMARGIN", new_y="NEXT")

    if note:
        pdf.ln(3)
        pdf.set_text_color(70, 70, 70)
        pdf.set_font("KR", "", 10.5)
        pdf.multi_cell(0, 6.5, note, new_x="LMARGIN", new_y="NEXT")

    # 표 머리: 색 없이 굵은 글씨만
    head_style = FontFace(emphasis="BOLD", color=TEXT)
    table_opts = dict(headings_style=head_style, line_height=6.8, padding=(2.2, 1.5),
                      borders_layout="HORIZONTAL_LINES")

    # ── 일정 (날짜별) ──
    pdf.section("여행 일정")
    if not plans:
        pdf.set_font("KR", "", 10)
        pdf.cell(0, 6, "등록된 일정이 없습니다.", new_x="LMARGIN", new_y="NEXT")
    by_day = defaultdict(list)
    for p in plans:
        by_day[p["date"]].append(p)
    for n, d in enumerate(sorted(by_day), start=1):
        pdf.set_font("KR", "B", 11.5)
        pdf.set_text_color(*TEXT)
        pdf.cell(0, 7, f"{n}일차  ·  {d} ({_weekday(d)})", new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(*TEXT)
        pdf.set_font("KR", "", 10.5)
        with pdf.table(col_widths=(16, 46, 40, 56), **table_opts) as t:
            t.row(["시간", "일정", "장소", "메모"])
            for p in sorted(by_day[d], key=lambda x: x["time"] or "99:99"):
                t.row([p["time"] or "-", p["title"], p["place"] or "", p["memo"] or ""])
        pdf.ln(3)

    # ── 준비물 ──
    if packing:
        pdf.section("준비물 체크리스트")
        pdf.set_font("KR", "", 10.5)
        with pdf.table(col_widths=(30, 108, 20), text_align=("LEFT", "LEFT", "CENTER"), **table_opts) as t:
            t.row(["분류", "항목", "챙김"])
            for it in sorted(packing, key=lambda x: (x["category"], x["item"])):
                t.row([it["category"], it["item"], "완료" if it["packed"] else ""])

    # ── 예상 예산 ──
    if budget:
        pdf.section("예상 예산")
        pdf.set_font("KR", "", 10.5)
        btotal = 0.0
        with pdf.table(col_widths=(60, 50, 48), text_align=("LEFT", "RIGHT", "RIGHT"), **table_opts) as t:
            t.row(["항목", "예상 금액", "원화 환산"])
            for b in budget:
                krw = b.get("krw")
                btotal += krw or 0
                amount = f"{b['amount']:,.0f}원" if b["currency"] == "KRW" else f"{b['amount']:,.2f} {b['currency']}"
                t.row([b["item"], amount, f"약 {krw:,.0f}원" if krw is not None else "환율 조회 실패"])
            partial = any(b.get("krw") is None for b in budget)
            t.row(["합계" + (" (환산 가능 항목)" if partial else ""), "", f"약 {btotal:,.0f}원"])
        pdf.ln(2)

    # ── 사용한 경비 ──
    if expenses:
        pdf.section("사용한 경비")
        pdf.set_font("KR", "", 10.5)
        total = 0.0
        with pdf.table(col_widths=(40, 60, 58), text_align=("LEFT", "RIGHT", "RIGHT"), **table_opts) as t:
            t.row(["분류", "현지 금액", "원화 환산"])
            for e in expenses:
                krw = e.get("krw")
                total += krw or 0
                t.row([e["category"], f"{e['amount']:,.2f} {e['currency']}",
                       f"약 {krw:,.0f}원" if krw is not None else "환율 조회 실패"])
            partial = any(e.get("krw") is None for e in expenses)
            t.row(["합계" + (" (환산 가능 항목)" if partial else ""), "", f"약 {total:,.0f}원"])
        pdf.set_font("KR", "", 8)
        pdf.set_text_color(*GRAY)
        pdf.cell(0, 6, "※ 원화 환산은 PDF 작성 시점의 환율 기준입니다.", new_x="LMARGIN", new_y="NEXT")

    # ── 저장 ──
    out_dir = chat_export_dir(chat_id)
    out_dir.mkdir(parents=True, exist_ok=True)
    safe = re.sub(r'[\\/:*?"<>|]+', "", title).strip().replace(" ", "_")[:40] or "travel_plan"
    path = out_dir / f"{safe}_{datetime.now(KST):%Y%m%d_%H%M%S}.pdf"
    pdf.output(str(path))
    return path


def chat_export_dir(chat_id: int) -> Path:
    return EXPORT_DIR / f"chat_{chat_id}"


def list_exports(chat_id: int, limit: int = 5) -> list[Path]:
    """이 대화에서 만든 PDF 목록 (최신순)."""
    folder = chat_export_dir(chat_id)
    if not folder.exists():
        return []
    return sorted(folder.glob("*.pdf"), key=lambda p: p.stat().st_mtime, reverse=True)[:limit]
