"""Bộ điều khiển giao diện kiểu phần mềm CAD/CAE (Tk): ribbon nhiều tab, nút viên thuốc (segmented control),
bảng nhập liệu dạng bảng tính sửa tại chỗ (dán nhiều dòng từ Excel), nút bật/tắt. Chỉ phần trình bày - không chứa
logic tính toán."""
from __future__ import annotations

import sys
import tkinter as tk
from tkinter import ttk

# bảng màu: giao diện tối (xám chì / xám trung tính), vùng bản vẽ nền trắng, màu nhấn xanh dương điện
P = {
    "bg0": "#1A1A1A",       # dải tiêu đề, đầu tab ribbon
    "bg": "#212121",        # panel
    "bg2": "#303030",       # thân ribbon, thanh công cụ
    "bg3": "#3C3C3C",       # rê chuột
    "line": "#454545",
    "cell": "#1B1B1B",      # ô nhập
    "row": "#262626",
    "row2": "#2B2B2B",
    "head": "#2D2D30",
    "sel": "#0E3A5C",       # dòng đang nhập
    "text": "#E8E8E8",
    "muted": "#A0A0A0",
    "dim": "#6E6E6E",
    "accent": "#007ACC",
    "accent_h": "#1C97EA",
    "accent_d": "#005A9E",
    "err": "#F48771",
    "warn": "#E2C08D",
    "ok": "#89D185",
    "stage": "#FFFFFF",
}

WIN = sys.platform == "win32"
FONT = "Segoe UI" if WIN else "DejaVu Sans"
MONO = "Consolas" if WIN else "DejaVu Sans Mono"
FS = 10 if WIN else 9


def font(size=0, bold=False, mono=False):
    return (MONO if mono else FONT, FS + size, "bold") if bold else (MONO if mono else FONT, FS + size)


def style(root):
    """ttk theme tối cho mọi điều khiển (kể cả các hộp thoại)."""
    st = ttk.Style(root)
    try:
        st.theme_use("clam")
    except tk.TclError:
        pass
    f, fb = font(), font(bold=True)
    root.configure(background=P["bg"])
    root.option_add("*Menu.background", P["bg2"])
    root.option_add("*Menu.foreground", P["text"])
    root.option_add("*Menu.activeBackground", P["accent"])
    root.option_add("*Menu.activeForeground", "#FFFFFF")
    root.option_add("*TCombobox*Listbox.background", P["cell"])
    root.option_add("*TCombobox*Listbox.foreground", P["text"])
    root.option_add("*TCombobox*Listbox.selectBackground", P["accent"])
    root.option_add("*TCombobox*Listbox.font", font(mono=True))
    st.configure(".", font=f, background=P["bg"], foreground=P["text"], bordercolor=P["line"],
                 lightcolor=P["bg2"], darkcolor=P["bg"], troughcolor=P["bg"], focuscolor=P["accent"],
                 selectbackground=P["accent"], selectforeground="#FFFFFF", insertcolor=P["text"])
    st.map(".", foreground=[("disabled", P["dim"])])
    for s in ("TFrame", "Bg.TFrame"):
        st.configure(s, background=P["bg"])
    st.configure("Bar.TFrame", background=P["bg2"])
    st.configure("TLabel", background=P["bg"], foreground=P["text"])
    st.configure("Sub.TLabel", background=P["bg"], foreground=P["muted"])
    st.configure("Bar.TLabel", background=P["bg2"], foreground=P["muted"])
    st.configure("Info.TLabel", background=P["bg"], foreground=P["muted"])
    st.configure("Info2.TLabel", background=P["bg2"], foreground=P["text"], font=fb)
    st.configure("Err.TLabel", background=P["bg"], foreground=P["err"])
    st.configure("TLabelframe", background=P["bg"], bordercolor=P["line"])
    st.configure("TLabelframe.Label", background=P["bg"], foreground=P["muted"], font=fb)
    for nm, bg, fg, hov, pad in (("TButton", P["bg2"], P["text"], P["bg3"], (12, 5)),
                                 ("Tool.TButton", P["bg2"], P["text"], P["bg3"], (12, 5)),
                                 ("Small.TButton", P["bg2"], P["text"], P["bg3"], (8, 3)),
                                 ("Primary.TButton", P["accent"], "#FFFFFF", P["accent_h"], (14, 6)),
                                 ("Export.TButton", P["accent"], "#FFFFFF", P["accent_h"], (14, 6))):
        st.configure(nm, background=bg, foreground=fg, bordercolor=P["line"] if bg != P["accent"] else bg,
                     lightcolor=bg, darkcolor=bg, focuscolor=bg, padding=pad, relief="flat",
                     font=fb if bg == P["accent"] else f)
        st.map(nm, background=[("disabled", P["bg"]), ("pressed", P["accent_d"]), ("active", hov)],
               lightcolor=[("active", hov)], darkcolor=[("active", hov)],
               foreground=[("disabled", P["dim"])])
    for nm in ("TCheckbutton", "TRadiobutton", "Bar.TCheckbutton"):
        bg = P["bg2"] if nm.startswith("Bar") else P["bg"]
        st.configure(nm, background=bg, foreground=P["text"], indicatorbackground=P["cell"],
                     indicatorforeground=P["accent"], padding=(2, 3))
        st.map(nm, background=[("active", bg)], indicatorbackground=[("selected", P["accent"])],
               indicatorforeground=[("selected", "#FFFFFF")])
    for nm in ("TEntry", "Cell.TEntry"):
        st.configure(nm, fieldbackground=P["cell"], foreground=P["text"], bordercolor=P["line"],
                     lightcolor=P["cell"], darkcolor=P["cell"], insertcolor=P["text"], padding=(6, 4))
        st.map(nm, bordercolor=[("focus", P["accent"])], lightcolor=[("focus", P["accent"])],
               fieldbackground=[("disabled", P["bg"])])
    for nm in ("TCombobox", "Cell.TCombobox"):
        st.configure(nm, fieldbackground=P["cell"], foreground=P["text"], background=P["bg2"],
                     bordercolor=P["line"], lightcolor=P["cell"], darkcolor=P["cell"], arrowcolor=P["muted"],
                     padding=(6, 3), insertcolor=P["text"])
        st.map(nm, fieldbackground=[("readonly", P["cell"])], foreground=[("readonly", P["text"])],
               bordercolor=[("focus", P["accent"])], arrowcolor=[("active", P["accent_h"])],
               selectbackground=[("readonly", P["cell"])], selectforeground=[("readonly", P["text"])])
    for o in ("Vertical", "Horizontal"):
        st.configure(f"{o}.TScrollbar", background=P["bg2"], troughcolor=P["bg"], bordercolor=P["bg"],
                     arrowcolor=P["muted"], lightcolor=P["bg2"], darkcolor=P["bg2"], gripcount=0)
        st.map(f"{o}.TScrollbar", background=[("active", P["bg3"])])
    st.configure("TPanedwindow", background=P["bg0"])
    st.configure("Sash", sashthickness=5, gripcount=0, background=P["bg0"])
    st.configure("TNotebook", background=P["bg"], bordercolor=P["line"])
    st.configure("TNotebook.Tab", background=P["bg2"], foreground=P["muted"], padding=(12, 5))
    st.map("TNotebook.Tab", background=[("selected", P["bg"])], foreground=[("selected", P["text"])])
    st.configure("Treeview", background=P["row"], fieldbackground=P["row"], foreground=P["text"],
                 bordercolor=P["line"], rowheight=int(FS * 2.6))
    st.map("Treeview", background=[("selected", P["sel"])], foreground=[("selected", "#FFFFFF")])
    st.configure("Treeview.Heading", background=P["head"], foreground=P["muted"], relief="flat", font=fb,
                 bordercolor=P["line"], lightcolor=P["head"], darkcolor=P["head"])
    st.map("Treeview.Heading", background=[("active", P["bg3"])])
    st.configure("Nav.Treeview", background=P["bg"], fieldbackground=P["bg"], bordercolor=P["bg"],
                 rowheight=int(FS * 3.2), font=font(1))
    st.layout("Nav.Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
    st.configure("TProgressbar", background=P["accent"], troughcolor=P["cell"], bordercolor=P["line"])
    return f, fb


def hover(w, bg, hov, kids=()):
    def on(_e=None):
        for x in (w, *kids):
            x.configure(background=hov)

    def off(_e=None):
        for x in (w, *kids):
            x.configure(background=bg)
    for x in (w, *kids):
        x.bind("<Enter>", on, add="+")
        x.bind("<Leave>", off, add="+")


def clickable(widgets, cmd):
    for x in widgets:
        x.bind("<ButtonRelease-1>", lambda e: cmd(), add="+")
        x.configure(cursor="hand2")


# ---------------------------------------------------------------------------
class Ribbon(tk.Frame):
    """Ribbon: hàng tab (bước quy trình) + thân chứa các nhóm lệnh; vùng lệnh chính cố định bên trái thân."""

    def __init__(self, master, on_tab=None):
        super().__init__(master, background=P["bg2"])
        self.on_tab = on_tab
        self.head = tk.Frame(self, background=P["bg0"])
        self.head.pack(side="top", fill="x")
        self.body = tk.Frame(self, background=P["bg2"], height=112)
        self.body.pack(side="top", fill="x")
        self.body.pack_propagate(False)
        self.fixed = tk.Frame(self.body, background=P["bg2"])           # lệnh chính (luôn thấy)
        self.fixed.pack(side="left", fill="y", padx=(10, 0))
        tk.Frame(self.body, background=P["line"], width=1).pack(side="left", fill="y", pady=10, padx=(12, 4))
        self.host = tk.Frame(self.body, background=P["bg2"])
        self.host.pack(side="left", fill="both", expand=True)
        tk.Frame(self, background=P["line"], height=1).pack(side="top", fill="x")
        self.tabs, self.pages, self.cur = [], [], -1

    def add_tab(self, title, step=None):
        i = len(self.tabs)
        if i:
            tk.Label(self.head, text="›", background=P["bg0"], foreground=P["dim"], font=font(2)).pack(side="left")
        fr = tk.Frame(self.head, background=P["bg0"])
        fr.pack(side="left", padx=(12 if i == 0 else 2, 2))
        row = tk.Frame(fr, background=P["bg0"])
        row.pack(side="top", padx=10, pady=(6, 4))
        num = tk.Label(row, text=str(step or i + 1), background=P["bg2"], foreground=P["muted"], width=2,
                       font=font(-1, True))
        num.pack(side="left", padx=(0, 6))
        lb = tk.Label(row, text=title.upper(), background=P["bg0"], foreground=P["muted"], font=font(0, True))
        lb.pack(side="left")
        bar = tk.Frame(fr, background=P["bg0"], height=2)
        bar.pack(side="top", fill="x")
        clickable((fr, row, num, lb), lambda i=i: self.select(i))
        page = tk.Frame(self.host, background=P["bg2"])
        self.tabs.append((fr, row, num, lb, bar))
        self.pages.append(page)
        return RibbonPage(page)

    def select(self, i):
        if i == self.cur:
            return
        self.cur = i
        for k, ((fr, row, num, lb, bar), page) in enumerate(zip(self.tabs, self.pages)):
            on = k == i
            lb.configure(foreground="#FFFFFF" if on else P["muted"])
            num.configure(background=P["accent"] if on else P["bg2"], foreground="#FFFFFF" if on else P["muted"])
            bar.configure(background=P["accent"] if on else P["bg0"])
            if on:
                page.pack(side="left", fill="both", expand=True)
            else:
                page.pack_forget()
        if self.on_tab:
            self.on_tab(i)


class RibbonPage:
    def __init__(self, frame):
        self.frame = frame

    def group(self, title):
        g = tk.Frame(self.frame, background=P["bg2"])
        g.pack(side="left", fill="y", padx=(10, 6))
        content = tk.Frame(g, background=P["bg2"])
        content.pack(side="top", fill="both", expand=True, pady=(8, 0))
        tk.Label(g, text=title, background=P["bg2"], foreground=P["dim"], font=font(-1)).pack(side="bottom",
                                                                                                pady=(0, 4))
        tk.Frame(self.frame, background=P["line"], width=1).pack(side="left", fill="y", pady=12)
        return Group(content)


class Group:
    def __init__(self, frame):
        self.frame = frame
        self._col = None

    def big(self, text, glyph, cmd, tip=None, tipcls=None):
        b = BigButton(self.frame, text, glyph, cmd)
        b.pack(side="left", padx=2, fill="y")
        if tip and tipcls:
            tipcls(b, *tip)
        self._col = None
        return b

    def small(self, text, glyph, cmd, tip=None, tipcls=None):
        """Nút nhỏ xếp thành cột 3 nút."""
        if self._col is None or len(self._col.winfo_children()) >= 3:
            self._col = tk.Frame(self.frame, background=P["bg2"])
            self._col.pack(side="left", fill="y", padx=2)
        b = SmallButton(self._col, text, glyph, cmd)
        b.pack(side="top", fill="x")
        if tip and tipcls:
            tipcls(b, *tip)
        return b

    def toggle(self, text, var, on="1", off="0", cmd=None, tip=None, tipcls=None):
        if self._col is None or len(self._col.winfo_children()) >= 3:
            self._col = tk.Frame(self.frame, background=P["bg2"])
            self._col.pack(side="left", fill="y", padx=2)
        t = Toggle(self._col, text, var, on, off, cmd)
        t.pack(side="top", fill="x", pady=1)
        if tip and tipcls:
            tipcls(t, *tip)
        return t


class BigButton(tk.Frame):
    """Nút lớn ribbon: biểu tượng trên, chữ dưới."""

    def __init__(self, master, text, glyph, cmd, primary=False):
        bg = P["accent"] if primary else P["bg2"]
        hov = P["accent_h"] if primary else P["bg3"]
        super().__init__(master, background=bg, padx=10 if primary else 6, pady=4)
        self.g = tk.Label(self, text=glyph, background=bg, foreground="#FFFFFF" if primary else P["accent_h"],
                          font=font(10 if primary else 7))
        self.g.pack(side="top")
        self.t = tk.Label(self, text=text, background=bg, foreground="#FFFFFF" if primary else P["text"],
                          font=font(1 if primary else 0, primary), justify="center")
        self.t.pack(side="top")
        hover(self, bg, hov, (self.g, self.t))
        clickable((self, self.g, self.t), cmd)


class SmallButton(tk.Frame):
    def __init__(self, master, text, glyph, cmd):
        super().__init__(master, background=P["bg2"], padx=6, pady=1)
        self.g = tk.Label(self, text=glyph, background=P["bg2"], foreground=P["accent_h"], font=font(1), width=2)
        self.g.pack(side="left")
        self.t = tk.Label(self, text=text, background=P["bg2"], foreground=P["text"], font=font())
        self.t.pack(side="left", padx=(2, 4))
        hover(self, P["bg2"], P["bg3"], (self.g, self.t))
        clickable((self, self.g, self.t), cmd)


class Toggle(tk.Frame):
    """Công tắc bật/tắt gắn với biến Tk (BooleanVar hoặc StringVar on/off)."""

    def __init__(self, master, text, var, on="1", off="0", cmd=None, bg=None):
        bg = bg or P["bg2"]
        super().__init__(master, background=bg, padx=6, pady=3)
        self.var, self.on, self.off, self.cmd = var, on, off, cmd
        self.cv = tk.Canvas(self, width=30, height=16, background=bg, highlightthickness=0)
        self.cv.pack(side="left")
        self.t = tk.Label(self, text=text, background=bg, foreground=P["text"], font=font())
        self.t.pack(side="left", padx=(6, 2))
        clickable((self, self.cv, self.t), self.flip)
        hover(self, bg, P["bg3"], (self.t, self.cv))
        var.trace_add("write", lambda *a: self.draw())
        self.draw()

    def value(self):
        v = self.var.get()
        return bool(v) if isinstance(self.var, tk.BooleanVar) else str(v) == str(self.on)

    def flip(self):
        if isinstance(self.var, tk.BooleanVar):
            self.var.set(not self.var.get())
        else:
            self.var.set(self.off if self.value() else self.on)
        if self.cmd:
            self.cmd()

    def draw(self):
        c, on = self.cv, self.value()
        c.delete("all")
        col = P["accent"] if on else P["bg3"]
        c.create_oval(1, 1, 15, 15, fill=col, outline=col)
        c.create_oval(15, 1, 29, 15, fill=col, outline=col)
        c.create_rectangle(8, 1, 22, 15, fill=col, outline=col)
        x = 21 if on else 3
        c.create_oval(x, 3, x + 10, 13, fill="#FFFFFF" if on else P["muted"], outline="")


# ---------------------------------------------------------------------------
def _rrect(c, x0, y0, x1, y1, r, **kw):
    pts = [x0 + r, y0, x1 - r, y0, x1, y0, x1, y0 + r, x1, y1 - r, x1, y1, x1 - r, y1, x0 + r, y1, x0, y1,
           x0, y1 - r, x0, y0 + r, x0, y0]
    return c.create_polygon(pts, smooth=True, **kw)


class Segmented(tk.Canvas):
    """Nút chuyển dạng viên thuốc: các mục liền nhau, mục chọn tô màu nhấn."""

    def __init__(self, master, items=(), command=None, bg=None, pad=14, h=28):
        self.bg = bg or P["bg2"]
        super().__init__(master, height=h, background=self.bg, highlightthickness=0, cursor="hand2")
        self.command, self.pad, self.h = command, pad, h
        self.items, self.cur, self._x = [], 0, []
        self.bind("<ButtonRelease-1>", self._click)
        self.set_items(items)

    def set_items(self, items, cur=None):
        self.items = list(items)
        if cur is not None:
            self.cur = cur
        self.cur = max(0, min(self.cur, len(self.items) - 1))
        self.draw()

    def select(self, i, fire=False):
        self.cur = i
        self.draw()
        if fire and self.command:
            self.command(i)

    def _click(self, e):
        for i, (a, b) in enumerate(self._x):
            if a <= e.x <= b and i != self.cur:
                return self.select(i, True)

    def draw(self):
        import tkinter.font as tkf
        self.delete("all")
        f = tkf.Font(family=FONT, size=FS, weight="bold")
        ws = [f.measure(t) + 2 * self.pad for t in self.items]
        W = sum(ws) + 4
        self.configure(width=max(W, 10))
        h = self.h
        _rrect(self, 1, 1, W - 1, h - 1, h / 2 - 1, fill=P["cell"], outline=P["line"])
        x, self._x = 2, []
        for i, (t, w) in enumerate(zip(self.items, ws)):
            if i == self.cur:
                _rrect(self, x + 1, 3, x + w - 1, h - 3, h / 2 - 3, fill=P["accent"], outline="")
            self.create_text(x + w / 2, h / 2, text=t, font=f,
                             fill="#FFFFFF" if i == self.cur else P["muted"])
            self._x.append((x, x + w))
            x += w


# ---------------------------------------------------------------------------
class Row:
    """1 dòng bảng nhập: ẩn / hiện cả dòng (giao diện cũ dùng grid() / grid_remove())."""

    def __init__(self, widgets):
        self.widgets = widgets

    def grid(self):
        for w in self.widgets:
            w.grid()

    def grid_remove(self):
        for w in self.widgets:
            w.grid_remove()


class SheetGrid(tk.Frame):
    """Bảng nhập liệu kiểu bảng tính: sửa tại ô; ↑ ↓ / Enter chuyển dòng; Ctrl+V dán nhiều dòng (cột Excel)
    vào các ô liên tiếp từ ô đang chọn (dán ngang theo Tab sang cột bên phải)."""

    def __init__(self, master, heads, widths):
        super().__init__(master, background=P["line"])
        self.cols = len(heads)
        self.rows = []              # [(label widget, [cell widgets])]
        self.cells = []             # ô nhập theo dòng: [[widget hoặc None] * số cột nhập]
        for j, (h, w) in enumerate(zip(heads, widths)):
            tk.Label(self, text=h, background=P["head"], foreground=P["muted"], font=font(-1, True), anchor="w",
                     padx=10, pady=6).grid(row=0, column=j, sticky="nsew", padx=(0 if j == 0 else 1, 0), pady=(0, 1))
            self.columnconfigure(j, weight=w)
        self._r = 1

    def add(self, label, entries, unit=None, justify="right"):
        """entries: [(StringVar, values | None, readonly, width)] hoặc None (ô trống)."""
        r = self._r
        self._r += 1
        bg = P["row"] if r % 2 else P["row2"]
        lb = tk.Label(self, text=label, background=bg, foreground=P["text"], anchor="w", padx=10, pady=5,
                      font=font())
        lb.grid(row=r, column=0, sticky="nsew", pady=(0, 1))
        widgets, row_cells = [lb], []
        for j, spec in enumerate(entries, start=1):
            if spec is None:
                w = tk.Frame(self, background=bg)
                row_cells.append(None)
            else:
                var, values, ro, width = spec
                if values:
                    w = ttk.Combobox(self, textvariable=var, values=values, style="Cell.TCombobox",
                                     width=width, state="readonly" if ro else "normal", font=font(mono=True))
                else:
                    w = tk.Entry(self, textvariable=var, width=width, font=font(mono=True), relief="flat",
                                 background=P["cell"], foreground=P["text"], insertbackground=P["text"],
                                 disabledbackground=P["bg"], highlightthickness=1, highlightbackground=bg,
                                 highlightcolor=P["accent"], selectbackground=P["accent"], justify=justify)
                self._bind(w, len(self.cells), j - 1)
                row_cells.append(w)
            w.grid(row=r, column=j, sticky="nsew", padx=(1, 0), pady=(0, 1), ipady=2)
            widgets.append(w)
        if unit is not None:
            u = tk.Label(self, text=unit, background=bg, foreground=P["muted"], anchor="w", padx=8, font=font(-1))
            u.grid(row=r, column=len(entries) + 1, sticky="nsew", padx=(1, 0), pady=(0, 1))
            widgets.append(u)
        self.cells.append(row_cells)
        self.rows.append((lb, row_cells, bg))
        return Row(widgets)

    def note(self, widget):
        """Dòng ghi chú chiếm cả bề ngang bảng."""
        widget.grid(row=self._r, column=0, columnspan=self.cols, sticky="nsew", pady=(0, 1))
        self._r += 1
        return widget

    # ----- bàn phím
    def _bind(self, w, i, j):
        w.bind("<FocusIn>", lambda e: self._hl(i, True), add="+")
        w.bind("<FocusOut>", lambda e: self._hl(i, False), add="+")
        if isinstance(w, ttk.Combobox):        # mũi tên trong combobox mở danh sách -> chỉ Enter chuyển dòng
            w.bind("<Return>", lambda e: self._go(i, j, 1))
        else:
            w.bind("<Up>", lambda e: self._go(i, j, -1))
            w.bind("<Down>", lambda e: self._go(i, j, 1))
            w.bind("<Return>", lambda e: self._go(i, j, 1))
            w.bind("<FocusIn>", lambda e: w.select_range(0, "end"), add="+")
        w.bind("<<Paste>>", lambda e: self._paste(i, j))
        w.bind("<Control-v>", lambda e: self._paste(i, j))
        w.bind("<Control-V>", lambda e: self._paste(i, j))

    def _hl(self, i, on):
        lb, _, bg = self.rows[i]
        lb.configure(background=P["sel"] if on else bg, foreground="#FFFFFF" if on else P["text"])

    def _live(self, w):
        return w is not None and w.winfo_ismapped() and str(w.cget("state")) not in ("disabled", "readonly")

    def _go(self, i, j, d):
        k = i + d
        while 0 <= k < len(self.cells):
            row = self.cells[k]
            w = row[j] if j < len(row) else None
            w = w if w is not None and w.winfo_ismapped() else next((x for x in row if x is not None and
                                                                     x.winfo_ismapped()), None)
            if w is not None:
                w.focus_set()
                return "break"
            k += d
        return "break"

    def _paste(self, i, j):
        try:
            data = self.clipboard_get()
        except tk.TclError:
            return "break"
        lines = [ln for ln in data.replace("\r", "").split("\n")]
        while lines and not lines[-1].strip():
            lines.pop()
        if len(lines) <= 1 and "\t" not in data:
            return None                        # dán 1 giá trị: để ô nhập xử lý bình thường
        k = i
        for ln in lines:
            while k < len(self.cells) and not any(self._live(x) for x in self.cells[k]):
                k += 1                         # bỏ qua dòng ẩn
            if k >= len(self.cells):
                break
            row = self.cells[k]
            for dj, v in enumerate(ln.split("\t")):
                if j + dj < len(row) and self._live(row[j + dj]):
                    w = row[j + dj]
                    var = w.cget("textvariable")
                    self.setvar(var, v.strip())
            k += 1
        return "break"


class Scrolled(tk.Frame):
    """Khung cuộn dọc (canvas) cho nội dung dài."""

    def __init__(self, master, bg=None):
        bg = bg or P["bg"]
        super().__init__(master, background=bg)
        self.cv = tk.Canvas(self, highlightthickness=0, background=bg)
        self.sb = ttk.Scrollbar(self, orient="vertical", command=self.cv.yview)
        self.body = tk.Frame(self.cv, background=bg)
        self._win = self.cv.create_window((0, 0), window=self.body, anchor="nw")
        self.body.bind("<Configure>", lambda e: self.cv.configure(scrollregion=self.cv.bbox("all")))
        self.cv.bind("<Configure>", lambda e: self.cv.itemconfigure(self._win, width=e.width))
        self.cv.configure(yscrollcommand=self.sb.set)
        self.cv.pack(side="left", fill="both", expand=True)
        self.sb.pack(side="right", fill="y")

    def yview_scroll(self, n, what):
        if self.body.winfo_height() > self.cv.winfo_height():
            self.cv.yview_scroll(n, what)

    def top(self):
        self.cv.yview_moveto(0.0)
