import sys,tempfile,tkinter as tk
from tkinter import ttk,messagebox
from pathlib import Path
from PIL import ImageGrab
from app import App
from db import DB
from workflow import Operations

def walk(w):
    for c in w.winfo_children():
        yield c;yield from walk(c)
def btn(root,text):return next(w for w in walk(root) if isinstance(w,ttk.Button) and w.cget('text')==text)
with tempfile.TemporaryDirectory() as td:
    root=tk.Tk();a=App(root);a.db=DB(True,'localhost','5432','autoparts_db','ivanov','Demo2026!',Path(td)/'demo.sqlite3');a.ops=Operations(a.db);a.main();root.geometry('1280x820+0+0');root.update()
    errors=[];a.err=lambda e,*args,**kw:errors.append(str(e));messagebox.askyesno=lambda *a,**k:True;messagebox.showinfo=lambda *a,**k:None
    def shot(name):root.update();ImageGrab.grab(bbox=(0,0,1280,820)).save(str(Path(td)/(name+'.png')))
    shot('home');a.operation('sale');root.update()
    combos=[w for w in walk(a.body) if isinstance(w,ttk.Combobox)];combos[0].current(0);combos[1].current(0)
    idx=next(i for i,v in enumerate(combos[3]['values']) if v.startswith('BS-001'));combos[3].current(idx);btn(a.body,'Добавить').invoke()
    idx=next(i for i,v in enumerate(combos[3]['values']) if v.startswith('BS-002'));combos[3].current(idx);btn(a.body,'Добавить').invoke();shot('cart')
    btn(a.body,'В заявку').invoke();root.update();assert next(w for w in walk(a.body) if isinstance(w,ttk.Treeview)).get_children()==('1','2')
    assert next(w for w in walk(a.body) if isinstance(w,ttk.Combobox)).get()
    btn(a.body,'Сохранить заявку').invoke();root.update();assert a.t=='product_request';rid=a.db.query('SELECT max(id) FROM product_request')[1][0][0];a.tree.selection_set(str(rid));btn(a.body,'Выдать по заявке').invoke();root.update();next(w for w in walk(a.body) if isinstance(w,ttk.Combobox)).current(0);btn(a.body,'Создать заказ и выдать').invoke();root.update();assert a.t=='orders';assert not errors,errors
    oid=a.db.query('SELECT max(id) FROM orders')[1][0][0];a.tree.selection_set(str(oid));a.detail();root.update();assert not errors,errors
    for w in root.winfo_children():
        if isinstance(w,tk.Toplevel):w.destroy()
    a.operation('receipt');root.update();combos=[w for w in walk(a.body) if isinstance(w,ttk.Combobox)];combos[0].current(0);combos[1].current(0);combos[2].current(0);btn(a.body,'Добавить').invoke();shot('receipt');btn(a.body,'Принять товар').invoke();root.update();assert a.t=='supply';assert not errors,errors
    root.destroy();print('PASS GUI: cart, transfer to request, fulfillment, order card, receipt')
