# -*- coding: utf-8 -*-
"""
数字图像处理系统
作者：葛飞越
学校：曲阜师范大学
专业：计算机科学与技术（计科）
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
import cv2
import numpy as np
from PIL import Image, ImageTk
import os

# ==================== 个人信息 ====================
AUTHOR = "葛飞越"
SCHOOL = "曲阜师范大学"
MAJOR  = "计算机科学与技术4班"
APP_TITLE = f"数字图像处理系统 — {AUTHOR} | {SCHOOL} {MAJOR}"

# ==================== 全局字体 ====================
FONT_FAMILY = "微软雅黑"
FONT_MENU   = (FONT_FAMILY, 12)
FONT_BTN    = (FONT_FAMILY, 11)
FONT_STATUS = (FONT_FAMILY, 11)
FONT_DIALOG = (FONT_FAMILY, 11)
FONT_TITLE  = (FONT_FAMILY, 36, "bold")
FONT_SUB    = (FONT_FAMILY, 16)
FONT_HINT   = (FONT_FAMILY, 13)


class ParamDialog(tk.Toplevel):
    """通用参数输入对话框（大字体版）"""

    def __init__(self, parent, title, params):
        super().__init__(parent)
        self.title(title)
        self.resizable(False, False)
        self.params = params
        self.result = None
        self.entries = {}

        frame = ttk.Frame(self, padding=15)
        frame.pack(fill="both", expand=True)

        for i, p in enumerate(self.params):
            name, label, default, ptype = p[0], p[1], p[2], p[3]
            ttk.Label(frame, text=label, font=FONT_DIALOG).grid(
                row=i, column=0, sticky="w", padx=8, pady=6)
            if ptype == "combo":
                var = tk.StringVar(value=default)
                w = ttk.Combobox(frame, textvariable=var, values=p[4],
                                 state="readonly", width=18, font=FONT_DIALOG)
                w.grid(row=i, column=1, padx=8, pady=6)
                self.entries[name] = var
            else:
                var = tk.StringVar(value=str(default))
                w = ttk.Entry(frame, textvariable=var, width=20, font=FONT_DIALOG)
                w.grid(row=i, column=1, padx=8, pady=6)
                self.entries[name] = var

        btn_frame = ttk.Frame(frame)
        btn_frame.grid(row=len(self.params), column=0, columnspan=2, pady=12)
        ttk.Button(btn_frame, text="确定", command=self._ok, width=8).pack(side="left", padx=10)
        ttk.Button(btn_frame, text="取消", command=self._cancel, width=8).pack(side="left", padx=10)

        self.transient(parent)
        self.grab_set()
        self.protocol("WM_DELETE_WINDOW", self._cancel)
        # 居中显示
        self.update_idletasks()
        w = self.winfo_width()
        h = self.winfo_height()
        x = parent.winfo_x() + (parent.winfo_width() - w) // 2
        y = parent.winfo_y() + (parent.winfo_height() - h) // 2
        self.geometry(f"+{x}+{y}")
        self.wait_window()

    def _ok(self):
        self.result = {}
        for p in self.params:
            name, ptype = p[0], p[3]
            val = self.entries[name].get()
            try:
                if ptype == "int":
                    self.result[name] = int(val)
                elif ptype == "float":
                    self.result[name] = float(val)
                else:
                    self.result[name] = val
            except ValueError:
                messagebox.showerror("输入错误", f"请输入有效的{'整数' if ptype == 'int' else '数值'}")
                return
        self.destroy()

    def _cancel(self):
        self.result = None
        self.destroy()


class ImageProcessor:
    """主应用程序"""

    def __init__(self):
        self.root = tk.Tk()
        self.root.title(APP_TITLE)
        self.root.geometry("1280x800")
        self.root.minsize(960, 640)

        self.original = None
        self.current = None
        self.file_path = None
        self.history = []

        self._setup_style()
        self._setup_menu()
        self._setup_ui()
        self.root.after(100, self._show_welcome)
        self.root.mainloop()

    # ==================== 界面设置 ====================

    def _setup_style(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TButton", font=FONT_BTN, padding=4)
        style.configure("TLabel", font=FONT_DIALOG, padding=2)
        style.configure("TEntry", font=FONT_DIALOG)
        style.configure("TCombobox", font=FONT_DIALOG)

    def _setup_menu(self):
        menubar = tk.Menu(self.root, font=FONT_MENU)

        # ---- 文件 ----
        file_menu = tk.Menu(menubar, tearoff=0, font=FONT_MENU)
        file_menu.add_command(label="打开图像 (Ctrl+O)", command=self.file_open)
        file_menu.add_command(label="保存图像 (Ctrl+S)", command=self.file_save)
        file_menu.add_separator()
        file_menu.add_command(label="重置为原图", command=self.file_reset)
        file_menu.add_separator()
        file_menu.add_command(label="退出", command=self.root.quit)
        menubar.add_cascade(label="文件", menu=file_menu)

        # ---- 图像信息 ----
        info_menu = tk.Menu(menubar, tearoff=0, font=FONT_MENU)
        info_menu.add_command(label="图像基本信息", command=self.show_info)
        info_menu.add_command(label="直方图显示", command=self.show_histogram)
        menubar.add_cascade(label="图像信息", menu=info_menu)

        # ---- 基本操作（第2章） ----
        basic_menu = tk.Menu(menubar, tearoff=0, font=FONT_MENU)
        basic_menu.add_command(label="缩放", command=self.op_zoom)
        basic_menu.add_command(label="旋转", command=self.op_rotate)
        basic_menu.add_command(label="翻转", command=self.op_flip)
        basic_menu.add_command(label="裁剪", command=self.op_crop)
        basic_menu.add_separator()
        basic_menu.add_command(label="灰度化", command=self.op_gray)
        basic_menu.add_command(label="反色（负片）", command=self.op_negative)
        menubar.add_cascade(label="基本操作", menu=basic_menu)

        # ---- 灰度变换（第2章） ----
        gray_menu = tk.Menu(menubar, tearoff=0, font=FONT_MENU)
        gray_menu.add_command(label="线性变换", command=self.gt_linear)
        gray_menu.add_command(label="分段线性变换", command=self.gt_piecewise)
        gray_menu.add_command(label="对数变换", command=self.gt_log)
        gray_menu.add_command(label="伽马变换", command=self.gt_gamma)
        gray_menu.add_separator()
        gray_menu.add_command(label="直方图均衡化", command=self.gt_histeq)
        gray_menu.add_command(label="直方图规定化", command=self.gt_histspec)
        menubar.add_cascade(label="灰度变换", menu=gray_menu)

        # ---- 算术运算（第3章） ----
        arith_menu = tk.Menu(menubar, tearoff=0, font=FONT_MENU)
        arith_menu.add_command(label="图像加常数", command=self.arith_add_const)
        arith_menu.add_command(label="图像减常数", command=self.arith_sub_const)
        arith_menu.add_command(label="图像乘常数", command=self.arith_mul_const)
        arith_menu.add_command(label="图像除常数", command=self.arith_div_const)
        arith_menu.add_separator()
        arith_menu.add_command(label="两图相加", command=self.arith_add_img)
        arith_menu.add_command(label="两图相减（差影法）", command=self.arith_sub_img)
        arith_menu.add_command(label="图像融合", command=self.arith_blend)
        menubar.add_cascade(label="算术运算", menu=arith_menu)

        # ---- 图像变换（第4章） ----
        trans_menu = tk.Menu(menubar, tearoff=0, font=FONT_MENU)
        trans_menu.add_command(label="傅里叶变换（FFT）", command=self.trans_fft)
        trans_menu.add_command(label="离散余弦变换（DCT）", command=self.trans_dct)
        trans_menu.add_command(label="逆傅里叶变换还原", command=self.trans_ifft)
        trans_menu.add_command(label="逆DCT还原", command=self.trans_idct)
        menubar.add_cascade(label="图像变换", menu=trans_menu)

        # ---- 空间域滤波（第5章-1） ----
        spatial_menu = tk.Menu(menubar, tearoff=0, font=FONT_MENU)
        spatial_menu.add_command(label="均值滤波", command=self.sf_mean)
        spatial_menu.add_command(label="中值滤波", command=self.sf_median)
        spatial_menu.add_command(label="高斯滤波", command=self.sf_gaussian)
        spatial_menu.add_separator()
        spatial_menu.add_command(label="拉普拉斯锐化", command=self.sf_laplacian)
        spatial_menu.add_command(label="Sobel边缘检测", command=self.sf_sobel)
        spatial_menu.add_command(label="Prewitt边缘检测", command=self.sf_prewitt)
        spatial_menu.add_separator()
        spatial_menu.add_command(label="自定义卷积核", command=self.sf_custom_kernel)
        menubar.add_cascade(label="空间域滤波", menu=spatial_menu)

        # ---- 频域滤波（第5章-2/3） ----
        freq_menu = tk.Menu(menubar, tearoff=0, font=FONT_MENU)
        freq_menu.add_command(label="理想低通滤波", command=self.ff_ideal_lp)
        freq_menu.add_command(label="理想高通滤波", command=self.ff_ideal_hp)
        freq_menu.add_separator()
        freq_menu.add_command(label="巴特沃斯低通滤波", command=self.ff_butter_lp)
        freq_menu.add_command(label="巴特沃斯高通滤波", command=self.ff_butter_hp)
        freq_menu.add_separator()
        freq_menu.add_command(label="高斯低通滤波", command=self.ff_gauss_lp)
        freq_menu.add_command(label="高斯高通滤波", command=self.ff_gauss_hp)
        menubar.add_cascade(label="频域滤波", menu=freq_menu)

        # ---- 边缘检测（第5章扩展） ----
        edge_menu = tk.Menu(menubar, tearoff=0, font=FONT_MENU)
        edge_menu.add_command(label="Sobel算子", command=self.edge_sobel)
        edge_menu.add_command(label="Prewitt算子", command=self.edge_prewitt)
        edge_menu.add_command(label="Laplacian算子", command=self.edge_laplacian)
        edge_menu.add_command(label="Canny边缘检测", command=self.edge_canny)
        edge_menu.add_command(label="LoG边缘检测", command=self.edge_log)
        menubar.add_cascade(label="边缘检测", menu=edge_menu)

        # ---- 图像复原（第6章） ----
        restore_menu = tk.Menu(menubar, tearoff=0, font=FONT_MENU)
        restore_menu.add_command(label="添加高斯噪声", command=self.res_gauss_noise)
        restore_menu.add_command(label="添加椒盐噪声", command=self.res_salt_pepper_noise)
        restore_menu.add_command(label="添加均匀噪声", command=self.res_uniform_noise)
        restore_menu.add_separator()
        restore_menu.add_command(label="均值滤波去噪", command=self.res_mean_denoise)
        restore_menu.add_command(label="中值滤波去噪", command=self.res_median_denoise)
        restore_menu.add_command(label="自适应中值滤波", command=self.res_adaptive_median)
        restore_menu.add_separator()
        restore_menu.add_command(label="逆滤波复原", command=self.res_inverse_filter)
        menubar.add_cascade(label="图像复原", menu=restore_menu)

        # ---- 图像分割（第7章） ----
        seg_menu = tk.Menu(menubar, tearoff=0, font=FONT_MENU)
        seg_menu.add_command(label="全局阈值分割", command=self.seg_global_thresh)
        seg_menu.add_command(label="Otsu自动阈值", command=self.seg_otsu)
        seg_menu.add_separator()
        seg_menu.add_command(label="区域生长法", command=self.seg_region_growing)
        menubar.add_cascade(label="图像分割", menu=seg_menu)

        # ---- 帮助 ----
        help_menu = tk.Menu(menubar, tearoff=0, font=FONT_MENU)
        help_menu.add_command(label="关于", command=self.show_about)
        menubar.add_cascade(label="帮助", menu=help_menu)

        self.root.config(menu=menubar)
        self.root.bind("<Control-o>", lambda e: self.file_open())
        self.root.bind("<Control-s>", lambda e: self.file_save())
        self.root.bind("<Control-z>", lambda e: self.undo())

    def _setup_ui(self):
        # 工具栏
        toolbar = ttk.Frame(self.root)
        toolbar.pack(side="top", fill="x", padx=4, pady=4)
        for text, cmd in [("打开", self.file_open), ("保存", self.file_save),
                          ("重置", self.file_reset), ("撤销", self.undo),
                          ("直方图", self.show_histogram), ("灰度化", self.op_gray),
                          ("反色", self.op_negative)]:
            ttk.Button(toolbar, text=text, command=cmd, style="TButton").pack(
                side="left", padx=3, pady=2)

        # 画布
        self.canvas = tk.Canvas(self.root, bg="#2b2b2b", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda e: self._refresh_display())

        # 状态栏
        self.status_var = tk.StringVar(value="就绪 | 请打开一幅图像开始处理")
        status_bar = ttk.Label(self.root, textvariable=self.status_var,
                               relief="sunken", anchor="w", font=FONT_STATUS)
        status_bar.pack(side="bottom", fill="x")

    def _show_welcome(self):
        self.canvas.update_idletasks()
        w, h = self.canvas.winfo_width(), self.canvas.winfo_height()
        if w < 50 or h < 50:
            return
        self.canvas.delete("all")
        self.canvas.create_text(w // 2, h // 2 - 90,
                                text="数字图像处理系统", font=FONT_TITLE, fill="#e0e0e0")
        self.canvas.create_text(w // 2, h // 2 - 20,
                                text=f"作者：{AUTHOR}", font=FONT_SUB, fill="#aaaaaa")
        self.canvas.create_text(w // 2, h // 2 + 20,
                                text=f"{SCHOOL} · {MAJOR}", font=FONT_SUB, fill="#888888")
        self.canvas.create_text(w // 2, h // 2 + 70,
                                text="按 Ctrl+O 打开图像，或从菜单栏选择功能",
                                font=FONT_HINT, fill="#666666")

    # ==================== 图像显示 ====================

    def _refresh_display(self):
        if self.current is None:
            self._show_welcome()
            return
        self._show_cv_image(self.canvas, self.current)

    def _show_cv_image(self, canvas, img):
        canvas.update_idletasks()
        cw, ch = canvas.winfo_width(), canvas.winfo_height()
        if cw < 10 or ch < 10:
            return
        rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB) if len(img.shape) == 3 \
            else cv2.cvtColor(img, cv2.COLOR_GRAY2RGB)
        pil_img = Image.fromarray(rgb)
        iw, ih = pil_img.size
        scale = min(cw / iw, ch / ih, 1.0)
        new_w, new_h = int(iw * scale), int(ih * scale)
        pil_img = pil_img.resize((new_w, new_h), Image.LANCZOS)
        self._tk_img = ImageTk.PhotoImage(pil_img)
        canvas.delete("all")
        canvas.create_image(cw // 2, ch // 2, image=self._tk_img, anchor="center")

    def _set_result(self, img, msg="处理完成"):
        self._push_history()
        self.current = img.copy()
        self._refresh_display()
        h, w = img.shape[:2]
        ch = img.shape[2] if len(img.shape) == 3 else 1
        self.status_var.set(f"{msg} | 尺寸: {w}×{h} | 通道: {ch}")

    def _push_history(self):
        if self.current is not None:
            self.history.append(self.current.copy())
            if len(self.history) > 20:
                self.history.pop(0)

    def undo(self):
        if self.history:
            self.current = self.history.pop()
            self._refresh_display()
            self.status_var.set("已撤销")
        else:
            self.status_var.set("无可撤销操作")

    def _require_image(self):
        if self.current is None:
            messagebox.showwarning("提示", "请先打开一幅图像！")
            return False
        return True

    def _to_gray(self, img):
        if len(img.shape) == 3:
            return cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        return img.copy()

    def _ensure_gray(self):
        return self._to_gray(self.current)

    def _ask_params(self, title, params):
        d = ParamDialog(self.root, title, params)
        return d.result

    # ==================== 文件操作 ====================

    def _imread(self, path):
        data = np.fromfile(path, dtype=np.uint8)
        return cv2.imdecode(data, cv2.IMREAD_UNCHANGED)

    def _imwrite(self, path, img):
        ext = os.path.splitext(path)[1]
        _, buf = cv2.imencode(ext, img)
        buf.tofile(path)

    def file_open(self):
        path = filedialog.askopenfilename(
            title="打开图像",
            filetypes=[("图像文件", "*.jpg *.jpeg *.png *.bmp *.tif *.tiff *.gif"),
                       ("所有文件", "*.*")])
        if not path:
            return
        img = self._imread(path)
        if img is None:
            messagebox.showerror("错误", "无法读取该图像文件！")
            return
        self.original = img.copy()
        self.current = img.copy()
        self.file_path = path
        self.history.clear()
        self._refresh_display()
        h, w = img.shape[:2]
        ch = img.shape[2] if len(img.shape) == 3 else 1
        self.status_var.set(f"已加载: {os.path.basename(path)} | {w}×{h} | {ch}通道")

    def file_save(self):
        if not self._require_image():
            return
        path = filedialog.asksaveasfilename(
            title="保存图像", defaultextension=".png",
            filetypes=[("PNG", "*.png"), ("JPEG", "*.jpg"), ("BMP", "*.bmp"), ("所有文件", "*.*")])
        if path:
            self._imwrite(path, self.current)
            self.status_var.set(f"已保存: {path}")

    def file_reset(self):
        if self.original is not None:
            self.current = self.original.copy()
            self.history.clear()
            self._refresh_display()
            self.status_var.set("已重置为原图")

    # ==================== 图像信息 ====================

    def show_info(self):
        if not self._require_image():
            return
        img = self.current
        h, w = img.shape[:2]
        ch = img.shape[2] if len(img.shape) == 3 else 1
        info = (
            f"文件路径: {self.file_path or 'N/A'}\n"
            f"图像尺寸: {w} × {h}\n"
            f"通道数: {ch}\n"
            f"数据类型: {img.dtype}\n"
            f"内存大小: {img.nbytes / 1024:.1f} KB\n"
            f"像素总数: {w * h}\n"
            f"灰度范围: [{img.min()}, {img.max()}]"
        )
        messagebox.showinfo("图像信息", info)

    def show_histogram(self):
        if not self._require_image():
            return
        win = tk.Toplevel(self.root)
        win.title("直方图")
        win.geometry("750x500")

        import matplotlib
        matplotlib.use("TkAgg")
        from matplotlib.figure import Figure
        from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
        import matplotlib.font_manager as fm
        font_path = "C:/Windows/Fonts/msyh.ttc"
        if os.path.exists(font_path):
            fm.fontManager.addfont(font_path)
            matplotlib.rcParams['font.sans-serif'] = ['Microsoft YaHei']

        fig = Figure(figsize=(7, 5), dpi=100)
        img = self.current
        ax = fig.add_subplot(111)
        if len(img.shape) == 3:
            for c, l in zip(('b', 'g', 'r'), ('Blue', 'Green', 'Red')):
                hist = cv2.calcHist([img], [c == 'b' and 0 or c == 'g' and 1 or 2],
                                    None, [256], [0, 256])
                ax.plot(hist, color=c, label=l)
            ax.legend(fontsize=12)
        else:
            hist = cv2.calcHist([img], [0], None, [256], [0, 256])
            ax.plot(hist, color='black')
        ax.set_title("直方图", fontsize=14)
        ax.set_xlabel("像素值", fontsize=12)
        ax.set_ylabel("频次", fontsize=12)
        ax.set_xlim([0, 256])

        canvas = FigureCanvasTkAgg(fig, master=win)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

    # ==================== 基本操作（第2章） ====================

    def op_zoom(self):
        if not self._require_image():
            return
        r = self._ask_params("缩放", [("scale", "缩放比例", 0.5, "float")])
        if not r: return
        scale = r["scale"]
        h, w = self.current.shape[:2]
        result = cv2.resize(self.current, (int(w * scale), int(h * scale)),
                            interpolation=cv2.INTER_LINEAR)
        self._set_result(result, f"缩放 {scale}x")

    def op_rotate(self):
        if not self._require_image():
            return
        r = self._ask_params("旋转", [("angle", "旋转角度（逆时针）", 45, "float")])
        if not r: return
        angle = r["angle"]
        h, w = self.current.shape[:2]
        M = cv2.getRotationMatrix2D((w // 2, h // 2), angle, 1.0)
        cos, sin = abs(M[0, 0]), abs(M[0, 1])
        nw, nh = int(h * sin + w * cos), int(h * cos + w * sin)
        M[0, 2] += (nw - w) / 2
        M[1, 2] += (nh - h) / 2
        result = cv2.warpAffine(self.current, M, (nw, nh))
        self._set_result(result, f"旋转 {angle}°")

    def op_flip(self):
        if not self._require_image():
            return
        r = self._ask_params("翻转", [
            ("mode", "翻转方式", "水平翻转", "combo",
             ["水平翻转", "垂直翻转", "水平+垂直"])])
        if not r: return
        code = {"水平翻转": 1, "垂直翻转": 0, "水平+垂直": -1}[r["mode"]]
        self._set_result(cv2.flip(self.current, code), r["mode"])

    def op_crop(self):
        if not self._require_image():
            return
        r = self._ask_params("裁剪", [
            ("x", "左上角X", 0, "int"), ("y", "左上角Y", 0, "int"),
            ("w", "宽度", 200, "int"), ("h", "高度", 200, "int")])
        if not r: return
        x, y, w, h = r["x"], r["y"], r["w"], r["h"]
        ih, iw = self.current.shape[:2]
        x, y = max(0, x), max(0, y)
        w, h = min(w, iw - x), min(h, ih - y)
        self._set_result(self.current[y:y + h, x:x + w], f"裁剪 ({x},{y},{w},{h})")

    def op_gray(self):
        if not self._require_image():
            return
        self._set_result(self._to_gray(self.current), "灰度化完成")

    def op_negative(self):
        if not self._require_image():
            return
        self._set_result(255 - self.current, "反色（负片）完成")

    # ==================== 灰度变换（第2章） ====================

    def gt_linear(self):
        if not self._require_image():
            return
        r = self._ask_params("线性变换 y = a·x + b", [
            ("a", "斜率 a", 1.5, "float"), ("b", "偏移 b", 0, "float")])
        if not r: return
        gray = self._ensure_gray().astype(np.float64)
        result = np.clip(r["a"] * gray + r["b"], 0, 255).astype(np.uint8)
        self._set_result(result, f"线性变换: y={r['a']}·x+{r['b']}")

    def gt_piecewise(self):
        if not self._require_image():
            return
        r = self._ask_params("分段线性变换", [
            ("x1", "转折点1 X", 80, "int"), ("y1", "转折点1 Y", 20, "int"),
            ("x2", "转折点2 X", 180, "int"), ("y2", "转折点2 Y", 240, "int")])
        if not r: return
        x1, y1, x2, y2 = r["x1"], r["y1"], r["x2"], r["y2"]
        gray = self._ensure_gray().astype(np.float64)
        result = np.zeros_like(gray)
        m1, m2, m3 = gray <= x1, (gray > x1) & (gray <= x2), gray > x2
        if x1 > 0: result[m1] = (y1 / x1) * gray[m1]
        if x2 > x1: result[m2] = y1 + (y2 - y1) / (x2 - x1) * (gray[m2] - x1)
        if 255 > x2: result[m3] = y2 + (255 - y2) / (255 - x2) * (gray[m3] - x2)
        self._set_result(np.clip(result, 0, 255).astype(np.uint8),
                         f"分段线性: ({x1},{y1})-({x2},{y2})")

    def gt_log(self):
        if not self._require_image():
            return
        r = self._ask_params("对数变换 y = c·log(1+x)", [("c", "系数 c", 30, "float")])
        if not r: return
        gray = self._ensure_gray().astype(np.float64)
        result = np.clip(r["c"] * np.log1p(gray), 0, 255).astype(np.uint8)
        self._set_result(result, f"对数变换: c={r['c']}")

    def gt_gamma(self):
        if not self._require_image():
            return
        r = self._ask_params("伽马变换 y = c·x^γ", [
            ("gamma", "伽马值 γ", 0.5, "float"), ("c", "系数 c", 1.0, "float")])
        if not r: return
        gray = self._ensure_gray().astype(np.float64) / 255.0
        result = np.clip(r["c"] * np.power(gray, r["gamma"]) * 255, 0, 255).astype(np.uint8)
        self._set_result(result, f"伽马变换: γ={r['gamma']}")

    def gt_histeq(self):
        if not self._require_image():
            return
        self._set_result(cv2.equalizeHist(self._ensure_gray()), "直方图均衡化完成")

    def gt_histspec(self):
        if not self._require_image():
            return
        path = filedialog.askopenfilename(title="选择参考图像",
                                          filetypes=[("图像文件", "*.jpg *.png *.bmp"), ("所有文件", "*.*")])
        if not path: return
        ref = self._imread(path)
        if ref is None:
            messagebox.showerror("错误", "无法读取参考图像")
            return
        if len(ref.shape) == 3:
            ref = cv2.cvtColor(ref, cv2.COLOR_BGR2GRAY)
        gray = self._ensure_gray()
        src_cdf = np.cumsum(cv2.calcHist([gray], [0], None, [256], [0, 256]).ravel())
        src_cdf /= src_cdf[-1]
        ref_cdf = np.cumsum(cv2.calcHist([ref], [0], None, [256], [0, 256]).ravel())
        ref_cdf /= ref_cdf[-1]
        mapping = np.array([np.argmin(np.abs(ref_cdf - s)) for s in src_cdf], dtype=np.uint8)
        self._set_result(mapping[gray], "直方图规定化完成")

    # ==================== 算术运算（第3章） ====================

    def arith_add_const(self):
        if not self._require_image(): return
        r = self._ask_params("图像加常数", [("val", "常数值", 50, "int")])
        if not r: return
        self._set_result(cv2.add(self.current, np.full_like(self.current, r["val"])),
                         f"图像 + {r['val']}")

    def arith_sub_const(self):
        if not self._require_image(): return
        r = self._ask_params("图像减常数", [("val", "常数值", 50, "int")])
        if not r: return
        self._set_result(cv2.subtract(self.current, np.full_like(self.current, r["val"])),
                         f"图像 - {r['val']}")

    def arith_mul_const(self):
        if not self._require_image(): return
        r = self._ask_params("图像乘常数", [("val", "乘数", 1.5, "float")])
        if not r: return
        result = np.clip(self.current.astype(np.float64) * r["val"], 0, 255).astype(np.uint8)
        self._set_result(result, f"图像 × {r['val']}")

    def arith_div_const(self):
        if not self._require_image(): return
        r = self._ask_params("图像除常数", [("val", "除数", 2.0, "float")])
        if not r: return
        if r["val"] == 0:
            messagebox.showerror("错误", "除数不能为0")
            return
        result = np.clip(self.current.astype(np.float64) / r["val"], 0, 255).astype(np.uint8)
        self._set_result(result, f"图像 ÷ {r['val']}")

    def _load_second_image(self, title="选择第二幅图像"):
        path = filedialog.askopenfilename(title=title)
        if not path: return None
        img2 = self._imread(path)
        if img2 is None:
            messagebox.showerror("错误", "无法读取图像")
            return None
        return cv2.resize(img2, (self.current.shape[1], self.current.shape[0]))

    def arith_add_img(self):
        if not self._require_image(): return
        img2 = self._load_second_image()
        if img2 is None: return
        self._set_result(cv2.add(self.current, img2), "两图相加")

    def arith_sub_img(self):
        if not self._require_image(): return
        img2 = self._load_second_image("选择第二幅图像（差影法）")
        if img2 is None: return
        self._set_result(cv2.absdiff(self.current, img2), "差影法完成")

    def arith_blend(self):
        if not self._require_image(): return
        img2 = self._load_second_image("选择第二幅图像用于融合")
        if img2 is None: return
        r = self._ask_params("图像融合", [("alpha", "第一幅权重 (0~1)", 0.6, "float")])
        if not r: return
        self._set_result(cv2.addWeighted(self.current, r["alpha"], img2, 1 - r["alpha"], 0),
                         f"融合: α={r['alpha']}")

    # ==================== 图像变换（第4章） ====================

    def _show_matplotlib_window(self, title, plots, figsize=(8, 4)):
        """通用 matplotlib 显示窗口"""
        win = tk.Toplevel(self.root)
        win.title(title)
        win.geometry(f"{figsize[0]*100+100}x{figsize[1]*100+60}")

        import matplotlib
        matplotlib.use("TkAgg")
        from matplotlib.figure import Figure
        from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

        fig = Figure(figsize=figsize, dpi=100)
        for i, (data, plot_title, is_gray) in enumerate(plots):
            ax = fig.add_subplot(1, len(plots), i + 1)
            if is_gray:
                ax.imshow(data, cmap='gray')
            else:
                ax.imshow(data)
            ax.set_title(plot_title, fontsize=13)
            ax.axis('off')
        fig.tight_layout()

        canvas = FigureCanvasTkAgg(fig, master=win)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

    def trans_fft(self):
        if not self._require_image(): return
        gray = self._ensure_gray()
        f = np.fft.fft2(gray.astype(np.float64))
        fshift = np.fft.fftshift(f)
        magnitude = np.clip(20 * np.log(np.abs(fshift) + 1), 0, 255).astype(np.uint8)
        self._show_matplotlib_window("傅里叶变换（频谱图）", [
            (gray, "原图", True), (magnitude, "频谱图 (log)", True)])
        self.status_var.set("傅里叶变换完成")

    def trans_dct(self):
        if not self._require_image(): return
        gray = self._ensure_gray().astype(np.float64)
        dct = cv2.dct(gray)
        dct_log = np.log(np.abs(dct) + 1)
        dct_log = (dct_log / dct_log.max() * 255).astype(np.uint8)
        self._show_matplotlib_window("离散余弦变换（DCT）", [
            (gray, "原图", True), (dct_log, "DCT系数 (log)", True)])
        self.status_var.set("DCT变换完成")

    def trans_ifft(self):
        if not self._require_image(): return
        gray = self._ensure_gray().astype(np.float64)
        f = np.fft.fft2(gray)
        fshift = np.fft.fftshift(f)
        result = np.abs(np.fft.ifft2(np.fft.ifftshift(fshift)))
        self._set_result(np.clip(result, 0, 255).astype(np.uint8), "逆FFT还原完成")

    def trans_idct(self):
        if not self._require_image(): return
        gray = self._ensure_gray().astype(np.float64)
        result = cv2.idct(cv2.dct(gray))
        self._set_result(np.clip(result, 0, 255).astype(np.uint8), "逆DCT还原完成")

    # ==================== 空间域滤波（第5章-1） ====================

    def sf_mean(self):
        if not self._require_image(): return
        r = self._ask_params("均值滤波", [("ksize", "核大小（奇数）", 3, "int")])
        if not r: return
        k = r["ksize"] | 1  # 确保奇数
        kernel = np.ones((k, k), np.float32) / (k * k)
        self._set_result(cv2.filter2D(self.current, -1, kernel), f"均值滤波 {k}×{k}")

    def sf_median(self):
        if not self._require_image(): return
        r = self._ask_params("中值滤波", [("ksize", "核大小（奇数）", 3, "int")])
        if not r: return
        k = r["ksize"] | 1
        self._set_result(cv2.medianBlur(self.current, k), f"中值滤波 {k}×{k}")

    def sf_gaussian(self):
        if not self._require_image(): return
        r = self._ask_params("高斯滤波", [
            ("ksize", "核大小（奇数）", 5, "int"), ("sigma", "标准差 σ", 1.0, "float")])
        if not r: return
        k = r["ksize"] | 1
        self._set_result(cv2.GaussianBlur(self.current, (k, k), r["sigma"]),
                         f"高斯滤波 {k}×{k}, σ={r['sigma']}")

    def sf_laplacian(self):
        if not self._require_image(): return
        gray = self._ensure_gray()
        lap = cv2.Laplacian(gray, cv2.CV_64F)
        self._set_result(np.clip(np.abs(lap), 0, 255).astype(np.uint8), "拉普拉斯锐化")

    def sf_sobel(self):
        """空间域滤波菜单中的Sobel边缘检测，复用边缘检测模块实现"""
        self.edge_sobel()

    def sf_prewitt(self):
        """空间域滤波菜单中的Prewitt边缘检测，复用边缘检测模块实现"""
        self.edge_prewitt()

    def sf_custom_kernel(self):
        if not self._require_image(): return
        r = self._ask_params("自定义 3×3 卷积核", [
            ("k00", "k[0][0]", -1, "float"), ("k01", "k[0][1]", -1, "float"),
            ("k02", "k[0][2]", -1, "float"),
            ("k10", "k[1][0]", -1, "float"), ("k11", "k[1][1]", 8, "float"),
            ("k12", "k[1][2]", -1, "float"),
            ("k20", "k[2][0]", -1, "float"), ("k21", "k[2][1]", -1, "float"),
            ("k22", "k[2][2]", -1, "float"),
        ])
        if not r: return
        kernel = np.array([[r["k00"], r["k01"], r["k02"]],
                           [r["k10"], r["k11"], r["k12"]],
                           [r["k20"], r["k21"], r["k22"]]], dtype=np.float32)
        self._set_result(cv2.filter2D(self.current, -1, kernel), "自定义卷积核滤波")

    # ==================== 频域滤波（第5章-2/3） ====================

    def _freq_filter(self, filter_type, name):
        gray = self._ensure_gray().astype(np.float64)
        rows, cols = gray.shape
        crow, ccol = rows // 2, cols // 2

        dft = np.fft.fft2(gray)
        dft_shift = np.fft.fftshift(dft)

        u = np.arange(rows).reshape(-1, 1)
        v = np.arange(cols).reshape(1, 1)
        D = np.sqrt((u - crow) ** 2 + (v - ccol) ** 2)

        if filter_type == "ideal_lp":
            r = self._ask_params("理想低通滤波", [("D0", "截止频率 D0", 30, "float")])
            if not r: return
            H = np.where(D <= r["D0"], 1.0, 0.0)
        elif filter_type == "ideal_hp":
            r = self._ask_params("理想高通滤波", [("D0", "截止频率 D0", 30, "float")])
            if not r: return
            H = np.where(D <= r["D0"], 0.0, 1.0)
        elif filter_type == "butter_lp":
            r = self._ask_params("巴特沃斯低通滤波", [
                ("D0", "截止频率 D0", 30, "float"), ("n", "阶数 n", 2, "int")])
            if not r: return
            H = 1 / (1 + (D / r["D0"]) ** (2 * r["n"]))
        elif filter_type == "butter_hp":
            r = self._ask_params("巴特沃斯高通滤波", [
                ("D0", "截止频率 D0", 30, "float"), ("n", "阶数 n", 2, "int")])
            if not r: return
            H = 1 / (1 + (r["D0"] / (D + 1e-6)) ** (2 * r["n"]))
        elif filter_type == "gauss_lp":
            r = self._ask_params("高斯低通滤波", [("D0", "截止频率 D0", 30, "float")])
            if not r: return
            H = np.exp(-(D ** 2) / (2 * r["D0"] ** 2))
        elif filter_type == "gauss_hp":
            r = self._ask_params("高斯高通滤波", [("D0", "截止频率 D0", 30, "float")])
            if not r: return
            H = 1 - np.exp(-(D ** 2) / (2 * r["D0"] ** 2))

        filtered = dft_shift * H
        result = np.abs(np.fft.ifft2(np.fft.ifftshift(filtered)))
        self._set_result(np.clip(result, 0, 255).astype(np.uint8), f"{name}完成")

    def ff_ideal_lp(self): self._freq_filter("ideal_lp", "理想低通滤波")
    def ff_ideal_hp(self): self._freq_filter("ideal_hp", "理想高通滤波")
    def ff_butter_lp(self): self._freq_filter("butter_lp", "巴特沃斯低通滤波")
    def ff_butter_hp(self): self._freq_filter("butter_hp", "巴特沃斯高通滤波")
    def ff_gauss_lp(self): self._freq_filter("gauss_lp", "高斯低通滤波")
    def ff_gauss_hp(self): self._freq_filter("gauss_hp", "高斯高通滤波")

    # ==================== 边缘检测（第5章扩展） ====================

    def edge_sobel(self):
        if not self._require_image(): return
        gray = self._ensure_gray()
        sx = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
        sy = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
        self._set_result(np.clip(np.sqrt(sx**2 + sy**2), 0, 255).astype(np.uint8),
                         "Sobel边缘检测")

    def edge_prewitt(self):
        if not self._require_image(): return
        gray = self._ensure_gray().astype(np.float64)
        kx = np.array([[-1, 0, 1], [-1, 0, 1], [-1, 0, 1]])
        ky = np.array([[-1, -1, -1], [0, 0, 0], [1, 1, 1]])
        sx = cv2.filter2D(gray, cv2.CV_64F, kx)
        sy = cv2.filter2D(gray, cv2.CV_64F, ky)
        self._set_result(np.clip(np.sqrt(sx**2 + sy**2), 0, 255).astype(np.uint8),
                         "Prewitt边缘检测")

    def edge_laplacian(self):
        if not self._require_image(): return
        self._set_result(cv2.Laplacian(self._ensure_gray(), cv2.CV_8U), "Laplacian边缘检测")

    def edge_canny(self):
        if not self._require_image(): return
        r = self._ask_params("Canny边缘检测", [
            ("t1", "低阈值", 50, "int"), ("t2", "高阈值", 150, "int")])
        if not r: return
        self._set_result(cv2.Canny(self._ensure_gray(), r["t1"], r["t2"]),
                         f"Canny: T1={r['t1']}, T2={r['t2']}")

    def edge_log(self):
        if not self._require_image(): return
        r = self._ask_params("LoG边缘检测", [
            ("ksize", "高斯核大小", 5, "int"), ("sigma", "标准差 σ", 1.0, "float")])
        if not r: return
        k = r["ksize"] | 1
        blurred = cv2.GaussianBlur(self._ensure_gray(), (k, k), r["sigma"])
        self._set_result(cv2.Laplacian(blurred, cv2.CV_8U), f"LoG: ksize={k}, σ={r['sigma']}")

    # ==================== 图像复原（第6章） ====================

    def res_gauss_noise(self):
        """添加高斯噪声"""
        if not self._require_image(): return
        r = self._ask_params("添加高斯噪声", [
            ("mean", "均值", 0, "float"), ("sigma", "标准差", 25, "float")])
        if not r: return
        img = self.current.astype(np.float64)
        noise = np.random.normal(r["mean"], r["sigma"], img.shape)
        result = np.clip(img + noise, 0, 255).astype(np.uint8)
        self._set_result(result, f"高斯噪声: μ={r['mean']}, σ={r['sigma']}")

    def res_salt_pepper_noise(self):
        """添加椒盐噪声"""
        if not self._require_image(): return
        r = self._ask_params("添加椒盐噪声", [("prob", "噪声比例", 0.05, "float")])
        if not r: return
        img = self.current.copy()
        prob = r["prob"]
        # 椒噪声（黑点）
        num_salt = int(prob * img.size / 2)
        coords = tuple(np.random.randint(0, d, num_salt) for d in img.shape)
        img[coords] = 0
        # 盐噪声（白点）
        num_pepper = int(prob * img.size / 2)
        coords = tuple(np.random.randint(0, d, num_pepper) for d in img.shape)
        img[coords] = 255
        self._set_result(img, f"椒盐噪声: 比例={prob}")

    def res_uniform_noise(self):
        """添加均匀噪声"""
        if not self._require_image(): return
        r = self._ask_params("添加均匀噪声", [
            ("low", "下限", -30, "float"), ("high", "上限", 30, "float")])
        if not r: return
        img = self.current.astype(np.float64)
        noise = np.random.uniform(r["low"], r["high"], img.shape)
        result = np.clip(img + noise, 0, 255).astype(np.uint8)
        self._set_result(result, f"均匀噪声: [{r['low']}, {r['high']}]")

    def res_mean_denoise(self):
        """均值滤波去噪"""
        if not self._require_image(): return
        r = self._ask_params("均值滤波去噪", [("ksize", "核大小（奇数）", 3, "int")])
        if not r: return
        k = r["ksize"] | 1
        kernel = np.ones((k, k), np.float32) / (k * k)
        self._set_result(cv2.filter2D(self.current, -1, kernel), f"均值去噪 {k}×{k}")

    def res_median_denoise(self):
        """中值滤波去噪"""
        if not self._require_image(): return
        r = self._ask_params("中值滤波去噪", [("ksize", "核大小（奇数）", 3, "int")])
        if not r: return
        k = r["ksize"] | 1
        self._set_result(cv2.medianBlur(self.current, k), f"中值去噪 {k}×{k}")

    def _adaptive_median_helper(self, img, max_ksize=7):
        """自适应中值滤波核心算法（灰度图优化版）"""
        # 将彩色图拆分通道单独处理，统一按灰度图逻辑处理单通道
        if len(img.shape) == 3:
            channels = cv2.split(img)
            result_channels = [self._adaptive_median_single(ch, max_ksize) for ch in channels]
            return cv2.merge(result_channels)
        else:
            return self._adaptive_median_single(img, max_ksize)

    def _adaptive_median_single(self, gray, max_ksize=7):
        """单通道自适应中值滤波"""
        result = gray.copy().astype(np.float64)
        h, w = gray.shape
        pad = max_ksize // 2
        padded = cv2.copyMakeBorder(gray.astype(np.float64), pad, pad, pad, pad, cv2.BORDER_REFLECT)

        for i in range(h):
            for j in range(w):
                k = 3
                while k <= max_ksize:
                    half = k // 2
                    region = padded[i:i+k, j:j+k].ravel()
                    z_med = np.median(region)
                    z_min = region.min()
                    z_max = region.max()
                    if z_min < z_med < z_max:
                        z_ij = gray[i, j]
                        if z_min < z_ij < z_max:
                            result[i, j] = z_ij
                        else:
                            result[i, j] = z_med
                        break
                    k += 2
                if k > max_ksize:
                    result[i, j] = z_med
        return result.astype(np.uint8)

    def res_adaptive_median(self):
        """自适应中值滤波"""
        if not self._require_image(): return
        r = self._ask_params("自适应中值滤波", [("max_ksize", "最大核大小（奇数）", 7, "int")])
        if not r: return
        k = r["max_ksize"] | 1
        self.status_var.set("自适应中值滤波处理中，请稍候...")
        self.root.update()
        result = self._adaptive_median_helper(self.current, k)
        self._set_result(result, f"自适应中值滤波: 最大核={k}")

    def res_inverse_filter(self):
        """带噪声约束的逆滤波复原（Wiener-like正则化）"""
        if not self._require_image(): return
        r = self._ask_params("逆滤波复原", [
            ("noise_var", "噪声方差（越大越平滑）", 0.001, "float")])
        if not r: return
        noise_var = r["noise_var"]
        gray = self._ensure_gray().astype(np.float64)
        # 模拟运动模糊退化
        h, w = gray.shape
        psf_size = 15
        psf = np.zeros((h, w))
        psf[h//2, w//2-psf_size//2:w//2+psf_size//2+1] = 1.0 / psf_size

        # 退化图像
        H = np.fft.fft2(psf)
        G = np.fft.fft2(gray) * H
        # 带噪声约束的逆滤波：F_hat = G * conj(H) / (|H|^2 + noise_var)
        H_conj = np.conj(H)
        H_mag_sq = np.abs(H) ** 2
        F_hat = G * H_conj / (H_mag_sq + noise_var)
        result = np.abs(np.fft.ifft2(F_hat))
        self._set_result(np.clip(result, 0, 255).astype(np.uint8),
                         f"逆滤波复原完成（噪声方差={noise_var}）")

    # ==================== 图像分割（第7章） ====================

    def seg_global_thresh(self):
        """全局阈值分割"""
        if not self._require_image(): return
        r = self._ask_params("全局阈值分割", [("thresh", "阈值", 128, "int")])
        if not r: return
        gray = self._ensure_gray()
        _, result = cv2.threshold(gray, r["thresh"], 255, cv2.THRESH_BINARY)
        self._set_result(result, f"全局阈值分割: T={r['thresh']}")

    def seg_otsu(self):
        """Otsu自动阈值"""
        if not self._require_image(): return
        gray = self._ensure_gray()
        thresh, result = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        self._set_result(result, f"Otsu阈值: T={thresh:.0f}")

    def seg_region_growing(self):
        """区域生长法"""
        if not self._require_image(): return
        gray = self._ensure_gray()
        h, w = gray.shape
        r = self._ask_params("区域生长法", [
            ("seed_x", "种子点X", w // 2, "int"),
            ("seed_y", "种子点Y", h // 2, "int"),
            ("thresh", "生长阈值", 20, "int")])
        if not r: return
        sx, sy = min(r["seed_x"], w-1), min(r["seed_y"], h-1)
        threshold = r["thresh"]

        result = np.zeros_like(gray)
        visited = np.zeros_like(gray, dtype=bool)
        stack = [(sy, sx)]
        seed_val = gray[sy, sx]

        while stack:
            y, x = stack.pop()
            if visited[y, x]:
                continue
            visited[y, x] = True
            if abs(int(gray[y, x]) - int(seed_val)) <= threshold:
                result[y, x] = 255
                for dy, dx in [(-1,0), (1,0), (0,-1), (0,1)]:
                    ny, nx = y + dy, x + dx
                    if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx]:
                        stack.append((ny, nx))
        self._set_result(result, f"区域生长: 种子({sx},{sy}), 阈值={threshold}")

    # ==================== 关于 ====================

    def show_about(self):
        messagebox.showinfo("关于", (
            f"数字图像处理系统\n\n"
            f"作者：{AUTHOR}\n"
            f"学校：{SCHOOL}\n"
            f"专业：{MAJOR}\n\n"
            f"技术栈：Python + OpenCV + NumPy + tkinter\n\n"
            f"功能模块（对应课程内容）：\n"
            f"  · 第2章 基本操作（缩放/旋转/翻转/裁剪/灰度化/反色）\n"
            f"  · 第2章 灰度变换（线性/分段线性/对数/伽马/直方图均衡化/规定化）\n"
            f"  · 第3章 算术运算（加减乘除/两图运算/融合/差影法）\n"
            f"  · 第4章 图像变换（FFT/DCT/逆变换还原）\n"
            f"  · 第5章 空间域滤波（均值/中值/高斯/拉普拉斯/Sobel/Prewitt）\n"
            f"  · 第5章 频域滤波（理想/巴特沃斯/高斯 低通/高通）\n"
            f"  · 第5章 边缘检测（Sobel/Prewitt/Laplacian/Canny/LoG）\n"
            f"  · 第6章 图像复原（噪声添加/去噪/逆滤波）\n"
            f"  · 第7章 图像分割（阈值分割/区域生长）\n"
        ))


if __name__ == "__main__":
    ImageProcessor()
