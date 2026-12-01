"""Bảng thống kê cốt thép (có hình dạng thanh), bảng kích thước từng thanh và bảng tổng kê 01 vị trí móng.
Cách trình bày theo app móng bản không dầm."""
from __future__ import annotations

from . import i18n, model
from .cad import Ctx, txtw
from .view import ni, rpl, tie

T_TBL = "BẢNG THỐNG KÊ CỐT THÉP (CHO 01 MÓNG)"
T_TBLH = ["SỐ HIỆU", "HÌNH DẠNG - KÍCH THƯỚC (mm)", "%%C (mm)", "CHIỀU DÀI 1 THANH (mm)", "SỐ LƯỢNG",
          "TỔNG C.DÀI (m)", "KL (kg)"]
CW = [10.0, 46.0, 10.0, 18.0, 16.0, 19.0, 18.0]
TH = 2.0                                  # chiều cao chữ trong bảng = chữ trong bản vẽ
STRAIGHT = (1, 8)
TALL = (5, 6)


def lbl(c: Ctx, x, y, s, rot=0.0):
    if rot:
        c.txr("BANG", x, y, TH, s, rot)
    else:
        c.txc("BANG", x, y, TH, s)


def row_h(pos, base):
    if pos in STRAIGHT:
        return base
    if pos in TALL:
        return base * 1.9
    return base * 1.45


def shape(c: Ctx, r, x, y, w, h):
    """Hình dạng thanh thép trong ô (x, y) rộng w cao h."""
    pos, d, ln = r["pos"], r["dims"], r["len"]
    yc, xm, lay = y + h / 2, x + w / 2, "BANG"
    if pos in STRAIGHT:
        c.ln(lay, x + 4, yc - 0.6, x + w - 4, yc - 0.6)
        lbl(c, xm, yc + 1.2, ni(ln))
    elif pos == 2:
        # thanh uốn theo mặt vát: chân móc d2, đoạn xiên d0 (trung bình), đoạn phẳng d1 (trung bình)
        yt = yc + 1.2
        yb = yt - 2.6
        sl, x0, x1 = 6.0, x + 8.0, x + w - 8.0
        rpl(c, lay, [(x0, yb - 2.2), (x0, yb), (x0 + sl, yt), (x1 - sl, yt), (x1, yb), (x1, yb - 2.2)], False, 0.3)
        lbl(c, xm, yt + 1.2, ni(d[1]))
        lbl(c, x0 - 0.5, yt + 1.2, ni(d[0]))
        lbl(c, x0 - 2.6, yb - 1.4, ni(d[2]))
        lbl(c, x1 + 2.6, yb - 1.4, ni(d[3]))
    elif pos == 3:
        # thanh chống chữ U: thân (trung bình) nằm ngang, 2 chân đứng
        hu = min(h - 3.2, 4.0)
        x0, x1 = xm - 8.0, xm + 8.0
        y0 = yc - hu / 2 - 0.6
        rpl(c, lay, [(x0, y0 + hu), (x0, y0), (x1, y0), (x1, y0 + hu)], False, 0.4)
        lbl(c, xm, y0 + 1.3, ni(d[2]))
        lbl(c, x0 - 3.0, y0 + hu / 2, ni(d[0]))
        lbl(c, x1 + 3.0, y0 + hu / 2, ni(d[1]))
    elif pos == 4:
        x0, x1 = x + 5.0, x + w - 5.0
        yb = yc - 1.6
        rpl(c, lay, [(x0, yb + 3.2), (x0, yb), (x1, yb)], False, 0.4)
        lbl(c, xm, yb + 1.2, ni(d[1]))
        lbl(c, x0 + 3.0, yb + 3.0, ni(d[0]))
    elif pos == 5:
        s = min(h - 3.5, 9.0)
        x0, y0 = xm - s / 2, yc - s / 2
        rpl(c, lay, [(x0, y0), (x0 + s, y0), (x0 + s, y0 + s), (x0, y0 + s)], True, 0.06 * s)
        c.ln(lay, x0 + s, y0 + 0.14 * s, x0 + 0.87 * s, y0 + 0.27 * s)
        c.ln(lay, x0 + 0.86 * s, y0, x0 + 0.73 * s, y0 + 0.13 * s)
        lbl(c, xm, y0 + s + 0.9, ni(d[1]))
        lbl(c, x0 - 1.9, yc, ni(d[1]), 90.0)
        lbl(c, x0 + s + 3.5, y0 + 0.8, ni(d[0]))
    elif pos == 6:
        s = min(h - 3.5, 9.0) / 2
        x0 = s * (0.5 * d[0] / (0.5 * d[0] + d[1] / 1.41421))
        c.pl(lay, True, [(xm - x0, yc + s), (xm + x0, yc + s), (xm + s, yc + x0), (xm + s, yc - x0),
                         (xm + x0, yc - s), (xm - x0, yc - s), (xm - s, yc - x0), (xm - s, yc + x0)])
        lbl(c, xm, yc + s + 0.9, ni(d[0]))
        lbl(c, xm + s + 3.5, yc + s - 1.0, ni(d[1]))
        lbl(c, xm - s - 3.0, yc - s + 1.0, ni(d[2]))
    elif pos in (7, 9):
        x0, x1 = x + 0.15 * w + 3.0, x + w - 0.15 * w - 3.0
        tie(c, lay, x0, yc - 1.5, 1.0, 0.0, x1 - x0, 0.7, 2.0)
        lbl(c, xm, yc + 0.2, ni(d[1]))
        lbl(c, x0 - 3.0, yc - 1.3, ni(d[0]))
        lbl(c, x1 + 3.0, yc - 1.3, ni(d[2]))


def _wrap(s, w, th, balance=False):
    """Ngắt dòng chữ theo bề rộng cột."""
    lines, cur = [], ""
    for wd in s.split(" "):
        t_ = (cur + " " + wd).strip()
        if cur and txtw(t_, th) > w - 1.5:
            lines.append(cur)
            cur = wd
        else:
            cur = t_
    lines.append(cur)
    if balance and len(lines) == 2:       # 2 dòng: chia cân (vd "LENGTH OF 1" / "BAR (mm)")
        wd = s.split(" ")
        best = min(range(1, len(wd)), key=lambda i: max(txtw(" ".join(wd[:i]), th), txtw(" ".join(wd[i:]), th)))
        a, b = " ".join(wd[:best]), " ".join(wd[best:])
        if max(txtw(a, th), txtw(b, th)) <= w - 1.5:
            lines = [a, b]
    return lines


def _head(c: Ctx, tx, ty, cw, hh, heads, th=TH):
    """Tiêu đề cột; song ngữ: các dòng tiếng Anh (cao 0.85) xếp dưới các dòng tiếng Việt, cả khối canh giữa ô."""
    xs = tx
    for i, w in enumerate(cw):
        lines = [(th, s) for s in _wrap(heads[i], w, th)]
        e = c.en_of(heads[i])
        if e:
            te = i18n.h_en(th)
            lines += [(te, s) for s in _wrap(e, w, te, True)]
        ys = [0.0]
        for (h0, _), (h1, _) in zip(lines, lines[1:]):
            ys.append(ys[-1] - (1.4 * th if h0 != h1 else 1.35 * h0))
        y0 = ty - hh / 2 - (ys[0] + ys[-1]) / 2
        for (h, s), dy in zip(lines, ys):
            c.txc("BANG", xs + w / 2, y0 + dy, h, s, en=False)
        xs += w


def table_title(c: Ctx, x, ty, h, s, just):
    """Tên bảng trên đỉnh bảng ty (gạch chân); song ngữ: tên tiếng Anh ngay trên đỉnh bảng, tiếng Việt bên trên."""
    e = c.en_of(s)
    if not e:
        c.txj("BANG", x, ty + 2.2 if h < 2.4 else ty + 2.2, h, s, just, underline=True, en=False)
        return
    c.txj("BANG", x, ty + 1.2 + 1.3 * h, h, s, just, underline=True, en=False)
    c.txj("BANG", x, ty + 1.2, i18n.h_en(h), e, just, en=False)


def total_label(c: Ctx, x, y):
    """Chữ CỘNG ở dòng tổng; song ngữ: 'CỘNG /TOTAL'."""
    c.txj("BANG", x, y, TH, "CỘNG", 0, en=False)
    e = c.en_of("CỘNG")
    if e:
        c.txj("BANG", x + txtw("CỘNG", TH) + 0.6, y, i18n.h_en(TH), "/" + e, 0, en=False)


def steel_table(c: Ctx, g, tx, ty, ybot):
    """Bảng thống kê thép, đỉnh tại ty, co chiều cao dòng để đáy bảng không thấp hơn ybot."""
    rows = g.kl
    hh = 13.0
    tot = sum(row_h(r["pos"], 1.0) for r in rows)
    base = max(4.6, min(7.0, (ty - hh - 6.0 - ybot) / tot))
    hs = [row_h(r["pos"], base) for r in rows]
    wcol = sum(CW)
    with c.table("table", "Bảng thống kê cốt thép"):
        table_title(c, tx + wcol / 2, ty, 2.5, T_TBL, 1)
        c.ln("BANG", tx, ty, tx + wcol, ty)
        c.ln("BANG", tx, ty - hh, tx + wcol, ty - hh)
        y = ty - hh
        for h in hs:
            y -= h
            c.ln("BANG", tx, y, tx + wcol, y)
        yend = y
        xs = tx
        c.ln("BANG", xs, ty, xs, yend - 6.0)
        for i, w in enumerate(CW):
            xs += w
            c.ln("BANG", xs, ty, xs, yend if i < len(CW) - 2 else yend - 6.0)
        _head(c, tx, ty, CW, hh, T_TBLH)
        y = ty - hh
        ssum = 0.0
        for r, h in zip(rows, hs):
            y -= h
            ym = y + h / 2
            ssum += r["kg"]
            c.txc("BANG", tx + CW[0] / 2, ym, TH, g.sq(r["pos"]))
            shape(c, r, tx + CW[0], y, CW[1], h)
            xs = tx + CW[0] + CW[1]
            vals = [ni(r["dia"]), ni(r["len"]), r["qty"], f"{r['tot']:.2f}", f"{r['kg']:.2f}"]
            for v, w in zip(vals, CW[2:]):
                c.txc("BANG", xs + w / 2, ym, TH, v)
                xs += w
        c.ln("BANG", tx, yend - 6.0, tx + wcol, yend - 6.0)
        total_label(c, tx + 3.0, yend - 4.2)
        c.txc("BANG", tx + wcol - CW[-1] / 2, yend - 3.0, TH, f"{ssum:.2f}")
    return yend - 6.0


# ---------------------------------------------------------------------------
BT_CW = [10.0, 18.0, 10.0, 10.0, 10.0, 12.0, 8.0, 14.0]


def _bar_shape(c: Ctx, pos, x0, x1, yc):
    if pos == 2:
        yt, hd, sl, dh = yc + 2.2, 2.2, 3.5, 2.6
        c.pl("BANG", False, [(x0, yt - hd - dh), (x0, yt - hd), (x0 + sl, yt), (x1 - sl, yt), (x1, yt - hd),
                             (x1, yt - hd - dh)])
        c.txc("BANG", 0.5 * (x0 + x1), yt + 1.4, 1.6, "L1")
        c.txc("BANG", x0 + 0.6, yt + 1.4, 1.6, "L2")
        c.txc("BANG", x0 - 2.0, yt - hd - 0.5 * dh, 1.6, "L3")
    elif pos == 4:                       # thép chủ cổ móng: thân L1, neo chân L2
        yb = yc - 2.0
        c.pl("BANG", False, [(x0, yb + 4.0), (x0, yb), (x1, yb)])
        c.txc("BANG", 0.5 * (x0 + x1), yb + 1.4, 1.6, "L2")
        c.txc("BANG", x0 - 2.0, yb + 2.0, 1.6, "L1")
    elif pos == 5:                       # đai kín: cạnh L1, móc L2
        s_ = 5.0
        xa, ya = 0.5 * (x0 + x1) - s_ / 2, yc - s_ / 2
        c.pl("BANG", True, [(xa, ya), (xa + s_, ya), (xa + s_, ya + s_), (xa, ya + s_)])
        c.ln("BANG", xa + s_, ya + 0.8, xa + s_ - 1.2, ya + 2.0)
        c.txc("BANG", xa + s_ / 2, ya + s_ + 1.4, 1.6, "L1")
        c.txc("BANG", xa + s_ + 2.4, ya + 0.6, 1.6, "L2")
    elif pos == 6:                       # đai bát giác: cạnh thẳng L1, cạnh xiên L2, móc L3
        r_, a_ = 3.0, 1.3
        xm_ = 0.5 * (x0 + x1)
        c.pl("BANG", True, [(xm_ - a_, yc + r_), (xm_ + a_, yc + r_), (xm_ + r_, yc + a_), (xm_ + r_, yc - a_),
                            (xm_ + a_, yc - r_), (xm_ - a_, yc - r_), (xm_ - r_, yc - a_), (xm_ - r_, yc + a_)])
        c.txc("BANG", xm_, yc + r_ + 1.4, 1.6, "L1")
        c.txc("BANG", xm_ + r_ + 1.6, yc + r_ - 0.2, 1.6, "L2")
        c.txc("BANG", xm_ - r_ - 1.8, yc - r_ + 0.6, 1.6, "L3")
    elif pos in (7, 9):                  # đai phụ thẳng / đai xiên: thân L1, 2 móc L2, L3
        tie(c, "BANG", x0 + 2.0, yc - 0.8, 1.0, 0.0, x1 - x0 - 4.0, 0.5, 1.4)
        c.txc("BANG", 0.5 * (x0 + x1), yc + 1.2, 1.6, "L1")
        c.txc("BANG", x0 - 0.8, yc + 1.6, 1.6, "L2")
        c.txc("BANG", x1 + 0.8, yc + 1.6, 1.6, "L3")
    else:
        yb = yc - 2.0
        c.pl("BANG", False, [(x0, yb + 4.0), (x0, yb), (x1, yb), (x1, yb + 4.0)])
        c.txc("BANG", 0.5 * (x0 + x1), yb + 1.4, 1.6, "L1")
        c.txc("BANG", x0 - 2.0, yb + 2.0, 1.6, "L2")
        c.txc("BANG", x1 + 2.0, yb + 2.0, 1.6, "L3")


BT_HH, BT_RH, BT_GAP = 9.0, 5.0, 9.0      # tiêu đề, dòng, khoảng cách giữa 2 bảng kích thước từng thanh


def bar_table_h(g, pos, rh=BT_RH):
    """Chiều cao bảng kích thước từng thanh (kể cả tên bảng và khoảng cách tới bảng sau)."""
    rows = g.klb.get(pos)
    if not rows or pos not in g.seq:
        return 0.0
    return BT_HH + len(rows) * rh + BT_GAP


def bar_table(c: Ctx, g, tx, ty, pos, ybot=None, rh=BT_RH):
    """Bảng kích thước từng thanh (thép lớp trên uốn theo mặt vát, thanh chống; cổ móng vát: thép chủ cổ, đai,
    đai bát giác, đai phụ). Trả về đáy bảng."""
    rows = g.klb.get(pos)
    if not rows or pos not in g.seq:
        return ty
    cw = BT_CW
    wtot = sum(cw)
    n = len(rows)
    hh = BT_HH
    if ybot is not None:                     # co chiều cao dòng để bảng không tràn
        rh = max(3.6, min(rh, (ty - hh - ybot) / n))
    with c.table(f"bar{pos}", f"Bảng kích thước thanh số {g.sq(pos)}"):
        table_title(c, tx, ty, TH, f"BẢNG KÍCH THƯỚC TỪNG THANH SỐ {g.sq(pos)} (mm)", 0)
        c.ln("BANG", tx, ty, tx + wtot, ty)
        c.ln("BANG", tx, ty - hh, tx + wtot, ty - hh)
        xw = tx + cw[0]
        x1 = xw + cw[1]
        for i in range(1, n + 1):
            y = ty - hh - i * rh
            c.ln("BANG", tx, y, xw, y)
            c.ln("BANG", x1, y, tx + wtot, y)
        xs = tx
        c.ln("BANG", xs, ty, xs, ty - hh - n * rh)
        for w in cw:
            xs += w
            c.ln("BANG", xs, ty, xs, ty - hh - n * rh)
        c.ln("BANG", xw, ty - hh - n * rh, x1, ty - hh - n * rh)
        _head(c, tx, ty, cw, hh, ["THANH", "HÌNH DẠNG", "L1", "L2", "L3", "DÀI", "SL", "TỔNG (m)"])
        _bar_shape(c, pos, xw + 3.5, x1 - 3.5, ty - hh - 0.5 * n * rh)
        for ri, r in enumerate(rows):
            ym = ty - hh - (ri + 0.5) * rh
            c.txc("BANG", tx + cw[0] / 2, ym, TH, f"{g.sq(pos)}.{ri + 1}")
            xs = x1
            vals = [ni(r[0]) if r[0] else "", ni(r[1]) if r[1] else "", ni(r[2]) if r[2] else "", ni(r[3]),
                    ni(r[4]), f"{r[5]:.2f}"]
            for i, v in enumerate(vals, start=2):
                c.txc("BANG", xs + cw[i] / 2, ym, TH, v)
                xs += cw[i]
    return ty - hh - n * rh


# ---------------------------------------------------------------------------
def summary_cols(g):
    p = g.p
    k = g.dp()
    cls = [x for x in g.klc if x[2] > 1e-6]
    tot = sum(x[2] for x in cls) * k
    cols = [(p["BTM"], "(m3)", 14.0, f"{model.vol_mong(p):.2f}"),
            (p["BTL"], "(m3)", 13.0, f"{model.vol_lot(p):.2f}")]
    for d, _, w in cls:
        cols.append((f"%%C{int(d + 0.5)}", "(kg)", 14.0, f"{w * k:.2f}"))
    if cls:
        cols.append(("TỔNG K.LƯỢNG", "THÉP (kg)", 19.0, f"{tot:.2f}"))
    cols.append(("BULONG", "NEO", 14.0, model.bolt_text(p)))
    return cols


T_SUM = "BẢNG TỔNG KÊ KHỐI LƯỢNG CHO 01 VỊ TRÍ MÓNG"


def summary_title(c: Ctx, x, y0):
    e = c.en_of(T_SUM)
    if not e:
        c.txj("BANG", x, y0 + 1.6, 2.2, T_SUM, 1, underline=True, en=False)
        return
    c.txj("BANG", x, y0 + 4.6, 2.2, T_SUM, 1, underline=True, en=False)
    c.txj("BANG", x, y0 + 1.6, i18n.h_en(2.2), e, 1, en=False)


def summary_heads(c: Ctx, x0, y0, hh, cols):
    """Tiêu đề 2 dòng + giá trị từng cột bảng tổng kê; song ngữ: cột có chữ thêm 2 dòng tiếng Anh."""
    xs = x0
    for col in cols:
        xm = xs + col[2] / 2
        e0, e1 = c.en_of(col[0]), c.en_of(col[1])
        if e0 or e1:
            for dy, h, s in ((1.9, TH, col[0]), (5.1, TH, col[1]), (8.1, 1.7, e0 or ""), (10.5, 1.7, e1 or "")):
                if s:
                    c.txc("BANG", xm, y0 - dy, h, s, en=False)
        else:
            c.txc("BANG", xm, y0 - 3.8, TH, col[0], en=False)
            c.txc("BANG", xm, y0 - 8.4, TH, col[1], en=False)
        c.txc("BANG", xm, y0 - hh - 4.0, TH, col[3], en=False)
        xs += col[2]


def summary(c: Ctx, g, xr, y0):
    """Bảng tổng kê, mép phải tại xr, đỉnh tại y0. Thép đã gồm dự phòng."""
    cols = summary_cols(g)
    w = sum(x[2] for x in cols)
    hh, rh = 12.0, 8.0
    x0 = xr - w
    with c.table("summary", "Bảng tổng kê"):
        summary_title(c, x0 + w / 2, y0)
        for y in (y0, y0 - hh, y0 - hh - rh):
            c.ln("BANG", x0, y, xr, y)
        xs = x0
        c.ln("BANG", xs, y0, xs, y0 - hh - rh)
        for col in cols:
            xs += col[2]
            c.ln("BANG", xs, y0, xs, y0 - hh - rh)
        summary_heads(c, x0, y0, hh, cols)
    return y0 - hh - rh - 5.0
