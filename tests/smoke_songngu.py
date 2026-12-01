"""Kiểm tra chế độ song ngữ Việt - Anh: mọi dòng chữ tiếng Việt có dòng tiếng Anh, chữ nằm trong khung tờ, tắt song ngữ
thì không có chữ tiếng Anh, tên tờ thép "CHI TIẾT THÉP MÓNG ...", lớp COT / MONG / TEN TRU của mặt bằng 1:1 không đổi."""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
from mongtru import batch, export, i18n, model  # noqa: E402

VN = re.compile(r"[ĂÂĐÊÔƠƯăâđêôơưÀ-ỹ]")
SM = os.path.join(ROOT, "samples")
cases = [("D112-30.xls", 0, "TKBVTC"), ("D112-30.xls", 2, "TKKT"), ("N112-30(60).xls", 1, "TKBVTC"),
         ("N112-30(60).xls", 4, "TKCS"), ("N112-52(60) - 3T-1T.xls", 3, "TKBVTC"),
         ("N112-52(60) - 3T-1T.xls", 5, "TKBVTC")]


def texts(r, layer=None):
    return [t for t in r.doc.modelspace().query("TEXT") if layer is None or t.dxf.layer == layer]


for f, ht, gd in cases:
    out = {}
    for bi in (0.0, 1.0):
        d, _, mix = batch.load(os.path.join(SM, f), {"SONGNGU": bi})
        assert d["SONGNGU"] == bi
        d.update(HT=ht, GD=gd)
        if not mix:
            d["SCALE"] = model.auto_scale(d)
        r = batch.build(d)
        out[bi] = r
        ts = [t.dxf.text for t in texts(r)]
        if bi:
            part = lambda s: any(s in k and s != k for k in i18n.EXACT)     # noqa: E731  dòng ngắt của tiêu đề cột
            miss = sorted({s for s in ts if VN.search(s) and i18n.en(s) is None and not part(s)})
            assert not miss, (f, miss)                   # mọi chữ tiếng Việt đều có bản dịch
            for s in {s for s in ts if VN.search(s) and not part(s)}:    # ... và bản dịch có trên bản vẽ
                if s in i18n.EXACT and any(len(x) < len(i18n.EXACT[s]) and x in i18n.EXACT[s] for x in ts):
                    continue                                             # tiêu đề cột: tiếng Anh ngắt dòng
                assert i18n.en(s) in ts or ("/" + i18n.en(s)) in ts, (f, s, i18n.en(s))
            # chữ các tờ nằm trong khung (20..410 x 10..287), trừ mặt bằng 1:1 bên trái tờ 1
            for t in texts(r):
                x, y = t.dxf.insert.x, t.dxf.insert.y
                if x < 0:
                    continue
                j = int(x // export.SHEET_DX)
                xs = x - j * export.SHEET_DX
                assert 20.0 <= xs <= 410.0 and 10.0 <= y <= 287.0, (f, gd, t.dxf.text, round(xs, 1), round(y, 1))
        else:
            assert not any(s in ts for s in ("SECTION A-A", "FOUNDATION PLAN", "NOTES", "ROUTE DIRECTION")), f
        # tên tờ thép
        if model.is_detail(d):
            assert any(s.startswith("CHI TIẾT THÉP MÓNG CỘT") for s in ts), f
            assert not any(s.startswith("CỐT THÉP MÓNG CỘT") for s in ts), f
    # mặt bằng 1:1: lớp quy ước cho phần mềm nhận không đổi
    for lay in ("COT", "MONG", "TEN TRU"):
        a = sorted(t.dxf.text for t in texts(out[0.0], lay))
        b = sorted(t.dxf.text for t in texts(out[1.0], lay))
        assert a == b and a, (f, lay, a, b)
    print(f"  {f} {gd} HT{ht}: {len(texts(out[1.0]))} chữ song ngữ, tỷ lệ 1/{out[1.0].geo.den if hasattr(out[1.0], 'geo') and out[1.0].geo else '?'}")

# bảng dịch: các mẫu chính
assert i18n.en("HÌNH THỨC MÓNG CỘT NÉO GÓC N111-47(30)") == "FOUNDATION TYPE OF ANGLE TENSION TOWER N111-47(30)"
assert i18n.en("CHI TIẾT THÉP MÓNG CỘT NÉO GÓC N111-47(30)") == \
    "REINFORCEMENT OF ANGLE TENSION TOWER FOUNDATION N111-47(30)"
assert i18n.en("MÓNG MT77.5 4T42-40") == "FOUNDATION MT77.5 4T42-40"
assert i18n.en("TL:1/100") == "SCALE 1:100" and i18n.en("(2 LỚP)") == "(2 LAYERS)"
assert i18n.en("CỘT NÉO GÓC:") == "ANGLE TENSION TOWER:" and i18n.en("MÓNG:") == "FOUNDATION:"
assert i18n.en("- XEM GHI CHÚ CHUNG TẠI BẢN VẼ SỐ: 2610MT01.F.DD.C.200") == \
    "- See general notes on drawing No.: 2610MT01.F.DD.C.200"
assert i18n.en("16M36") is None and i18n.en("%%C8@200") is None
print("OK - song ngu")
