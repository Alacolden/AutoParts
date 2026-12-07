from pathlib import Path
from tempfile import TemporaryDirectory
import tkinter as tk
from tkinter import ttk,messagebox
from PIL import ImageGrab
from app import App
from db import DB
from workflow import Operations
from grid_view import GridTree
from datetime import date
import sys

def walk(w):
    for c in w.winfo_children():yield c;yield from walk(c)
def btn(w,text):return next(c for c in walk(w) if isinstance(c,ttk.Button) and c.cget('text')==text)
with TemporaryDirectory() as td:
    root=tk.Tk();a=App(root);a.db=DB(True,'localhost','5432','autoparts_db','ivanov','Demo2026!',Path(td)/'demo.sqlite3');a.ops=Operations(a.db);a.main();root.geometry('1280x820+0+0');root.update()
    errors=[];a.err=lambda e,*args,**kw:errors.append(str(e));messagebox.askyesno=lambda *a,**k:True;messagebox.showinfo=lambda *a,**k:None
    def shot(name):
        root.update()
        if len(sys.argv)>1:ImageGrab.grab(bbox=(0,0,root.winfo_width(),root.winfo_height())).save(Path(sys.argv[1])/(name+'.png'))
    pane=next(w for w in walk(root) if isinstance(w,tk.PanedWindow));assert pane.sash_coord(0)[0]>=230,pane.sash_coord(0)
    groups=[w for w in walk(root) if isinstance(w,ttk.Button) and w.cget('text').startswith('▸')];assert len(groups)>1
    groups[0].invoke();root.update();assert groups[0].cget('text').startswith('▾');groups[1].invoke();root.update();assert groups[0].cget('text').startswith('▸') and groups[1].cget('text').startswith('▾')
    groups[1].invoke();root.update();shot('home')
    a.operation('sale');root.update();combos=[w for w in walk(a.body) if isinstance(w,ttk.Combobox)];combos[0].current(0);combos[1].current(0);combos[3].current(next(i for i,v in enumerate(combos[3]['values']) if v.startswith('BS-001')));btn(a.body,'Добавить').invoke();root.update()
    day=next(w for w in walk(a.body) if isinstance(w,ttk.Entry) and not isinstance(w,ttk.Combobox) and w.get()==date.today().isoformat());day.delete(0,'end');day.insert(0,'2026-11-29');shot('sale');root.geometry('1050x700+0+0');root.update();shot('sale_small');save=btn(a.body,'Сохранить заказ');assert save.winfo_ismapped() and save.winfo_height()>=25 and save.winfo_rootx()+save.winfo_width()<=root.winfo_width(),(save.winfo_width(),save.winfo_height());root.geometry('1280x820+0+0');root.update()
    btn(a.body,'Сохранить заказ').invoke();root.update();assert a.t=='orders';assert a.db.query('SELECT order_date FROM orders ORDER BY id DESC LIMIT 1')[1][0][0]=='2026-11-29'
    a.documents('Инвентаризационная ведомость');root.update();ready=next(w for w in walk(a.body) if isinstance(w,ttk.Notebook));assert len(ready.tabs())==2;assert not any(isinstance(w,tk.Text) and w.winfo_ismapped() for w in walk(a.body));tree=next(w for w in walk(a.body) if isinstance(w,GridTree));assert tree.get_children();assert any(w.winfo_ismapped() for w in tree._lines);shot('documents')
    original=a.result_data;ready.select(1);root.update();a.sql.delete('1.0','end');a.sql.insert('1.0','SELECT id,name FROM part LIMIT 2');btn(a.body,'Выполнить SELECT').invoke();root.update();assert len(a.result_data[1])==2;shot('sql')
    captured=[];a.xlsx_export=lambda:captured.append(a.result_data);ready.select(0);root.update();btn(ready.nametowidget(ready.tabs()[0]),'Экспорт Excel').invoke();assert captured[0]==original
    root.geometry('1050x700+0+0');root.update();shot('small');assert pane.sash_coord(0)[0]>=230;assert not errors,errors
    a.db.close();root.destroy()
print('PASS GUI: sidebar, accordion, visible date and sale save, separators, documents tabs and independent export')
