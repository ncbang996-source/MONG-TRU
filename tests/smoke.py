"""Kiểm tra nhanh: đọc Excel mẫu (.xls), dựng 2 tờ, xuất PDF + DXF + Excel khối lượng, so với Excel mẫu."""
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
from mongtru import export, kl_excel, model, sheet1, sheet2, view3d  # noqa: E402
from mongtru.geom import Geo  # noqa: E402

p, warn = model.read_excel(os.path.join(ROOT, "samples", "D112-30.xls"))
assert not warn, warn
assert int(p["NPIER"]) == 4 and abs(p["DP"] - 10) < 1e-9 and p["RL_N"] == 2
# khối lượng theo sheet "KL" của Excel mẫu (4 trụ, đào chung 1 hố)
assert abs(model.vol_mong(p) - 18.872) < 0.001
assert abs(model.vol_lot(p) - 3.364) < 0.001
assert model.pit_joint(p)
assert abs(model.vol_dao(p) - 159.649) < 0.001 and abs(model.vol_dap(p) - 138.393) < 0.001
assert abs(model.area_vk(p) - 38.72) < 0.001
res = export.build(p, os.path.join(ROOT, "assets", "frames", "KT-A3.dxf"))
g = res.geo
# thép tính theo bố trí trên bản vẽ (quy tắc app móng bản không dầm), khác sheet "KL" của Excel mẫu:
# - thép bản đế rải theo vùng gờ cổ móng / phần vát: 15 thanh mỗi phương (Excel 14)
# - đai cổ móng: 2 đai dưới 2 lớp lưới đầu trụ, còn lại @200 (Excel: @100 trên 1950 mm + @200)
# - thanh chống đủ lưới (16), vị trí gần thép chủ cổ móng dời tránh; neo chân thép chủ 500 (Excel 400)
kl = {r["pos"]: r for r in g.kl}
assert kl[1]["qty"] == "30x4" and kl[2]["qty"] == "30x4" and kl[3]["qty"] == "16x4", kl
assert kl[4]["qty"] == "20x4" and kl[5]["qty"] == "13x4" and kl[8]["qty"] == "28x4", kl
d = tempfile.mkdtemp()
export.save_dxf(res, os.path.join(d, "t.dxf"))
data = export.pdf_bytes(res)
assert data[:4] == b"%PDF" and len(res.origins) == 2
print("OK - thep", round(sum(r["kg"] for r in g.kl), 2), "kg; PDF", len(data), "bytes")
kl_excel.export(p, g, os.path.join(d, "kl.xlsx"))
# giai đoạn TKCS: 1 tờ
assert len(export.build(dict(p, GD="TKCS")).origins) == 1
# đào riêng từng trụ, cổ móng nhiều thanh, móng lớn
for ov in (dict(BT=8.0), dict(RC_N=32, B1=1.2, B2=1.2, B=5.5, BT=8.06, H1=4.0, H2=1.0, HB=1.0, HV=0.4),
           dict(HT=1), dict(HT=2, RL_N=1)):
    q = dict(p, **ov)
    q["SCALE"] = model.auto_scale(q)
    assert model.validate(q) is None, (ov, model.validate(q))
    r = export.build(q)
    export.pdf_bytes(r)
    view3d.Scene(Geo(q), quarter=True)
print("OK - Excel khoi luong, TKCS, cac truong hop khac")

# --- móc 2 đầu thép lớp trên: hv − cv − cvb − (Ø dưới + Ø trên), làm tròn xuống bội số 5 mm
import math  # noqa: E402
for hv in (0.25, 0.30, 0.35, 0.45):
    q = dict(p, HV=hv, HB=max(p["HB"], hv + 0.2))
    g2 = Geo(q)
    hk = g2.hook_top()
    raw = 1000 * (hv - g2.cov - g2.covb - g2.db - g2.dt)
    assert abs(1000 * hk - 5 * math.floor(raw / 5 + 1e-6)) < 1e-6, (hv, hk, raw)
    g2.calc_kl()
    assert abs({r["pos"]: r for r in g2.kl}[2]["dims"][2] - 1000 * hk) < 1e-6

# --- đọc 2 file liên tiếp: ô trống ở file 2 không giữ giá trị của file 1
import openpyxl  # noqa: E402

def make_xlsx(path, **cells):
    src = openpyxl.Workbook()
    ws = src.active
    ws.title = "TONG HOP"
    vals = {"B4": "ĐỠ", "C4": "D1", "C6": "TKBVTC", "J4": "B20", "J5": "B7.5", "B9": 2.7, "B10": 2.5, "B11": 0.5,
            "B12": 3.2, "B13": 0.7, "B14": 0.7, "B15": 0.7, "B16": 0.3, "C18": 0.5, "C19": 0.3, "C20": "BLN-",
            "D20": "M36-250", "H21": 12, "I21": 200, "H22": 12, "I22": 200, "H23": 12, "I23": 600, "C22": 50,
            "C23": 50, "C24": 4, "H25": 20, "I25": 20, "H26": 8, "I26": 200, "H27": 8, "I27": 400, "H28": 8,
            "I28": 100, "K28": "02 lớp", "H29": 10}
    vals.update(cells)
    for a, v in vals.items():
        if v is not None:
            ws[a] = v
    src.save(path)

f1, f2 = os.path.join(d, "f1.xlsx"), os.path.join(d, "f2.xlsx")
make_xlsx(f1, C5="MT-FILE1", J6="MA-FILE1", C24=8, H29=5, B12=20.0, D20="M42-300")
make_xlsx(f2, C5=None, J6=None)
p1, _ = model.read_excel(f1, "TONG HOP", model.fresh_params(dict(model.default_params(), MABV="X", PIT_DRAW=2.0)))
p1["SCALE"] = model.auto_scale(p1)
assert p1["TENMONG"] == "MT-FILE1" and p1["NPIER"] == 8 and p1["MABV"] == "" and p1["PIT_DRAW"] == 0.0
p2, _ = model.read_excel(f2, "TONG HOP", model.fresh_params(p1))
p2["SCALE"] = model.auto_scale(p2)
assert p2["TENMONG"] == "" and p2["CODE"] == "" and p2["NPIER"] == 4 and p2["DP"] == 10 and p2["BLN"] == "BLN-M36-250"
assert p2["MABV"] == "" and p2["PIT_DRAW"] == 0.0, p2              # mở file mới: lựa chọn về mặc định
assert p1["SCALE"] > p2["SCALE"], (p1["SCALE"], p2["SCALE"])          # mở file nhỏ sau file lớn: tỷ lệ đổi lại
make_xlsx(f2, C22=None, C24=None, H29=None)
_, w3 = model.read_excel(f2, "TONG HOP", model.fresh_params())
assert any("C22" in w for w in w3) and any("C24" in w for w in w3) and any("H29" in w for w in w3), w3

# --- tỷ lệ tờ 1: tỷ lệ lớn nhất vẽ đúng tỷ lệ (không thu gọn Bt)
for bt in (3.2, 8.0, 15.0, 20.0):
    q = dict(p, BT=bt)
    den = model.auto_scale(q)
    assert model.draw_bt(q, den) >= bt - 1e-9, (bt, den)
    bigger = [s for s in model.SCALES if s < den]
    assert not bigger or model.draw_bt(q, bigger[-1]) < bt - 1e-9, (bt, den)

# --- trình bày hố đào: dựng được cả 3 lựa chọn (kể cả khi Bt bị thu gọn), khối lượng đào / đắp không đổi
for ov in (dict(BT=3.2), dict(B=4.0, BT=7.5), dict(B=4.0, BT=7.5, SCALE=75)):
    q0 = dict(p, **ov)
    if "SCALE" not in ov:
        q0["SCALE"] = model.auto_scale(q0)
    vd, vp = model.vol_dao(q0), model.vol_dap(q0)
    for m in (0.0, 1.0, 2.0):
        q = dict(q0, PIT_DRAW=m)
        export.pdf_bytes(export.build(q))
        assert model.vol_dao(q) == vd and model.vol_dap(q) == vp
        assert model.pit_joint_draw(q) == (model.pit_joint(q) if m == 0 else m == 1)
    assert ov.get("SCALE") != 75 or model.draw_bt(q0, 75) < q0["BT"]     # trường hợp thu gọn Bt

# --- TKKT: 2 tờ, không có bảng thống kê thép
r = export.build(dict(p, GD="TKKT"))
assert len(r.origins) == 2
ids = {o.id for o in r.objs[1]}
assert not any("table" in i or ".bar" in i for i in ids), ids
assert any("table" in o.id for o in res.objs[1])
print("OK - moc lop tren, doc 2 file, ty le, trinh bay ho dao, TKKT")

# --- cổ móng vát (N112-30(60).xls): khối lượng theo sheet KL, ván khuôn theo diện tích vát thật
pv, wv = model.read_excel(os.path.join(ROOT, "samples", "N112-30(60).xls"))
pv["SCALE"] = model.auto_scale(pv)
assert not wv, wv
assert pv["B2"] > pv["B1"] and int(pv["HT"]) == 1 and pv["MABV"] == "2511TNC2.F.NM.C.201", pv
for f, want in ((model.vol_mong, 27.38), (model.vol_lot, 4.096), (model.vol_dao, 255.563), (model.vol_dap, 225.227),
                (model.area_vk, 49.768)):
    assert abs(f(pv) - want) < 0.001, (f.__name__, f(pv), want)
rv = export.build(pv)
gv = rv.geo
assert all(k in gv.klb for k in (4, 5)), gv.klb.keys()          # bảng kích thước từng thanh cho thép chiều dài thay đổi
assert len(rv.origins) == model.n_sheets(pv)
ids = {o.id for objs in rv.objs[1:] for o in objs}
assert all(any(f"bar{k}" in i for i in ids) for k in gv.klb if k in gv.seq), ids
# móng lớn hơn, nhiều thanh: bảng kích thước từng thanh chuyển sang tờ 3
pb = dict(pv, B=4.5, B2=1.6, RC_N=40, RT_S=100, RP_S=200)
assert model.validate(pb) is None, model.validate(pb)
rb = export.build(pb)
print("  bố trí bảng móng lớn:", sheet2.table_plan(rb.geo)[0], len(rb.origins), "tờ")
export.pdf_bytes(rb)
export.pdf_bytes(rv)
export.save_dxf(rv, os.path.join(d, "vat.dxf"))
kl_excel.export(pv, gv, os.path.join(d, "vat.xlsx"))
assert len(export.build(dict(pv, GD="TKKT")).origins) == 2
view3d.Scene(gv)
view3d.Scene(Geo(pv), quarter=True)
# chiều dài trung bình thép chủ cổ = trung bình bảng kích thước từng thanh
r4 = {r["pos"]: r for r in gv.kl}[4]
rows = gv.klb[4]
assert abs(sum(x[3] * x[4] for x in rows) / sum(x[4] for x in rows) - r4["len"]) < 1.0, (r4["len"], rows[:2])
# đai phụ khi số thanh 1 cạnh chẵn (28 thanh = 8 thanh / cạnh): cổ vát -> đai xiên, cổ thẳng -> đai bát giác
g8 = Geo(dict(pv, RC_N=28))
grp8, st8, nd8 = g8.tie_plan3()
assert nd8 == 1 and not grp8 and 3 not in st8 and 4 not in st8, (grp8, st8, nd8)
g8.calc_kl()
k8 = {r["pos"]: r for r in g8.kl}
assert k8[7]["n"] == len(g8.tie_zs()) * 2 * len(st8) * 4 and k8[9]["n"] == len(g8.tie_zs()) * 2 * 4   # đai xiên số hiệu riêng
assert g8.seq[9] == g8.seq[7] + 1 and g8.seq[8] == g8.seq[9] + 1
# thép chủ cổ móng tựa trên 2 phương thép lớp dưới
assert abs(g8.pier_z0() - (g8.covb + 2 * g8.db + g8.dc / 2)) < 1e-9
# tờ 2 không đủ chỗ: bảng thống kê sang tờ 1, không cần tờ 3
assert sheet2.table_plan(Geo(pv))[0] == "s1" and model.n_sheets(pv) == 2
r1 = export.build(pv)
assert any(o.id.endswith("table") for o in r1.objs[0]) and not any(o.id.endswith("table") for o in r1.objs[1])
grp8, st8, nd8 = Geo(dict(pv, RC_N=28, B1=1.2)).tie_plan3()
assert nd8 == 0 and grp8 and {3, 4} <= set(grp8), (grp8, st8)
export.pdf_bytes(export.build(dict(pv, RC_N=28)))
view3d.Scene(Geo(dict(pv, RC_N=28)))
print("OK - co mong vat")
# hình thức cột: néo thẳng, néo hãm (đọc chữ ô B4, tên bản vẽ, hướng tuyến 2 chiều như cột đỡ)
for txt, ht in (("ĐỠ", 0), ("NÉO GÓC", 1), ("NÉO DỪNG", 2), ("NÉO THẲNG", 3), ("Néo hãm", 4), ("NÉO", 1),
                ("NÉO GÓC 90", 5), ("Néo góc 90°", 5)):
    assert model.ht_from_string(txt) == ht, txt
for ht in range(len(model.HT_NAMES)):
    r = export.build(dict(pv, HT=ht))
    txt = [t.dxf.text for t in r.doc.modelspace().query("TEXT")]
    ins = {h for h in r.handles[0]}
    assert sum(1 for t in r.doc.modelspace().query("TEXT") if t.dxf.handle in ins and t.dxf.text == sheet1.T_ROUTE) \
        == (2 if ht == model.HT_90 else 1), ht                  # néo góc 90°: 2 mũi tên hướng tuyến
    assert any(t.startswith(f"HÌNH THỨC MÓNG CỘT {model.HT_NAMES[ht]} ") for t in txt)
    assert (sheet1.T_BISECT in txt) == (ht in (1, 3, 4)), ht     # phân giác: néo góc, néo thẳng, néo hãm
    export.pdf_bytes(r, only={0})
r = export.build(dict(pv, HT=model.HT_90))                    # néo góc 90°: tên bản vẽ chỉ ghi "NÉO GÓC"
tt = [t.dxf.text for t in r.doc.modelspace().query("TEXT") if t.dxf.text.startswith("HÌNH THỨC MÓNG CỘT")]
assert tt and all("NÉO GÓC " in t and "90°" not in t for t in tt), tt
print("OK - hinh thuc cot")
# phá đá (ô C25): đá thành đứng riêng từng trụ ở đáy hố, đất phía trên mở mái từ mặt đá; đá tận dụng để đắp.
# Số liệu móng 7.N111-47(30): Bm 4, Hm 3.2, d 1, Bt 7.75, b1 = b2 0.8, hb 0.8, hv 0.4, phá đá 0.5 m
pr = dict(pv, B=4.0, H1=3.2, H2=1.0, BT=7.75, B1=0.8, B2=0.8, HB=0.8, HV=0.4, SLOPE=0.5, MPIT=0.3, NPIER=4.0)
p0 = dict(pr, ROCK=0.0)
assert abs(model.vol_dao(p0) - 649.79475) < 1e-6 and model.pit_joint(p0)        # = sheet KL Excel mẫu (không đá)
p5 = dict(pr, ROCK=0.5)
assert abs(model.rock_depth(p5) - 0.5) < 1e-12 and abs(model.earth_depth(p5) - 2.8) < 1e-9
assert not model.pit_joint(p5) and model.pit_joint_draw(p5)        # đất nông hơn -> đào riêng; hình vẽ giữ như cũ
assert abs(model.vol_pha(p5) - 4 * 4.6 ** 2 * 0.5) < 1e-9 and abs(model.vol_dao(p5) - 4 * 2.8 / 3 * (4.6 ** 2 + 7.4 ** 2 + 4.6 * 7.4)) < 1e-9
assert abs(model.vol_dap(p5) - (model.vol_dao(p5) + model.vol_pha(p5) - model.vol_lot(p5)
                                  - (model.vol_mong(p5) - model.vol_above(p5)))) < 1e-9
ph = dict(pr, ROCK=9.0)                                                         # cả hố trong đá
assert model.vol_dao(ph) == 0 and abs(model.vol_pha(ph) - 4 * 4.6 ** 2 * 3.3) < 1e-9
assert model.validate(dict(pr, ROCK=-1.0))
print("OK - pha da")

# mã số bản vẽ hàng 7: J7 + số ở K7; bỏ chữ ghi chú ("nhập tay") ở ô bên cạnh, lấy số ở ô kế tiếp
vals = {"J7": "2608TK68.F.DD.C.", "K7": "nhập tay", "L7": 201.0}
w7 = []
assert model.mabv_tail(vals.get, w7) == "201" and not w7
assert model.mabv_tail({"K7": 201.0}.get) == "201" and model.mabv_tail({"K7": "201A"}.get) == "201A"
w7 = []
assert model.mabv_tail({"K7": "nhập tay"}.get, w7) is None and w7 and "K7" in w7[0]
# K7 là công thức lấy số đầu tên file (giá trị lưu sẵn "nhập tay"): app tính lại theo tên file như Excel

td = tempfile.mkdtemp()
wb7 = openpyxl.Workbook()
wb7.active.title = "TONG HOP"
wb7["TONG HOP"]["K7"] = ('=IFERROR(200+VALUE(LEFT(MID(CELL("filename",$A$1),FIND("[",CELL("filename",$A$1))+1,50),'
                         'FIND(".",MID(CELL("filename",$A$1),FIND("[",CELL("filename",$A$1))+1,50))-1)),"nhập tay")')
for nm, want in (("01._D112-34.xlsx", "201"), ("12.D112-34.xlsx", "212"), ("D112-34.xlsx", None)):
    wb7.save(os.path.join(td, nm))
    assert model.filename_tail(os.path.join(td, nm)) == want, nm
print("OK - ma so ban ve")
