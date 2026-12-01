"""Chế độ song ngữ Việt - Anh: dòng tiếng Anh ghi ngay dưới dòng tiếng Việt, cao 0.85 lần (theo bản vẽ mẫu
7.N111-47(30) song ngữ). en(s) trả về chữ tiếng Anh của 1 dòng chữ tiếng Việt, None nếu không cần dịch (số, ký hiệu
thép, mã móng...)."""
from __future__ import annotations

import re

EN_K = 0.85                 # cao chữ tiếng Anh / cao chữ tiếng Việt

# loại cột (model.HT_NAMES) -> tiếng Anh
HT_EN = {
    "ĐỠ": "SUSPENSION TOWER",
    "NÉO GÓC": "ANGLE TENSION TOWER",
    "NÉO DỪNG": "DEAD-END TOWER",
    "NÉO THẲNG": "STRAIGHT-LINE TENSION TOWER",
    "NÉO HÃM": "ANCHOR TENSION TOWER",
}

EXACT = {
    # tờ 1
    "ĐẤT THỪA ĐẮP LẠI": "BACKFILLED EXCESS SOIL",
    "ĐẤT ĐẮP ĐẦM CHẶT": "COMPACTED BACKFILL",
    "TIM MÓNG": "FOUNDATION CENTRE",
    "HƯỚNG TUYẾN": "ROUTE DIRECTION",
    "HƯỚNG PHÂN GIÁC": "BISECTOR DIRECTION",
    "MẶT BẰNG MÓNG": "FOUNDATION PLAN",
    # tờ thép
    "BỐ TRÍ THÉP TRỤ": "PEDESTAL REBAR LAYOUT",
    "THÉP BẢN ĐẾ": "FOOTING SLAB REBAR",
    "LƯỚI THÉP ĐẦU TRỤ": "PEDESTAL TOP REBAR MESH",
    "LỚP TRÊN": "TOP LAYER",
    "LỚP DƯỚI": "BOTTOM LAYER",
    "THANH CHỐNG": "SPACER BAR",
    "THÉP ĐAI": "STIRRUPS",
    "LƯỚI THÉP": "REBAR MESH",
    # ghi chú
    "GHI CHÚ": "NOTES",
    "- KÍCH THƯỚC GHI TRÊN BẢN VẼ TÍNH BẰNG mm, CAO ĐỘ TÍNH BẰNG m.": "- Dimensions in mm, elevations in m.",
    "- KÍCH THƯỚC GHI TRÊN BẢN VẼ TÍNH BẰNG mm.": "- Dimensions on the drawing are in mm.",
    # bảng thống kê thép
    "BẢNG THỐNG KÊ CỐT THÉP (CHO 01 MÓNG)": "REBAR SCHEDULE (PER 1 FOUNDATION)",
    "SỐ HIỆU": "BAR MARK",
    "HÌNH DẠNG - KÍCH THƯỚC (mm)": "SHAPE - DIMENSIONS (mm)",
    "CHIỀU DÀI 1 THANH (mm)": "LENGTH OF 1 BAR (mm)",
    "SỐ LƯỢNG": "QUANTITY",
    "TỔNG C.DÀI (m)": "TOTAL LENGTH (m)",
    "KL (kg)": "WEIGHT (kg)",
    "CỘNG": "TOTAL",
    # bảng kích thước từng thanh
    "THANH": "BAR",
    "HÌNH DẠNG": "SHAPE",
    "DÀI": "LENGTH",
    "SL": "QTY",
    "TỔNG (m)": "TOTAL (m)",
    # bảng tổng kê
    "BẢNG TỔNG KÊ KHỐI LƯỢNG CHO 01 VỊ TRÍ MÓNG": "QUANTITY SUMMARY (PER 1 FOUNDATION LOCATION)",
    "TỔNG K.LƯỢNG": "TOTAL WEIGHT",
    "THÉP (kg)": "OF STEEL (kg)",
    "BULONG": "ANCHOR",
    "NEO": "BOLTS",
    # mặt bằng 1:1
    "MẶT BẰNG MÓNG - TỶ LỆ 1:1 (ĐƠN VỊ BẢN VẼ: m, KÍCH THƯỚC GHI: mm)":
        "FOUNDATION PLAN - SCALE 1:1 (DRAWING UNIT: m, DIMENSIONS IN: mm)",
    "MÓNG:": "FOUNDATION:",
    "Gốc toạ độ tại tim móng": "Origin at foundation centre",
}


def _ht(s):
    return HT_EN.get(s.strip(), s.strip())


def _pos(s):
    n = len([x for x in s.split(",") if x.strip()])
    return ("FOOTINGS " if n > 1 else "FOOTING ") + s


PATTERNS = [
    (r"MẶT CẮT (\S+)", lambda m: f"SECTION {m[1]}"),
    (r"TL:\s*1/(\d+)", lambda m: f"SCALE 1:{m[1]}"),
    (r"\((\d+) LỚP\)", lambda m: f"({m[1]} LAYER{'S' if m[1] != '1' else ''})"),
    (r"- XEM GHI CHÚ CHUNG TẠI BẢN VẼ SỐ: ?(.*)", lambda m: f"- See general notes on drawing No.: {m[1]}"),
    (r"- BẢNG THỐNG KÊ CỐT THÉP XEM TỜ (\S+)\.", lambda m: f"- Rebar schedule: see sheet {m[1]}."),
    (r"- BẢNG KÍCH THƯỚC TỪNG THANH XEM TỜ (\S+)\.", lambda m: f"- Bar dimension tables: see sheet {m[1]}."),
    (r"BẢNG KÍCH THƯỚC TỪNG THANH SỐ (\S+) \(mm\)", lambda m: f"DIMENSION TABLE OF BAR No. {m[1]} (mm)"),
    (r"HÌNH THỨC MÓNG CỘT (.+?) (\S+)", lambda m: f"FOUNDATION TYPE OF {_ht(m[1])} {m[2]}"),
    (r"HÌNH THỨC MÓNG CỘT (.+)", lambda m: f"FOUNDATION TYPE OF {_ht(m[1])}"),
    (r"CHI TIẾT THÉP MÓNG CỘT (.+?) (\S+)", lambda m: f"REINFORCEMENT OF {_ht(m[1])} FOUNDATION {m[2]}"),
    (r"CHI TIẾT THÉP MÓNG CỘT (.+)", lambda m: f"REINFORCEMENT OF {_ht(m[1])} FOUNDATION"),
    (r"MÓNG (.+) \(VỊ TRÍ (.+)\)", lambda m: f"FOUNDATION {m[1]} ({_pos(m[2])})"),
    (r"MÓNG (.+)", lambda m: f"FOUNDATION {m[1]}"),
    (r"TRỤ (\d+): (.*)", lambda m: f"FOOTING {m[1]}: {m[2]}"),
    (r"CỘT (.+):", lambda m: f"{_ht(m[1])}:"),
    (r"ĐƯỜNG BAO ĐỀN BÙ \(CÁCH MÉP BÊ TÔNG MÓNG (\S+) m\): (.*)",
     lambda m: f"COMPENSATION BOUNDARY ({m[1]} m FROM FOUNDATION CONCRETE EDGE): {m[2]}"),
    (r"MÁI HẠ CAO ĐỘ (.*)", lambda m: f"GROUND LOWERING SLOPE {m[1]}"),
]
_PAT = [(re.compile(a + r"\Z"), f) for a, f in PATTERNS]


def en(s) -> str | None:
    """Chữ tiếng Anh tương ứng; None: không có (giữ 1 dòng)."""
    s = str(s or "").strip()
    if not s:
        return None
    if s in EXACT:
        return EXACT[s]
    for rx, f in _PAT:
        m = rx.match(s)
        if m:
            return f(m)
    return None


def h_en(h: float) -> float:
    return round(EN_K * h, 3)
