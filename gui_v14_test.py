"""UI regression: database-driven horizontal menu, reports, keyboard, roles."""
from pathlib import Path
from tempfile import TemporaryDirectory
import tkinter as tk
from tkinter import ttk,messagebox
from PIL import ImageGrab
from app import App
from db import DB
from workflow import Operations
from reports import REPORTS
import sys

def labels(menu):
    return [menu.entrycget(i,'label') for i in range(menu.index('end')+1) if menu.type(i)!='separator'] if menu.index('end') is not None else []
def invoke(menu,label):
    for i in range(menu.index('end')+1):
        if menu.type(i)!='separator' and menu.entrycget(i,'label')==label:
            menu.invoke(i);return
    raise AssertionError(label)
def state(menu,label):
    return next(menu.entrycget(i,'state') for i in range(menu.index('end')+1) if menu.type(i)!='separator' and menu.entrycget(i,'label')==label)
with TemporaryDirectory() as td:
    root=tk.Tk();app=App(root);root.geometry('1280x820+0+0');errors=[];app.err=lambda e,*args,**kw:errors.append(str(e));messagebox.showinfo=lambda *a,**kw:None
    def login(user):
        app.db=DB(True,'127.0.0.1','5432','autoparts_db',user,'Demo2026!',Path(td)/'demo.sqlite3');app.ops=Operations(app.db);app.main();root.update();assert root.cget('menu')==str(app.menubar)
    def shot(name):
        root.update()
        if len(sys.argv)>1:ImageGrab.grab(bbox=(0,0,root.winfo_width(),root.winfo_height())).save(Path(sys.argv[1])/(name+'.png'))
    login('ivanov');assert {'Разное','Справочники','Закупки','Продажи','Склад','Кадры','Журналы','Документы','Аналитика','Справка','Команды'}==set(labels(app.menubar));shot('home')
    assert set(labels(app.top_menus['documents']))=={n for n in REPORTS if 'PostgreSQL' not in n}|{'Ручной SQL'}
    invoke(app.top_menus['documents'],'Инвентаризационная ведомость');root.update();assert app.report.get()=='Инвентаризационная ведомость' and app.result_data[1];shot('documents')
    invoke(app.top_menus['documents'],'Ручной SQL');root.update();tabs=next(w for w in app.body.winfo_children() if isinstance(w,ttk.Notebook));assert tabs.index(tabs.select())==1
    invoke(app.top_menus['group:0'],'Страны');root.update();assert app.t=='country';assert state(app.commands,'Добавить')=='normal';root.focus_force();root.update();root.event_generate('<Control-f>');root.update();assert isinstance(root.focus_get(),ttk.Entry)
    app.tree.selection_set('1');app.tree.focus_set();root.update();app.tree.event_generate('<F2>');root.update();w=next(w for w in root.winfo_children() if isinstance(w,tk.Toplevel));w.destroy();root.update()
    root.geometry('1050x700+0+0');root.update();shot('table_small');app.logout();root.update();assert not root.cget('menu') and not root.bind('<Control-f>')
    print('PASS horizontal database menu, separate report entries, manual SQL, keyboard and logout')
    for user in ('sorokina','lebedeva','orlova','reader1','reader2'):
        login(user)
        for name,(deps,_) in REPORTS.items():
            expected=app.db.menu_allowed('doc:'+name) and app.avail(deps) and 'PostgreSQL' not in name
            actual='documents' in app.top_menus and name in labels(app.top_menus['documents'])
            assert expected==actual,(user,name)
        assert 'Ручной SQL' not in labels(app.top_menus['documents'])
        all_menu_labels={name for key,menu in app.top_menus.items() if key.startswith('group:') for name in labels(menu)}
        from model import TABLES
        assert all_menu_labels=={title for t,(title,_,_) in TABLES.items() if app.db.allowed(t,'R')}
        if user.startswith('reader'):
            invoke(app.top_menus['group:0'],'Страны');root.update();assert all(state(app.commands,n)=='disabled' for n in ('Добавить','Изменить','Удалить'));assert state(app.commands,'Обновить')=='normal'
            if user=='reader1':shot('readonly')
        app.logout();root.update()
    # Change the actual catalog permission and re-enter: both menus must respect it.
    login('ivanov');app.db.query("UPDATE app_role_menu SET r=0 WHERE role_name='director' AND menu_key='table:country'");app.logout();login('ivanov');assert 'Страны' not in labels(app.top_menus['group:0']);assert not app.db.allowed('country','R');app.logout();root.update();assert not errors,errors;root.destroy()
    print('PASS all five functional roles / six accounts, readonly commands, database permission update')
