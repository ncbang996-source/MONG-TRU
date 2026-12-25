"""Kiểm tra bố cục in: chữ PDF đúng cỡ (font Roboto kèm chương trình, kể cả khi máy không cài Roboto Condensed),
chữ trên mọi tờ không chồng nhau, không ra ngoài khung. Theo tests/smoke_layout.py của app móng bản không sườn.

Chạy riêng 1 trường hợp: python tests/smoke_layout.py d112 n112_song_ngu"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
import pymupdf  # noqa: E402

from mongtru import batch, export  # noqa: E402

MM = 25.4 / 72
FRAME = os.path.join(ROOT, "assets", "frames", "KT-A3.dxf")
SIGN = "Phạm Văn Tin"            # chữ có sẵn trong khung KT-A3, cao 2 mm -> cỡ 7,97 pt trong PDF
D112, N112, MIX = "D112-30.xls", "N112-30(60).xls", "N112-52(60) - 3T-1T.xls"
CASES = {
    "d112": (D112, {}), "d112_tkcs": (D112, dict(GD="TKCS")), "d112_tkkt": (D112, dict(GD="TKKT")),
    "d112_neo_dung": (D112, dict(HT=2)), "d112_neo_goc_90": (D112, dict(HT=5)),
    "n112": (N112, {}), "n112_neo_tham": (N112, dict(HT=4)),
    "mix": (MIX, {}),
    "d112_song_ngu": (D112, dict(SONGNGU=1.0)), "n112_song_ngu": (N112, dict(SONGNGU=1.0)),
    "mix_song_ngu": (MIX, dict(SONGNGU=1.0)),
}


def words(pg):
    """Các cụm chữ ngang / dọc của trang: (chữ, x0, y0, x1, y1 mm - khung bao thu về chiều cao chữ hoa, cỡ pt)."""
    out = []
    for b in pg.get_text("dict")["blocks"]:
        for ln in b.get("lines", []):
            for s in ln["spans"]:
                if not s["text"].strip():
                    continue
                x0, y0, x1, y1 = (v * MM for v in s["bbox"])
                if abs(ln["dir"][0]) > 0.99:             # khung bao theo dòng -> thu về chiều cao chữ hoa
                    h = y1 - y0
                    y0, y1 = y0 + 0.22 * h, y1 - 0.2 * h
                elif abs(ln["dir"][1]) > 0.99:
                    h = x1 - x0
                    x0, x1 = x0 + 0.22 * h, x1 - 0.2 * h
                else:
                    continue
                out.append((s["text"], x0, y0, x1, y1, s["size"]))
    return out


def check(names):
    bad, nt = [], {}
    for nm in names:
        f, over = CASES[nm]
        d, _, mix = batch.load(os.path.join(ROOT, "samples", f), {"SONGNGU": over.get("SONGNGU", 0.0)})
        d.update(over)
        r = batch.build(d, FRAME)
        doc = pymupdf.open("pdf", export.pdf_bytes(r))
        nt[nm] = len(doc)
        for i, pg in enumerate(doc, 1):
            ws = words(pg)
            sz = [w[5] for w in ws if w[0].strip() == SIGN]
            if not (sz and abs(sz[0] - 7.97) < 0.1):
                bad.append(f"[{nm}] tờ {i}: cỡ chữ khung tên {sz} pt (đúng 7,97 pt)")
            for j, a in enumerate(ws):
                if not (20 <= a[1] and a[3] <= 410 and 10 <= a[2] and a[4] <= 287) and \
                        not a[0].startswith(("©", "A3 FRAME")):
                    bad.append(f"[{nm}] tờ {i}: ngoài khung {a[0]!r}")
                for b in ws[j + 1:]:
                    if min(a[3], b[3]) - max(a[1], b[1]) > 0.25 and min(a[4], b[4]) - max(a[2], b[2]) > 0.25:
                        bad.append(f"[{nm}] tờ {i}: chồng {a[0]!r} / {b[0]!r}")
    return bad, nt


if __name__ == "__main__":
    bad, nt = check(sys.argv[1:] or CASES)
    print("Số tờ:", nt)
    print("\n".join(bad) or "OK - bo cuc: chu dung co, khong chong chu, khong ra ngoai khung")
    sys.exit(1 if bad else 0)
