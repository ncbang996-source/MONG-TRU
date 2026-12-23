"""Mặt bằng móng tỷ lệ 1:1, đơn vị mét (1 đơn vị bản vẽ = 1 m) trong file DXF - để chép sang bản vẽ tổng mặt bằng /
định vị. Theo quy ước cho phần mềm nhận: 4 block BLN (tim cụm bu lông từng trụ), block TIM TRU (gốc 0,0, hình ở toạ
độ thật, chèn tại 0,0), bản đế polyline kín layer MAIN (ô vuông lớn nhất quanh mỗi chân), bê tông lót polyline kín
layer THIN, mã cột chữ layer COT, tên móng chữ layer MONG (không ghi VI TRI: phần mềm nhận lấy tên file DXF),
số trụ M1..M4 từng chân chữ layer TEN TRU (trùng tag Mk khối IFC "Móng trụ k"). Kích thước thật (không rút ngắn khoảng cách tim như tờ in), gốc toạ độ tại tim móng, đặt bên trái tờ 1;
không in ra PDF. Chữ, kích thước ghi theo mm (DIMLFAC 1000) như các tờ bản vẽ."""
from __future__ import annotations

import math

from ezdxf.enums import TextEntityAlignment

from . import cad, i18n, model
from .geom import Geo
from .sheet1 import T_AXIS, T_BISECT, T_ROUTE

from .lech.model import QUAD  # noqa: E402  vị trí trụ 1..4 - một nguồn cho DXF, IFC, móng 2 loại
H_TXT = 0.20                    # cao chữ (m) - in tỷ lệ 1:100 ra chữ 2 mm
DIMSTYLE = "MB_1_1_M"


def _dimstyle(doc):
    if DIMSTYLE in doc.dimstyles:
        return DIMSTYLE
    nm = cad.ensure_dimstyle(doc, 1000)                    # cùng kiểu như tờ in, đổi cỡ theo mét
    ds = doc.dimstyles.duplicate_entry(nm, DIMSTYLE)
    a = ds.dxf
    a.dimtxt, a.dimasz, a.dimexo, a.dimexe, a.dimgap, a.dimdle = H_TXT, 0.1, 0.1, 0.1, 0.06, 0.1
    a.dimlfac, a.dimrnd = 1000.0, 1.0
    return DIMSTYLE


def piers(data):
    """[(vị trí 1..4, Geo, tên loại)] - 4 trụ giống nhau (p) hoặc móng 2 loại (mp)."""
    if "TYPES" in data:
        from .lech import model as lm
        return [(q, Geo(lm.type_params(data, i)), t["NAME"]) for i, t in enumerate(data["TYPES"]) for q in t["POS"]]
    g = Geo(data)
    return [(q, g, model.type_name(data)) for q in (1, 2, 3, 4)]


# Tim móng của mặt bằng 1:1 đặt CỐ ĐỊNH tại (TIM_X, TIM_Y) trong mọi file DXF: block TIM TRU (gốc 0,0, hình ở toạ độ
# thật, chèn tại 0,0) của mọi file giống hệt nhau -> copy nhiều móng sang cùng 1 bản vẽ không bị tim nhảy (AutoCAD giữ
# định nghĩa block TIM TRU đã có trong bản vẽ đích). Bên trái tờ 1, đủ chỗ cho móng rộng tới ~30 m.
TIM_X, TIM_Y = -40.0, 148.5


def draw(doc, data, xc=TIM_X, ym=TIM_Y):
    """Vẽ mặt bằng 1:1 (m) vào modelspace: tim móng tại (xc, ym) - cố định, bên trái tờ 1.
    Trả về (ox, oy) - toạ độ tim móng."""
    msp = doc.modelspace()
    dn = _dimstyle(doc)
    ps = piers(data)
    ext = max((g.bt + g.tp) / 2 + g.Bh + model.ML for _, g, _ in ps)
    e = ext + 0.6
    ox, oy = xc, ym
    A = lambda x, y: (ox + x, oy + y)
    # quy ước trao đổi với phần mềm khác: block BLN (4 chân móng), block TIM TRU, layer MAIN / THIN / COT / MONG
    for nm, col in (("THIN", 8), ("COT", 2), ("MONG", 3), ("TEN TRU", 4)):
        if nm not in doc.layers:
            doc.layers.add(nm, color=col)
    if "BLN" not in doc.blocks:                              # dấu chân móng: chữ thập + điểm tại gốc block
        b = doc.blocks.new("BLN")
        b.add_point((0.0, 0.0), dxfattribs={"layer": "0"})
        b.add_line((-0.1, 0.0), (0.1, 0.0), dxfattribs={"layer": "0"})
        b.add_line((0.0, -0.1), (0.0, 0.1), dxfattribs={"layer": "0"})

    def rect(lay, x0, y0, x1, y1):
        msp.add_lwpolyline([A(x0, y0), A(x1, y0), A(x1, y1), A(x0, y1)], close=True, dxfattribs={"layer": lay})

    def ln(lay, x0, y0, x1, y1):
        e_ = msp.add_line(A(x0, y0), A(x1, y1), dxfattribs={"layer": lay})
        if lay == "TRUC":
            e_.dxf.ltscale = 0.025                      # kiểu nét trục định nghĩa theo mm giấy -> theo m

    bi = bool(data.get("SONGNGU"))

    def tx(s, x, y, h=H_TXT, al=TextEntityAlignment.MIDDLE_CENTER, bold=False, rot=0.0, gap=None):
        """Chữ layer CHU; song ngữ: dòng tiếng Anh (0.85h) cách gap (mặc định 1.3h) phía dưới chữ."""
        t = msp.add_text(s, height=h, rotation=rot, dxfattribs={"layer": "CHU", "width": cad.WIDTH,
                                                                "style": cad.STYLE_B if bold else cad.STYLE})
        t.set_placement(A(x, y), align=al)
        e = i18n.en(s) if bi else None
        if e:
            gp = 1.3 * h if gap is None else gap
            ra = math.radians(rot)
            tx_en = msp.add_text(e, height=i18n.h_en(h), rotation=rot,
                                 dxfattribs={"layer": "CHU", "width": cad.WIDTH,
                                             "style": cad.STYLE_B if bold else cad.STYLE})
            tx_en.set_placement(A(x + gp * math.sin(ra), y - gp * math.cos(ra)), align=al)

    def vee(x1, y1, x2, y2):
        """Mũi tên chữ V tại (x2, y2) - như tờ in (đầu 1.2 x 1.6 mm giấy ở 1:100)."""
        d_ = math.hypot(x2 - x1, y2 - y1)
        ux, uy = (x2 - x1) / d_, (y2 - y1) / d_
        bx, by = x2 - ux * 0.12, y2 - uy * 0.12
        msp.add_lwpolyline([A(x1, y1), A(x2, y2), A(bx - uy * 0.16, by + ux * 0.16), A(x2, y2),
                            A(bx + uy * 0.16, by - ux * 0.16)], dxfattribs={"layer": "CHU"})

    def dim(p1, p2, loc, rot):
        msp.add_linear_dim(base=A(*loc), p1=A(*p1), p2=A(*p2), angle=rot, dimstyle=dn,
                           dxfattribs={"layer": "DIM"}).render()

    xs_ax, ys_ax = set(), set()
    for q, g, name in ps:
        sx, sy = QUAD[q]
        P, T = (g.bt + g.tp) / 2, g.bt / 2
        xc, yc = sx * P, sy * P
        B, pm, bh, ml = g.Bh, g.pm, g.b2 / 2, model.ML
        rect("THIN", xc - B - ml, yc - B - ml, xc + B + ml, yc + B + ml)               # bê tông lót
        rect("MAIN", xc - B, yc - B, xc + B, yc + B)                                    # bản đế
        rect("MAIN", xc - pm, yc - pm, xc + pm, yc + pm)                                # gờ
        for qx in (-1, 1):
            for qy in (-1, 1):
                ln("MAIN", xc + qx * pm, yc + qy * pm, xc + qx * B, yc + qy * B)       # nét vát
        rect("MAIN", xc - bh, yc - bh, xc + bh, yc + bh)                                # chân cổ b2
        b1 = g.b1
        x0 = xc - bh if sx > 0 else xc + bh - b1                                        # đỉnh cổ b1, mặt trong thẳng
        y0 = yc - bh if sy > 0 else yc + bh - b1
        if g.tp > 1e-6:
            rect("MAIN", x0, y0, x0 + b1, y0 + b1)
            ln("MAIN", x0 + b1 if sx > 0 else x0, y0 + b1 if sy > 0 else y0, xc + sx * bh, yc + sy * bh)
        cx, cy = x0 + b1 / 2, y0 + b1 / 2                                               # tim cột = tim cụm bu lông
        o = model.bolt_gap(g.p, g.bb) / 2
        r = model.bolt_dia(g.p) / 2000.0
        for bx in (-1, 1):
            for by in (-1, 1):
                msp.add_circle(A(cx + bx * o, cy + by * o), r, dxfattribs={"layer": "CHU"})
        msp.add_blockref("BLN", A(cx, cy), dxfattribs={"layer": "CHU"})              # chân móng = tim cụm bu lông
        tx(f"TRỤ {q}: {name}", xc, yc + sy * (B + ml + 0.2) + (0.26 if bi and sy > 0 else 0.0))           # phía ngoài bản đế (khe giữa 2 trụ có thể hẹp)
        # số trụ cho app san gạt (trùng tag Mk của khối IFC "Móng trụ k"): trong ô bản đế, dải vát phía ngoài (xa
        # block BLN ở tim cụm bu lông), chữ đứng, không xoay -> copy / xoay mặt bằng thì chữ đi theo chân
        t = msp.add_text(f"M{q}", height=0.25, dxfattribs={"layer": "TEN TRU", "width": cad.WIDTH,
                                                           "style": cad.STYLE})
        t.set_placement(A(xc, yc + sy * 0.5 * (pm + B)), align=TextEntityAlignment.MIDDLE_CENTER)
        xs_ax.add(round(sx * T, 6))
        ys_ax.add(round(sy * T, 6))
    ln("TRUC", 0.0, -e, 0.0, e)                                          # chỉ trục qua tim móng
    ln("TRUC", -e, 0.0, e, 0.0)
    # đường bao đền bù: cách mép bê tông móng (bản đế) 0.5 m - cùng cạnh với khối lượng (model.den_bu)
    if "TYPES" in data:
        from .lech import model as lm
        a_db = lm.den_bu(data)
    else:
        a_db = model.den_bu(data)
    if "MB_DASH_M" not in doc.linetypes:
        doc.linetypes.add("MB_DASH_M", pattern=[0.3, 0.2, -0.1], description="Net dut (m) __ __ __")
    hb = a_db / 2
    msp.add_lwpolyline([A(-hb, -hb), A(hb, -hb), A(hb, hb), A(-hb, hb)], close=True,
                       dxfattribs={"layer": "HINH THUC", "linetype": "MB_DASH_M"})
    tx(f"ĐƯỜNG BAO ĐỀN BÙ (CÁCH MÉP BÊ TÔNG MÓNG 0.5 m): {a_db:.2f} x {a_db:.2f} = {a_db * a_db:.2f} m²",
       0.0, e + (0.45 if bi else 0.25))
    # tim móng: block TIM TRU gốc (0,0), hình bên trong ở toạ độ thật -> chèn tại 0,0
    rc = 0.15
    nm = "TIM TRU"
    while nm in doc.blocks:                                  # (dựng lại trong cùng document: tên mới)
        nm += "_"
    bt = doc.blocks.new(nm, base_point=(0.0, 0.0))
    bt.add_point(A(0.0, 0.0), dxfattribs={"layer": "0"})
    bt.add_circle(A(0.0, 0.0), rc, dxfattribs={"layer": "0"})
    for a0 in (0.0, 180.0):
        pts = [A(0.0, 0.0)] + [A(rc * math.cos(math.radians(a0 + t)), rc * math.sin(math.radians(a0 + t)))
                               for t in range(0, 91, 10)]
        hh = bt.add_hatch(color=256, dxfattribs={"layer": "0"})
        hh.paths.add_polyline_path(pts, is_closed=True)
    msp.add_blockref(nm, (0.0, 0.0), dxfattribs={"layer": "CHU"})
    ht = int(data.get("HT", 0))
    w = cad.txtw(T_AXIS, H_TXT)                         # ghi chú tim móng có đường dẫn, như tờ in
    sg = 1.0 if ht in model.HT_TIM_BR else -1.0          # mũi tên sang trái -> ghi phía dưới bên phải
    msp.add_lwpolyline([A(0.0, 0.0), A(sg * 0.3, -sg * 0.47), A(sg * (0.4 + w), -sg * 0.47)], dxfattribs={"layer": "CHU"})
    tx(T_AXIS, sg * 0.39 - (w if sg < 0 else 0.0), -sg * 0.47 + 0.09, al=TextEntityAlignment.LEFT)
    # hướng tuyến, hướng phân giác - cùng quy tắc mặt bằng tờ in (sheet1.draw_route), kích thước thật
    lh = min((g.bt + g.tp) / 2 + g.Bh for _, g, _ in ps)                 # tới mép bản đế
    lx = min((g.bt + g.tp) / 2 + 0.6 * g.Bh for _, g, _ in ps)           # phân giác: quá khe hở, chưa tới mép
    wr = cad.txtw(T_ROUTE, H_TXT)
    a = max(0.3 + wr / 2, min(0.5 * lh, lh - 0.24 - wr / 2))
    if ht in model.HT_ANGLE:
        dlt = math.radians(10.0)
        sn, cs = math.sin(dlt), math.cos(dlt)
        vee(0.0, 0.0, -lh * sn, lh * cs)
        vee(0.0, 0.0, -lh * sn, -lh * cs)
        tx(T_ROUTE, -a * sn - 0.24 * cs, a * cs - 0.24 * sn, rot=100.0, gap=0.48)
    elif ht == 2:
        vee(0.0, 0.0, 0.0, -lh)
        tx(T_ROUTE, -0.24, -a, rot=90.0, gap=0.48)
    elif ht == model.HT_90:                                      # néo góc 90°: lên và sang trái, không phân giác
        vee(0.0, 0.0, 0.0, lh)
        tx(T_ROUTE, -0.24, a, rot=90.0, gap=0.48)
        vee(0.0, 0.0, -lh, 0.0)
        tx(T_ROUTE, -a, 0.24, gap=0.48)
    else:
        vee(0.0, 0.0, 0.0, -lh)
        vee(0.0, 0.0, 0.0, lh)
        tx(T_ROUTE, -0.24, a, rot=90.0, gap=0.48)
    if ht in model.HT_BISECT:
        vee(0.0, 0.0, -lx, 0.0)
        tx(T_BISECT, -lx + 0.25, 0.16, al=TextEntityAlignment.LEFT, gap=0.46)
    # kích thước: mép bản đế - tim cột - tim cột - mép bản đế, tổng (dưới và trái)
    for axis in (0, 1):
        cs = sorted({round(c, 6) for c in (xs_ax if axis == 0 else ys_ax)})
        lo = min((QUAD[q][axis] * (g.bt + g.tp) / 2 - g.Bh) for q, g, _ in ps if QUAD[q][axis] < 0)
        hi = max((QUAD[q][axis] * (g.bt + g.tp) / 2 + g.Bh) for q, g, _ in ps if QUAD[q][axis] > 0)
        chain = [lo] + cs + [hi]
        for k, off in ((0, e + 0.6), (1, e + 1.2)):
            pts = chain if k == 0 else [lo, hi]
            for a, b in zip(pts, pts[1:]):
                if axis == 0:
                    dim((a, -ext), (b, -ext), (0.0, -off), 0)
                else:
                    dim((-ext, a), (-ext, b), (-off, 0.0), 90)
    tx("MẶT BẰNG MÓNG - TỶ LỆ 1:1 (ĐƠN VỊ BẢN VẼ: m, KÍCH THƯỚC GHI: mm)", 0.0, -e - 2.2, h=0.3, bold=True)
    ys = (-e - 3.05, -e - 3.75, -e - 4.45) if bi else (-e - 2.75, -e - 3.15, -e - 3.55)   # song ngữ: giãn dòng
    # mã cột (layer COT) và tên móng (layer MONG): ghi nguyên chữ, nhãn bên trái ở layer CHU
    ten = data.get("TENMONG") or (lm.type_name(data) if "TYPES" in data else model.type_name(data))
    for y, lab, val, lay in ((ys[0], f"CỘT {model.HT_NAMES[int(data.get('HT', 0))]}:", str(data.get("COT", "")), "COT"),
                             (ys[1], "MÓNG:", str(ten), "MONG")):
        tx(lab, -0.06, y, h=0.25, al=TextEntityAlignment.RIGHT)
        t = msp.add_text(val, height=0.25, dxfattribs={"layer": lay, "width": cad.WIDTH, "style": cad.STYLE})
        t.set_placement(A(0.06, y), align=TextEntityAlignment.LEFT)
    tx("Gốc toạ độ tại tim móng", 0.0, ys[2])
    return ox, oy
