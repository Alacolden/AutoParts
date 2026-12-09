"""Tk tests for the defense menu. Uses an in-memory SQLite fixture only."""
from pathlib import Path
import tkinter as tk
from tkinter import font, ttk

from app import App, EXIT_BG, NAV_ICONS
from db import create_demo
from gui_workflow_test import demo, widgets
from navigation_ui import JA_MENU, load_japanese_font
from ui_theme import NAVIGATION_MODES


def menu(app, key):
    button = app.nav_buttons[key]
    return button.nametowidget(button['menu'])


def invoke_last(app, key):
    popup = menu(app, key)
    popup.invoke(popup.index('end'))
    app.root.update()


def test_defense_menu():
    has_bundled_font = load_japanese_font()
    root = tk.Tk()
    root.withdraw()
    conn = create_demo(Path(':memory:'))
    app = App(root)
    app.preferences = {**app.preferences, 'navigation': NAVIGATION_MODES[0]}
    errors = []
    root.report_callback_exception = lambda *args: errors.append(args[1])
    try:
        if has_bundled_font:
            assert 'Noto Sans JP' in font.families(root)
        for login in ('ivanov', 'sorokina', 'lebedeva', 'orlova', 'reader1'):
            app.japanese = False
            demo(app, login, conn)
            allowed_keys = {k for _, items in app.nav_sections.values() for k, _, _ in items}
            assert allowed_keys <= JA_MENU.keys(), allowed_keys - JA_MENU.keys()
            assert app.nav_buttons.keys() <= NAV_ICONS.keys()
            for key, widget in app.nav_buttons.items():
                assert widget['text'].startswith(NAV_ICONS[key] + ' ')
                assert not widget['image']
            ru_keys = list(app.nav_buttons)
            assert app.exit_button['bg'] == EXIT_BG and app.exit_button['text'] == '× Выйти'
            invoke_last(app, 'misc')
            assert app.nav_buttons['home']['text'] == '⌂ ホーム'
            assert app.exit_button['text'] == '× ログアウト'
            assert list(app.nav_buttons) == ru_keys
            assert any(w['text'] == 'ホーム画面' for w in widgets(app.body, ttk.Label))
            invoke_last(app, 'misc')
            assert app.nav_buttons['home']['text'] == '⌂ Главная'

        demo(app, 'ivanov', conn)
        app.table('part')
        table = app.tree
        invoke_last(app, 'misc')
        assert app.tree is table and table.winfo_exists()
        app.apply_preferences({**app.preferences, 'navigation': NAVIGATION_MODES[1]})
        assert app.nav_buttons['group:0']['text'] == '≡ マスター'
        assert not app.nav_buttons['group:0']['image']
        app.nav_buttons['group:0'].invoke()
        assert any(w['text'] == '部品' for w in widgets(app.body, ttk.Label))
        app.nav_buttons['misc'].invoke()
        assert any(w['text'] == 'Русский (ロシア語)' for w in widgets(app.body, ttk.Label))
        app.toggle_japanese()
        assert any(w['text'] == 'Японский язык (日本語)' for w in widgets(app.body, ttk.Label))
        app.exit_button.invoke()
        assert app.db is None and all(v.get() == '' for v in app.login_vars[-1:])
        assert not errors, errors
    finally:
        root.destroy()


if __name__ == '__main__':
    test_defense_menu()
    print('PASS GUI: icons, red logout, language toggle, both modes, five roles.')
