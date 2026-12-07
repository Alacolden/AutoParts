from pathlib import Path
from tempfile import TemporaryDirectory
import tkinter as tk
from tkinter import ttk,messagebox
from app import App
from db import DB
from workflow import Operations

def walk(w):
    for c in w.winfo_children():
        yield c;yield from walk(c)
def btn(w,t):return next(x for x in walk(w) if isinstance(x,ttk.Button) and x.cget('text')==t)
with TemporaryDirectory() as td:
    root=tk.Tk();a=App(root);a.db=DB(True,'localhost','5432','autoparts_db','ivanov','Demo2026!',Path(td)/'demo.sqlite3');a.ops=Operations(a.db);a.main();root.update()
    errors=[];a.err=lambda e,*args,**kw:errors.append(str(e));messagebox.askyesno=lambda *a,**kw:True;messagebox.showinfo=lambda *a,**kw:None
    a.operation('sale');root.update();combos=[w for w in walk(a.body) if isinstance(w,ttk.Combobox)];combos[0].current(0);combos[1].current(0);assert combos[2].get()=='В обработке';combos[3].current(next(i for i,v in enumerate(combos[3]['values']) if v.startswith('BS-001')));btn(a.body,'Добавить').invoke();btn(a.body,'Сохранить заказ').invoke();root.update()
    oid=a.db.query('SELECT max(id) FROM orders')[1][0][0];assert a.t=='orders';assert a.db.query('SELECT status FROM orders WHERE id=?',(oid,))[1][0][0]=='В обработке'
    for target in ('Оплачен','Выполнен'):
        a.tree.selection_set(str(oid));btn(a.body,'Сменить статус').invoke();root.update();w=next(x for x in root.winfo_children() if isinstance(x,tk.Toplevel));combo=next(x for x in walk(w) if isinstance(x,ttk.Combobox));combo.set(target);btn(w,'Сохранить').invoke();root.update();assert a.db.query('SELECT status FROM orders WHERE id=?',(oid,))[1][0][0]==target
    assert not errors,errors;root.destroy()
print('PASS GUI: default pending order, selection of statuses, payment and fulfillment through history')
