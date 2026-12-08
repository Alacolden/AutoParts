"""Shared visual system for the desktop client (no external theme dependency)."""
import json
import os
from dataclasses import dataclass
from pathlib import Path
import tkinter as tk
from tkinter import ttk, font, messagebox
@dataclass(frozen=True)
class Palette:
    page: str
    surface: str
    field: str
    ink: str
    muted: str
    line: str
    divider: str
    soft: str
    stripe: str
    accent: str
    on_accent: str
    accent_hover: str
    danger: str


PALETTES = {
    'Графит': Palette('#111827','#1b2535','#141e2d','#edf3fb','#a9bbd1',
                      '#34465e','#29384d','#2a3a51','#1e2a3b','#8ab5ff',
                      '#10213a','#a8c9ff','#ffc0c5'),
    'Светло-синий': Palette('#eef3fa','#ffffff','#f7faff','#172a43','#4d6179',
                            '#cad7e7','#e2eaf4','#e8f0ff','#f5f8fd','#285ec7',
                            '#ffffff','#1d4fac','#9d3144'),
    'Нейтральный': Palette('#f2f4f7','#ffffff','#f7f8fb','#202938','#536174',
                          '#d1d8e2','#e6ebf2','#e9eef5','#f7f8fa','#375b83',
                          '#ffffff','#284969','#9d3144'),
    'Мятный': Palette('#eaf3ef','#ffffff','#f5faf8','#172e2a','#42635a',
                      '#c6dad3','#e0ece7','#e1f0e8','#f3f9f6','#186a58',
                      '#ffffff','#115747','#9d3144'),
}
DEFAULT_PALETTE = 'Графит'
DARK = '#17263b'


def palette_for(preferences=None):
    return PALETTES[_normalized(preferences)['palette']]


def style_text(widget, c):
    widget.configure(bg=c.field,fg=c.ink,insertbackground=c.ink,
                     selectbackground=c.accent,selectforeground=c.on_accent,
                     highlightbackground=c.line,highlightcolor=c.accent)


DENSITIES = {'Компактный': 24, 'Обычный': 33, 'Просторный': 42}
NAVIGATION_MODES = ('Выпадающие меню', 'Карточки разделов')
DEFAULT_PREFERENCES = {
    'font': 'DejaVu Sans', 'size': 10, 'palette': DEFAULT_PALETTE, 'density': 'Обычный',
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
    c = palette_for(options)
    root._autoparts_palette = c
    line_height = font.Font(root=root,family=family,size=size).metrics('linespace')
    rowheight = max(DENSITIES[options['density']], line_height + 10)
    pad = {'Компактный': (10, 5), 'Обычный': (14, 8), 'Просторный': (16, 10)}[options['density']]
    for name in ('TkDefaultFont','TkTextFont','TkMenuFont','TkHeadingFont'):
        font.nametofont(name).configure(family=family,size=size)
    root.configure(bg=c.page)
    s=ttk.Style(root)
    if s.theme_use()!='clam':s.theme_use('clam')
    s.configure('.',font=(family,size),background=c.page,foreground=c.ink,
                bordercolor=c.line,lightcolor=c.line,darkcolor=c.line,
                troughcolor=c.page,focuscolor=c.accent)
    s.configure('TFrame',background=c.page)
    s.configure('TLabel',background=c.page,foreground=c.ink)
    s.configure('Title.TLabel',font=(family,size+12,'bold'),foreground=c.ink)
    s.configure('Sub.TLabel',font=(family,size),foreground=c.muted)
    s.configure('Eyebrow.TLabel',font=(family,max(9,size-1),'bold'),foreground=c.muted)
    s.configure('Warning.TLabel',foreground=c.danger)
    s.configure('Card.TFrame',background=c.surface,relief='flat',borderwidth=0)
    s.configure('CardInner.TFrame',background=c.surface,relief='flat',borderwidth=0)
    s.configure('Card.TLabel',background=c.surface,foreground=c.ink)
    s.configure('CardTitle.TLabel',background=c.surface,foreground=c.ink,font=(family,size+3,'bold'))
    s.configure('CardMuted.TLabel',background=c.surface,foreground=c.muted,font=(family,max(9,size-1)))
    s.configure('Nav.TFrame',background=c.surface)
    s.configure('Status.TLabel',background=c.surface,foreground=c.muted,font=(family,max(9,size-1)))
    s.configure('TSeparator',background=c.divider)
    s.configure('TButton',padding=pad,background=c.soft,foreground=c.ink,
                bordercolor=c.soft,lightcolor=c.soft,darkcolor=c.soft,relief='flat',borderwidth=1)
    s.map('TButton',background=[('disabled',c.surface),('pressed',c.line),('active',c.line)],
          foreground=[('disabled',c.muted)],bordercolor=[('focus',c.accent)])
    s.configure('Accent.TButton',background=c.accent,foreground=c.on_accent,
                bordercolor=c.accent,lightcolor=c.accent,darkcolor=c.accent,font=(family,size,'bold'))
    s.map('Accent.TButton',background=[('disabled',c.soft),('pressed',c.accent_hover),('active',c.accent_hover)],
          foreground=[('disabled',c.muted),('!disabled',c.on_accent)])
    s.configure('Danger.TButton',foreground=c.danger)
    s.configure('Link.TButton',anchor='w',padding=(8,6),background=c.surface,
                bordercolor=c.surface,lightcolor=c.surface,darkcolor=c.surface)
    s.configure('TNotebook',background=c.page,bordercolor=c.line)
    s.configure('TNotebook.Tab',padding=(15,9),background=c.soft,foreground=c.muted,bordercolor=c.line)
    s.map('TNotebook.Tab',background=[('selected',c.surface)],foreground=[('selected',c.ink)])
    s.configure('TEntry',padding=(9,7),fieldbackground=c.field,foreground=c.ink,
                bordercolor=c.line,lightcolor=c.line,darkcolor=c.line,insertcolor=c.ink,
                selectbackground=c.accent,selectforeground=c.on_accent)
    s.map('TEntry',bordercolor=[('focus',c.accent)])
    s.configure('TCombobox',padding=(8,6),fieldbackground=c.field,background=c.soft,
                bordercolor=c.line,lightcolor=c.line,darkcolor=c.line,arrowcolor=c.muted,
                foreground=c.ink,insertcolor=c.ink,arrowsize=11)
    s.map('TCombobox',fieldbackground=[('readonly',c.field)],foreground=[('readonly',c.ink)],
          selectbackground=[('readonly',c.field),('!readonly',c.accent)],
          selectforeground=[('readonly',c.ink),('!readonly',c.on_accent)],
          bordercolor=[('focus',c.accent)])
    s.configure('Placeholder.TLabel',background=c.field,foreground=c.muted,font=(family,size))
    s.configure('TCheckbutton',background=c.page,foreground=c.ink,indicatorcolor=c.field)
    s.map('TCheckbutton',indicatorcolor=[('selected',c.accent)])
    s.configure('Treeview',rowheight=rowheight,font=(family,size),background=c.surface,
                fieldbackground=c.surface,foreground=c.ink,borderwidth=0,relief='flat')
    s.configure('Treeview.Heading',font=(family,max(9,size-1),'bold'),background=c.soft,
                foreground=c.ink,bordercolor=c.soft,lightcolor=c.soft,darkcolor=c.soft,
                relief='flat',borderwidth=0,padding=(10,10))
    s.map('Treeview',background=[('selected',c.accent)],foreground=[('selected',c.on_accent)])
    s.map('Treeview.Heading',background=[('active',c.line)])
    for direction in ('Vertical','Horizontal'):
        s.configure(direction+'.TScrollbar',background=c.line,troughcolor=c.page,
                    bordercolor=c.page,lightcolor=c.line,darkcolor=c.line,
                    arrowcolor=c.muted,arrowsize=9,width=10)
    for key,value in {
        '*Menu.background':c.surface,'*Menu.foreground':c.ink,'*Menu.activeBackground':c.soft,
        '*Menu.activeForeground':c.ink,'*TCombobox*Listbox.background':c.surface,
        '*TCombobox*Listbox.foreground':c.ink,'*TCombobox*Listbox.selectBackground':c.accent,
        '*TCombobox*Listbox.selectForeground':c.on_accent,
    }.items():root.option_add(key,value)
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
        ('Палитра', 'palette', tuple(PALETTES)),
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
