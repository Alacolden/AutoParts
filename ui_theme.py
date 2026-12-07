"""Shared visual system for the desktop client (no external theme dependency)."""
import json
import os
from pathlib import Path
import tkinter as tk
from tkinter import ttk, font, messagebox
BG='#e8eef4'; SURFACE='#ffffff'; INK='#172b43'; MUTED='#52657b'; BORDER='#9dabbc'; ACCENT='#176b87'; DARK='#142c45'; SOFT='#e5f2f6'

PALETTES = {
    'Светло-синий': (BG, SURFACE, SOFT, ACCENT),
    'Нейтральный': ('#f0f2f4', '#ffffff', '#e9eef1', '#3c5b72'),
    'Мятный': ('#e9f3ef', '#ffffff', '#dbefe7', '#186a58'),
}
DENSITIES = {'Компактный': 24, 'Обычный': 33, 'Просторный': 42}
NAVIGATION_MODES = ('Выпадающие меню', 'Карточки разделов')
DEFAULT_PREFERENCES = {
    'font': 'DejaVu Sans', 'size': 10, 'palette': 'Светло-синий', 'density': 'Обычный',
    'navigation': NAVIGATION_MODES[0],
}

def _preferences_path():
    config = Path(os.environ.get('XDG_CONFIG_HOME') or (Path.home() / '.config'))
    return config / 'autoparts' / 'appearance.json'

def _normalized(raw):
    result = DEFAULT_PREFERENCES.copy()
    if not isinstance(raw, dict):
        return result
    if isinstance(raw.get('font'), str) and raw['font'].strip() and len(raw['font']) <= 100:
        result['font'] = raw['font']
    if type(raw.get('size')) is int and 10 <= raw['size'] <= 18:
        result['size'] = raw['size']
    for key, choices in (('palette', PALETTES), ('density', DENSITIES), ('navigation', NAVIGATION_MODES)):
        if isinstance(raw.get(key), str) and raw[key] in choices:
            result[key] = raw[key]
    return result

def load_preferences():
    try:
        return _normalized(json.loads(_preferences_path().read_text(encoding='utf-8')))
    except (OSError, ValueError):
        return DEFAULT_PREFERENCES.copy()

def _save_preferences(preferences):
    target = _preferences_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_suffix('.tmp')
    temporary.write_text(json.dumps(preferences, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    temporary.replace(target)

def apply_theme(root, preferences=None):
    options = _normalized(preferences)
    family, size = options['font'], options['size']
    BG, SURFACE, SOFT, ACCENT = PALETTES[options['palette']]
    rowheight = max(DENSITIES[options['density']], size + 11)
    pad = {'Компактный': (9, 5), 'Обычный': (12, 8), 'Просторный': (14, 10)}[options['density']]
    for name in ('TkDefaultFont','TkTextFont','TkMenuFont','TkHeadingFont'):
        font.nametofont(name).configure(family=family,size=size)
    root.configure(bg=BG)
    s=ttk.Style(root);s.theme_use('clam')
    s.configure('.',font=(family,size),background=BG,foreground=INK)
    s.configure('TFrame',background=BG)
    s.configure('TLabel',background=BG,foreground=INK)
    s.configure('Title.TLabel',font=(family,size+12,'bold'),foreground=INK)
    s.configure('Sub.TLabel',font=(family,size),foreground=MUTED)
    s.configure('Card.TFrame',background=SURFACE,relief='solid',borderwidth=1,bordercolor=BORDER)
    s.configure('CardInner.TFrame',background=SURFACE,borderwidth=0,relief='flat')
    s.configure('Card.TLabel',background=SURFACE,foreground=INK)
    s.configure('CardTitle.TLabel',background=SURFACE,foreground=INK,font=(family,size+2,'bold'))
    s.configure('CardMuted.TLabel',background=SURFACE,foreground=MUTED,font=(family,max(9,size-1)))
    s.configure('Nav.TFrame',background=SURFACE)
    s.configure('Status.TLabel',background=SURFACE,foreground=MUTED,font=(family,max(9,size-1)))
    s.configure('TButton',padding=pad,background=SURFACE,foreground=INK,bordercolor=BORDER,lightcolor=BORDER,darkcolor=BORDER,relief='solid',borderwidth=1)
    s.map('TButton',background=[('disabled','#e9eef3'),('pressed','#d9eaf1'),('active',SOFT)],foreground=[('disabled','#8291a2')],bordercolor=[('focus',ACCENT),('active','#a8c9d5')])
    s.configure('Accent.TButton',background=ACCENT,foreground='white',bordercolor=ACCENT,lightcolor=ACCENT,darkcolor=ACCENT,font=(family,size,'bold'))
    s.map('Accent.TButton',background=[('disabled','#e9eef3'),('pressed','#104d63'),('active','#125a73')],foreground=[('disabled','#8291a2')])
    s.configure('Danger.TButton',foreground='#a92d38')
    s.configure('Link.TButton',anchor='w',padding=(9,6),background=SURFACE,bordercolor=SURFACE,lightcolor=SURFACE,darkcolor=SURFACE)
    s.configure('NavGroup.TButton',anchor='w',padding=(9,8),background='#e5edf5',font=(family,size,'bold'),bordercolor=BORDER)
    s.configure('NavActive.TButton',anchor='w',padding=(9,6),background='#d3e8f2',foreground='#103d5b',font=(family,size,'bold'),bordercolor='#6a9eb5')
    s.configure('TNotebook',background=BG,bordercolor=BORDER)
    s.configure('TNotebook.Tab',padding=(15,9),background='#d7e1eb',foreground=INK,bordercolor=BORDER)
    s.map('TNotebook.Tab',background=[('selected',SURFACE)],foreground=[('selected',ACCENT)])
    s.configure('TMenubutton',padding=(4,7),background=SURFACE,foreground=INK,bordercolor=SURFACE,lightcolor=SURFACE,darkcolor=SURFACE,arrowsize=10)
    s.map('TMenubutton',background=[('active',SOFT)])
    s.configure('NavActive.TMenubutton',background='#d3e8f2',foreground='#103d5b',font=(family,size,'bold'),bordercolor='#6a9eb5')
    s.configure('Placeholder.TLabel',background=SURFACE,foreground='#69788a',font=(family,size))
    s.configure('TEntry',padding=6,fieldbackground=SURFACE,bordercolor=BORDER,lightcolor=BORDER,darkcolor=BORDER,insertcolor=INK)
    s.configure('TCombobox',padding=5,fieldbackground=SURFACE,background=SURFACE,bordercolor=BORDER,arrowcolor=INK)
    s.map('TCombobox',fieldbackground=[('readonly',SURFACE)],foreground=[('readonly',INK)],selectbackground=[('readonly',SURFACE)],selectforeground=[('readonly',INK)])
    s.configure('TCheckbutton',background=BG,foreground=INK)
    s.configure('Treeview',rowheight=rowheight,font=(family,size),background=SURFACE,fieldbackground=SURFACE,foreground=INK,bordercolor=BORDER,relief='solid',borderwidth=1)
    s.configure('Treeview.Heading',font=(family,size,'bold'),background='#e1eaf3',foreground=INK,bordercolor='#9aaabd',lightcolor='#9aaabd',darkcolor='#9aaabd',relief='raised',borderwidth=1,padding=8)
    s.map('Treeview',background=[('selected',ACCENT)],foreground=[('selected','white')])
    s.map('Treeview.Heading',background=[('active','#d1e3ed')])
    s.configure('Vertical.TScrollbar',background='#c6d5e2',troughcolor=BG,bordercolor=BG,arrowcolor=MUTED)
    s.configure('Horizontal.TScrollbar',background='#c6d5e2',troughcolor=BG,bordercolor=BG,arrowcolor=MUTED)
    root.option_add('*Menu.background',SURFACE);root.option_add('*Menu.foreground',INK);root.option_add('*Menu.activeBackground',SOFT);root.option_add('*Menu.activeForeground',INK)
    return s


def input_hint(widget, variable, example):
    """Show hint text without ever writing it into the data variable."""
    hint = ttk.Label(widget, text=example, style='Placeholder.TLabel', takefocus=False)
    def sync(*_):
        if not widget.winfo_exists():
            return
        if variable.get() or str(widget.tk.call('focus')) == str(widget):
            hint.place_forget()
        else:
            hint.place(x=7, rely=.5, anchor='w', relwidth=1,
                       width=-34 if isinstance(widget, ttk.Combobox) else -14)
    def activate(_event):
        widget.focus_set()
        if isinstance(widget, ttk.Combobox) and widget.instate(('readonly',)):
            widget.event_generate('<Down>')
        return 'break'
    watch = variable.trace_add('write', sync)
    pending = None
    def flush():
        nonlocal pending
        pending = None
        sync()
    def focus_out(_event):
        nonlocal pending
        if pending is None:
            pending = widget.after_idle(flush)
    def cleanup(_event):
        variable.trace_remove('write', watch)
        if pending is not None:
            widget.after_cancel(pending)
    widget.bind('<Destroy>', cleanup, add='+')
    widget.bind('<FocusIn>', lambda _e: hint.place_forget(), add='+')
    widget.bind('<FocusOut>', focus_out, add='+')
    hint.bind('<Button-1>', activate)
    sync()
    return widget


def record_hint(field):
    name, caption, kind, _, ref = field
    if ref:
        return 'Выберите из списка'
    examples = {
        'article':'Например, FL-042', 'phone':'Например, +7 900 123-45-67',
        'email':'Например, info@example.org', 'surname':'Например, Иванов',
        'first_name':'Например, Алексей', 'patronymic':'Например, Сергеевич',
        'brand':'Например, Bosch', 'cell_number':'Например, A-01',
        'contract_number':'Например, Д-001', 'category':'Например, Фильтры',
    }
    return examples.get(name, {'date':'ГГГГ-ММ-ДД', 'money':'Например, 1200,50',
                               'int':'Например, 1'}.get(kind, 'Укажите: '+caption.lower()))


def show_preferences(parent, preferences, on_apply):
    """Edit display preferences locally; no database access is required."""
    existing = getattr(parent, '_autoparts_appearance', None)
    if existing is not None and existing.winfo_exists():
        existing.lift()
        return existing
    win = tk.Toplevel(parent)
    parent._autoparts_appearance = win
    win.title('AutoParts • Настройка внешнего вида')
    win.transient(parent)
    win.resizable(False, False)
    win.bind('<Escape>', lambda _e: win.destroy())
    win.grab_set()
    panel = ttk.Frame(win, padding=24)
    panel.pack(fill='both', expand=True)
    panel.columnconfigure(1, weight=1)
    ttk.Label(panel, text='Внешний вид', style='Title.TLabel').grid(row=0, columnspan=2, sticky='w')
    ttk.Label(panel, text='Изменения сохраняются на этом компьютере.', style='Sub.TLabel').grid(row=1, columnspan=2, sticky='w', pady=(2, 14))
    keys = ('font', 'size', 'palette', 'density', 'navigation')
    current = _normalized(preferences)
    values = {key: tk.StringVar(value=current[key]) for key in keys}
    families = sorted(set(font.families(root=parent)), key=str.casefold)
    families = sorted(set(families) | {current['font'], DEFAULT_PREFERENCES['font']}, key=str.casefold)
    fields = (
        ('Шрифт', 'font', families),
        ('Размер текста', 'size', tuple(range(10, 19))),
        ('Цвет фона', 'palette', tuple(PALETTES)),
        ('Плотность таблиц и кнопок', 'density', tuple(DENSITIES)),
        ('Навигация', 'navigation', NAVIGATION_MODES),
    )
    for i, (caption, key, choices) in enumerate(fields, 2):
        ttk.Label(panel, text=caption).grid(row=i, column=0, sticky='w', padx=(0, 16), pady=4)
        ttk.Combobox(panel, textvariable=values[key], values=choices, state='readonly', width=23).grid(row=i, column=1, sticky='ew', pady=4)
    footer = ttk.Frame(panel)
    footer.grid(row=2+len(fields), columnspan=2, sticky='ew', pady=(16, 0))
    def reset_fields():
        for key, value in DEFAULT_PREFERENCES.items():
            values[key].set(value)
    def save():
        selected = {key: value.get() for key, value in values.items()}
        selected['size'] = int(selected['size'])
        selected = _normalized(selected)
        try:
            _save_preferences(selected)
        except OSError:
            messagebox.showerror('Настройка', 'Не удалось сохранить внешний вид на этом компьютере.', parent=win)
            return
        on_apply(selected)
        win.destroy()
    ttk.Button(footer, text='По умолчанию', command=reset_fields).pack(side='left')
    ttk.Button(footer, text='Сохранить', style='Accent.TButton', command=save).pack(side='right')
    ttk.Button(footer, text='Отмена', command=win.destroy).pack(side='right', padx=8)
    return win
