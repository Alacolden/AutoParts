"""Check the shared Tk palette and its live application to real widgets."""
from tkinter import ttk

from gui_workflow_test import button, demo
from dashboard import render
from db import create_demo
from matplotlib.figure import Figure
from matplotlib.colors import to_rgba
from pathlib import Path
from ui_theme import PALETTES, DEFAULT_PALETTE, load_preferences, palette_for
from app import App
import tkinter as tk


def luminance(color):
    rgb=[int(color[i:i+2],16)/255 for i in (1,3,5)]
    linear=[x/12.92 if x<=0.04045 else ((x+0.055)/1.055)**2.4 for x in rgb]
    return sum(v*w for v,w in zip(linear,(0.2126,0.7152,0.0722)))


def contrast(a,b):
    dark,light=sorted((luminance(a),luminance(b)))
    return (light+0.05)/(dark+0.05)


def test_visuals():
    palettes=list(PALETTES)
    assert DEFAULT_PALETTE=='Графит' and load_preferences()['palette']==DEFAULT_PALETTE
    for name,c in PALETTES.items():
        for a,b in ((c.ink,c.surface),(c.ink,c.field),(c.muted,c.field),(c.on_accent,c.accent),
                    (c.muted,c.page),(c.ink,c.soft)):
            assert contrast(a,b)>=4.5,(name,a,b,contrast(a,b))

    root=tk.Tk()
    conn=create_demo(Path(':memory:'))
    app=App(root)
    errors=[]
    app.err=lambda error,*args,**kw:errors.append(str(error))
    try:
        demo(app,'ivanov',conn)
        app.table('customer')
        tree=app.tree
        assert tree['columns'] and tree.column('0','stretch')==0 and tree.column('1','stretch')!=0
        app.search.set('непохожая строка')
        assert not tree.get_children()
        button(app.body,'Сбросить').invoke()
        assert tree.get_children()
        assert button(app.body,'Добавить').pack_info()['side']=='right'
        app.help()
        root.update()
        guide=root._autoparts_guide
        assert guide.winfo_exists()
        for name in palettes:
            app.apply_preferences({**app.preferences,'palette':name})
            root.update()
            c=palette_for(app.preferences)
            assert root.cget('bg')==c.page
            assert ttk.Style(root).lookup('TEntry','fieldbackground')==c.field
            assert str(tree.tag_configure('odd','background'))==c.stripe
            assert tree.row_line==c.line and tree.column_line==c.divider
            assert guide.body.cget('bg')==c.surface and guide.body.cget('fg')==c.ink
        guide.destroy()
        settings=app.settings()
        root.update()
        palette_picker=next(w for frame in settings.winfo_children() for w in frame.winfo_children()
                            if isinstance(w,ttk.Combobox) and tuple(w['values'])==tuple(palettes))
        palette_picker.set(DEFAULT_PALETTE)
        button(settings,'Сохранить').invoke()
        root.update()
        assert app.tree is tree and load_preferences()['palette']==DEFAULT_PALETTE
        fig=Figure(figsize=(10,8))
        render(fig,[('Детали, шт.','barh',[('Тест',2)])],('x','y'),palette=app.colors)
        assert fig.get_facecolor()==to_rgba(app.colors.page)
        assert fig.axes[0].get_facecolor()==to_rgba(app.colors.surface)
        assert not errors,errors
    finally:
        root.destroy()
        conn.close()


if __name__=='__main__':
    test_visuals()
    print('PASS GUI: four palettes, text contrast, table layout, reset, guide and stored preferences')
