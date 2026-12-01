"""VẼ MÓNG TRỤ - app vẽ nhanh bản vẽ móng trụ rời 4 trụ (móng cột đường dây) từ file Excel, xuất PDF / DXF.

Chạy:  python app.py
"""
from __future__ import annotations

import copy
import json
import os
import queue
import sys
import threading
import tkinter as tk
import traceback
from tkinter import filedialog, messagebox, ttk

from mongtru import __version__, _meta, batch, cad, export, frame, model
from mongtru import uikit as uk
from mongtru.uikit import P
from mongtru.lech import export as lexport
from mongtru.lech import model as lmodel
from mongtru.lech import ui as lui
from mongtru.ui3d import View3D

APP_NAME = "VE_MONGTRU"
APP_VER = __version__
APP_DESC = "Móng trụ (4 trụ) dùng cho cột đường dây cao thế bằng thép hình."


def settings_path():
    base = os.environ.get("APPDATA") or os.path.expanduser("~/.config")
    d = os.path.join(base, "VE_MONGTRU")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, "settings.json")


def load_settings():
    try:
        with open(settings_path(), encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_settings(s):
    try:
        with open(settings_path(), "w", encoding="utf-8") as f:
            json.dump(s, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def layout_path(xls):
    return batch.layout_path(xls)


def load_layout(xls):
    """Vị trí đã dịch chuyển, lưu cạnh file Excel."""
    try:
        return {k: [float(v[0]), float(v[1])] for k, v in batch.read_layout(xls).get("offsets", {}).items()}
    except Exception:
        return {}


def save_layout(xls, offsets):
    batch.write_layout(xls, offsets=offsets)


def default_frame():
    p = os.path.join(cad.resource_dir(), "frames", "KT-A3.dxf")
    return p if os.path.isfile(p) else ""


# (khoá, nhãn, kiểu) - kiểu: f = số, s = chữ
DIM_FIELDS = [
    ("B", "Bm = Lm - cạnh bản đế (m)"), ("H1", "Hm - chiều sâu chôn móng (m)"),
    ("H2", "d - cao cổ móng trên mặt đất (m)"), ("BT", "Bt - khoảng cách tim trụ (m)"),
    ("B1", "b1 - cạnh cổ móng ở đỉnh (m)"), ("B2", "b2 - cạnh cổ móng ở chân (m)"),
    ("HB", "hb - cao bản đế tại gờ cổ móng (m)"), ("HV", "hv - cao bản đế ở mép (m)"),
    ("SLOPE", "Hệ số mở mái (tính KL)"), ("MPIT", "Mở rộng đáy hố đào (m)"),
    ("ROCK", "Chiều sâu phá đá (m, 0 = không)"),
    ("NPIER", "Số trụ móng"),
]
# (nhãn, khoá Ø, khoá bước)
REBAR_FIELDS = [
    ("Thép bản đế - lớp dưới", "RB_BOT_D", "RB_BOT_S"), ("Thép bản đế - lớp trên", "RB_TOP_D", "RB_TOP_S"),
    ("Thanh chống", "RB_CH_D", "RB_CH_S"), ("Đai cổ móng", "RT_D", "RT_S"),
    ("Đai phụ cổ móng", "RP_D", "RP_S"), ("Lưới đầu trụ", "RL_D", "RL_S"),
]
STAGES = ["TKCS", "TKBVTC", "TKKT"]
# tỷ lệ từng hình tờ thép (trống / "Tự động" = chương trình chọn)
TL_FIELDS = [("TL_PIER", "Bố trí thép trụ 1/"), ("TL_SLAB", "Thép bản đế 1/"), ("TL_11", "Mặt cắt 1-1 1/"),
             ("TL_MESH", "Lưới thép đầu trụ 1/")]
TL_AUTO = "Tự động"
LEFT_W, LEFT_MIN, NAV_W = 540, 500, 150     # bề rộng panel thông số (tối đa, tối thiểu), cây điều hướng (px)
TL_VALUES = [TL_AUTO, "10", "15", "20", "25", "30", "40", "50", "60", "75", "100", "125"]

# bảng màu giao diện (mongtru.uikit.P): giao diện tối kiểu phần mềm CAD/CAE, vùng bản vẽ nền trắng, màu nhấn xanh
# dương điện. C giữ các khoá cũ cho các màn hình dùng chung (View3D).
C = {"muted": P["muted"], "navy": P["text"], "text": P["text"], "bg": P["bg"], "card": P["bg"], "line": P["line"],
     "blue": P["accent"], "red": P["err"], "stage": P["stage"]}


class Tip:
    """Chú giải khi rê chuột (kiểu AutoCAD): tên đầy đủ (đậm) + mô tả ngắn."""

    def __init__(self, w, title, desc="", delay=500):
        self.w, self.title, self.desc, self.delay, self._job, self._tw = w, title, desc, delay, None, None
        w.bind("<Enter>", self._enter, add="+")
        w.bind("<Leave>", self._hide, add="+")
        w.bind("<ButtonPress>", self._hide, add="+")
        w.bind("<Destroy>", self._hide, add="+")

    def _enter(self, e=None):
        self._hide()
        self._job = self.w.after(self.delay, self._show)

    def _show(self):
        self._job = None
        try:
            x, y = self.w.winfo_rootx() + 8, self.w.winfo_rooty() + self.w.winfo_height() + 4
            tw = tk.Toplevel(self.w)
            tw.wm_overrideredirect(True)
            tw.attributes("-topmost", True)
            fr = tk.Frame(tw, background=P["head"], highlightbackground=P["accent"], highlightthickness=1,
                          padx=10, pady=7)
            fr.pack()
            tk.Label(fr, text=self.title, background=P["head"], foreground="#FFFFFF", anchor="w", justify="left",
                     font=uk.font(0, True)).pack(anchor="w")
            if self.desc:
                tk.Label(fr, text=self.desc, background=P["head"], foreground=P["muted"], anchor="w",
                         justify="left", wraplength=340, font=uk.font()).pack(anchor="w", pady=(3, 0))
            tw.wm_geometry(f"+{x}+{y}")
            self._tw = tw
        except tk.TclError:
            self._tw = None

    def _hide(self, e=None):
        if self._job:
            try:
                self.w.after_cancel(self._job)
            except tk.TclError:
                pass
            self._job = None
        if self._tw is not None:
            try:
                self._tw.destroy()
            except tk.TclError:
                pass
            self._tw = None

class App(tk.Tk):
    def __init__(self):
        if sys.platform == "win32":
            try:                                   # thanh taskbar dùng icon của app (không gộp với python / Tk)
                import ctypes
                ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("SEIAC.VE_MONGTRU")
            except Exception:
                pass
        super().__init__()
        self.title(f"{APP_NAME} {APP_VER}")
        try:
            ico = os.path.join(cad.resource_dir(), "icon.ico")
            if sys.platform == "win32":
                self.iconbitmap(default=ico)       # mọi cửa sổ (kể cả hộp thoại)
            from PIL import Image, ImageTk
            im = Image.open(os.path.join(cad.resource_dir(), "icon.png")).convert("RGBA")
            # icon lớn + nhỏ (taskbar / thanh tiêu đề) cho mọi cửa sổ
            self._icos = [ImageTk.PhotoImage(im.resize((n, n), Image.LANCZOS)) for n in (256, 64, 48, 32, 16)]
            self.iconphoto(True, *self._icos)
        except Exception:
            pass
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"{min(1400, sw - 40)}x{min(860, sh - 80)}")
        self.minsize(min(1100, sw - 40), min(700, sh - 80))
        self.st = load_settings()
        self.p = model.default_params()
        self.p.update({k: v for k, v in self.st.get("params", {}).items() if k in self.p})
        self.xls = self.st.get("xls", "")
        # móng 2 loại (mongtru.lech): mp = thông số cả vị trí móng, ti = loại đang sửa; None = 4 trụ giống nhau
        self.mp = lui.restore(self.st["mixed"]) if self.st.get("mixed") else None
        if self.mp is None and model.npier(self.p) % 4:      # thông số loại móng 2 loại mà không khôi phục được
            self.p["NPIER"] = 4.0
        self.ti = 0
        if self.mp:
            self.p = lui.fill_params(self.mp, 0)
        self.frame_path = self.st.get("frame", default_frame())
        if self.frame_path and not os.path.isfile(self.frame_path):
            self.frame_path = default_frame()
        self.fields = copy.deepcopy(self.st.get("fields") or frame.DEFAULT_FIELDS)
        pj = self.st.get("project") or {}               # dự án đã mở lần trước (danh sách file Excel móng)
        self.project = [f for f in (pj.get("files") or []) if isinstance(f, str) and os.path.isfile(f)]
        self.proj_i = max(0, min(int(pj.get("i") or 0), len(self.project) - 1))
        self.project_file = pj.get("file") if isinstance(pj.get("file"), str) and os.path.isfile(pj.get("file")) else ""
        self.vars: dict[str, tk.Variable] = {}
        self.pdf = None
        self.pages = []          # ảnh PIL từng trang
        self.page_i = 0
        self.zoom = None         # None = vừa khung
        self.busy = False
        self.dirty = True
        self.ver = 0             # phiên bản số liệu: tăng mỗi lần sửa ô / dịch chuyển / đổi khung tên
        self.offsets: dict = load_layout(self.xls)   # dịch chuyển đã lưu {id: [dx, dy]} (mm giấy)
        self.pending: dict = {}      # dịch chuyển chưa dựng lại
        self._drag = None
        self._geom = None
        self._undo: list = []        # Ctrl+Z / Ctrl+Y khi sắp xếp
        self._redo: list = []
        self._job = None
        self._info_job = None        # trễ thông báo lỗi khi đang gõ
        self._kjob = None            # gom các lần nhấn phím mũi tên thành 1 lần dựng lại / 1 lần hoàn tác
        self._build_ui()
        self._fill()
        self._proj_refresh()
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        for k in ("<Control-z>", "<Control-Z>"):
            self.bind_all(k, lambda e: self._undo_redo(True))
        for k in ("<Control-y>", "<Control-Y>"):
            self.bind_all(k, lambda e: self._undo_redo(False))
        if self.xls and os.path.isfile(self.xls) and not self.st.get("params"):
            self.after(200, lambda: self.read_excel(self.xls))
        else:
            self.after(300, self.preview)

    # ------------------------------------------------------------------ UI
    # Bố cục kiểu phần mềm CAD/CAE: ribbon gọn 2 hàng (tên app + 4 bước Dữ liệu > Thiết kế > Xem > Xuất; 1 hàng lệnh,
    # nút CẬP NHẬT cố định bên trái) / panel trái hẹp: cây điều hướng 4 nhóm thông số + bảng nhập dạng bảng tính /
    # panel phải: vùng xem nền xám, trang bản vẽ trắng, nút viên thuốc Bản in - 3D, chọn tờ / thanh trạng thái.
    def _theme(self):
        return uk.style(self)

    def _build_ui(self):
        f, fb = self._theme()
        self._f = f
        self._ribbon()
        # thanh trạng thái (dưới cùng): dòng tác giả + thông báo + khung tên
        st = tk.Frame(self, background=P["accent"])
        st.pack(side="bottom", fill="x")
        self._cr = tk.Label(st, text=_meta.credit(), background=P["accent"], foreground="#FFFFFF",
                            font=uk.font(-1, True), padx=12, pady=3)
        self._cr.pack(side="left")
        tk.Frame(st, background="#3A9AD9", width=1).pack(side="left", fill="y", pady=3)
        self.l_frame = tk.Label(st, text="", background=P["accent"], foreground="#DCEBF7", font=uk.font(-1),
                                padx=12, pady=3)
        self.l_frame.pack(side="right")
        self.l_pfile = tk.Label(st, text="", background=P["accent"], foreground="#DCEBF7", font=uk.font(-1), padx=12)
        self.l_pfile.pack(side="right")
        self.l_msg = tk.Label(st, text=APP_DESC, background=P["accent"], foreground="#FFFFFF", anchor="w",
                              font=uk.font(-1), padx=12, pady=3)
        self.l_msg.pack(side="left", fill="x", expand=True)
        # vùng làm việc: panel nhập liệu | vùng bản vẽ
        pw = ttk.PanedWindow(self, orient="horizontal")
        pw.pack(fill="both", expand=True)
        self._pw = pw
        left = tk.Frame(pw, background=P["bg"], width=LEFT_W)
        right = tk.Frame(pw, background=P["bg2"])
        pw.add(left, weight=0)
        pw.add(right, weight=1)
        left.pack_propagate(False)                  # giữ bề rộng panel thông số (kéo vách ngăn để đổi)
        self._left_panel(left)
        self._right_panel(right)
        self._info_bar = left
        self.bind_all("<MouseWheel>", self._wheel_any)
        self.bind_all("<Button-4>", lambda e: self._wheel_any(e, 120))
        self.bind_all("<Button-5>", lambda e: self._wheel_any(e, -120))
        # Combobox không tự đổi giá trị khi lăn qua -> cuộn khung thông số
        for ev, dl in (("<MouseWheel>", None), ("<Button-4>", 120), ("<Button-5>", -120)):
            self.bind_class("TCombobox", ev, lambda e, dl=dl: (self._wheel_any(e, dl), "break")[1])
        self.bind("<F5>", lambda e: self.run_calc())
        self.bind("<Control-o>", lambda e: self.pick_excel())
        self.rb.select(0)
        self._flow(False)
        self.after(200, self._left_cols)

    def _left_cols(self, fit=True):
        """Hiện các cột đang bật của panel trái và đặt lại bề rộng panel cho vừa."""
        nav, tab = self.v_nav.get(), self.v_tab.get()
        for b, v in self._colbtn:
            b.configure(foreground=P["accent_h"] if v.get() else P["dim"])
        for w in (self._navf, self._navsep, self._scroll_left):
            w.pack_forget()
        if nav:
            self._navf.pack(side="left", fill="y" if tab else "both", expand=not tab)
        if nav and tab:
            self._navsep.pack(side="left", fill="y")
        if tab:
            self._scroll_left.pack(side="left", fill="both", expand=True)
        if tab:
            self._lhd_info.pack(side="left", fill="x", expand=True, padx=(6, 0))
            if self.project:
                self._proj_bar.pack(side="top", fill="x", pady=(5, 0))
        else:
            self._lhd_info.pack_forget()
            self._proj_bar.pack_forget()
        if fit:
            self._fit_sash()

    def _fit_sash(self):
        """Bề rộng panel thông số: vùng xem còn lại gần đúng tỉ lệ khổ A3 (420 x 297), panel trong LEFT_MIN..LEFT_W px
        (đủ đọc tên thông số trên laptop 1366 px)."""
        try:
            self.update_idletasks()
            W, H = self._pw.winfo_width(), self.pv.winfo_height()
            if W < 200 or H < 100:
                return
            nav, tab = self.v_nav.get(), self.v_tab.get()
            if not tab:                                  # chỉ cây điều hướng / thu hẹp hết
                self._pw.sashpos(0, NAV_W + 8 if nav else 64)
                return
            want = int(H * 420 / 297) + 24
            lo, hi = LEFT_MIN - (0 if nav else NAV_W), LEFT_W - (0 if nav else NAV_W)
            self._pw.sashpos(0, max(lo, min(hi, W - want)))
        except tk.TclError:
            pass

    def _ribbon(self):
        ui = self.st.get("ui") or {}                 # cột đang hiện của panel trái (lưu ở settings)
        self.v_nav = tk.BooleanVar(value=ui.get("nav", True))
        self.v_tab = tk.BooleanVar(value=ui.get("table", True))
        rb = uk.Ribbon(self, on_tab=lambda i: None)
        rb.pack(side="top", fill="x")
        self.rb = rb
        try:
            from PIL import Image, ImageTk
            im = Image.open(os.path.join(cad.resource_dir(), "icon.png")).convert("RGBA").resize((20, 20))
            self._logo = ImageTk.PhotoImage(im)
            tk.Label(rb.brand, image=self._logo, background=P["bg0"]).pack(side="left", padx=(10, 6))
        except Exception:
            pass
        tk.Label(rb.brand, text=APP_NAME, background=P["bg0"], foreground="#FFFFFF",
                 font=uk.font(1, True)).pack(side="left", padx=(0, 4))
        tk.Label(rb.right, text=f"v{APP_VER}", background=P["bg0"], foreground=P["dim"],
                 font=uk.font(-1)).pack(side="right", padx=12)
        self.l_flow = tk.Label(rb.right, text="", background=P["bg0"], font=uk.font(-1, True), padx=8)
        self.l_flow.pack(side="right")
        run = uk.Button(rb.fixed, "CẬP NHẬT", "⟳", self.run_calc, primary=True)
        run.pack(side="left", fill="y")
        Tip(run, "Cập nhật (F5)", "Kiểm tra số liệu, tính khối lượng và dựng lại bản vẽ, mô hình 3D từ số liệu "
                                  "hiện tại.")
        self.b_run = run
        T = Tip
        # 1. DỮ LIỆU - nhập liệu
        pg = rb.add_tab("Dữ liệu")
        g = pg.group("Excel")
        g.big("Mở Excel", "▤", self.pick_excel, ("Mở file Excel móng (Ctrl+O)",
              "Chọn file Excel móng (sheet TONG HOP) để đọc số liệu và vẽ bản vẽ."), T)
        g.big("Đọc lại", "⟳", lambda: self.read_excel(self.xls), ("Đọc lại file Excel",
              "Đọc lại số liệu từ file Excel đang mở (sau khi sửa file Excel)."), T)
        g = pg.group("Dự án (nhiều móng)")
        g.small("Tạo dự án…", "⊞", self.new_project, ("Tạo dự án", "Chọn đồng loạt nhiều file Excel móng."), T)
        g.small("Mở dự án…", "▦", self.open_project_file, ("Mở file dự án", "Mở file dự án *.mongtru."), T)
        g.small("Đóng dự án", "✕", self.close_project, ("Đóng dự án",
                "Đóng dự án (dự án đã lưu được tự lưu trước khi đóng)."), T)
        g.small("Lưu", "⇩", self.save_project, ("Lưu dự án",
                "Lưu dự án vào file *.mongtru (chưa có file: hỏi tên)."), T)
        g.small("Lưu thành…", "⇓", self.save_project_as, ("Lưu dự án thành", "Lưu dự án thành file *.mongtru mới."), T)
        g.small("Thêm móng…", "⊕", self.add_to_project, ("Thêm móng vào dự án",
                "Chọn thêm file Excel móng vào dự án."), T)
        g.small("Bớt móng", "⊖", self.remove_from_project, ("Bớt móng khỏi dự án",
                "Bớt móng đang xem khỏi dự án (file Excel không bị xoá)."), T)
        g = pg.group("Thư mục")
        g.big("Thư mục\ndự án", "▣", lambda: BatchDialog(self), ("Thư mục dự án",
              "Liệt kê các file Excel móng trong một thư mục: mở từng file, nhập vào dự án, xuất đồng loạt."), T)
        # 2. THIẾT KẾ - tính toán
        pg = rb.add_tab("Thiết kế")
        g = pg.group("Tính toán")
        self.v_auto = tk.BooleanVar(value=self.st.get("auto", True))
        g.toggle("Tự cập nhật", self.v_auto, tip=("Tự cập nhật",
                 "Tự tính và dựng lại bản vẽ sau khi sửa số liệu (chờ khoảng 1 giây sau lần gõ cuối)."), tipcls=T)
        g.small("Kiểm tra số liệu", "✓", self.check_data, ("Kiểm tra số liệu",
                "Kiểm tra số liệu nhập (lỗi, cảnh báo) mà không dựng bản vẽ."), T)
        g = pg.group("Bản vẽ")
        g.big("Tự chọn\ntỷ lệ", "⤢", self.auto_scale, ("Tỷ lệ tờ 1 tự chọn",
              "Chọn lại tỷ lệ lớn nhất vẽ được đúng tỷ lệ (bỏ tỷ lệ đã chọn tay)."), T)
        g = pg.group("Khung tên")
        g.big("Khung tên", "▭", self.pick_frame, ("Nạp khung tên",
              "Chọn file DXF khung tên (khung bản vẽ) dùng cho các tờ."), T)
        g.big("Cấu hình", "⚙", self.edit_fields, ("Cấu hình khung tên",
              "Vị trí, cỡ chữ các ô điền trong khung tên (tên bản vẽ, tỷ lệ, tờ, mã số) và logo."), T)
        self._rb_design = pg
        # 3. XEM
        pg = rb.add_tab("Xem")
        g = pg.group("Chế độ xem")
        g.big("Bản in", "▯", lambda: self._view(0, True), ("Bản in (PDF)", "Xem trước các tờ bản vẽ A3."), T)
        g.big("Mô hình 3D", "◈", lambda: self._view(1, True), ("Mô hình 3D", "Xem mô hình 3D móng, cốt thép."), T)
        g = pg.group("Panel thông số")
        g.toggle("Cây điều hướng", self.v_nav, cmd=self._left_cols, tip=("Cây điều hướng",
                 "Ẩn / hiện cột cây điều hướng của panel trái."), tipcls=T)
        g.toggle("Bảng thông số", self.v_tab, cmd=self._left_cols, tip=("Bảng thông số",
                 "Ẩn / hiện cột bảng thông số. Ẩn cả 2 cột: panel thu thành dải hẹp, vùng xem rộng tối đa."), tipcls=T)
        g = pg.group("Thu phóng")
        g.small("Vừa khung", "⤢", self.zoom_fit)
        g.small("Phóng to", "+", lambda: self.zoom_by(1.25))
        g.small("Thu nhỏ", "−", lambda: self.zoom_by(0.8))
        g = pg.group("Sắp xếp bản vẽ")
        self.v_arr = tk.BooleanVar(value=False)
        g.toggle("Sắp xếp", self.v_arr, cmd=self._redraw, tip=("Sắp xếp bản vẽ",
                 "Kéo thả hoặc nhấp rồi dùng phím mũi tên để dịch chuyển chữ, kích thước, ký hiệu; "
                 "Ctrl + nhấp: chọn nhiều; chuột phải: về vị trí mặc định."), tipcls=T)
        g.small("Hoàn tác", "↶", lambda: self._undo_redo(True), ("Hoàn tác (Ctrl+Z)", "Hoàn tác lần dịch chuyển."), T)
        g.small("Làm lại", "↷", lambda: self._undo_redo(False), ("Làm lại (Ctrl+Y)", "Làm lại lần dịch chuyển."), T)
        # 4. XUẤT
        pg = rb.add_tab("Xuất")
        g = pg.group("Xuất file")
        g.big("PDF", "⎙", self.export_pdf, ("PDF bản vẽ", "Xuất các tờ bản vẽ ra file PDF (chữ sửa được)."), T)
        g.big("DXF", "◰", self.export_dxf, ("AutoCAD DXF", "Xuất bản vẽ AutoCAD, kèm mặt bằng 1:1 đơn vị m."), T)
        g.big("Excel KL", "▦", self.export_xlsx, ("Excel khối lượng", "Xuất bảng khối lượng có công thức."), T)
        g.big("IFC", "◈", self.export_ifc, ("Mô hình IFC (BIM)", "Xuất mô hình IFC4 (Revit, Tekla, Navisworks...)."), T)
        g = pg.group("Nhiều file")
        g.big("Tất cả…", "☰", self.export_all, ("Xuất tất cả", "Chọn các loại file cần xuất (cùng thư mục, cùng tên)."),
              T)
        g.big("Đồng loạt…", "⧉", self.export_batch, ("Xuất đồng loạt",
              "Xuất cho cả dự án / thư mục, kèm khối lượng tổng hợp phần móng."), T)

    def _project_strip(self, parent):
        # chọn móng trong dự án (chỉ hiện khi đã mở dự án): ◀ danh sách ▶ i/N
        pj = tk.Frame(parent, background=P["bg"])
        self._proj_bar = pj
        self.v_proj = tk.StringVar()
        for t, d, tt in (("◀", -1, "Móng trước"), ("▶", 1, "Móng sau")):
            b = ttk.Button(pj, text=t, width=2, style="Small.TButton", command=lambda d=d: self.proj_go(self.proj_i + d))
            Tip(b, tt, "Chuyển sang móng " + ("trước" if d < 0 else "sau") + " trong dự án.")
            if d < 0:
                b.pack(side="left")
                self.cb_proj = ttk.Combobox(pj, textvariable=self.v_proj, state="readonly", width=10)
                self.cb_proj.pack(side="left", fill="x", expand=True, padx=3)
                self.cb_proj.bind("<<ComboboxSelected>>", lambda e: self.proj_go(self.cb_proj.current()))
            else:
                b.pack(side="left")
        self.l_proj = tk.Label(pj, text="", background=P["bg"], foreground=P["muted"], font=uk.font(-1))
        self.l_proj.pack(side="left", padx=(6, 0))

    def _left_panel(self, left):
        hd = tk.Frame(left, background=P["bg"])
        hd.pack(side="top", fill="x", padx=10, pady=(6, 5))
        self._lhead = hd
        r = tk.Frame(hd, background=P["bg"])
        r.pack(side="top", fill="x")
        # ẩn / hiện từng cột của panel: cây điều hướng, bảng thông số (ẩn cả 2: thu panel thành dải hẹp)
        self._colbtn = []
        for var, g, tt, d in ((self.v_nav, "☰", "Cây điều hướng", "Ẩn / hiện cột cây điều hướng (nhóm thông số, móng của dự án)."),
                              (self.v_tab, "▦", "Bảng thông số", "Ẩn / hiện cột bảng thông số. Ẩn cả 2 cột: thu panel "
                                                                "thành dải hẹp, vùng xem bản vẽ rộng tối đa.")):
            b = tk.Label(r, text=g, width=2, font=uk.font(2), cursor="hand2", background=P["bg"])
            b.pack(side="left", padx=(0, 2))
            b.bind("<ButtonRelease-1>", lambda e, v=var: (v.set(not v.get()), self._left_cols()))
            Tip(b, tt, d)
            self._colbtn.append((b, var))
        self._lhd_info = tk.Frame(r, background=P["bg"])
        self._lhd_info.pack(side="left", fill="x", expand=True, padx=(6, 0))
        tk.Label(self._lhd_info, text="THÔNG SỐ", background=P["bg"], foreground=P["muted"],
                 font=uk.font(-1, True)).pack(side="left", padx=(0, 8))
        self.l_xls = tk.Label(self._lhd_info, text="", background=P["bg"], foreground=P["text"],
                              font=uk.font(0, True), anchor="w")
        self.l_xls.pack(side="left", fill="x", expand=True)
        self._project_strip(hd)
        tk.Frame(left, background=P["line"], height=1).pack(side="top", fill="x")
        # lỗi / cảnh báo số liệu: khung dưới panel, chỉ hiện khi có nội dung
        self.l_err = tk.Label(left, text="", background="#3A1D1D", foreground=P["err"], anchor="w",
                              justify="left", padx=10, pady=5, font=uk.font(-1, True), wraplength=LEFT_W - 30)
        body = tk.Frame(left, background=P["bg"])
        body.pack(side="top", fill="both", expand=True)
        self._lbody = body
        # cây điều hướng (thẻ dọc): nhóm thông số + các móng của dự án
        nav = tk.Frame(body, background=P["bg"], width=NAV_W)
        nav.pack(side="left", fill="y")
        nav.pack_propagate(False)
        self._navf = nav
        self.tv_nav = ttk.Treeview(nav, style="Nav.Treeview", show="tree", selectmode="browse")
        self.tv_nav.pack(fill="both", expand=True, padx=(4, 0), pady=6)
        self.tv_nav.column("#0", width=NAV_W - 6)
        self.tv_nav.tag_configure("root", foreground=P["muted"], font=uk.font(-1, True))
        self.tv_nav.tag_configure("sec", foreground=P["text"])
        self.tv_nav.tag_configure("file", foreground=P["text"], font=uk.font(-1))
        self.tv_nav.insert("", "end", "g", text="MÓNG", open=True, tags=("root",))
        self._navsep = tk.Frame(body, background=P["line"], width=1)
        self._navsep.pack(side="left", fill="y")
        self._scroll_left = uk.Scrolled(body)
        self._scroll_left.pack(side="left", fill="both", expand=True)
        self._form(self._scroll_left.body)
        self.tv_nav.bind("<<TreeviewSelect>>", lambda e: self._nav())

    def _right_panel(self, right):
        top = tk.Frame(right, background=P["bg2"])
        top.pack(side="top", fill="x")
        row = tk.Frame(top, background=P["bg2"])
        row.pack(side="top", fill="x", padx=10, pady=5)
        self.seg_view = uk.Segmented(row, ["Bản in (PDF)", "Mô hình 3D"], command=lambda i: self._view(i))
        self.seg_view.pack(side="left")
        self._pg_box = tk.Frame(row, background=P["bg2"])
        self._pg_box.pack(side="left", padx=(18, 0))
        tk.Label(self._pg_box, text="TỜ", background=P["bg2"], foreground=P["dim"],
                 font=uk.font(-1, True)).pack(side="left", padx=(0, 8))
        self.seg_page = uk.Segmented(self._pg_box, ["Tờ 1"], command=self._show_page, pad=12)
        self.seg_page.pack(side="left")
        for t, cmd, tt in (("−", lambda: self.zoom_by(0.8), "Thu nhỏ"), ("+", lambda: self.zoom_by(1.25), "Phóng to"),
                           ("⤢", self.zoom_fit, "Vừa khung")):
            b = tk.Label(self._pg_box, text=t, background=P["bg2"], foreground=P["text"], font=uk.font(3),
                         width=2, cursor="hand2")
            b.pack(side="left", padx=(10 if tt == "Thu nhỏ" else 2, 0))
            uk.hover(b, P["bg2"], P["bg3"])
            b.bind("<ButtonRelease-1>", lambda e, c=cmd: c())
            Tip(b, tt)
        self.l_state = tk.Label(row, text="", background=P["bg2"], foreground=P["muted"], font=uk.font(-1))
        self.l_state.pack(side="right")
        tk.Frame(right, background=P["line"], height=1).pack(side="top", fill="x")
        host = tk.Frame(right, background=P["stage"])
        host.pack(fill="both", expand=True)
        self._pdf_fr = tk.Frame(host, background=P["stage"])
        self.pv = tk.Canvas(self._pdf_fr, background=P["stage"], highlightthickness=0)
        self.pv.pack(fill="both", expand=True)
        self.v3d = View3D(host, APP_NAME, C)
        self._view_i = -1
        self._view(0)
        self.pv.bind("<Configure>", lambda e: self._redraw())
        self.pv.bind("<ButtonPress-1>", self._press)
        self.pv.bind("<B1-Motion>", self._motion)
        self.pv.bind("<ButtonRelease-1>", self._release)
        self.pv.bind("<ButtonPress-2>", lambda e: self.pv.scan_mark(e.x, e.y))
        self.pv.bind("<B2-Motion>", lambda e: (self.pv.scan_dragto(e.x, e.y, gain=1),
                                              None if self._view_covered() else self._paint(fast=True)))
        self.pv.bind("<ButtonRelease-2>", lambda e: self._paint_later(60))
        self.bind("<Escape>", lambda e: (setattr(self, "_sel", []), self._overlay()))
        # sắp xếp: phím mũi tên dịch đối tượng đang chọn 1 mm (Shift: 5 mm) trên giấy
        for k, d in (("<Left>", (-1, 0)), ("<Right>", (1, 0)), ("<Up>", (0, 1)), ("<Down>", (0, -1))):
            self.pv.bind(k, lambda e, d=d: self._key_move(e, *d))
            self.pv.bind("<Shift-" + k[1:], lambda e, d=d: self._key_move(e, *d))
        self.pv.bind("<ButtonPress-3>", self._context)
        self.pv.bind("<Motion>", self._hover)

    def _view(self, i, sync=False):
        """0: bản in (PDF), 1: mô hình 3D."""
        if sync:
            self.seg_view.select(i)
        if i == self._view_i:
            return
        self._view_i = i
        if i == 1:
            self._pdf_fr.pack_forget()
            self.v3d.pack(fill="both", expand=True)
            self._pg_box.pack_forget()
            self.v3d.refresh()
        else:
            self.v3d.pack_forget()
            self._pdf_fr.pack(fill="both", expand=True)
            self._pg_box.pack(side="left", padx=(18, 0))

    def _set_pages(self, n):
        self.seg_page.set_items([f"Tờ {i + 1}" for i in range(max(1, n))], min(self.page_i, max(0, n - 1)))

    def _flow(self, ok):
        """Trạng thái quy trình trên dải tiêu đề: bản vẽ đã khớp số liệu hay cần cập nhật."""
        try:
            self.l_flow.config(text="●  Bản vẽ đã cập nhật" if ok else "●  Cần cập nhật",
                               foreground=P["ok"] if ok else P["warn"])
        except (AttributeError, tk.TclError):
            pass

    def run_calc(self):
        """Nút CẬP NHẬT: kiểm tra số liệu -> tính -> dựng bản vẽ; số liệu sai thì báo ở panel trái."""
        if self._update_info() is None:
            self.l_msg.config(text="Số liệu chưa hợp lệ - xem thông báo đỏ ở panel thông số.")
            return
        self.preview()

    def check_data(self):
        p = self._update_info()
        if p is not None:
            self.l_msg.config(text="Số liệu hợp lệ." + ("" if not self.l_err.cget("text") else " Có cảnh báo."))

    def _nav(self):
        sel = self.tv_nav.selection()
        if not sel:
            return
        k = sel[0]
        if k.startswith("s"):
            if not self.v_tab.get():
                self.v_tab.set(True)
                self._left_cols()
            for i, fr in enumerate(self._secs):
                fr.pack_forget() if f"s{i + 1}" != k else fr.pack(side="top", fill="both", expand=True,
                                                                  padx=10, pady=(8, 10))
            self._scroll_left.top()
        elif k.startswith("f:"):
            i = int(k[2:])
            if i != self.proj_i:
                self.proj_go(i)

    def _inside(self, w, root):
        while w is not None:
            if w == root:
                return True
            w = getattr(w, "master", None)
        return False

    def _wheel_any(self, e, delta=None):
        delta = e.delta if delta is None else delta
        if not delta:
            return
        try:
            w = self.winfo_containing(e.x_root, e.y_root)
        except (KeyError, tk.TclError):
            return
        if w is None:
            return
        if self._inside(w, self.pv):
            self.zoom_by(1.15 if delta > 0 else 1 / 1.15, e)
        elif self._inside(w, self.v3d.cv):
            self.v3d.wheel(e, delta)
        elif self._inside(w, self._scroll_left):
            step = -1 if delta > 0 else 1
            n = max(1, abs(int(delta / 120)))
            self._scroll_left.yview_scroll(step * n, "units")

    def _var(self, key, kind="s"):
        v = tk.StringVar()
        v.trace_add("write", lambda *a: self._changed())
        self.vars[key] = v
        return v

    def _form(self, body):
        """4 nhóm thông số (thẻ dọc bên trái chọn nhóm), mỗi nhóm là bảng nhập dạng bảng tính."""
        self._secs = []
        V = self._var

        def sec(no, title, sub):
            fr = tk.Frame(body, background=P["bg"])
            self._secs.append(fr)
            self.tv_nav.insert("g", "end", f"s{no}", text=f"{no}  {title}", tags=("sec",))
            hd = tk.Frame(fr, background=P["bg"])
            hd.grid(row=0, column=0, sticky="we", pady=(0, 6))
            lt = tk.Label(hd, text=f"{no}. {title.upper()}", background=P["bg"], foreground="#FFFFFF",
                          font=uk.font(0, True))
            lt.pack(side="left")
            Tip(lt, f"{no}. {title}", sub)
            fr.columnconfigure(0, weight=1)
            return fr, hd

        def grid(fr, r, heads=("THÔNG SỐ", "GIÁ TRỊ"), widths=(1, 0), pady=(0, 10)):
            hold = tk.Frame(fr, background=P["bg"])
            hold.grid(row=r, column=0, sticky="we", pady=pady)
            g = uk.SheetGrid(hold, heads, widths)
            g.pack(fill="x")
            return g, hold

        def ent(key, w=12, values=None, ro=False):
            return (self.vars[key] if key in self.vars else V(key), values, ro, w)

        # 1. thông tin chung
        fr, _ = sec(1, "Thông tin chung", "Thông tin bản vẽ, vật liệu, bu lông neo. Ô chọn: gõ hoặc chọn trong danh sách.")
        g, _ = grid(fr, 2)
        for lbl, key, w, vals in (("Hình thức cột", "HT", 18, model.HT_UI), ("Loại cột", "COT", 18, None),
                                  ("Tên móng (trống = tự đặt)", "TENMONG", 18, None),
                                  ("Giai đoạn thiết kế", "GD", 18, STAGES),
                                  ("Mã bản vẽ ghi chú chung", "CODE", 18, None),
                                  ("Mã số bản vẽ (khung tên)", "MABV", 18, None), ("Bê tông móng", "BTM", 18, None),
                                  ("Bê tông lót", "BTL", 18, None), ("Bu lông neo", "BLN", 18, model.BOLT_NAMES)):
            g.add(lbl, [ent(key, w, vals)], justify="left")
        # 2. kích thước
        fr, hd = sec(2, "Kích thước", "Kích thước móng (m). Dán cả cột số từ Excel: chọn ô đầu rồi Ctrl+V.")
        self._mixw = []
        self.v_ti = tk.StringVar()
        self.cb_ti = ttk.Combobox(hd, textvariable=self.v_ti, width=14, state="readonly")
        self.cb_ti.bind("<<ComboboxSelected>>", lambda e: self._switch_type(self.cb_ti.current()))
        self._tiw = [self.cb_ti, tk.Label(hd, text="Loại móng", background=P["bg"], foreground=P["muted"],
                                          font=uk.font(-1, True))]
        g, hold = grid(fr, 2)                               # móng 2 loại: vị trí trụ, cao độ thiết kế
        for k, lbl in (("POS", "Vị trí trụ (1-4 vd 2,3,4)"), ("CD", "Cao độ thiết kế (m)")):
            g.add(lbl, [ent(k, 8)])
        self._mixw.append(hold)
        g, hold = grid(fr, 3, ("HẠ CAO ĐỘ (CHUNG 2 LOẠI)", "x (m)", "y (m)", "mái 1:"), (1, 0, 0, 0))
        for kx, ky, km, lbl in (("GX", "GY", "GM", "Mặt đất"), ("FX", "FY", "FM", "Đáy hố đào")):
            g.add(lbl, [ent(kx, 4), ent(ky, 4), ent(km, 4)])
        self._mixw.append(hold)
        g, _ = grid(fr, 4, pady=(0, 6))
        self._npw = []
        for k, lbl in DIM_FIELDS:
            r = g.add(lbl, [ent(k, 6)])
            if k in ("NPIER", "ROCK"):       # chế độ 2 loại: số trụ theo vị trí trụ; phá đá chưa tính
                self._npw.append(r)
            if k == "MPIT":                  # trình bày hố đào ngay dưới mở rộng đáy hố đào
                g.add("Trình bày hố đào (hình vẽ)", [ent("PIT_DRAW", 12, model.PIT_DRAW_NAMES, True)])
        self.l_pit = tk.Label(fr, text="", background=P["bg"], foreground=P["accent_h"], font=uk.font(-1),
                              anchor="w", justify="left", wraplength=LEFT_W - NAV_W - 40)
        self.l_pit.grid(row=5, column=0, sticky="we", pady=(2, 0))
        # 3. cốt thép
        fr, _ = sec(3, "Cốt thép", "Đường kính và bước / số thanh (mm). Dán nhiều dòng, nhiều cột từ Excel bằng Ctrl+V.")
        g, _ = grid(fr, 2, ("THÉP", "Ø (mm)", "@ / SL"), (1, 0, 0))
        for lbl, kd, ks in REBAR_FIELDS:
            g.add(lbl, [ent(kd, 4), ent(ks, 5)])
        g.add("Thép chủ cổ móng: số thanh / Ø", [ent("RC_N", 4), ent("RC_D", 5)])
        g, _ = grid(fr, 3)
        for lbl, key in (("Số lớp lưới đầu trụ", "RL_N"), ("Lớp BT bảo vệ đáy móng (mm)", "COVER_B"),
                         ("Lớp BT bảo vệ còn lại (mm)", "COVER"), ("Dự phòng thép (%)", "DP")):
            g.add(lbl, [ent(key, 6)])
        # 4. bản vẽ
        fr, _ = sec(4, "Bản vẽ", "Tỷ lệ các hình (Tự động = chương trình chọn) và cách trình bày.")
        g, _ = grid(fr, 2)
        V("SCALE").trace_add("write", lambda *a: self._remember_scale())
        g.add("Tỷ lệ tờ 1 (A-A, mặt bằng) 1/", [ent("SCALE", 6, [str(s) for s in model.SCALES], True)])
        for k, lbl in TL_FIELDS:                   # tỷ lệ từng hình tờ thép: chọn trong danh sách hoặc gõ số
            g.add(lbl, [ent(k, 8, TL_VALUES)])
        bt = ttk.Button(fr, text="⤢  Tự chọn tỷ lệ tờ 1", style="Small.TButton", command=self.auto_scale)
        bt.grid(row=3, column=0, sticky="w", pady=(0, 10))
        V("SONGNGU").trace_add("write", lambda *a: self._songngu())
        tg = uk.Toggle(fr, "Song ngữ Việt - Anh", self.vars["SONGNGU"],
                       bg=P["bg"])
        tg.grid(row=4, column=0, sticky="w")
        Tip(tg, "Song ngữ Việt - Anh", "Ghi thêm tiếng Anh cho tên hình, ghi chú, chú thích thép, bảng, khung tên và "
                                       "mặt bằng 1:1. Giữ nguyên khi mở file Excel khác và khi xuất đồng loạt.")
        self.tv_nav.selection_set("s1")
        self._secs[0].pack(side="top", fill="both", expand=True, padx=10, pady=(8, 10))

    # ------------------------------------------------------------ dữ liệu
    def _fill(self):
        self._filling = True
        p = lui.fill_params(self.mp, self.ti) if self.mp else self.p
        for w in self._mixw:
            w.grid() if self.mp else w.grid_remove()
        for w in self._tiw:                        # ô "Loại móng" trên thanh tiêu đề mục 2
            w.pack(side="right", padx=(0, 6), pady=2) if self.mp else w.pack_forget()
        for w in self._npw:
            w.grid_remove() if self.mp else w.grid()
        if self.mp:
            self.cb_ti.config(values=lui.type_labels(self.mp))
            self.cb_ti.current(self.ti)
        for k, v in self.vars.items():
            if k in lui.MIX_KEYS + lui.STEP_KEYS and not self.mp:
                continue
            if k == "HT":
                v.set(model.HT_UI[int(p["HT"])])
            elif k == "PIT_DRAW":
                v.set(model.PIT_DRAW_NAMES[int(p.get("PIT_DRAW", 0) or 0) % 3])
            elif k in ("COVER", "COVER_B"):
                v.set(f"{p[k] * 1000:g}")
            elif k in ("SCALE",):
                v.set(str(int(p[k])))
            elif k.startswith("TL_"):
                v.set(f"{p.get(k, 0):g}" if p.get(k, 0) > 0 else TL_AUTO)
            elif isinstance(p.get(k), float):
                v.set(f"{p[k]:g}")
            else:
                v.set(str(p.get(k, "")))
        self._filling = False
        self.l_xls.config(text=os.path.basename(self.xls) if self.xls else "(chưa mở file Excel)")
        self.l_frame.config(text=f"Khung tên: {os.path.basename(self.frame_path) if self.frame_path else '(khung A3 đơn giản)'}")
        self._update_info()

    def _collect(self):
        """Thông số từ ô nhập; chế độ 2 loại trả về mp (thông số cả vị trí móng)."""
        p = self._collect_p()
        if self.mp:
            return lui.merge(self.mp, self.ti, p, self.vars["POS"].get(), self.vars["CD"].get())
        return p

    def _switch_type(self, i):
        """Đổi loại móng đang sửa: lưu số liệu loại hiện tại rồi hiện loại i."""
        try:
            self.mp = self._collect()
        except ValueError:
            self.cb_ti.current(self.ti)
            self._set_err("[!] Có ô nhập không phải số.")
            return
        self.ti = max(0, i)
        self._fill()

    def _collect_p(self):
        p = dict(self.p)
        for k, v in self.vars.items():
            if k in lui.MIX_KEYS or (k in lui.STEP_KEYS and not self.mp):
                continue
            s = v.get().strip()
            if k in lui.STEP_KEYS:
                p[k] = float(s.replace(",", ".") or 0)
                continue
            if k == "HT":
                ui = [t.lower() for t in model.HT_UI]
                p["HT"] = ui.index(s.lower()) if s.lower() in ui else model.ht_from_string(s)
            elif k == "PIT_DRAW":
                p[k] = float(model.PIT_DRAW_NAMES.index(s)) if s in model.PIT_DRAW_NAMES else 0.0
            elif k in ("COVER", "COVER_B"):
                p[k] = float(s.replace(",", ".")) / 1000.0
            elif k == "SCALE":
                p[k] = int(float(s))
            elif k.startswith("TL_"):
                p[k] = 0.0 if s in ("", TL_AUTO) else float(s.replace(",", "."))
            elif isinstance(model.default_params().get(k), float):
                p[k] = float(s.replace(",", "."))
            else:
                p[k] = s
        return p

    def _bump(self):
        """Số liệu / bố trí đã thay đổi: bản vẽ hiện có không còn mới."""
        self.ver += 1
        self.dirty = True
        self._flow(False)

    def _changed(self):
        if getattr(self, "_filling", False):
            return
        self._bump()
        if self._info_job:                         # đang gõ: chờ ~1,2 s rồi mới kiểm tra / báo lỗi
            self.after_cancel(self._info_job)
        self._info_job = self.after(1200, self._info_later)
        if self.v_auto.get():
            if self._job:
                self.after_cancel(self._job)
            self._job = self.after(1200, self.preview)

    def _info_later(self):
        self._info_job = None
        self._update_info()

    def _set_err(self, text):
        self.l_err.config(text=text.replace("   [", "\n[") if text else "",
                          background="#3A1D1D" if text.startswith("[!]") else "#332B1A",
                          foreground=P["err"] if text.startswith("[!]") else P["warn"])
        if text:
            self.l_err.pack(side="bottom", fill="x", before=self._lbody)
        else:
            self.l_err.pack_forget()

    def _update_info(self):
        try:
            p = self._collect()
        except ValueError:
            self._set_err("[!] Có ô nhập không phải số.")
            return None
        if self.mp:
            err = lmodel.validate(p)
            warn = [] if err else lmodel.warnings(p)
            self._set_err(f"[!] {err}" if err else "   ".join(f"[Cảnh báo] {w}" for w in warn))
            self.l_pit.config(text="" if err else lui.pit_text(p))
            return None if err else p
        err = model.validate(p)
        warn = [] if err else model.warnings(p)
        self._set_err(f"[!] {err}" if err else "   ".join(f"[Cảnh báo] {w}" for w in warn))
        if err:
            self.l_pit.config(text="")
        else:
            j, jd = model.pit_joint(p), model.pit_joint_draw(p)
            txt = "Hố đào (tính khối lượng): " + ("đào chung 1 hố cho 4 trụ" if j else "đào riêng từng trụ")
            if model.rock_depth(p) > 1e-9:
                txt += f"; phá đá {model.rock_depth(p):g} m riêng từng trụ"
            if jd != j:
                txt += "  (hình vẽ thể hiện: " + ("đào chung" if jd else "đào riêng") + ")"
            self.l_pit.config(text=txt)
        return None if err else p

    def _songngu(self):
        """Bật / tắt song ngữ: giữ cho các file mở sau (cả móng 2 loại); tỷ lệ tờ 1 chưa chọn tay thì tự chọn lại
        (tên hình song ngữ cao hơn, có thể cần tỷ lệ nhỏ hơn)."""
        if getattr(self, "_filling", False):
            return
        on = 1.0 if self.vars["SONGNGU"].get() == "1" else 0.0
        self.p["SONGNGU"] = on
        if self.mp:
            self.mp["SONGNGU"] = on
        if not (self.xls and batch.saved_scale(self.xls)):
            try:
                p = self._collect()
                self.vars["SCALE"].set(str((lmodel if self.mp else model).auto_scale(p)))
            except Exception:
                pass

    def _remember_scale(self):
        """Tỷ lệ chọn tay khác tỷ lệ tự chọn -> lưu cạnh file Excel để mở lại / xuất đồng loạt vẫn giữ."""
        if getattr(self, "_filling", False) or not self.xls:
            return
        try:
            p = self._collect()
            s = int(float(self.vars["SCALE"].get()))
            auto = (lmodel if self.mp else model).auto_scale(p)
        except Exception:
            return
        batch.write_layout(self.xls, scale=None if s == auto else s)

    def auto_scale(self):
        try:
            p = self._collect()
            self.vars["SCALE"].set(str((lmodel if self.mp else model).auto_scale(p)))
        except ValueError:
            pass

    # ---------------------------------------------------------- hành động
    # ------------------------------------------------------------ dự án (nhiều móng)
    PRJ_TYPES = [("Dự án VE_MONGTRU", "*" + batch.PROJECT_EXT), ("File Excel móng", "*.xls *.xlsx *.xlsm")]

    def new_project(self):
        """Dự án mới = chọn đồng loạt nhiều file Excel móng (sheet TONG HOP); lưu thành file *.mongtru bằng Lưu dự án."""
        fs = filedialog.askopenfilenames(title="Tạo dự án - chọn đồng loạt các file Excel móng (Ctrl / Shift + nhấp)",
                                         filetypes=[("File Excel móng", "*.xls *.xlsx *.xlsm")],
                                         initialdir=os.path.dirname(self.xls) if self.xls else None)
        if fs:
            self.project_file = ""
            self.set_project(sorted(fs, key=batch.natural_key))
            self.l_msg.config(text="Đã tạo dự án mới (chưa lưu) - dùng Dự án > Lưu dự án thành... để lưu file *.mongtru.")

    def open_project_file(self):
        f = filedialog.askopenfilename(title="Mở file dự án (*.mongtru)", filetypes=self.PRJ_TYPES[:1],
                                       initialdir=os.path.dirname(self.project_file) if self.project_file else None)
        if f:
            self.load_project_file(f)

    def load_project_file(self, f):
        try:
            files, qty, cur, missing = batch.load_project(f)
        except (OSError, ValueError) as ex:
            messagebox.showerror(APP_NAME, f"Không mở được file dự án:\n{ex}")
            return
        if not files:
            messagebox.showerror(APP_NAME, "Dự án không có file Excel nào còn tồn tại.")
            return
        self.st.setdefault("qty", {}).update({os.path.abspath(k): v for k, v in qty.items()})
        self.project_file = os.path.abspath(f)
        self.set_project(files, cur)
        if missing:
            messagebox.showwarning(APP_NAME, "Không tìm thấy %d file Excel của dự án (đã bỏ qua):\n%s" % (
                len(missing), "\n".join(missing[:8])))

    def save_project(self, quiet=False):
        """Lưu dự án vào file *.mongtru đang dùng (chưa có -> hỏi tên)."""
        if not self.project:
            return
        if not self.project_file:
            return self.save_project_as()
        try:
            q = self.st.get("qty") or {}
            batch.save_project(self.project_file, self.project, {k: q.get(k, 1) for k in self.project}, self.proj_i)
        except OSError as ex:
            messagebox.showerror(APP_NAME, f"Không lưu được dự án:\n{ex}")
            return
        self._proj_refresh()
        if not quiet:
            self.l_msg.config(text=f"Đã lưu dự án: {self.project_file}")

    def save_project_as(self):
        if not self.project:
            messagebox.showinfo(APP_NAME, "Chưa có dự án: dùng Dự án > Tạo dự án từ nhiều file Excel móng...")
            return
        f = filedialog.asksaveasfilename(title="Lưu dự án", defaultextension=batch.PROJECT_EXT,
                                         filetypes=self.PRJ_TYPES[:1], initialfile="DU_AN" + batch.PROJECT_EXT,
                                         initialdir=os.path.dirname(self.project[0]))
        if f:
            self.project_file = os.path.abspath(f)
            self.save_project()

    def add_to_project(self):
        fs = filedialog.askopenfilenames(title="Thêm móng vào dự án", filetypes=self.PRJ_TYPES[1:],
                                         initialdir=os.path.dirname(self.project[0]) if self.project else None)
        if fs:
            self.set_project(self.project + [f for f in fs if f not in self.project], self.proj_i, load=False)
            self._autosave()

    def remove_from_project(self):
        if len(self.project) > 1 and messagebox.askyesno(
                APP_NAME, f"Bớt móng \"{os.path.basename(self.project[self.proj_i])}\" khỏi dự án?\n"
                          "(File Excel không bị xoá.)"):
            fs = [f for k, f in enumerate(self.project) if k != self.proj_i]
            self.set_project(fs, self.proj_i)
            self._autosave()

    def _autosave(self):
        """Dự án đã có file *.mongtru: tự lưu mỗi khi đổi danh sách / móng đang xem."""
        if self.project_file and self.project:
            self.save_project(quiet=True)

    def set_project(self, files, i=0, load=True):
        """Dự án = danh sách file Excel móng (thứ tự đã chọn, bỏ trùng). load: mở móng thứ i."""
        seen, out = set(), []
        for f in files:
            k = os.path.normcase(os.path.abspath(f))
            if k not in seen and os.path.isfile(f):
                seen.add(k)
                out.append(os.path.abspath(f))
        self.project = out
        self.proj_i = max(0, min(i, len(out) - 1))
        self._proj_refresh()
        if out and load:
            self.read_excel(out[self.proj_i])

    def _proj_refresh(self):
        tv = self.tv_nav                            # cây điều hướng: các móng của dự án
        if tv.exists("p"):
            tv.delete("p")
        if self.project:
            tv.insert("", "end", "p", text=f"DỰ ÁN ({len(self.project)} MÓNG)", open=True, tags=("root",))
            for k, f in enumerate(self.project):
                tv.insert("p", "end", f"f:{k}", text=f"{'▸' if k == self.proj_i else ' '} {k + 1}. "
                          f"{os.path.splitext(os.path.basename(f))[0]}", tags=("file",))
        if not self.project:
            self._proj_bar.pack_forget()
            self.l_pfile.config(text="")
            return
        self.cb_proj.config(values=[f"{k + 1}. {os.path.basename(f)}" for k, f in enumerate(self.project)])
        self.cb_proj.current(self.proj_i)
        self.l_proj.config(text=f"{self.proj_i + 1}/{len(self.project)}")
        self.l_pfile.config(text=("Dự án: " + os.path.basename(self.project_file)) if self.project_file
                            else "Dự án chưa lưu")
        if not self._proj_bar.winfo_ismapped() and self.v_tab.get():
            self._proj_bar.pack(side="top", fill="x", pady=(5, 0))

    def proj_go(self, i):
        if not self.project:
            return
        i = max(0, min(i, len(self.project) - 1))
        f = self.project[i]
        if not os.path.isfile(f):
            messagebox.showerror(APP_NAME, f"Không tìm thấy file:\n{f}")
            return
        self.proj_i = i
        self._proj_refresh()
        if os.path.abspath(self.xls or "") != f:
            self.read_excel(f)
        self._autosave()

    def close_project(self):
        self._autosave()
        self.project, self.proj_i, self.project_file = [], 0, ""
        self._proj_refresh()

    def export_batch(self):
        BatchDialog(self, self.project or None)

    def pick_excel(self):
        f = filedialog.askopenfilename(title="Chọn file Excel (sheet TONG HOP)",
                                       filetypes=[("Excel", "*.xls *.xlsx *.xlsm"), ("Tất cả", "*.*")],
                                       initialdir=os.path.dirname(self.xls) if self.xls else None)
        if f:
            self.read_excel(f)

    def read_excel(self, path):
        if not path:
            return self.pick_excel()
        try:
            if lmodel.detect(path):                   # file móng 2 loại (2 khối "Móng:" ở sheet TONG HOP)
                mp, warn = lmodel.read_excel(path)
                mp["SONGNGU"] = float(self.p.get("SONGNGU", 0.0) or 0.0)     # chế độ song ngữ giữ theo app
                if lmodel.validate(mp) is None:
                    mp["SCALE"] = batch.saved_scale(path) or lmodel.auto_scale(mp)
                p = lui.fill_params(mp, 0)
            else:
                mp = None
                # nền là thông số mặc định: ô trống trong file mới không giữ giá trị của file trước;
                # chỉ giữ các thông số không có trong Excel (mã số bản vẽ, tuỳ chọn trình bày)
                p, warn = model.read_excel(path, "TONG HOP", model.fresh_params(self.p))
                if model.validate(p) is None:
                    # mở file: tỷ lệ đã chọn tay cho file này (lưu trong .layout.json), không có thì tự chọn
                    p["SCALE"] = batch.saved_scale(path) or model.auto_scale(p)
        except Exception as ex:
            messagebox.showerror(APP_NAME, f"Không đọc được file Excel:\n{ex}")
            return
        self.mp, self.ti = mp, 0
        self.p, self.xls = p, path
        self._bump()
        self.offsets = load_layout(path)
        self.pending = {}
        self._undo.clear()
        self._redo.clear()
        self._fill()
        ap = os.path.abspath(path)
        if self.project and ap in self.project:
            self.proj_i = self.project.index(ap)
            self._proj_refresh()
        msg = f"Đã đọc {os.path.basename(path)}." + ("  Móng 2 loại." if mp else "")
        if warn:
            msg += "  Cảnh báo: " + " ".join(warn)
        self.l_msg.config(text=msg)
        self.preview()

    def pick_frame(self):
        f = filedialog.askopenfilename(title="Chọn file DXF khung tên", filetypes=[("DXF", "*.dxf")])
        if not f:
            return
        try:
            doc, tags = frame.new_output_doc(f, "TKBVTC", self.fields)
        except Exception as ex:
            messagebox.showerror(APP_NAME, f"Không nạp được khung tên:\n{ex}")
            return
        self.frame_path = f
        self._bump()
        self._fill()
        msg = f"Đã nạp khung tên {os.path.basename(f)}."
        if tags:
            msg += " Attribute: " + ", ".join(sorted(tags))
        self.l_msg.config(text=msg)
        self.preview()

    def edit_fields(self):
        FieldsDialog(self)

    def _render(self, p, done, only=None):
        def work():
            try:
                build = lexport.build if "TYPES" in p else export.build
                res = build(p, self.frame_path or None, self.fields, dict(self.offsets))
                res.params = p
                data = export.pdf_bytes(res, only)
                imgs = pdf_images(data)
                if only is not None:          # chỉ dựng lại tờ đang xem, các tờ khác giữ ảnh cũ
                    full = list(self.pages)
                    for k, i in enumerate(sorted(only)):
                        if i < len(full):
                            full[i] = imgs[k]
                    imgs, data = full, None
                self.after(0, lambda: done(res, data, imgs, None))
            except Exception as ex:
                err = (ex, traceback.format_exc())
                sys.stderr.write(err[1])
                self.after(0, lambda: done(None, None, None, err))
        threading.Thread(target=work, daemon=True).start()

    def preview(self, only=None):
        self._job = None
        if self.busy:
            self._job = self.after(400, lambda: self.preview(only))
            return
        p = self._update_info()
        if p is None:
            return
        self.v3d.set_params(p)
        self.busy = True
        self.l_state.config(text="Đang dựng bản vẽ...")
        self.config(cursor="watch")
        v0 = self.ver

        def done(res, data, imgs, err):
            self.busy = False
            self.config(cursor="")
            if err:
                self.l_state.config(text="Lỗi khi dựng bản vẽ")
                messagebox.showerror(APP_NAME, f"{err[0]}\n\n{err[1][-1500:]}")
                return
            self.res, self.pdf, self.pages = res, data, imgs
            # chỉ coi là bản mới nếu dựng đủ các tờ và số liệu không đổi trong lúc dựng
            self.dirty = data is None or self.ver != v0
            self.pending = {}
            if self.l_msg.cget("text").startswith("Đã dịch chuyển"):
                self.l_msg.config(text="")
            self._flow(not self.dirty)
            self._set_pages(len(imgs))
            self._show_page(min(self.page_i, len(imgs) - 1))
            self.l_state.config(text=f"{len(imgs)} tờ A3 - tỷ lệ 1/{res.geo.den}")
        ns = lexport.n_sheets(p) if "TYPES" in p else model.n_sheets(p)
        if only is not None and len(self.pages) != ns:
            only = None
        self._render(p, done, only)

    def _ensure_fresh(self, then):
        if self.busy:                              # đang dựng: chờ xong rồi kiểm tra lại
            self.l_state.config(text="Đang dựng bản vẽ... (chờ để xuất)")
            self.after(300, lambda: self._ensure_fresh(then))
            return
        if self.pdf is not None and not self.dirty:
            return then()
        p = self._update_info()
        if p is None:
            messagebox.showwarning(APP_NAME, self.l_err.cget("text") or "Số liệu chưa hợp lệ.")
            return
        self.busy = True
        self.l_state.config(text="Đang dựng bản vẽ...")
        v0 = self.ver

        def done(res, data, imgs, err):
            self.busy = False
            if err:
                messagebox.showerror(APP_NAME, f"{err[0]}")
                return
            self.res, self.pdf, self.pages = res, data, imgs
            self.dirty = self.ver != v0
            if self.dirty:                         # số liệu đổi trong lúc dựng -> dựng lại
                return self._ensure_fresh(then)
            self.pending = {}
            self._set_pages(len(imgs))
            self._flow(True)
            self._show_page(min(self.page_i, len(imgs) - 1))
            then()
        self._render(p, done)

    def _default_name(self, ext):
        if self.xls:
            return os.path.splitext(os.path.basename(self.xls))[0] + ext
        p = self.mp or self.p
        tn = lmodel.type_name(p) if self.mp else model.type_name(p)
        nm = f"MONG_{tn}_{p.get('COT', '')}_{p.get('GD', '')}".replace(" ", "_").replace("/", "-")
        return nm + ext

    # loại file xuất: (khoá, tên, đuôi tên file mặc định, bộ lọc hộp thoại)
    KINDS = [("pdf", "PDF bản vẽ", ".pdf", ("PDF", "*.pdf")),
             ("dxf", "AutoCAD DXF (kèm mặt bằng 1:1 đơn vị m)", ".dxf", ("AutoCAD DXF", "*.dxf")),
             ("xlsx", "Excel khối lượng", "_KL.xlsx", ("Excel", "*.xlsx")),
             ("ifc", "Mô hình IFC (BIM)", ".ifc", ("IFC", "*.ifc"))]

    def _write(self, kind, f):
        """Ghi 1 loại file từ bản vẽ đã dựng (self.res, self.pdf)."""
        if kind == "xlsx" and self.xls and os.path.abspath(f) == os.path.abspath(self.xls):
            raise OSError("Không được ghi đè lên file Excel đầu vào.")
        self.res.params = getattr(self.res, "params", None) or self.res.geo.p
        batch.write(self.res, kind, f, self.pdf)

    def export_ifc(self):
        def go():
            f = filedialog.asksaveasfilename(title="Xuất mô hình IFC (BIM)", defaultextension=".ifc",
                                             filetypes=[("IFC", "*.ifc")], initialfile=self._default_name(".ifc"),
                                             initialdir=os.path.dirname(self.xls) if self.xls else None)
            if f:
                try:
                    self._write("ifc", f)
                    self.l_msg.config(text=f"Đã xuất IFC: {f}  (mở bằng Revit, Tekla, Navisworks, BIM viewer...)")
                except Exception as ex:
                    messagebox.showerror(APP_NAME, f"Không ghi được file:\n{ex}")
        self._ensure_fresh(go)

    def export_all(self):
        ExportAllDialog(self)

    def _export_many(self, kinds, base):
        """Ghi các loại file đã chọn: base + đuôi (cùng thư mục, cùng tên gốc)."""
        def go():
            ok, bad = [], []
            for k, _, ext, _ in self.KINDS:
                if k not in kinds:
                    continue
                f = base + ext
                try:
                    self._write(k, f)
                    ok.append(os.path.basename(f))
                except Exception as ex:
                    bad.append(f"{os.path.basename(f)}: {ex}")
            self.l_msg.config(text=f"Đã xuất {len(ok)} file vào {os.path.dirname(base)}: " + ", ".join(ok))
            if bad:
                messagebox.showerror(APP_NAME, "Không ghi được:\n" + "\n".join(bad))
        self._ensure_fresh(go)

    def export_pdf(self):
        def go():
            f = filedialog.asksaveasfilename(title="Xuất PDF", defaultextension=".pdf", filetypes=[("PDF", "*.pdf")],
                                             initialfile=self._default_name(".pdf"),
                                             initialdir=os.path.dirname(self.xls) if self.xls else None)
            if f:
                try:
                    with open(f, "wb") as fh:
                        fh.write(self.pdf)
                    self.l_msg.config(text=f"Đã xuất PDF: {f}")
                except OSError as ex:
                    messagebox.showerror(APP_NAME, f"Không ghi được file:\n{ex}")
        self._ensure_fresh(go)

    def export_dxf(self):
        def go():
            f = filedialog.asksaveasfilename(title="Xuất AutoCAD (DXF)", defaultextension=".dxf",
                                             filetypes=[("AutoCAD DXF", "*.dxf")],
                                             initialfile=self._default_name(".dxf"),
                                             initialdir=os.path.dirname(self.xls) if self.xls else None)
            if f:
                try:
                    export.save_dxf(self.res, f)
                    self.l_msg.config(text=f"Đã xuất DXF: {f}  (mở bằng AutoCAD, Save As .dwg nếu cần)")
                except Exception as ex:
                    messagebox.showerror(APP_NAME, f"Không ghi được file:\n{ex}")
        self._ensure_fresh(go)

    def export_xlsx(self):
        def go():
            base = os.path.splitext(self._default_name(".xlsx"))[0] + "_KL.xlsx"
            f = filedialog.asksaveasfilename(title="Xuất Excel khối lượng", defaultextension=".xlsx",
                                             filetypes=[("Excel", "*.xlsx")], initialfile=base,
                                             initialdir=os.path.dirname(self.xls) if self.xls else None)
            if not f:
                return
            try:
                self._write("xlsx", f)
                self.l_msg.config(text=f"Đã xuất Excel khối lượng: {f}")
            except Exception as ex:
                messagebox.showerror(APP_NAME, f"Không ghi được file:\n{ex}")
        self._ensure_fresh(go)

    # ------------------------------------------------------------ xem trước
    def _show_page(self, i):
        if not self.pages:
            return
        self.page_i = max(0, i)
        self.seg_page.select(self.page_i)
        self._redraw()

    def zoom_fit(self):
        self.zoom = None
        self._redraw()

    def zoom_by(self, f, e=None):
        """Phóng to / thu nhỏ; có sự kiện chuột thì giữ nguyên điểm bản vẽ dưới con trỏ.
        Vẽ nhanh (nội suy thô) ngay, vẽ nét đẹp sau khi ngừng lăn chuột."""
        if not self.pages:
            return
        old = self._geom
        if e is not None and old:
            ex, ey = e.x_root - self.pv.winfo_rootx(), e.y_root - self.pv.winfo_rooty()
            cx, cy = self.pv.canvasx(ex), self.pv.canvasy(ey)
            ow, oh = self._zs[1], self._zs[2]
            fu, fv = (cx - old[0]) / ow, (cy - old[1]) / oh
        self.zoom = min(4.0, max(0.1, (self.zoom or self._fit_zoom()) * f))
        self._redraw(paint=False)
        if e is not None and old and self._geom:
            x0, y0, _ = self._geom
            nw, nh = self._zs[1], self._zs[2]
            sw = max(self.pv.winfo_width(), nw + 20)
            sh = max(self.pv.winfo_height(), nh + 20)
            self.pv.xview_moveto(max(0.0, (x0 + fu * nw - ex) / sw))
            self.pv.yview_moveto(max(0.0, (y0 + fv * nh - ey) / sh))
        self._paint(fast=True)
        self._paint_later()

    def _paint_later(self, ms=180):
        if getattr(self, "_pjob", None):
            self.after_cancel(self._pjob)
        self._pjob = self.after(ms, self._paint)

    def _fit_zoom(self):
        im = self.pages[self.page_i]
        w, h = max(50, self.pv.winfo_width() - 20), max(50, self.pv.winfo_height() - 20)
        return min(w / im.width, h / im.height)

    def _redraw(self, paint=True):
        """Bố trí trang trên khung xem (kích thước ảo theo zoom); chỉ dựng ảnh phần đang thấy (_paint)."""
        if not self.pages:
            return
        im = self.pages[self.page_i]
        z = self.zoom or self._fit_zoom()
        w, h = max(1, int(im.width * z)), max(1, int(im.height * z))
        self.pv.delete("all")
        cw, ch = self.pv.winfo_width(), self.pv.winfo_height()
        x0 = max(10, (cw - w) // 2)
        y0 = max(10, (ch - h) // 2)
        self.pv.create_rectangle(x0 + 4, y0 + 4, x0 + w + 4, y0 + h + 4, fill="#4A4A4A", outline="", tags="bg")
        self.pv.create_rectangle(x0, y0, x0 + w, y0 + h, fill="#FFFFFF", outline="#B0B0B0", tags="bg")
        self.pv.configure(scrollregion=(0, 0, max(cw, w + 20), max(ch, h + 20)))
        self._geom = (x0, y0, w / export.PAGE_W)
        self._zs = (z, w, h)
        self._painted = None
        if paint:
            self._paint()
        self._overlay()

    def _paint(self, fast=False):
        """Dựng ảnh vùng nhìn thấy (+ lề nửa khung mỗi phía để kéo không bị trống)."""
        from PIL import Image, ImageTk
        self._pjob = None
        if not self.pages or not self._geom:
            return
        im = self.pages[self.page_i]
        x0, y0, _ = self._geom
        z, w, h = self._zs
        cw, ch = self.pv.winfo_width(), self.pv.winfo_height()
        vx, vy = self.pv.canvasx(0), self.pv.canvasy(0)
        rx0, ry0 = max(x0, int(vx - cw / 2)), max(y0, int(vy - ch / 2))
        rx1, ry1 = min(x0 + w, int(vx + 1.5 * cw)), min(y0 + h, int(vy + 1.5 * ch))
        if rx1 - rx0 < 1 or ry1 - ry0 < 1:
            return
        box = ((rx0 - x0) / z, (ry0 - y0) / z, min(im.width, (rx1 - x0) / z), min(im.height, (ry1 - y0) / z))
        self._zimg = im.resize((rx1 - rx0, ry1 - ry0), Image.BILINEAR if fast else Image.BICUBIC, box=box)
        self._zorg = (rx0, ry0)
        self._tkimg = ImageTk.PhotoImage(self._zimg)
        self.pv.delete("pg")
        self.pv.create_image(rx0, ry0, image=self._tkimg, anchor="nw", tags="pg")
        self.pv.tag_raise("pg", "bg")
        self.pv.tag_raise("ov")
        self._painted = (rx0, ry0, rx1, ry1)

    def _view_covered(self):
        p = getattr(self, "_painted", None)
        if not p:
            return False
        vx, vy = self.pv.canvasx(0), self.pv.canvasy(0)
        cw, ch = self.pv.winfo_width(), self.pv.winfo_height()
        x0, y0, _ = self._geom
        z, w, h = self._zs
        return (p[0] <= max(vx, x0) and p[1] <= max(vy, y0) and p[2] >= min(vx + cw, x0 + w)
                and p[3] >= min(vy + ch, y0 + h))

    def _zcrop(self, x1, y1, x2, y2):
        """Ảnh trang (đã zoom) trong khung toạ độ canvas, lấy thẳng từ ảnh gốc (nền trắng ngoài trang)."""
        from PIL import Image
        im = self.pages[self.page_i]
        gx, gy, _ = self._geom
        z = self._zs[0]
        out = Image.new("RGB", (max(1, int(x2 - x1)), max(1, int(y2 - y1))), "white")
        sx0, sy0 = max(0.0, (x1 - gx) / z), max(0.0, (y1 - gy) / z)
        sx1, sy1 = min(im.width, (x2 - gx) / z), min(im.height, (y2 - gy) / z)
        if sx1 > sx0 and sy1 > sy0:
            px0, py0 = int(gx + sx0 * z - x1), int(gy + sy0 * z - y1)
            part = im.resize((max(1, int((sx1 - sx0) * z)), max(1, int((sy1 - sy0) * z))), Image.BILINEAR,
                             box=(sx0, sy0, sx1, sy1))
            out.paste(part, (px0, py0))
        return out

    # ------------------------------------------------------------ sắp xếp
    def _objs(self):
        res = getattr(self, "res", None)
        if not res or not self.v_arr.get() or self.page_i >= len(res.objs):
            return []
        return res.objs[self.page_i]

    def _pend(self, o):
        """Dịch chuyển chưa dựng lại của đối tượng (cộng cả nhóm chứa nó)."""
        dx = dy = 0.0
        for oid, d in self.pending.items():
            if o.id == oid or o.id.startswith(oid + "."):
                dx += d[0]
                dy += d[1]
        return dx, dy

    def _box_px(self, o):
        x0, y0, s = self._geom
        dx, dy = self._pend(o)
        b = o.bbox
        return (x0 + (b[0] + dx) * s, y0 + (export.PAGE_H - b[3] - dy) * s,
                x0 + (b[2] + dx) * s, y0 + (export.PAGE_H - b[1] - dy) * s)

    def _overlay(self):
        self.pv.delete("ov")
        if not self._geom:
            return
        sel = set(getattr(self, "_sel", []))
        for o in self._objs():
            x1, y1, x2, y2 = self._box_px(o)
            moved = any(o.id == k or o.id.startswith(k + ".") for k in self.pending)
            if o.id in sel:                        # đang chọn (kéo thả / phím mũi tên)
                self.pv.create_rectangle(x1 - 3, y1 - 3, x2 + 3, y2 + 3, outline="#6A1B9A", width=2, tags="ov")
                continue
            if o.kind == "anchor" and o.id.endswith("@k"):        # điểm gãy leader
                cx_, cy_ = (x1 + x2) / 2, (y1 + y2) / 2
                self.pv.create_rectangle(cx_ - 3, cy_ - 3, cx_ + 3, cy_ + 3, outline="#1565c0", width=2, tags="ov")
                continue
            if o.kind == "group":
                self.pv.create_rectangle(x1 - 3, y1 - 3, x2 + 3, y2 + 3, outline="#1565c0", dash=(6, 3), tags="ov")
            elif o.kind == "anchor":
                cx_, cy_ = (x1 + x2) / 2, (y1 + y2) / 2
                self.pv.create_oval(cx_ - 3, cy_ - 3, cx_ + 3, cy_ + 3, outline="#2e7d32", width=2, tags="ov")
            else:
                self.pv.create_rectangle(x1 - 1, y1 - 1, x2 + 1, y2 + 1,
                                         outline="#d32f2f" if moved else "#ef6c00", tags="ov")

    def _pick(self, e):
        if not self._geom:
            return None
        x, y = self.pv.canvasx(e.x), self.pv.canvasy(e.y)
        best = None
        for pref in (("anchor",), ("item", "table"), ("group",)):
            for o in self._objs():
                if o.kind not in pref:
                    continue
                x1, y1, x2, y2 = self._box_px(o)
                pad = 3 if o.kind in ("group", "anchor") else 1
                if x1 - pad <= x <= x2 + pad and y1 - pad <= y <= y2 + pad:
                    a = (x2 - x1) * (y2 - y1)
                    if best is None or a < best[0]:
                        best = (a, o)
            if best:
                return best[1]
        return None

    def _hover(self, e):
        if not self.v_arr.get():
            return
        o = self._pick(e)
        self.l_state.config(text=f"{o.label or o.id}  (kéo / nhấp rồi dùng phím mũi tên để dịch chuyển, Ctrl+nhấp: chọn nhiều, "
                                 f"chuột phải: về mặc định)" if o else "")

    def _press(self, e):
        if not self.v_arr.get():
            self.pv.scan_mark(e.x, e.y)
            self._drag = "pan"
            return
        self.pv.focus_set()                        # nhận phím mũi tên
        o = self._pick(e)
        self._dlast = (0.0, 0.0)
        sel = getattr(self, "_sel", [])
        if e.state & 0x0004:                      # Ctrl + nhấp: thêm / bớt khỏi nhóm chọn
            if o is not None:
                self._sel = [i for i in sel if i != o.id] if o.id in sel else sel + [o.id]
            self._drag = None
            self._overlay()
            return
        if o is None:
            self._drag = None
            if sel:
                self._sel = []
                self._overlay()
            return
        if o.id in sel and len(sel) > 1:
            objs = [ob for ob in self._objs() if ob.id in sel]
        else:
            self._sel = [o.id]
            objs = [o]
        items = []
        from PIL import ImageTk
        self._dragimgs = []
        for ob in objs:
            x1, y1, x2, y2 = self._box_px(ob)
            if ob.kind != "anchor":
                # phần hình của đối tượng đi theo chuột -> thấy kết quả ngay khi kéo
                tki = ImageTk.PhotoImage(self._zcrop(x1 - 2, y1 - 2, x2 + 3, y2 + 3))
                self._dragimgs.append(tki)
                self.pv.create_rectangle(x1 - 2, y1 - 2, x2 + 3, y2 + 3, fill="white", outline="", tags="ov")
                items.append(self.pv.create_image(x1 - 2, y1 - 2, image=tki, anchor="nw", tags="ov"))
            items.append(self.pv.create_rectangle(x1, y1, x2, y2, outline="#d32f2f", width=2, dash=(4, 2),
                                                  tags="ov"))
        self._drag = (objs, self.pv.canvasx(e.x), self.pv.canvasy(e.y), items)

    def _motion(self, e):
        if self._drag == "pan":
            self.pv.scan_dragto(e.x, e.y, gain=1)
            if not self._view_covered():
                self._paint(fast=True)
            return
        if not self._drag:
            return
        objs, sx, sy, items = self._drag
        dx, dy = self.pv.canvasx(e.x) - sx, self.pv.canvasy(e.y) - sy
        last = getattr(self, "_dlast", (0.0, 0.0))
        for it in items:                          # nền trắng (không có trong items) đứng yên che chỗ cũ
            self.pv.move(it, dx - last[0], dy - last[1])
        self._dlast = (dx, dy)

    def _release(self, e):
        d = self._drag
        self._drag = None
        if d == "pan":
            self._paint_later(60)
            return
        if not d:
            return
        objs, sx, sy, items = d
        self._dlast = (0.0, 0.0)
        s = self._geom[2]
        dx = (self.pv.canvasx(e.x) - sx) / s
        dy = -(self.pv.canvasy(e.y) - sy) / s
        if abs(dx) < 0.2 and abs(dy) < 0.2:
            self._overlay()
            return
        self._move_many(self._top_ids([o.id for o in objs]), dx, dy)

    @staticmethod
    def _top_ids(ids):
        """Bỏ đối tượng con khi đã chọn cả đối tượng cha (tránh dịch 2 lần)."""
        return [i for i in ids if not any(i != j and (i.startswith(j + ".") or i.startswith(j + "@")) for j in ids)]

    def _key_move(self, e, ux, uy):
        if not self.v_arr.get() or not getattr(self, "_sel", []) or not self._geom:
            return None
        step = 5.0 if e.state & 0x0001 else 1.0
        ids = self._top_ids(list(self._sel))
        if self._kjob is None:
            self._snap()
        else:
            self.after_cancel(self._kjob)
        for oid in ids:
            cur = self.offsets.get(oid, [0.0, 0.0])
            self.offsets[oid] = [round(cur[0] + ux * step, 2), round(cur[1] + uy * step, 2)]
            pd = self.pending.get(oid, [0.0, 0.0])
            self.pending[oid] = [pd[0] + ux * step, pd[1] + uy * step]
        self._overlay()
        self._kjob = self.after(450, self._key_done)
        return "break"

    def _key_done(self):
        self._kjob = None
        self._layout_changed()

    def _snap(self):
        """Lưu trạng thái sắp xếp trước khi thay đổi (cho Ctrl+Z)."""
        self._undo.append(copy.deepcopy(self.offsets))
        del self._undo[:-100]
        self._redo.clear()

    def _undo_redo(self, back):
        if not self.v_arr.get():
            return
        src, dst = (self._undo, self._redo) if back else (self._redo, self._undo)
        if not src:
            return
        dst.append(copy.deepcopy(self.offsets))
        self.offsets = src.pop()
        self.pending = {}
        self._bump()
        save_layout(self.xls, self.offsets)
        self.l_msg.config(text="Đã hoàn tác." if back else "Đã làm lại.")
        self.preview()

    def _move(self, oid, dx, dy):
        self._move_many([oid], dx, dy)

    def _move_many(self, ids, dx, dy):
        self._snap()                               # 1 lần hoàn tác cho cả nhóm
        for oid in ids:
            cur = self.offsets.get(oid, [0.0, 0.0])
            self.offsets[oid] = [round(cur[0] + dx, 2), round(cur[1] + dy, 2)]
            pd = self.pending.get(oid, [0.0, 0.0])
            self.pending[oid] = [pd[0] + dx, pd[1] + dy]
        self._layout_changed()

    def _layout_changed(self):
        """Dịch chuyển: dựng lại ngay tờ đang xem (phần đã kéo vẫn hiện ở vị trí mới trong lúc chờ)."""
        self._bump()
        save_layout(self.xls, self.offsets)
        self.preview(only={self.page_i})

    def _context(self, e):
        if not self.v_arr.get():
            return
        o = self._pick(e)
        m = tk.Menu(self, tearoff=0)
        if o is not None:
            m.add_command(label=f"Về vị trí mặc định: {o.label or o.id}", command=lambda: self._reset([o.id]))
        sheet = f"s{self.page_i + 1}."
        m.add_command(label="Về vị trí mặc định cả tờ",
                      command=lambda: self._reset([k for k in self.offsets if k.startswith(sheet)]))
        m.tk_popup(e.x_root, e.y_root)

    def _reset(self, ids):
        if any(any(k == i or k.startswith(i + ".") for i in ids) for k in self.offsets):
            self._snap()
        changed = False
        for k in list(self.offsets):
            if any(k == i or k.startswith(i + ".") for i in ids):
                del self.offsets[k]
                changed = True
        if changed:
            self.pending = {k: v for k, v in self.pending.items() if k not in ids}
            self._layout_changed()

    def _guard(self):
        """Dòng tác giả phải luôn hiển thị đúng."""
        try:
            if self._cr.cget("text") != _meta.credit() or not self._cr.winfo_ismapped():
                self._cr.config(text=_meta.credit())
                self._cr.pack(side="left", before=self._cr.master.winfo_children()[0])
        except Exception:
            self.destroy()
            return
        self.after(5000, self._guard)

    def on_close(self):
        try:
            p = self._collect()
        except ValueError:
            p = self.mp or self.p
        mp = None
        if self.mp:
            mp, p = p, lui.fill_params(p, 0)
            p = {k: v for k, v in p.items() if k in model.default_params()}
        self._autosave()
        save_settings({"xls": self.xls, "frame": self.frame_path, "fields": self.fields,
                       "auto": self.v_auto.get(), "params": p, "mixed": mp,
                       "ui": {"nav": self.v_nav.get(), "table": self.v_tab.get()},
                       "export_all": self.st.get("export_all"), "batch": self.st.get("batch"),
                       "project": {"files": self.project, "i": self.proj_i, "file": self.project_file}, "qty": self.st.get("qty")})
        self.destroy()


def pdf_images(data, dpi=150):
    import pymupdf
    from PIL import Image
    out = []
    with pymupdf.open("pdf", data) as d:
        for pg in d:
            pix = pg.get_pixmap(dpi=dpi)
            out.append(Image.frombytes("RGB", (pix.width, pix.height), pix.samples))
    return out


class BatchDialog(tk.Toplevel):
    """Thư mục dự án: danh sách file Excel, mở từng file, xuất bản vẽ / file đồng loạt (chạy nền)."""

    def __init__(self, app: App, files=None):
        super().__init__(app)
        self.app = app
        self.fixed = list(files) if files else None          # dự án: danh sách file cố định (không quét thư mục)
        self.title("Dự án" if self.fixed else "Thư mục dự án")
        self.transient(app)
        self.geometry("880x600")
        self.minsize(640, 420)
        cfg = app.st.get("batch") or {}
        f = ttk.Frame(self, padding=10)
        f.pack(fill="both", expand=True)
        f.columnconfigure(1, weight=1)
        f.rowconfigure(2, weight=1)
        d0 = cfg.get("dir") or (os.path.dirname(app.xls) if app.xls else "")
        self.v_dir = tk.StringVar(value=d0)
        self.v_sub = tk.BooleanVar(value=bool(cfg.get("sub")))
        bar = ttk.Frame(f)
        bar.grid(row=1, column=0, columnspan=3, sticky="we", pady=(6, 4))
        if self.fixed:
            pf = os.path.basename(app.project_file) if app.project_file else "chưa lưu"
            ttk.Label(f, text=f"Dự án ({pf}): {len(self.fixed)} móng - thư mục gốc: {self.root()}").grid(
                row=0, column=0, columnspan=3, sticky="w")
        else:
            ttk.Label(f, text="Thư mục dự án").grid(row=0, column=0, sticky="w")
            ttk.Entry(f, textvariable=self.v_dir).grid(row=0, column=1, sticky="we", padx=4)
            ttk.Button(f, text="Chọn...", command=self.pick_dir).grid(row=0, column=2)
            ttk.Checkbutton(bar, text="Gồm thư mục con", variable=self.v_sub, command=self.scan).pack(side="left")
            ttk.Button(bar, text="⟳ Tải lại danh sách", command=self.scan).pack(side="left", padx=6)
        ttk.Button(bar, text="Chọn tất cả", command=lambda: self.tv.selection_set(self.tv.get_children())).pack(
            side="left")
        ttk.Button(bar, text="Bỏ chọn", command=lambda: self.tv.selection_set(())).pack(side="left", padx=4)
        if not self.fixed:
            ttk.Button(bar, text="Mở file đang chọn", command=self.open_sel).pack(side="left", padx=(4, 0))
            ttk.Button(bar, text="Nhập các file đang chọn vào dự án", command=self.to_project).pack(side="left", padx=4)
        # đổi vị trí (thứ tự móng, thứ tự dòng trong bảng khối lượng tổng hợp)
        for t, d in (("▼", 1), ("▲", -1)):
            b = ttk.Button(bar, text=t, width=3, command=lambda d=d: self.move(d))
            b.pack(side="right", padx=(0, 4))
            Tip(b, "Đổi vị trí", "Đưa các móng đang chọn " + ("xuống" if d > 0 else "lên") + " 1 vị trí"
                + (" (thứ tự trong dự án)." if self.fixed else "."))
        cols = ("sl", "loai", "tt")
        self.tv = ttk.Treeview(f, columns=cols, selectmode="extended")
        self.tv.heading("#0", text="File Excel (nhấp đúp: mở; nhấp đúp cột SL: nhập số lượng)")
        self.tv.heading("sl", text="SL")
        self.tv.column("sl", width=50, stretch=False, anchor="center")
        self.tv.heading("loai", text="Loại")
        self.tv.heading("tt", text="Trạng thái")
        self.tv.column("#0", width=420)
        self.tv.column("loai", width=110, stretch=False)
        self.tv.column("tt", width=300)
        self.tv.grid(row=2, column=0, columnspan=3, sticky="nsew")
        sb = ttk.Scrollbar(f, orient="vertical", command=self.tv.yview)
        sb.grid(row=2, column=3, sticky="ns")
        self.tv.configure(yscrollcommand=sb.set)
        self.tv.bind("<Double-1>", self._dbl)
        kf = ttk.LabelFrame(f, text="Loại file xuất", padding=6)
        kf.grid(row=3, column=0, columnspan=3, sticky="we", pady=(8, 4))
        sel = cfg.get("kinds") or app.st.get("export_all") or [k for k, *_ in batch.KINDS]
        self.v_k = {}
        for i, (k, lbl, ext) in enumerate(batch.KINDS):
            v = tk.BooleanVar(value=k in sel)
            ttk.Checkbutton(kf, text=f"{lbl} (*{ext})", variable=v).grid(row=i // 2, column=i % 2, sticky="w",
                                                                         padx=(0, 20))
            self.v_k[k] = v
        self.sum_key = "sum_p" if self.fixed else "sum"                 # nhớ riêng: dự án (mặc định bật) / thư mục
        self.v_sum = tk.BooleanVar(value=cfg.get(self.sum_key, bool(self.fixed)))
        ttk.Checkbutton(kf, text=f"Khối lượng tổng hợp phần móng - cả dự án, theo số lượng SL ({batch.SUMMARY_NAME})",
                        variable=self.v_sum).grid(row=2, column=0, columnspan=2, sticky="w")
        ttk.Label(f, text="Thư mục xuất").grid(row=4, column=0, sticky="w")
        self.v_out = tk.StringVar(value=cfg.get("out") or "")
        ttk.Entry(f, textvariable=self.v_out).grid(row=4, column=1, sticky="we", padx=4)
        ttk.Button(f, text="Chọn...", command=self.pick_out).grid(row=4, column=2)
        ttk.Label(f, text="(để trống = thư mục con XUAT trong thư mục dự án / thư mục gốc của dự án; tên file = tên file Excel; dùng khung "
                          "tên, cấu hình khung và vị trí đã sắp xếp của từng file như khi mở trong app)",
                  wraplength=820, justify="left", foreground=P["muted"]).grid(row=5, column=0, columnspan=3, sticky="w")
        bot = ttk.Frame(f)
        bot.grid(row=6, column=0, columnspan=3, sticky="we", pady=(8, 0))
        self.pb = ttk.Progressbar(bot, mode="determinate")
        self.pb.pack(side="left", fill="x", expand=True)
        self.b_run = ttk.Button(bot, text="Xuất đồng loạt", command=self.run, style="Primary.TButton")
        self.b_run.pack(side="left", padx=6)
        self.b_stop = ttk.Button(bot, text="Dừng", command=self.stop, state="disabled")
        self.b_stop.pack(side="left")
        ttk.Button(bot, text="Đóng", command=self.close).pack(side="left", padx=(6, 0))
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.files, self._stop, self._q, self._busy = [], False, None, False
        self.scan()

    def _save(self):
        if self.fixed:                                     # dự án: chỉ nhớ loại file, thư mục xuất
            b = dict(self.app.st.get("batch") or {})
            b.update({"out": self.v_out.get().strip(), "kinds": [k for k, v in self.v_k.items() if v.get()],
                      self.sum_key: self.v_sum.get()})
            self.app.st["batch"] = b
            return
        b = dict(self.app.st.get("batch") or {})
        b.update({"dir": self.v_dir.get().strip(), "sub": self.v_sub.get(), self.sum_key: self.v_sum.get(),
                  "out": self.v_out.get().strip(), "kinds": [k for k, v in self.v_k.items() if v.get()]})
        self.app.st["batch"] = b

    def pick_dir(self):
        d = filedialog.askdirectory(parent=self, title="Chọn thư mục dự án", initialdir=self.v_dir.get() or None)
        if d:
            self.v_dir.set(d)
            self.scan()

    def pick_out(self):
        d = filedialog.askdirectory(parent=self, title="Chọn thư mục xuất",
                                    initialdir=self.v_out.get() or self.v_dir.get() or None)
        if d:
            self.v_out.set(d)

    def root(self):
        """Thư mục gốc: thư mục dự án, hoặc thư mục chung của các file trong dự án."""
        if self.fixed:
            try:
                return os.path.commonpath([os.path.dirname(os.path.abspath(f)) for f in self.fixed])
            except ValueError:                             # khác ổ đĩa
                return os.path.dirname(os.path.abspath(self.fixed[0]))
        return self.v_dir.get().strip()

    def qty(self, f):
        return int((self.app.st.get("qty") or {}).get(os.path.abspath(f), 1))

    def _dbl(self, e):
        iid, col = self.tv.identify_row(e.y), self.tv.identify_column(e.x)
        if iid and col == "#1":                              # cột SL: nhập số lượng ngay tại bảng
            self._edit_qty(iid)
        else:
            self.open_sel()
        return "break"

    def _edit_qty(self, iid):
        bb = self.tv.bbox(iid, "#1")
        if not bb:
            return
        ent = ttk.Entry(self.tv, justify="center")
        ent.place(x=bb[0], y=bb[1], width=bb[2], height=bb[3])
        ent.insert(0, str(self.tv.set(iid, "sl")))
        ent.select_range(0, "end")
        ent.focus_set()
        done = {"v": False}

        def commit(e=None):
            if done["v"]:
                return
            done["v"] = True
            txt = ent.get().strip()
            ent.destroy()
            try:
                q = int(float(txt.replace(",", ".")))
                if q < 0:
                    raise ValueError
            except ValueError:
                messagebox.showerror(APP_NAME, "Số lượng phải là số nguyên >= 0.", parent=self)
                return
            self.app.st.setdefault("qty", {})[os.path.abspath(self.files[int(iid)])] = q
            self.tv.set(iid, "sl", q)
            if self.fixed:
                self.app._autosave()

        def cancel(e=None):
            done["v"] = True
            ent.destroy()
        ent.bind("<Return>", commit)
        ent.bind("<KP_Enter>", commit)
        ent.bind("<FocusOut>", commit)
        ent.bind("<Escape>", cancel)

    def move(self, d):
        """Đưa các dòng đang chọn lên (d = -1) / xuống (d = 1) 1 vị trí. Dự án: đổi thứ tự trong dự án (lưu theo)."""
        if self._busy:
            return
        idx = sorted(int(i) for i in self.tv.selection())
        if not idx:
            return
        fs, sel = list(self.files), set(idx)
        order = range(len(fs)) if d < 0 else range(len(fs) - 1, -1, -1)
        for i in order:
            j = i + d
            if i in sel and 0 <= j < len(fs) and j not in sel:
                fs[i], fs[j] = fs[j], fs[i]
                sel = (sel - {i}) | {j}
        keep = [fs[i] for i in sel]
        if self.fixed:
            a = self.app
            cur = a.project[a.proj_i] if a.project else None
            a.project = fs + [f for f in a.project if f not in fs]
            a.proj_i = a.project.index(cur) if cur in a.project else 0
            a._proj_refresh()
            a._autosave()
            self.fixed = list(a.project)
        self.files = fs
        self._fill_tree(keep)

    def to_project(self):
        s = self.tv.selection()
        if s and not self._busy:
            self._save()
            self.app.project_file = ""
            self.app.set_project([self.files[int(i)] for i in s])
            self.destroy()

    def scan(self):
        if self._busy:
            return
        d = self.root()
        if self.fixed:
            self.files = [f for f in self.fixed if os.path.isfile(f)]
        else:
            self.files = batch.find_excel(d, self.v_sub.get()) if d and os.path.isdir(d) else []
        self._fill_tree(None)

    def _fill_tree(self, selected):
        """Dựng lại bảng theo self.files; selected: danh sách file đang chọn (None = chọn tất cả)."""
        d = self.root()
        self.tv.delete(*self.tv.get_children())
        for i, f in enumerate(self.files):
            try:
                kind = "Móng 2 loại" if lmodel.detect(f) else "4 trụ"
            except Exception:
                kind = "?"
            self.tv.insert("", "end", iid=str(i), text=os.path.relpath(f, d), values=(self.qty(f), kind, ""))
        kids = self.tv.get_children()
        self.tv.selection_set(kids if selected is None else [str(i) for i, f in enumerate(self.files) if f in selected])
        self.pb.configure(value=0, maximum=max(1, len(self.files)))

    def open_sel(self):
        s = self.tv.selection()
        if s and not self._busy:
            self._save()
            f = self.files[int(s[0])]
            if self.fixed and f in self.app.project:
                self.app.proj_go(self.app.project.index(f))
            else:
                self.app.read_excel(f)

    def stop(self):
        self._stop = True

    def close(self):
        if self._busy:
            self._stop = True
            return
        self._save()
        self.destroy()

    def run(self):
        sel = [int(i) for i in self.tv.selection()]
        kinds = [k for k, v in self.v_k.items() if v.get()]
        d = self.root()
        do_sum = self.v_sum.get()
        if not sel or not (kinds or do_sum):
            messagebox.showwarning(APP_NAME, "Chọn ít nhất 1 file Excel và 1 loại file xuất.", parent=self)
            return
        out = self.v_out.get().strip() or os.path.join(d, "XUAT")
        self._save()
        self._q = queue.Queue()
        self._stop, self._busy = False, True
        self.b_run.configure(state="disabled")
        self.b_stop.configure(state="normal")
        self.pb.configure(value=0, maximum=len(sel))
        a = self.app
        job = [(i, self.files[i], load_layout(self.files[i])) for i in sorted(sel)]
        qty = {i: self.qty(self.files[i]) for i in sel}
        args = (a.frame_path or None, copy.deepcopy(a.fields), dict(a.p))

        def work():
            ok, rows = 0, []
            for n, (i, f, offs) in enumerate(job):
                if self._stop:
                    self._q.put(("row", i, "Đã dừng"))
                    continue
                self._q.put(("row", i, "Đang xuất..."))
                try:
                    sub = os.path.relpath(os.path.dirname(f), d)
                    res = batch.export_file(f, os.path.normpath(os.path.join(out, sub)), kinds, args[0], args[1],
                                            offs, args[2])
                    if do_sum:
                        rows.append((qty[i], batch.summary_row(res.data)))
                    msg = f"Xong {len(res)} file" + (" + khối lượng" if do_sum else "") + \
                        (f" - cảnh báo: {' '.join(res.warn)[:120]}" if res.warn else "")
                    ok += 1
                except Exception as ex:
                    msg = f"LỖI: {ex}"
                self._q.put(("row", i, msg))
                self._q.put(("prog", n + 1))
            extra = ""
            if do_sum and rows and not self._stop:
                try:
                    os.makedirs(out, exist_ok=True)
                    fs = os.path.join(out, batch.SUMMARY_NAME)
                    batch.write_summary(rows, fs)
                    extra = f"\nKhối lượng tổng hợp: {fs}"
                except Exception as ex:
                    extra = f"\nKHÔNG ghi được khối lượng tổng hợp: {ex}"
            self._q.put(("end", ok, len(job), out + extra))
        threading.Thread(target=work, daemon=True).start()
        self.after(100, self._poll)

    def _poll(self):
        try:
            while True:
                m = self._q.get_nowait()
                if m[0] == "row":
                    self.tv.set(str(m[1]), "tt", m[2])
                    self.tv.see(str(m[1]))
                elif m[0] == "prog":
                    self.pb.configure(value=m[1])
                else:
                    self._busy = False
                    self.b_run.configure(state="normal")
                    self.b_stop.configure(state="disabled")
                    self.app.l_msg.config(text=f"Xuất đồng loạt: {m[1]}/{m[2]} file Excel thành công -> {m[3]}")
                    messagebox.showinfo(APP_NAME, f"Đã xuất {m[1]}/{m[2]} file Excel.\nThư mục: {m[3]}", parent=self)
                    return
        except queue.Empty:
            pass
        self.after(150, self._poll)


class ExportAllDialog(tk.Toplevel):
    """Xuất nhiều loại file 1 lần: chọn loại (mặc định tất cả) + tên file gốc."""

    def __init__(self, app: App):
        super().__init__(app)
        self.app = app
        self.title("Xuất tất cả")
        self.transient(app)
        self.resizable(False, False)
        f = ttk.Frame(self, padding=12)
        f.pack(fill="both")
        ttk.Label(f, text="Chọn loại file cần xuất (cùng thư mục, cùng tên gốc):").grid(row=0, column=0, columnspan=3,
                                                                                         sticky="w", pady=(0, 6))
        sel = app.st.get("export_all") or [k for k, *_ in App.KINDS]
        self.v = {}
        for i, (k, lbl, ext, _) in enumerate(App.KINDS):
            var = tk.BooleanVar(value=k in sel)
            ttk.Checkbutton(f, text=f"{lbl}  (*{ext})", variable=var).grid(row=i + 1, column=0, columnspan=3, sticky="w")
            self.v[k] = var
        r = len(App.KINDS) + 1
        ttk.Label(f, text="Tên file gốc").grid(row=r, column=0, sticky="w", pady=(10, 0))
        d = os.path.dirname(app.xls) if app.xls else os.path.expanduser("~")
        self.v_base = tk.StringVar(value=os.path.join(d, os.path.splitext(app._default_name(".pdf"))[0]))
        ttk.Entry(f, textvariable=self.v_base, width=56).grid(row=r + 1, column=0, columnspan=2, sticky="we")
        ttk.Button(f, text="Chọn...", command=self.pick).grid(row=r + 1, column=2, padx=(4, 0))
        bf = ttk.Frame(f)
        bf.grid(row=r + 2, column=0, columnspan=3, sticky="e", pady=(12, 0))
        ttk.Button(bf, text="Chọn tất cả", command=lambda: [v.set(True) for v in self.v.values()]).pack(side="left")
        ttk.Button(bf, text="Xuất", command=self.ok, style="Primary.TButton").pack(side="left", padx=6)
        ttk.Button(bf, text="Huỷ", command=self.destroy).pack(side="left")

    def pick(self):
        cur = self.v_base.get()
        f = filedialog.asksaveasfilename(parent=self, title="Tên file gốc (không cần đuôi)",
                                         initialdir=os.path.dirname(cur), initialfile=os.path.basename(cur))
        if f:
            self.v_base.set(os.path.splitext(f)[0] if f.lower().endswith((".pdf", ".dxf", ".xlsx", ".ifc")) else f)

    def ok(self):
        kinds = [k for k, v in self.v.items() if v.get()]
        base = self.v_base.get().strip()
        if not kinds or not base:
            messagebox.showwarning(APP_NAME, "Chọn ít nhất 1 loại file và tên file gốc.", parent=self)
            return
        if not os.path.isdir(os.path.dirname(os.path.abspath(base))):
            messagebox.showerror(APP_NAME, "Thư mục không tồn tại.", parent=self)
            return
        self.app.st["export_all"] = kinds
        self.destroy()
        self.app._export_many(kinds, base)


class FieldsDialog(tk.Toplevel):
    """Chỉnh vị trí các ô điền trong khung tên (toạ độ mm trong khung)."""

    COLS = [("x", 8), ("y", 8), ("h", 6), ("align", 6), ("wmax", 7)]

    def __init__(self, app: App):
        super().__init__(app)
        self.app = app
        self.title("Cấu hình khung tên")
        self.transient(app)
        self.resizable(False, False)
        f = ttk.Frame(self, padding=10)
        f.pack(fill="both")
        ttk.Label(f, text="Toạ độ (mm) tính từ góc dưới trái khung. align: L trái, C giữa (đường cơ sở), "
                          "MC giữa, R phải.\nNếu khung có attribute (TENBV, TYLE, TO, MASO...), app điền vào "
                          "attribute và bỏ qua ô tương ứng.", wraplength=560, justify="left").grid(
            row=0, column=0, columnspan=8, sticky="w", pady=(0, 8))
        ttk.Label(f, text="Ô thông tin").grid(row=1, column=0, sticky="w")
        for j, (c, _) in enumerate(self.COLS):
            ttk.Label(f, text=c).grid(row=1, column=j + 1)
        ttk.Label(f, text="đậm").grid(row=1, column=len(self.COLS) + 1)
        self.v = {}
        for i, (k, lbl) in enumerate(frame.FIELD_LABELS.items()):
            cfg = app.fields.get(k, frame.DEFAULT_FIELDS[k])
            ttk.Label(f, text=lbl).grid(row=i + 2, column=0, sticky="w", padx=(0, 8))
            for j, (c, w) in enumerate(self.COLS):
                var = tk.StringVar(value=str(cfg.get(c, "")))
                ttk.Entry(f, textvariable=var, width=w).grid(row=i + 2, column=j + 1, padx=2, pady=1)
                self.v[(k, c)] = var
            bv = tk.BooleanVar(value=bool(cfg.get("bold")))
            ttk.Checkbutton(f, variable=bv).grid(row=i + 2, column=len(self.COLS) + 1)
            self.v[(k, "bold")] = bv
        # logo: file ảnh + ô đặt (khung có logo OLE nhưng file DXF không lưu dữ liệu ảnh)
        lg = frame.logo_cfg(app.fields)
        r0 = len(frame.FIELD_LABELS) + 2
        ttk.Separator(f).grid(row=r0, column=0, columnspan=8, sticky="ew", pady=(8, 4))
        ttk.Label(f, text="Logo (ảnh PNG/JPG; \"Logo SEIAC\" = logo kèm chương trình) - dùng khi file khung DXF không "
                          "lưu ảnh logo; để trống = tự dùng logo SEIAC khi khung có chỗ logo bị mất ảnh",
                  wraplength=560, justify="left").grid(row=r0 + 1, column=0, columnspan=8, sticky="w")
        self.v_logo = tk.StringVar(value=lg.get("file") or "")
        ttk.Entry(f, textvariable=self.v_logo, width=48).grid(row=r0 + 2, column=0, columnspan=5, sticky="w")
        ttk.Button(f, text="Chọn...", command=self.pick_logo).grid(row=r0 + 2, column=5, sticky="w")
        ttk.Button(f, text="Logo SEIAC", command=lambda: self.v_logo.set(frame.LOGO_BUILTIN)).grid(
            row=r0 + 2, column=6, columnspan=2, sticky="w")
        ttk.Label(f, text="Ô đặt logo x0, y0, x1, y1 (mm)").grid(row=r0 + 3, column=0, sticky="w")
        self.v_rect = []
        for j, val in enumerate(lg["rect"]):
            var = tk.StringVar(value=f"{float(val):g}")
            ttk.Entry(f, textvariable=var, width=8).grid(row=r0 + 3, column=j + 1, padx=2, pady=1)
            self.v_rect.append(var)
        bf = ttk.Frame(f)
        bf.grid(row=20, column=0, columnspan=8, sticky="e", pady=(10, 0))
        ttk.Button(bf, text="Mặc định", command=self.reset).pack(side="left")
        ttk.Button(bf, text="Lưu", command=self.ok).pack(side="left", padx=6)
        ttk.Button(bf, text="Huỷ", command=self.destroy).pack(side="left")

    def pick_logo(self):
        f = filedialog.askopenfilename(parent=self, title="Chọn ảnh logo",
                                       filetypes=[("Ảnh", "*.png *.jpg *.jpeg *.bmp"), ("Tất cả", "*.*")])
        if f:
            self.v_logo.set(f)

    def reset(self):
        for (k, c), var in self.v.items():
            var.set(frame.DEFAULT_FIELDS[k].get(c, "") if c != "bold" else bool(frame.DEFAULT_FIELDS[k].get("bold")))
        for var, val in zip(self.v_rect, frame.DEFAULT_LOGO["rect"]):
            var.set(f"{val:g}")

    def ok(self):
        out = copy.deepcopy(self.app.fields)
        try:
            for (k, c), var in self.v.items():
                cfg = out.setdefault(k, copy.deepcopy(frame.DEFAULT_FIELDS[k]))
                if c == "bold":
                    cfg[c] = bool(var.get())
                elif c == "align":
                    cfg[c] = var.get().strip().upper() or "L"
                else:
                    cfg[c] = float(var.get().replace(",", "."))
            out["LOGO"] = {"file": self.v_logo.get().strip(),
                           "rect": [float(v.get().replace(",", ".")) for v in self.v_rect]}
        except ValueError:
            messagebox.showerror(APP_NAME, "Toạ độ / chiều cao phải là số.", parent=self)
            return
        if out["LOGO"]["file"] and not frame.logo_png(out):
            messagebox.showerror(APP_NAME, "Không đọc được file ảnh logo.", parent=self)
            return
        self.app.fields = out
        self.app._bump()
        self.destroy()
        self.app.dirty = True
        self.app.preview()


def main():
    try:
        ok = _meta.check(cad._SIG)
    except Exception:
        ok = False
    if not ok:
        r = tk.Tk()
        r.withdraw()
        messagebox.showerror(APP_NAME, "Tệp chương trình đã bị thay đổi, không thể chạy.")
        return
    cad.init_fonts()
    app = App()
    app.after(1500, app._guard)
    app.mainloop()


if __name__ == "__main__":
    main()
