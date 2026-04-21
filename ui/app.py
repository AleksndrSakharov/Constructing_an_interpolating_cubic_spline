from __future__ import annotations

import json
import os
import subprocess
import tkinter as tk
import tkinter.font as tkfont
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import matplotlib.pyplot as plt

plt.rcParams["toolbar"] = "None"
plt.rcParams["font.family"] = "Segoe UI"


class RoundedFrame(tk.Canvas):
    def __init__(self, parent, bg_color="#ffffff", corner_radius=10, padding=10, autoresize=True, **kwargs):
        super().__init__(parent, highlightthickness=0, borderwidth=0, **kwargs)
        self.bg_color = bg_color
        self.corner_radius = corner_radius
        self.padding = padding
        self.autoresize = autoresize
        self.bind("<Configure>", self._on_resize)

        self.inner_frame = ttk.Frame(self, style="Card.TFrame")
        self.window_id = self.create_window(0, 0, window=self.inner_frame, anchor="nw")
        self.inner_frame.bind("<Configure>", self._on_inner_configure)

    def _on_inner_configure(self, event):
        if not self.autoresize:
            return
        target_height = event.height + 2 * self.padding
        if abs(self.winfo_height() - target_height) > 4:
            self.configure(height=target_height)

    def _on_resize(self, event):
        width, height = event.width, event.height
        self._draw_background(width, height)
        inner_width = max(1, width - 2 * self.padding)
        inner_height = max(1, height - 2 * self.padding)
        self.itemconfigure(self.window_id, width=inner_width, height=inner_height)
        self.coords(self.window_id, self.padding, self.padding)

    def _draw_background(self, width, height):
        self.delete("bg_rect")
        radius = self.corner_radius
        self.create_rectangle(radius, 0, width - radius, height, fill=self.bg_color, outline=self.bg_color, tags="bg_rect")
        self.create_rectangle(0, radius, width, height - radius, fill=self.bg_color, outline=self.bg_color, tags="bg_rect")
        self.create_oval(0, 0, 2 * radius, 2 * radius, fill=self.bg_color, outline=self.bg_color, tags="bg_rect")
        self.create_oval(width - 2 * radius, 0, width, 2 * radius, fill=self.bg_color, outline=self.bg_color, tags="bg_rect")
        self.create_oval(0, height - 2 * radius, 2 * radius, height, fill=self.bg_color, outline=self.bg_color, tags="bg_rect")
        self.create_oval(width - 2 * radius, height - 2 * radius, width, height, fill=self.bg_color, outline=self.bg_color, tags="bg_rect")


class RoundedButton(tk.Canvas):
    def __init__(
        self,
        parent,
        text,
        command=None,
        width=120,
        height=36,
        bg_color="#3b82f6",
        fg_color="white",
        hover_color="#2563eb",
        corner_radius=18,
        font=None,
    ):
        try:
            parent_bg = parent["background"]
        except tk.TclError:
            style = ttk.Style()
            parent_bg = style.lookup("TFrame", "background") or "#ffffff"

        super().__init__(parent, width=width, height=height, highlightthickness=0, borderwidth=0, bg=parent_bg)
        self.command = command
        self.text = text
        self.bg_color = bg_color
        self.fg_color = fg_color
        self.hover_color = hover_color
        self.corner_radius = corner_radius
        self.font = font or ("Segoe UI", 9, "bold")

        self.rect_id = self._draw_rounded_rect(0, 0, width, height, corner_radius, bg_color)
        self.text_id = self.create_text(width / 2, height / 2, text=text, fill=fg_color, font=self.font)

        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", self._on_click)
        self.bind("<Configure>", self._on_resize)

    def _draw_rounded_rect(self, x, y, width, height, radius, color):
        radius = min(radius, width / 2, height / 2)
        points = [
            x + radius, y,
            x + width - radius, y,
            x + width, y,
            x + width, y + radius,
            x + width, y + height - radius,
            x + width, y + height,
            x + width - radius, y + height,
            x + radius, y + height,
            x, y + height,
            x, y + height - radius,
            x, y + radius,
            x, y,
        ]
        return self.create_polygon(points, smooth=True, fill=color, outline=color)

    def _on_resize(self, event):
        width, height = event.width, event.height
        self.delete(self.rect_id)
        self.delete(self.text_id)
        self.rect_id = self._draw_rounded_rect(0, 0, width, height, self.corner_radius, self.bg_color)
        self.text_id = self.create_text(width / 2, height / 2, text=self.text, fill=self.fg_color, font=self.font)

    def _on_enter(self, _event):
        self.itemconfig(self.rect_id, fill=self.hover_color, outline=self.hover_color)
        self.config(cursor="hand2")

    def _on_leave(self, _event):
        self.itemconfig(self.rect_id, fill=self.bg_color, outline=self.bg_color)
        self.config(cursor="")

    def _on_click(self, _event):
        if self.command:
            self.command()


class CustomScrollbar(tk.Canvas):
    def __init__(self, parent, width=14, bg_color="#f3f4f6", thumb_color="#d1d5db", thumb_hover_color="#9ca3af", **kwargs):
        super().__init__(parent, width=width, highlightthickness=0, borderwidth=0, bg=bg_color, **kwargs)
        self.command = None
        self.bg_color = bg_color
        self.thumb_color = thumb_color
        self.thumb_hover_color = thumb_hover_color
        self.top = 0.0
        self.bottom = 1.0
        self.dragging = False
        self.drag_start_y = 0
        self.drag_start_top = 0.0
        self.thumb_id = self.create_rectangle(0, 0, 0, 0, width=0)

        self.bind("<Button-1>", self._on_press)
        self.bind("<B1-Motion>", self._on_drag)
        self.bind("<ButtonRelease-1>", self._on_release)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Configure>", self._on_resize)

    def set(self, lo, hi):
        self.top = float(lo)
        self.bottom = float(hi)
        self._redraw()

    def _draw_rounded_rect(self, x, y, width, height, radius, color):
        radius = min(radius, width / 2, height / 2)
        points = [
            x + radius, y,
            x + width - radius, y,
            x + width, y,
            x + width, y + radius,
            x + width, y + height - radius,
            x + width, y + height,
            x + width - radius, y + height,
            x + radius, y + height,
            x, y + height,
            x, y + height - radius,
            x, y + radius,
            x, y,
        ]
        return self.create_polygon(points, smooth=True, fill=color, outline="", tags="thumb")

    def _redraw(self):
        height = self.winfo_height()
        width = self.winfo_width()
        if height <= 0 or width <= 0:
            return
        y1 = height * self.top
        y2 = height * self.bottom
        if y2 - y1 < 10:
            mid = (y1 + y2) / 2
            y1 = mid - 5
            y2 = mid + 5

        pad = 4
        thumb_width = width - 2 * pad
        thumb_height = y2 - y1

        self.delete("all")
        self.create_rectangle(0, 0, width, height, fill=self.bg_color, outline="", width=0)
        if thumb_width > 0 and thumb_height > 0:
            self.thumb_id = self._draw_rounded_rect(pad, y1, thumb_width, thumb_height, 4, self.thumb_color)

    def _on_resize(self, _event):
        self._redraw()

    def _on_press(self, event):
        height = self.winfo_height()
        if height == 0:
            return
        y1 = height * self.top
        y2 = height * self.bottom
        if y1 <= event.y <= y2:
            self.dragging = True
            self.drag_start_y = event.y
            self.drag_start_top = self.top
            self.itemconfig("thumb", fill=self.thumb_hover_color)
        elif self.command:
            pos = event.y / height
            self.command("moveto", pos - (self.bottom - self.top) / 2)

    def _on_drag(self, event):
        if self.dragging and self.command:
            self.command("moveto", self.drag_start_top + (event.y - self.drag_start_y) / self.winfo_height())

    def _on_release(self, event):
        self.dragging = False
        hover = 0 <= event.x <= self.winfo_width() and 0 <= event.y <= self.winfo_height()
        self.itemconfig(self.thumb_id, fill=self.thumb_hover_color if hover else self.thumb_color)

    def _on_enter(self, _event):
        self.itemconfig(self.thumb_id, fill=self.thumb_hover_color)

    def _on_leave(self, _event):
        if not self.dragging:
            self.itemconfig(self.thumb_id, fill=self.thumb_color)


class LabUI(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Лабораторная работа: кубические сплайны")
        self.geometry("1500x900")
        self.minsize(1220, 760)

        self.project_root = Path(__file__).resolve().parent.parent
        self.default_input = self.project_root / "input_examples" / "default_input.json"
        self.default_output = self.project_root / "output"
        self.default_output.mkdir(exist_ok=True)

        self.input_path_var = tk.StringVar(value=str(self.default_input))
        self.output_dir_var = tk.StringVar(value=str(self.default_output))
        self.solver_path_var = tk.StringVar(value=str(self._default_solver_path()))

        self.test_segments_var = tk.StringVar()
        self.base_segments_var = tk.StringVar()
        self.control_multiplier_var = tk.StringVar()
        self.tolerance_var = tk.StringVar()
        self.convergence_var = tk.StringVar()
        self.search_start_var = tk.StringVar()
        self.search_multiplier_var = tk.StringVar()
        self.search_max_var = tk.StringVar()
        self.include_second_var = tk.BooleanVar(value=True)

        self.result_data: dict | None = None
        self.case_entries: list[dict] = []
        self.dataset_var = tk.StringVar()
        self.current_table_mode = "comparison"
        self.text_scale_var = tk.DoubleVar(value=100.0)
        self.text_scale_label_var = tk.StringVar(value="100%")
        self.style = ttk.Style(self)

        self._init_fonts()
        self._configure_style()
        self._build_ui()
        self._load_input_file(self.default_input, show_message=False)

    def _init_fonts(self) -> None:
        self.font_specs = {
            "header": {"family": "Segoe UI", "size": 20, "weight": "bold"},
            "subheader": {"family": "Segoe UI", "size": 10},
            "label": {"family": "Segoe UI", "size": 9, "weight": "bold"},
            "section": {"family": "Segoe UI", "size": 10, "weight": "bold"},
            "card_title": {"family": "Segoe UI", "size": 12, "weight": "bold"},
            "body": {"family": "Segoe UI", "size": 10},
            "button": {"family": "Segoe UI", "size": 9, "weight": "bold"},
            "mono": {"family": "Consolas", "size": 10},
            "table": {"family": "Consolas", "size": 9},
            "table_heading": {"family": "Segoe UI", "size": 9, "weight": "bold"},
        }
        self.fonts = {
            name: tkfont.Font(root=self, **spec)
            for name, spec in self.font_specs.items()
        }

    def _scaled_size(self, base_size: int) -> int:
        return max(8, int(round(base_size * self.text_scale_var.get() / 100)))

    def _apply_font_scale(self) -> None:
        for name, spec in self.font_specs.items():
            self.fonts[name].configure(size=self._scaled_size(spec["size"]))

        self.text_scale_label_var.set(f"{int(round(self.text_scale_var.get()))}%")
        plt.rcParams["font.size"] = self.fonts["body"].cget("size")
        plt.rcParams["axes.titlesize"] = self.fonts["section"].cget("size")
        plt.rcParams["axes.labelsize"] = self.fonts["body"].cget("size")
        plt.rcParams["xtick.labelsize"] = self.fonts["body"].cget("size")
        plt.rcParams["ytick.labelsize"] = self.fonts["body"].cget("size")
        plt.rcParams["legend.fontsize"] = self.fonts["body"].cget("size")
        self._refresh_styles()

    def _on_text_scale_changed(self, value: str) -> None:
        self.text_scale_var.set(max(100.0, min(160.0, round(float(value)))))
        self._apply_font_scale()

    def _configure_style(self) -> None:
        self.configure(bg="#f3f4f6")

        try:
            self.style.theme_use("clam")
        except tk.TclError:
            pass

        self._apply_font_scale()

    def _refresh_styles(self) -> None:
        self.style.configure("TFrame", background="#f3f4f6")
        self.style.configure("TLabel", background="#f3f4f6", foreground="#111827", font=self.fonts["body"])
        self.style.configure("TButton", font=self.fonts["body"])
        self.style.configure("TCheckbutton", font=self.fonts["body"], background="#f3f4f6", foreground="#1f2937")
        self.style.configure("TLabelframe", background="#f3f4f6")
        self.style.configure("TLabelframe.Label", background="#f3f4f6", foreground="#374151", font=self.fonts["label"])
        self.style.configure("TCombobox", font=self.fonts["body"], arrowsize=14)
        self.style.configure("TNotebook", background="#f3f4f6")
        self.style.configure("TNotebook.Tab", font=self.fonts["body"], padding=(14, 8))
        self.style.configure("Card.TFrame", background="#ffffff")
        self.style.configure("Header.TLabel", font=self.fonts["header"], background="#f3f4f6", foreground="#111827")
        self.style.configure("Subheader.TLabel", font=self.fonts["subheader"], background="#f3f4f6", foreground="#6b7280")
        self.style.configure("Field.TLabel", font=self.fonts["label"], background="#ffffff", foreground="#374151")
        self.style.configure("Card.TCheckbutton", font=self.fonts["body"], background="#ffffff", foreground="#1f2937")
        self.style.configure(
            "TEntry",
            font=self.fonts["body"],
            fieldbackground="#f9fafb",
            foreground="#1f2937",
            borderwidth=0,
            relief="flat",
            padding=(10, 8),
        )
        self.style.configure(
            "Treeview",
            font=self.fonts["table"],
            rowheight=self.fonts["table"].metrics("linespace") + 12,
            background="#ffffff",
            fieldbackground="#ffffff",
            foreground="#1f2937",
            borderwidth=0,
        )
        self.style.configure(
            "Treeview.Heading",
            font=self.fonts["table_heading"],
            background="#f3f4f6",
            foreground="#6b7280",
            relief="flat",
            padding=(8, 8),
        )
        self.style.map("Treeview.Heading", background=[("active", "#e5e7eb")])

    def _default_solver_path(self) -> Path:
        candidates = [
            self.project_root / "build" / "Release" / "spline_solver.exe",
            self.project_root / "build" / "Debug" / "spline_solver.exe",
            self.project_root / "build" / "spline_solver",
        ]
        for candidate in candidates:
            if candidate.exists():
                return candidate
        return candidates[0]

    def _build_ui(self) -> None:
        root = ttk.Frame(self, padding=12)
        root.pack(fill=tk.BOTH, expand=True)

        ttk.Label(root, text="Интерполирующие кубические сплайны", style="Header.TLabel").pack(anchor=tk.W)
        ttk.Label(
            root,
            text="Вариант 6: a = 1, b = pi, f(x) = sin(x + 1) / x. Backend на C++, UI на Python.",
        ).pack(anchor=tk.W, pady=(0, 10))

        paths = ttk.LabelFrame(root, text="Пути", padding=10)
        paths.pack(fill=tk.X)
        self._add_path_row(paths, 0, "Solver", self.solver_path_var, self.pick_solver)
        self._add_path_row(paths, 1, "Input JSON", self.input_path_var, self.pick_input)
        self._add_path_row(paths, 2, "Output dir", self.output_dir_var, self.pick_output)

        params = ttk.LabelFrame(root, text="Параметры расчета", padding=10)
        params.pack(fill=tk.X, pady=(10, 0))
        fields = [
            ("testSegments", self.test_segments_var),
            ("baseSegments", self.base_segments_var),
            ("controlMultiplier", self.control_multiplier_var),
            ("tolerance", self.tolerance_var),
            ("convergenceSegments", self.convergence_var),
            ("searchStartSegments", self.search_start_var),
            ("searchMultiplier", self.search_multiplier_var),
            ("searchMaxSegments", self.search_max_var),
        ]
        for index, (label, var) in enumerate(fields):
            row = index // 4
            col = (index % 4) * 2
            ttk.Label(params, text=label).grid(row=row, column=col, sticky="w", padx=(0, 6), pady=4)
            ttk.Entry(params, textvariable=var, width=18).grid(row=row, column=col + 1, sticky="ew", padx=(0, 14), pady=4)
        ttk.Checkbutton(params, text="Показывать вторую производную", variable=self.include_second_var).grid(
            row=2, column=0, columnspan=4, sticky="w", pady=(8, 0)
        )
        for column in range(8):
            params.columnconfigure(column, weight=1 if column % 2 == 1 else 0)

        actions = ttk.Frame(root)
        actions.pack(fill=tk.X, pady=(10, 0))
        ttk.Button(actions, text="Запустить расчет", command=self.run_solver).pack(side=tk.LEFT, padx=(0, 8))
        ttk.Button(actions, text="Загрузить result.json", command=self.load_result_from_output).pack(side=tk.LEFT, padx=(0, 8))
        ttk.Button(actions, text="Обновить таблицы", command=self.refresh_current_case).pack(side=tk.LEFT, padx=(0, 8))
        ttk.Button(actions, text="График F и S", command=self.plot_current_function).pack(side=tk.LEFT, padx=(0, 8))
        ttk.Button(actions, text="Графики производных", command=self.plot_current_derivatives).pack(side=tk.LEFT, padx=(0, 8))
        ttk.Button(actions, text="Графики ошибок", command=self.plot_current_errors).pack(side=tk.LEFT, padx=(0, 8))
        ttk.Button(actions, text="Сходимость f(x)", command=lambda: self.plot_convergence("convergenceMain")).pack(side=tk.LEFT, padx=(0, 8))
        ttk.Button(actions, text="Сходимость f(x)+cos(10x)", command=lambda: self.plot_convergence("convergenceOscillatory")).pack(side=tk.LEFT)

        select_frame = ttk.Frame(root)
        select_frame.pack(fill=tk.X, pady=(10, 0))
        ttk.Label(select_frame, text="Набор данных:").pack(side=tk.LEFT)
        self.dataset_combo = ttk.Combobox(select_frame, textvariable=self.dataset_var, state="readonly", width=45)
        self.dataset_combo.pack(side=tk.LEFT, padx=(8, 0))
        self.dataset_combo.bind("<<ComboboxSelected>>", lambda _event: self.refresh_current_case())

        self.summary = tk.Text(root, height=10, wrap="word", font=("Consolas", 10))
        self.summary.pack(fill=tk.X, pady=(10, 0))

        notebook = ttk.Notebook(root)
        notebook.pack(fill=tk.BOTH, expand=True, pady=(10, 0))

        coeff_frame = ttk.Frame(notebook, padding=6)
        comp_frame = ttk.Frame(notebook, padding=6)
        notebook.add(coeff_frame, text="Коэффициенты сплайна")
        notebook.add(comp_frame, text="Сравнение F и S")

        self.coeff_table = self._make_table(coeff_frame)
        self.comp_table = self._make_table(comp_frame)

    def _add_path_row(self, parent: ttk.LabelFrame, row: int, label: str, variable: tk.StringVar, command) -> None:
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", padx=(0, 8), pady=4)
        ttk.Entry(parent, textvariable=variable).grid(row=row, column=1, sticky="ew", padx=(0, 8), pady=4)
        ttk.Button(parent, text="...", width=4, command=command).grid(row=row, column=2, pady=4)
        parent.columnconfigure(1, weight=1)

    def _make_table(self, parent: ttk.Frame) -> ttk.Treeview:
        frame = ttk.Frame(parent)
        frame.pack(fill=tk.BOTH, expand=True)
        table = ttk.Treeview(frame, show="headings")
        yscroll = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=table.yview)
        xscroll = ttk.Scrollbar(frame, orient=tk.HORIZONTAL, command=table.xview)
        table.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)
        table.grid(row=0, column=0, sticky="nsew")
        yscroll.grid(row=0, column=1, sticky="ns")
        xscroll.grid(row=1, column=0, sticky="ew")
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(0, weight=1)
        return table

    def _load_input_file(self, path: Path, show_message: bool = True) -> None:
        try:
            with path.open("r", encoding="utf-8") as file:
                data = json.load(file)
        except Exception as ex:
            if show_message:
                messagebox.showerror("Ошибка", f"Не удалось открыть JSON:\n{ex}")
            return

        self.input_path_var.set(str(path))
        self.test_segments_var.set(str(data.get("testSegments", 4)))
        self.base_segments_var.set(str(data.get("baseSegments", 16)))
        self.control_multiplier_var.set(str(data.get("controlMultiplier", 20)))
        self.tolerance_var.set(str(data.get("tolerance", 1e-6)))
        self.convergence_var.set(", ".join(str(value) for value in data.get("convergenceSegments", [8, 16, 32, 64])))
        self.search_start_var.set(str(data.get("searchStartSegments", 8)))
        self.search_multiplier_var.set(str(data.get("searchMultiplier", 2)))
        self.search_max_var.set(str(data.get("searchMaxSegments", 4096)))
        self.include_second_var.set(bool(data.get("includeSecondDerivative", True)))
        if show_message:
            messagebox.showinfo("Готово", f"Параметры загружены из:\n{path}")

    def _build_input_payload(self) -> dict:
        values = [part.strip() for part in self.convergence_var.get().replace(";", ",").split(",") if part.strip()]
        if not values:
            raise ValueError("Поле convergenceSegments не должно быть пустым.")
        return {
            "testSegments": int(self.test_segments_var.get()),
            "baseSegments": int(self.base_segments_var.get()),
            "controlMultiplier": int(self.control_multiplier_var.get()),
            "tolerance": float(self.tolerance_var.get().replace(",", ".")),
            "convergenceSegments": [int(value) for value in values],
            "searchStartSegments": int(self.search_start_var.get()),
            "searchMultiplier": int(self.search_multiplier_var.get()),
            "searchMaxSegments": int(self.search_max_var.get()),
            "includeSecondDerivative": bool(self.include_second_var.get()),
        }

    def _result_path(self) -> Path:
        return Path(self.output_dir_var.get()) / "result.json"

    def _read_result(self) -> dict:
        path = self._result_path()
        with path.open("r", encoding="utf-8") as file:
            return json.load(file)

    def _populate_case_entries(self, data: dict) -> None:
        self.case_entries = [
            {"label": "Тестовая phi(x)", "case": data["testCase"], "base": "test"},
            {"label": "Основная f(x)", "case": data["mainCase"], "base": "main"},
            {"label": "Осциллирующая f(x)+cos(10x)", "case": data["oscillatoryCase"], "base": "oscillatory"},
            {"label": "Точность eps для f(x)", "case": data["toleranceMain"]["analysis"], "base": "main"},
            {"label": "Точность eps для f(x)+cos(10x)", "case": data["toleranceOscillatory"]["analysis"], "base": "oscillatory"},
        ]
        labels = [entry["label"] for entry in self.case_entries]
        self.dataset_combo["values"] = labels
        if labels and self.dataset_var.get() not in labels:
            self.dataset_var.set(labels[0])

    def _selected_case_entry(self) -> dict:
        if not self.case_entries:
            raise RuntimeError("Нет загруженных результатов.")
        current = self.dataset_var.get()
        for entry in self.case_entries:
            if entry["label"] == current:
                return entry
        return self.case_entries[0]

    def _show_summary(self, entry: dict) -> None:
        case = entry["case"]
        summary = case["summary"]
        lines = [
            f"{entry['label']}",
            f"Формула: {case['formula']}",
            f"Граничные условия: {case['boundaryDescription']}",
            f"n = {summary['n']}, N = {summary['controlN']}",
            f"max |F-S| = {summary['functionError']['value']:.6e} при x = {summary['functionError']['x']:.6f}",
            f"max |F'-S'| = {summary['firstDerivativeError']['value']:.6e} при x = {summary['firstDerivativeError']['x']:.6f}",
        ]
        if case.get("includeSecondDerivative", True):
            lines.append(
                f"max |F''-S''| = {summary['secondDerivativeError']['value']:.6e} при x = {summary['secondDerivativeError']['x']:.6f}"
            )
        if self.result_data and entry["base"] == "main":
            study = self.result_data["convergenceMain"]
            lines.append(f"Оценка порядка: p(F)={study['functionOrder']:.3f}, p(F')={study['firstDerivativeOrder']:.3f}, p(F'')={study['secondDerivativeOrder']:.3f}")
        if self.result_data and entry["base"] == "oscillatory":
            study = self.result_data["convergenceOscillatory"]
            lines.append(f"Оценка порядка: p(F)={study['functionOrder']:.3f}, p(F')={study['firstDerivativeOrder']:.3f}, p(F'')={study['secondDerivativeOrder']:.3f}")

        self.summary.configure(state=tk.NORMAL)
        self.summary.delete("1.0", tk.END)
        self.summary.insert(tk.END, "\n".join(lines))
        self.summary.configure(state=tk.DISABLED)

    def _fill_coeff_table(self, case: dict) -> None:
        columns = ["i", "xLeft", "xRight", "a", "b", "c", "d"]
        self.coeff_table.delete(*self.coeff_table.get_children())
        self.coeff_table["columns"] = columns
        for column in columns:
            self.coeff_table.heading(column, text=column)
            self.coeff_table.column(column, width=110, stretch=True)
        for row in case["coefficientRows"]:
            self.coeff_table.insert("", tk.END, values=[row[column] if column == "i" else f"{row[column]:.8f}" for column in columns])

    def _fill_comp_table(self, case: dict) -> None:
        columns = ["j", "x", "f", "s", "diff", "fPrime", "sPrime", "diffPrime", "fSecond", "sSecond", "diffSecond"]
        self.comp_table.delete(*self.comp_table.get_children())
        self.comp_table["columns"] = columns
        for column in columns:
            self.comp_table.heading(column, text=column)
            self.comp_table.column(column, width=115, stretch=True)
        for row in case["comparisonRows"]:
            values = [row["j"]] + [f"{row[column]:.8e}" if column.startswith("diff") else f"{row[column]:.8f}" for column in columns[1:]]
            self.comp_table.insert("", tk.END, values=values)

    def refresh_current_case(self) -> None:
        if not self.result_data:
            return
        entry = self._selected_case_entry()
        self._show_summary(entry)
        self._fill_coeff_table(entry["case"])
        self._fill_comp_table(entry["case"])

    def pick_solver(self) -> None:
        path = filedialog.askopenfilename(filetypes=[("Executable", "*.exe"), ("All files", "*.*")])
        if path:
            self.solver_path_var.set(path)

    def pick_input(self) -> None:
        path = filedialog.askopenfilename(filetypes=[("JSON", "*.json")])
        if path:
            self._load_input_file(Path(path))

    def pick_output(self) -> None:
        path = filedialog.askdirectory()
        if path:
            self.output_dir_var.set(path)

    def load_result_from_output(self) -> None:
        try:
            self.result_data = self._read_result()
        except Exception as ex:
            messagebox.showerror("Ошибка", f"Не удалось открыть result.json:\n{ex}")
            return
        self._populate_case_entries(self.result_data)
        self.refresh_current_case()

    def run_solver(self) -> None:
        solver = Path(self.solver_path_var.get())
        if not solver.exists():
            messagebox.showerror("Ошибка", "Не найден solver. Сначала соберите backend через .\\run.ps1 -Mode build")
            return

        try:
            payload = self._build_input_payload()
        except Exception as ex:
            messagebox.showerror("Ошибка ввода", str(ex))
            return

        output_dir = Path(self.output_dir_var.get())
        output_dir.mkdir(parents=True, exist_ok=True)
        input_json = output_dir / "_ui_runtime_input.json"
        with input_json.open("w", encoding="utf-8") as file:
            json.dump(payload, file, ensure_ascii=False, indent=2)

        command = [str(solver), str(input_json), str(output_dir)]
        try:
            completed = subprocess.run(command, capture_output=True, text=True, check=True, encoding="utf-8", errors="replace")
        except subprocess.CalledProcessError as ex:
            messagebox.showerror("Ошибка запуска", ex.stderr or ex.stdout or str(ex))
            return

        self.load_result_from_output()
        messagebox.showinfo("Готово", completed.stdout.strip() or "Расчет завершен.")

    def _get_current_case(self) -> dict:
        if not self.result_data:
            raise RuntimeError("Сначала выполните расчет или загрузите result.json.")
        return self._selected_case_entry()["case"]

    def plot_current_function(self) -> None:
        try:
            case = self._get_current_case()
        except Exception as ex:
            messagebox.showerror("Ошибка", str(ex))
            return
        x = [row["x"] for row in case["comparisonRows"]]
        f = [row["f"] for row in case["comparisonRows"]]
        s = [row["s"] for row in case["comparisonRows"]]
        plt.figure(case["title"] + ": F and S", figsize=(10, 5))
        plt.plot(x, f, label="F(x)", linewidth=2)
        plt.plot(x, s, label="S(x)", linestyle="--")
        plt.title(case["title"])
        plt.xlabel("x")
        plt.ylabel("value")
        plt.grid(True, alpha=0.3)
        plt.legend()
        plt.tight_layout()
        plt.show()

    def plot_current_derivatives(self) -> None:
        try:
            case = self._get_current_case()
        except Exception as ex:
            messagebox.showerror("Ошибка", str(ex))
            return
        rows = case["comparisonRows"]
        x = [row["x"] for row in rows]
        has_second = case.get("includeSecondDerivative", True)
        fig, axes = plt.subplots(2 if has_second else 1, 1, figsize=(10, 7), sharex=True)
        axes = list(axes if hasattr(axes, "__iter__") else [axes])
        axes[0].plot(x, [row["fPrime"] for row in rows], label="F'(x)")
        axes[0].plot(x, [row["sPrime"] for row in rows], label="S'(x)", linestyle="--")
        axes[0].grid(True, alpha=0.3)
        axes[0].legend()
        axes[0].set_ylabel("first derivative")
        if has_second:
            axes[1].plot(x, [row["fSecond"] for row in rows], label="F''(x)")
            axes[1].plot(x, [row["sSecond"] for row in rows], label="S''(x)", linestyle="--")
            axes[1].grid(True, alpha=0.3)
            axes[1].legend()
            axes[1].set_ylabel("second derivative")
            axes[1].set_xlabel("x")
        else:
            axes[0].set_xlabel("x")
        fig.suptitle(case["title"])
        plt.tight_layout()
        plt.show()

    def plot_current_errors(self) -> None:
        try:
            case = self._get_current_case()
        except Exception as ex:
            messagebox.showerror("Ошибка", str(ex))
            return
        rows = case["comparisonRows"]
        x = [row["x"] for row in rows]
        fig, axes = plt.subplots(3, 1, figsize=(10, 8), sharex=True)
        axes[0].plot(x, [row["diff"] for row in rows], color="#d97706")
        axes[0].set_ylabel("F-S")
        axes[1].plot(x, [row["diffPrime"] for row in rows], color="#2563eb")
        axes[1].set_ylabel("F'-S'")
        axes[2].plot(x, [row["diffSecond"] for row in rows], color="#059669")
        axes[2].set_ylabel("F''-S''")
        axes[2].set_xlabel("x")
        for axis in axes:
            axis.grid(True, alpha=0.3)
        fig.suptitle(case["title"] + ": errors")
        plt.tight_layout()
        plt.show()

    def plot_convergence(self, key: str) -> None:
        if not self.result_data:
            messagebox.showerror("Ошибка", "Сначала выполните расчет.")
            return
        study = self.result_data[key]
        rows = study["rows"]
        n = [row["n"] for row in rows]
        plt.figure(study["title"] + ": convergence", figsize=(9, 5))
        plt.loglog(n, [row["functionError"] for row in rows], marker="o", label="max |F-S|")
        plt.loglog(n, [row["firstDerivativeError"] for row in rows], marker="o", label="max |F'-S'|")
        plt.loglog(n, [row["secondDerivativeError"] for row in rows], marker="o", label="max |F''-S''|")
        plt.xlabel("n")
        plt.ylabel("error")
        plt.title(study["title"])
        plt.grid(True, which="both", alpha=0.3)
        plt.legend()
        plt.tight_layout()
        plt.show()


    def _build_ui(self) -> None:
        shell = ttk.Frame(self)
        shell.pack(fill=tk.BOTH, expand=True, padx=24, pady=24)

        header = ttk.Frame(shell)
        header.pack(fill=tk.X, anchor="nw", pady=(0, 20))
        header_left = ttk.Frame(header)
        header_left.pack(side=tk.LEFT, fill=tk.X, expand=True)
        header_right = ttk.Frame(header)
        header_right.pack(side=tk.RIGHT, anchor="ne")

        ttk.Label(header_left, text="Численные методы", style="Subheader.TLabel").pack(anchor="w")
        ttk.Label(header_left, text="Лабораторная работа №2", style="Header.TLabel").pack(anchor="w")
        ttk.Label(
            header_left,
            text="Интерполирующие кубические сплайны · Вариант 6 · a = 1, b = pi, f(x) = sin(x + 1) / x",
            style="Subheader.TLabel",
        ).pack(anchor="w", pady=(4, 0))

        ttk.Label(header_right, text="Размер текста", style="Field.TLabel").pack(anchor="e")
        scale_row = ttk.Frame(header_right)
        scale_row.pack(anchor="e", pady=(6, 0))
        ttk.Label(scale_row, text="100%", style="Subheader.TLabel").pack(side=tk.LEFT, padx=(0, 8))
        ttk.Scale(
            scale_row,
            from_=100,
            to=160,
            orient=tk.HORIZONTAL,
            length=170,
            variable=self.text_scale_var,
            command=self._on_text_scale_changed,
        ).pack(side=tk.LEFT)
        ttk.Label(scale_row, textvariable=self.text_scale_label_var, style="Subheader.TLabel", width=5).pack(side=tk.LEFT, padx=(8, 0))

        grid = ttk.Frame(shell)
        grid.pack(fill=tk.BOTH, expand=True)
        grid.columnconfigure(0, weight=1, minsize=360)
        grid.columnconfigure(1, weight=3)
        grid.rowconfigure(0, weight=1)

        left_col = ttk.Frame(grid)
        left_col.grid(row=0, column=0, sticky="nsew", padx=(0, 22))
        right_col = ttk.Frame(grid)
        right_col.grid(row=0, column=1, sticky="nsew")

        self._build_config_card(left_col)
        ttk.Frame(left_col, height=20).pack(fill=tk.X)
        self._build_actions_card(left_col)

        self._build_summary_card(right_col)
        ttk.Frame(right_col, height=20).pack(fill=tk.X)
        self._build_table_card(right_col)

    def _build_config_card(self, parent):
        card = RoundedFrame(parent, bg_color="#ffffff", corner_radius=16, padding=20, autoresize=False, height=610)
        card.pack(fill=tk.X)
        inner = card.inner_frame

        ttk.Label(inner, text="Конфигурация и ввод", style="Field.TLabel", font=self.fonts["card_title"]).pack(anchor="w", pady=(0, 16))

        scroll_outer = ttk.Frame(inner, style="Card.TFrame")
        scroll_outer.pack(fill=tk.BOTH, expand=True)
        scroll_canvas = tk.Canvas(scroll_outer, highlightthickness=0, borderwidth=0, background="#ffffff")
        scroll_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        scroll_bar = CustomScrollbar(scroll_outer, width=12, bg_color="#ffffff", thumb_color="#d1d5db", thumb_hover_color="#9ca3af")
        scroll_bar.pack(side=tk.RIGHT, fill=tk.Y, pady=2)
        scroll_bar.command = scroll_canvas.yview
        scroll_canvas.configure(yscrollcommand=scroll_bar.set)

        form_inner = ttk.Frame(scroll_canvas, style="Card.TFrame")
        form_window = scroll_canvas.create_window(0, 0, window=form_inner, anchor="nw")
        form_inner.bind("<Configure>", lambda _event: scroll_canvas.configure(scrollregion=scroll_canvas.bbox("all")))
        scroll_canvas.bind("<Configure>", lambda event: scroll_canvas.itemconfigure(form_window, width=event.width))
        self._bind_mousewheel_scroll(scroll_canvas, scroll_canvas)
        self._bind_mousewheel_scroll(form_inner, scroll_canvas)

        self._create_input_field(form_inner, "Исполняемый файл решателя", self.solver_path_var, self.pick_solver)
        self._create_input_field(form_inner, "Файл входного JSON", self.input_path_var, self.pick_input)
        self._create_input_field(form_inner, "Каталог результатов", self.output_dir_var, self.pick_output)

        self._create_section_title(form_inner, "Параметры расчёта", top_pad=4)
        self._create_parameter_row(form_inner, "Число участков для теста", self.test_segments_var, "Базовое число участков", self.base_segments_var)
        self._create_parameter_row(form_inner, "Множитель контрольной сетки", self.control_multiplier_var, "Требуемая точность ε", self.tolerance_var)
        self._create_parameter_row(form_inner, "Старт поиска n", self.search_start_var, "Множитель увеличения n", self.search_multiplier_var)
        self._create_parameter_row(form_inner, "Максимальное n", self.search_max_var)
        self._create_wide_field(form_inner, "Список n для исследования сходимости", self.convergence_var)

        check_frame = ttk.Frame(form_inner, style="Card.TFrame")
        check_frame.pack(fill=tk.X, pady=(0, 12))
        ttk.Label(check_frame, text="Дополнительно", style="Field.TLabel").pack(anchor="w", pady=(0, 4))
        ttk.Checkbutton(
            check_frame,
            text="Показывать вторую производную в таблицах и на графиках",
            variable=self.include_second_var,
            style="Card.TCheckbutton",
        ).pack(anchor="w")

        buttons_frame = ttk.Frame(inner, style="Card.TFrame")
        buttons_frame.pack(fill=tk.X, pady=(16, 0))
        RoundedButton(buttons_frame, text="Запустить расчёт", command=self.run_solver, width=300, bg_color="#3b82f6", hover_color="#2563eb", font=self.fonts["button"]).pack(fill=tk.X, pady=(0, 10))
        RoundedButton(
            buttons_frame,
            text="Загрузить готовый результат",
            command=self.load_result_from_output,
            width=300,
            bg_color="#e5e7eb",
            fg_color="#1f2937",
            hover_color="#d1d5db",
            font=self.fonts["button"],
        ).pack(fill=tk.X)

    def _build_actions_card(self, parent):
        card = RoundedFrame(parent, bg_color="#ffffff", corner_radius=16, padding=20, autoresize=False)
        card.pack(fill=tk.BOTH, expand=True)
        inner = card.inner_frame

        ttk.Label(inner, text="Визуализация", style="Field.TLabel", font=self.fonts["card_title"]).pack(anchor="w", pady=(0, 16))
        RoundedButton(inner, text="Функция и сплайн", command=self.plot_current_function, bg_color="#e5e7eb", fg_color="#1f2937", hover_color="#d1d5db", width=300, font=self.fonts["button"]).pack(fill=tk.X, pady=(0, 10))
        RoundedButton(inner, text="Производные", command=self.plot_current_derivatives, bg_color="#e5e7eb", fg_color="#1f2937", hover_color="#d1d5db", width=300, font=self.fonts["button"]).pack(fill=tk.X, pady=(0, 10))
        RoundedButton(inner, text="Погрешности", command=self.plot_current_errors, bg_color="#e5e7eb", fg_color="#1f2937", hover_color="#d1d5db", width=300, font=self.fonts["button"]).pack(fill=tk.X, pady=(0, 10))
        RoundedButton(inner, text="Сходимость для основной функции", command=lambda: self.plot_convergence("convergenceMain"), bg_color="#e5e7eb", fg_color="#1f2937", hover_color="#d1d5db", width=300, font=self.fonts["button"]).pack(fill=tk.X, pady=(0, 10))
        RoundedButton(inner, text="Сходимость для осциллирующей функции", command=lambda: self.plot_convergence("convergenceOscillatory"), bg_color="#e5e7eb", fg_color="#1f2937", hover_color="#d1d5db", width=300, font=self.fonts["button"]).pack(fill=tk.X)

    def _build_summary_card(self, parent):
        card = RoundedFrame(parent, bg_color="#ffffff", corner_radius=16, padding=20, autoresize=False, height=250)
        card.pack(fill=tk.X)
        inner = card.inner_frame

        ttk.Label(inner, text="Сводка результатов", style="Field.TLabel", font=self.fonts["card_title"]).pack(anchor="w", pady=(0, 8))
        container = ttk.Frame(inner, style="Card.TFrame")
        container.pack(fill=tk.BOTH, expand=True)

        scrollbar = CustomScrollbar(container, width=12, bg_color="#ffffff", thumb_color="#d1d5db", thumb_hover_color="#9ca3af")
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, pady=2)

        self.summary = tk.Text(container, height=10, wrap=tk.WORD, bd=0, padx=0, pady=0, font=self.fonts["mono"], background="#ffffff", foreground="#374151", yscrollcommand=scrollbar.set)
        self.summary.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.summary.configure(state=tk.DISABLED)
        scrollbar.command = self.summary.yview

    def _build_table_card(self, parent):
        card = RoundedFrame(parent, bg_color="#ffffff", corner_radius=16, padding=20, autoresize=False)
        card.pack(fill=tk.BOTH, expand=True)
        inner = card.inner_frame

        header_frame = ttk.Frame(inner, style="Card.TFrame")
        header_frame.pack(fill=tk.X, pady=(0, 12))
        self.table_title = ttk.Label(header_frame, text="Таблица сравнения функции и сплайна", style="Field.TLabel", font=self.fonts["card_title"])
        self.table_title.pack(side=tk.LEFT)

        controls_frame = ttk.Frame(header_frame, style="Card.TFrame")
        controls_frame.pack(side=tk.RIGHT)
        ttk.Label(controls_frame, text="Набор данных:", style="Field.TLabel").pack(side=tk.LEFT, padx=(0, 8))
        self.dataset_combo = ttk.Combobox(controls_frame, textvariable=self.dataset_var, state="readonly", width=34)
        self.dataset_combo.pack(side=tk.LEFT, padx=(0, 12))
        self.dataset_combo.bind("<<ComboboxSelected>>", lambda _event: self.refresh_current_case())

        RoundedButton(controls_frame, text="Сравнение", command=lambda: self._switch_table_mode("comparison"), width=90, height=28, bg_color="#e5e7eb", fg_color="#374151", hover_color="#d1d5db", corner_radius=14, font=self.fonts["button"]).pack(side=tk.LEFT, padx=(0, 8))
        RoundedButton(controls_frame, text="Коэффициенты", command=lambda: self._switch_table_mode("coefficients"), width=100, height=28, bg_color="#e5e7eb", fg_color="#374151", hover_color="#d1d5db", corner_radius=14, font=self.fonts["button"]).pack(side=tk.LEFT)

        container = ttk.Frame(inner, style="Card.TFrame")
        container.pack(fill=tk.BOTH, expand=True)
        self.table_scrollbar = CustomScrollbar(container, width=12, bg_color="#ffffff", thumb_color="#d1d5db", thumb_hover_color="#9ca3af")
        self.table_scrollbar.pack(side=tk.RIGHT, fill=tk.Y, pady=2)
        self.table = ttk.Treeview(container, show="headings", yscrollcommand=self.table_scrollbar.set)
        self.table.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.table_scrollbar.command = self.table.yview

    def _create_input_field(self, parent, label, variable, command):
        ttk.Label(parent, text=label, style="Field.TLabel").pack(anchor="w", pady=(0, 4))
        container = ttk.Frame(parent, style="Card.TFrame")
        container.pack(fill=tk.X, pady=(0, 12))
        ttk.Entry(container, textvariable=variable, font=self.fonts["body"]).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
        ttk.Button(container, text="...", width=3, command=command).pack(side=tk.RIGHT)

    def _create_section_title(self, parent, text, top_pad=10):
        ttk.Label(parent, text=text, style="Field.TLabel", font=self.fonts["section"]).pack(anchor="w", pady=(top_pad, 8))

    def _create_parameter_row(self, parent, label1, var1, label2=None, var2=None):
        row = ttk.Frame(parent, style="Card.TFrame")
        row.pack(fill=tk.X, pady=(0, 8))

        left = ttk.Frame(row, style="Card.TFrame")
        left.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8 if label2 else 0))
        ttk.Label(left, text=label1, style="Field.TLabel").pack(anchor="w", pady=(0, 4))
        ttk.Entry(left, textvariable=var1).pack(fill=tk.X)

        if label2 and var2:
            right = ttk.Frame(row, style="Card.TFrame")
            right.pack(side=tk.LEFT, fill=tk.X, expand=True)
            ttk.Label(right, text=label2, style="Field.TLabel").pack(anchor="w", pady=(0, 4))
            ttk.Entry(right, textvariable=var2).pack(fill=tk.X)

    def _create_wide_field(self, parent, label, variable):
        container = ttk.Frame(parent, style="Card.TFrame")
        container.pack(fill=tk.X, pady=(0, 8))
        ttk.Label(container, text=label, style="Field.TLabel").pack(anchor="w", pady=(0, 4))
        ttk.Entry(container, textvariable=variable).pack(fill=tk.X)

    def _bind_mousewheel_scroll(self, widget, canvas) -> None:
        def on_mousewheel(event) -> None:
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        widget.bind("<Enter>", lambda _event: canvas.bind_all("<MouseWheel>", on_mousewheel))
        widget.bind("<Leave>", lambda _event: canvas.unbind_all("<MouseWheel>"))

    def _populate_case_entries(self, data: dict) -> None:
        self.case_entries = [
            {"label": "Тестовая функция φ(x)", "case": data["testCase"], "base": "test"},
            {"label": "Основная функция f(x)", "case": data["mainCase"], "base": "main"},
            {"label": "Осциллирующая функция f(x) + cos(10x)", "case": data["oscillatoryCase"], "base": "oscillatory"},
            {"label": "Основная функция при достижении точности ε", "case": data["toleranceMain"]["analysis"], "base": "main"},
            {"label": "Осциллирующая функция при достижении точности ε", "case": data["toleranceOscillatory"]["analysis"], "base": "oscillatory"},
        ]
        labels = [entry["label"] for entry in self.case_entries]
        self.dataset_combo["values"] = labels
        if labels and self.dataset_var.get() not in labels:
            self.dataset_var.set(labels[0])

    def _show_summary(self, entry: dict) -> None:
        case = entry["case"]
        summary = case["summary"]
        lines = [
            entry["label"],
            f"Формула: {case['formula']}",
            f"Граничные условия: {case['boundaryDescription']}",
            f"Сетка сплайна: n = {summary['n']}",
            f"Контрольная сетка: N = {summary['controlN']}",
            f"Максимальная погрешность функции: {self._format_number(summary['functionError']['value'], precision=6, scientific=True)} при x = {self._format_number(summary['functionError']['x'], precision=6)}",
            f"Максимальная погрешность первой производной: {self._format_number(summary['firstDerivativeError']['value'], precision=6, scientific=True)} при x = {self._format_number(summary['firstDerivativeError']['x'], precision=6)}",
        ]
        if case.get("includeSecondDerivative", True):
            lines.append(
                f"Максимальная погрешность второй производной: {self._format_number(summary['secondDerivativeError']['value'], precision=6, scientific=True)} при x = {self._format_number(summary['secondDerivativeError']['x'], precision=6)}"
            )
        if self.result_data and entry["base"] == "main":
            study = self.result_data["convergenceMain"]
            lines.append(
                f"Оценка порядка сходимости: p(F)={self._format_number(study['functionOrder'], precision=3)}, p(F')={self._format_number(study['firstDerivativeOrder'], precision=3)}, p(F'')={self._format_number(study['secondDerivativeOrder'], precision=3)}"
            )
        if self.result_data and entry["base"] == "oscillatory":
            study = self.result_data["convergenceOscillatory"]
            lines.append(
                f"Оценка порядка сходимости: p(F)={self._format_number(study['functionOrder'], precision=3)}, p(F')={self._format_number(study['firstDerivativeOrder'], precision=3)}, p(F'')={self._format_number(study['secondDerivativeOrder'], precision=3)}"
            )
        lines.append("")
        lines.append("Сплайны на всех отрезках:")
        lines.extend(self._format_spline_segments(case))

        self.summary.configure(state=tk.NORMAL)
        self.summary.delete("1.0", tk.END)
        self.summary.insert(tk.END, "\n".join(lines))
        self.summary.configure(state=tk.DISABLED)

    def _format_spline_segments(self, case: dict) -> list[str]:
        segments = []
        for row in case["coefficientRows"]:
            basis = self._format_shift_basis(row["xRight"])
            quad = row["c"] / 2.0
            cubic = row["d"] / 6.0
            segments.append(
                f"S_{row['i']}(x) = {self._format_number(row['a'], precision=6, scientific=True)} "
                f"{self._format_signed_term(row['b'], basis)} "
                f"{self._format_signed_term(quad, f'{basis}^2')} "
                f"{self._format_signed_term(cubic, f'{basis}^3')}, "
                f"x in [{self._format_number(row['xLeft'], precision=6)}, {self._format_number(row['xRight'], precision=6)}]"
            )
        return segments

    def _format_signed_term(self, value: float, basis: str) -> str:
        sign = "+" if value >= 0 else "-"
        return f"{sign} {self._format_number(abs(value), precision=6, scientific=True)} * {basis}"

    def _format_shift_basis(self, shift: float) -> str:
        if abs(shift) < 1e-12:
            return "x"
        operation = "-" if shift >= 0 else "+"
        return f"(x {operation} {self._format_number(abs(shift), precision=6)})"

    @staticmethod
    def _format_number(value: float, *, precision: int = 8, scientific: bool = False) -> str:
        if abs(value) < 1e-12:
            return "0"

        if scientific:
            mantissa, exponent = f"{value:.{precision}e}".split("e")
            mantissa = mantissa.rstrip("0").rstrip(".")
            return f"{mantissa}e{int(exponent):+d}"

        text = f"{value:.{precision}f}".rstrip("0").rstrip(".")
        return text if text != "-0" else "0"

    def _switch_table_mode(self, mode: str):
        self.current_table_mode = mode
        self.table_title.configure(
            text="Таблица сравнения функции и сплайна" if mode == "comparison" else "Таблица коэффициентов сплайна"
        )
        self.refresh_current_case()

    def _fill_coeff_table(self, case: dict) -> None:
        columns = [
            ("i", "i", 60),
            ("xLeft", "x(i-1)", 110),
            ("xRight", "x(i)", 110),
            ("a", "a(i)", 110),
            ("b", "b(i)", 110),
            ("c", "c(i)", 110),
            ("d", "d(i)", 110),
        ]
        self.table.delete(*self.table.get_children())
        self.table["columns"] = [column[0] for column in columns]
        for name, title, width in columns:
            self.table.heading(name, text=title)
            self.table.column(name, width=width, stretch=True)
        for row in case["coefficientRows"]:
            values = [row["i"]] + [self._format_number(row[key]) for key in ["xLeft", "xRight", "a", "b", "c", "d"]]
            self.table.insert("", tk.END, values=values)

    def _fill_comp_table(self, case: dict) -> None:
        columns = [
            ("j", "j", 60),
            ("x", "x_j", 100),
            ("f", "F(x_j)", 115),
            ("s", "S(x_j)", 115),
            ("diff", "F-S", 115),
            ("fPrime", "F'(x_j)", 115),
            ("sPrime", "S'(x_j)", 115),
            ("diffPrime", "F'-S'", 115),
            ("fSecond", "F''(x_j)", 115),
            ("sSecond", "S''(x_j)", 115),
            ("diffSecond", "F''-S''", 115),
        ]
        self.table.delete(*self.table.get_children())
        self.table["columns"] = [column[0] for column in columns]
        for name, title, width in columns:
            self.table.heading(name, text=title)
            self.table.column(name, width=width, stretch=True)
        for row in case["comparisonRows"]:
            values = [
                row["j"],
                self._format_number(row["x"]),
                self._format_number(row["f"]),
                self._format_number(row["s"]),
                self._format_number(row["diff"], scientific=True),
                self._format_number(row["fPrime"]),
                self._format_number(row["sPrime"]),
                self._format_number(row["diffPrime"], scientific=True),
                self._format_number(row["fSecond"]),
                self._format_number(row["sSecond"]),
                self._format_number(row["diffSecond"], scientific=True),
            ]
            self.table.insert("", tk.END, values=values)

    def refresh_current_case(self) -> None:
        if not self.result_data:
            return
        entry = self._selected_case_entry()
        self._show_summary(entry)
        if self.current_table_mode == "comparison":
            self._fill_comp_table(entry["case"])
        else:
            self._fill_coeff_table(entry["case"])

    def pick_solver(self) -> None:
        path = filedialog.askopenfilename(filetypes=[("Исполняемые файлы", "*.exe"), ("Все файлы", "*.*")])
        if path:
            self.solver_path_var.set(path)

    def pick_input(self) -> None:
        path = filedialog.askopenfilename(filetypes=[("Файлы JSON", "*.json")])
        if path:
            self._load_input_file(Path(path))

    def load_result_from_output(self) -> None:
        try:
            self.result_data = self._read_result()
        except Exception as ex:
            messagebox.showerror("Ошибка", f"Не удалось открыть файл результатов:\n{ex}")
            return
        self._populate_case_entries(self.result_data)
        self.refresh_current_case()

    def run_solver(self) -> None:
        solver = Path(self.solver_path_var.get())
        if not solver.exists():
            messagebox.showerror("Ошибка", "Не найден файл решателя. Сначала соберите проект через .\\run.ps1 -Mode build")
            return

        try:
            payload = self._build_input_payload()
        except Exception as ex:
            messagebox.showerror("Ошибка ввода", str(ex))
            return

        output_dir = Path(self.output_dir_var.get())
        output_dir.mkdir(parents=True, exist_ok=True)
        input_json = output_dir / "_ui_runtime_input.json"

        try:
            with input_json.open("w", encoding="utf-8") as file:
                json.dump(payload, file, ensure_ascii=False, indent=2)
        except Exception as ex:
            messagebox.showerror("Ошибка", f"Не удалось создать временный JSON:\n{ex}")
            return

        command = [str(solver), str(input_json), str(output_dir)]
        try:
            completed = subprocess.run(command, capture_output=True, text=True, check=True, encoding="utf-8", errors="replace")
        except subprocess.CalledProcessError as ex:
            messagebox.showerror("Ошибка запуска", ex.stderr or ex.stdout or str(ex))
            return

        self.load_result_from_output()
        messagebox.showinfo("Готово", completed.stdout.strip() or "Расчёт завершён.")

    def plot_current_function(self) -> None:
        try:
            case = self._get_current_case()
        except Exception as ex:
            messagebox.showerror("Ошибка", str(ex))
            return
        x = [row["x"] for row in case["comparisonRows"]]
        f = [row["f"] for row in case["comparisonRows"]]
        s = [row["s"] for row in case["comparisonRows"]]
        fig, ax = plt.subplots(num="Функция и сплайн", figsize=(9.8, 5.8), clear=True)
        ax.plot(x, f, label="Функция F(x)", linewidth=2, color="#3b82f6")
        ax.plot(x, s, label="Сплайн S(x)", linestyle="--", color="#f97316")
        ax.set_title(case["title"])
        ax.set_xlabel("x")
        ax.set_ylabel("Значение")
        ax.grid(True, alpha=0.3, linestyle="--")
        ax.legend(loc="upper right", framealpha=0.95, facecolor="white")
        plt.tight_layout()
        plt.show()

    def plot_current_derivatives(self) -> None:
        try:
            case = self._get_current_case()
        except Exception as ex:
            messagebox.showerror("Ошибка", str(ex))
            return
        rows = case["comparisonRows"]
        x = [row["x"] for row in rows]
        fig, axes = plt.subplots(2, 1, num="Производные", figsize=(9.8, 7.2), sharex=True, clear=True)
        axes[0].plot(x, [row["fPrime"] for row in rows], label="F'(x)", color="#0d9488")
        axes[0].plot(x, [row["sPrime"] for row in rows], label="S'(x)", linestyle="--", color="#8b5cf6")
        axes[0].set_ylabel("Первая производная")
        axes[0].grid(True, alpha=0.3, linestyle="--")
        axes[0].legend(loc="upper right", framealpha=0.95, facecolor="white")

        axes[1].plot(x, [row["fSecond"] for row in rows], label="F''(x)", color="#ef4444")
        axes[1].plot(x, [row["sSecond"] for row in rows], label="S''(x)", linestyle="--", color="#f59e0b")
        axes[1].set_xlabel("x")
        axes[1].set_ylabel("Вторая производная")
        axes[1].grid(True, alpha=0.3, linestyle="--")
        axes[1].legend(loc="upper right", framealpha=0.95, facecolor="white")
        plt.tight_layout()
        plt.show()

    def plot_current_errors(self) -> None:
        try:
            case = self._get_current_case()
        except Exception as ex:
            messagebox.showerror("Ошибка", str(ex))
            return
        rows = case["comparisonRows"]
        x = [row["x"] for row in rows]
        fig, axes = plt.subplots(3, 1, num="Погрешности", figsize=(10, 8), sharex=True, clear=True)
        axes[0].plot(x, [row["diff"] for row in rows], color="#d97706")
        axes[0].set_ylabel("F - S")
        axes[1].plot(x, [row["diffPrime"] for row in rows], color="#2563eb")
        axes[1].set_ylabel("F' - S'")
        axes[2].plot(x, [row["diffSecond"] for row in rows], color="#059669")
        axes[2].set_ylabel("F'' - S''")
        axes[2].set_xlabel("x")
        for axis in axes:
            axis.grid(True, alpha=0.3, linestyle="--")
        plt.tight_layout()
        plt.show()

    def plot_convergence(self, key: str) -> None:
        if not self.result_data:
            messagebox.showerror("Ошибка", "Сначала выполните расчёт.")
            return
        study = self.result_data[key]
        rows = study["rows"]
        n = [row["n"] for row in rows]
        fig, ax = plt.subplots(num="Сходимость", figsize=(9.5, 5.8), clear=True)
        ax.loglog(n, [row["functionError"] for row in rows], marker="o", label="max |F - S|", color="#3b82f6")
        ax.loglog(n, [row["firstDerivativeError"] for row in rows], marker="o", label="max |F' - S'|", color="#10b981")
        ax.loglog(n, [row["secondDerivativeError"] for row in rows], marker="o", label="max |F'' - S''|", color="#ef4444")
        ax.set_xlabel("Число участков n")
        ax.set_ylabel("Погрешность")
        ax.set_title(study["title"])
        ax.grid(True, which="both", alpha=0.3, linestyle="--")
        ax.legend(loc="upper right", framealpha=0.95, facecolor="white")
        plt.tight_layout()
        plt.show()

if __name__ == "__main__":
    os.chdir(Path(__file__).resolve().parent.parent)
    app = LabUI()
    app.mainloop()
