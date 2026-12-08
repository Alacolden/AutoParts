"""Native, illustrated AutoParts user manual."""
import re
import tkinter as tk
from tkinter import ttk, messagebox
from ui_theme import palette_for

BACKGROUND = "#eef3f7"
PAPER = "#ffffff"
NAVY = "#17384e"
INK = "#172b3a"
MUTED = "#496173"
ACCENT = "#006f6c"
IMAGES = (
    "01-login.png", "02-home.png", "03-order.png",
    "04-status.png", "05-request.png", "06-receipt.png",
    "07-table.png", "08-reports.png", "09-analytics.png",
)
STEP = re.compile(r"^(\d+)\.\s+(.+)$")


def parse_sections(source):
    """Read the numbered uppercase headings in USER_GUIDE.txt."""
    sections = []
    for raw in source.splitlines():
        line = raw.strip()
        m = STEP.fullmatch(line)
        if m and m.group(2).isupper() and int(m.group(1)) == len(sections) + 1:
            sections.append((m.group(2).capitalize(), []))
        elif sections:
            sections[-1][1].append(line)
    if not sections:
        return [("Руководство пользователя", source.strip().splitlines())]
    return sections


class GuideWindow(tk.Toplevel):
    def __init__(self, parent, base, sections):
        super().__init__(parent)
        self.sections = sections
        self.figures = base / "screenshots" / "guide_v141"
        self.index = 0
        self.image = None
        self.photo = None
        self.resize_job = None
        self.title("AutoParts • Руководство пользователя")
        self.geometry("1060x740")
        self.minsize(760, 520)
        self.configure(bg=BACKGROUND)
        self.transient(parent)
        self.bind("<Escape>", lambda _event: self.destroy())
        self.protocol("WM_DELETE_WINDOW", self.destroy)

        header = tk.Frame(self, bg=NAVY, padx=22, pady=14)
        header.pack(fill="x")
        tk.Label(header, text="AUTOPARTS  /  1.4.1", fg="#bce4e3", bg=NAVY,
                 font=("DejaVu Sans", 9, "bold")).pack(anchor="w")
        tk.Label(header, text="Руководство пользователя", fg=PAPER, bg=NAVY,
                 font=("DejaVu Sans", 21, "bold")).pack(anchor="w")
        ttk.Button(header, text="Закрыть", command=self.destroy).place(
            relx=1.0, rely=0.5, anchor="e")

        panels = tk.Frame(self, bg=BACKGROUND, padx=14, pady=14)
        panels.pack(fill="both", expand=True)
        nav = tk.Frame(panels, bg=PAPER, width=230, padx=8, pady=10)
        nav.pack(side="left", fill="y", padx=(0, 12))
        nav.pack_propagate(False)
        tk.Label(nav, text="СОДЕРЖАНИЕ", bg=PAPER, fg=ACCENT, padx=8, pady=6,
                 font=("DejaVu Sans", 9, "bold")).pack(anchor="w")
        self.nav = tk.Listbox(nav, bg=PAPER, fg=INK, selectbackground="#dcefee",
                              selectforeground=NAVY, activestyle="none",
                              highlightthickness=0, relief="flat",
                              exportselection=False, font=("DejaVu Sans", 9))
        self.nav.pack(fill="both", expand=True)
        for i, (title, _) in enumerate(sections, 1):
            self.nav.insert("end", f" {i:02d}   {title}")
        self.nav.bind("<<ListboxSelect>>", self.pick)

        reading = tk.Frame(panels, bg=PAPER)
        reading.pack(side="left", fill="both", expand=True)
        scrollbar = ttk.Scrollbar(reading, orient="vertical")
        scrollbar.pack(side="right", fill="y")
        self.body = tk.Text(
            reading, wrap="word", padx=24, pady=16, relief="flat",
            highlightthickness=0, bg=PAPER, fg=INK,
            yscrollcommand=scrollbar.set, font=("DejaVu Sans", 11),
        )
        self.body.pack(side="left", fill="both", expand=True)
        scrollbar.config(command=self.body.yview)
        self.body.tag_configure("title", font=("DejaVu Sans", 20, "bold"),
                                foreground=NAVY, spacing3=12)
        self.body.tag_configure("paragraph", spacing3=9)
        self.body.tag_configure("figure", justify="center", spacing1=4, spacing3=2)
        self.body.tag_configure("caption", justify="center", foreground=MUTED,
                                font=("DejaVu Sans", 9), spacing1=3, spacing3=11)
        self.body.bind("<Configure>", self.queue_resize)

        footer = tk.Frame(self, bg=BACKGROUND, padx=14, pady=10)
        footer.pack(fill="x")
        self.previous = ttk.Button(footer, text="‹ Назад", command=lambda: self.show(self.index - 1))
        self.previous.pack(side="left")
        self.next = ttk.Button(footer, text="Далее ›", command=lambda: self.show(self.index + 1))
        self.next.pack(side="right")
        self.position = tk.Label(footer, bg=BACKGROUND, fg=MUTED, font=("DejaVu Sans", 9))
        self.position.pack()
        self._palette_pages=(panels,footer)
        self._palette_panels=(nav,reading)
        self._palette_caption=nav.winfo_children()[0]
        self.set_palette(getattr(parent,'_autoparts_palette',palette_for()))
        self.show(0)
        self.nav.focus_set()

    def set_palette(self,c):
        self.configure(bg=c.page)
        for widget in self._palette_pages:widget.configure(bg=c.page)
        for widget in self._palette_panels:widget.configure(bg=c.surface)
        self._palette_caption.configure(bg=c.surface,fg=c.accent)
        self.position.configure(bg=c.page,fg=c.muted)
        self.nav.configure(bg=c.surface,fg=c.ink,selectbackground=c.accent,selectforeground=c.on_accent)
        self.body.configure(bg=c.surface,fg=c.ink,selectbackground=c.accent,selectforeground=c.on_accent)
        self.body.tag_configure('title',foreground=c.ink)
        self.body.tag_configure('caption',foreground=c.muted)

    def destroy(self):
        if self.resize_job is not None:
            self.after_cancel(self.resize_job)
            self.resize_job = None
        super().destroy()

    def pick(self, _event):
        sel = self.nav.curselection()
        if sel and sel[0] != self.index:
            self.show(sel[0])

    def show(self, index):
        if not 0 <= index < len(self.sections):
            return
        if self.resize_job is not None:
            self.after_cancel(self.resize_job)
            self.resize_job = None
        self.index = index
        title, lines = self.sections[index]
        self.nav.selection_clear(0, "end")
        self.nav.selection_set(index)
        self.nav.activate(index)
        self.nav.see(index)
        self.position.configure(text=f"Раздел {index + 1} из {len(self.sections)}")
        self.previous.configure(state="normal" if index else "disabled")
        self.next.configure(state="normal" if index + 1 < len(self.sections) else "disabled")

        self.body.configure(state="normal")
        self.body.delete("1.0", "end")
        self.photo = None
        self.image = None
        self.body.insert("end", title + "\n", "title")
        content = list(lines)
        if len(self.sections) == len(IMAGES) and index < len(IMAGES):
            path = self.figures / IMAGES[index]
            try:
                from PIL import Image
                with Image.open(path) as opened:
                    self.image = opened.convert("RGB")
            except (ImportError, OSError):
                pass
        while content and not content[0]:
            content.pop(0)
        if self.image is not None:
            first = []
            while content and content[0]:
                first.append(content.pop(0))
            if first:
                self.body.insert("end", "\n".join(first) + "\n", "paragraph")
            self.body.mark_set("figure_start", "end-1c")
            self.body.mark_gravity("figure_start", "left")
            self.body.insert("end", "\n", "figure")
            self.body.insert("end", f"Рисунок {index + 1}. {title}\n", "caption")
            self.image_key = None
            self.last_width = None
        for line in content:
            if line:
                self.body.insert("end", line + "\n", "paragraph")
        self.body.configure(state="disabled")
        self.body.yview_moveto(0)
        self.queue_resize()

    def queue_resize(self, _event=None):
        if self.resize_job is not None:
            self.after_cancel(self.resize_job)
        self.resize_job = self.after(60, self.draw_figure)

    def draw_figure(self):
        self.resize_job = None
        if self.image is None:
            return
        width = min(self.image.width, max(120, self.body.winfo_width() - 54))
        if width == self.last_width:
            return
        from PIL import Image, ImageTk
        height = max(1, round(self.image.height * width / self.image.width))
        size = (width, height)
        picture = self.image if size == self.image.size else self.image.resize(size, Image.Resampling.LANCZOS)
        photo = ImageTk.PhotoImage(picture, master=self)
        self.body.configure(state="normal")
        if self.image_key is None:
            self.image_key = self.body.image_create("figure_start", image=photo, name="guide_figure")
        else:
            self.body.image_configure(self.image_key, image=photo)
        self.photo = photo
        self.last_width = width
        self.body.configure(state="disabled")


def open_guide(parent, base):
    existing = getattr(parent, "_autoparts_guide", None)
    if existing is not None and existing.winfo_exists():
        existing.deiconify()
        existing.lift()
        existing.nav.focus_set()
        return existing
    try:
        content = (base / "USER_GUIDE.txt").read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        messagebox.showerror("Руководство пользователя",
                             "Не удалось прочитать файл USER_GUIDE.txt.", parent=parent)
        return None
    window = GuideWindow(parent, base, parse_sections(content))
    parent._autoparts_guide = window
    return window



def open_about(parent, base):
    """Show project identity, purpose and a direct path to its manual."""
    existing = getattr(parent, '_autoparts_about', None)
    if existing is not None and existing.winfo_exists():
        existing.lift()
        return existing
    win = tk.Toplevel(parent)
    parent._autoparts_about = win
    win.title('AutoParts • О программе')
    win.transient(parent)
    win.resizable(False, False)
    win.bind('<Escape>', lambda _e: win.destroy())
    panel = ttk.Frame(win, padding=24)
    panel.pack(fill='both', expand=True)
    ttk.Label(panel, text='AutoParts', style='Title.TLabel').pack(anchor='w')
    ttk.Label(panel, text='Версия 1.4.1 · Магазин автозапчастей', style='Sub.TLabel').pack(anchor='w', pady=(0, 14))
    ttk.Label(panel, wraplength=430, justify='left', text='Рабочее место для учёта запчастей, закупок, складских остатков, заказов и заявок клиентов. Доступ к разделам определяется ролью пользователя.').pack(anchor='w')
    ttk.Label(panel, text='Курсовая работа по базам данных\nНГТУ · АВТ-412 · вариант 11\nРостислав Скальский', justify='left').pack(anchor='w', pady=(14, 18))
    footer = ttk.Frame(panel)
    footer.pack(fill='x')
    ttk.Button(footer, text='Руководство пользователя', command=lambda: open_guide(parent, base)).pack(side='left')
    ttk.Button(footer, text='Закрыть', style='Accent.TButton', command=win.destroy).pack(side='right', padx=(8, 0))
    return win
