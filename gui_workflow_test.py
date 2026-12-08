"""Tk regression for toolbar operations and navigation. Run with an X display."""
from datetime import date
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk
from unittest.mock import patch

from app import App
from db import DB, create_demo
from model import USERS
from ui_theme import NAVIGATION_MODES
from workflow import Operations


def widgets(root, kind):
    for child in root.winfo_children():
        if isinstance(child, kind):
            yield child
        yield from widgets(child, kind)


def button(root, text):
    return next(w for w in widgets(root, ttk.Button) if w.cget('text') == text)


def dialog(app, caption='Добавить'):
    button(app.body, caption).invoke()
    app.root.update()
    win = app.root.grab_current()
    assert isinstance(win, tk.Toplevel) and str(win.transient()) == str(app.root), (win, win.transient() if win else None, button(app.body, caption)['state'])
    return win


def add_part(win, article):
    list(widgets(win, ttk.Combobox))[-1].set(article)
    button(win, 'Добавить').invoke()


def demo(app, login, connection):
    # The fixture is already initialized and does not test login credentials.
    db = DB.__new__(DB)
    db.demo, db.login, db.role, db.c = True, login, USERS[login], connection
    app.db = db
    app.ops = Operations(db)
    app.main()
    app.root.update()


def test_workflow_and_navigation():
    root = tk.Tk()
    root.geometry('1280x820')
    conn = create_demo(Path(':memory:'))
    app = App(root)
    app.preferences = {**app.preferences, 'navigation': NAVIGATION_MODES[0]}
    errors = []
    def show_failure(error, *args, **kw):
        errors.append(str(error))
        print(type(error).__name__ + ': ' + str(error), flush=True)
    app.err = show_failure
    try:
        demo(app, 'ivanov', conn)
        assert 'work' not in app.nav_sections
        sales = app.nav_buttons['group:2']
        assert isinstance(sales, tk.Menubutton) and not int(sales['indicatoron'])
        sales_menu = sales.nametowidget(sales['menu'])
        orders_entry = next(i for i in range(sales_menu.index('end')+1)
                            if sales_menu.entrycget(i,'label') == 'Заказы')
        sales_menu.invoke(orders_entry)
        anchor = app.tree
        assert app.t == 'orders'
        app.search.set('no matching record')
        initial = app.db.query('SELECT COUNT(*) FROM orders')[1][0][0]
        win = dialog(app)
        assert app.tree is anchor and app.search.get() == 'no matching record'
        button(win,'Отмена').invoke()
        assert not win.winfo_exists() and app.root.grab_current() is None
        assert app.db.query('SELECT COUNT(*) FROM orders')[1][0][0] == initial

        win = dialog(app)
        customer, worker, *_ = widgets(win, ttk.Combobox)
        customer.current(0);worker.current(0)
        add_part(win, 'BS-001')
        button(win,'Сохранить заказ').invoke()
        assert not win.winfo_exists()
        assert app.tree is anchor and app.search.get() == 'no matching record'
        assert app.db.query('SELECT COUNT(*) FROM orders')[1][0][0] == initial+1
        day, status = app.db.query('SELECT order_date,status FROM orders ORDER BY id DESC LIMIT 1')[1][0]
        assert (day,status) == (date.today().isoformat(),'В обработке')
        app.search.set('')
        order_id = app.db.query('SELECT max(id) FROM orders')[1][0][0]
        anchor.selection_set(str(order_id))
        status_win = dialog(app,'Сменить статус')
        next(widgets(status_win,ttk.Combobox)).set('Оплачен')
        button(status_win,'Сохранить').invoke()
        assert not status_win.winfo_exists() and app.tree is anchor
        assert app.db.query('SELECT status FROM orders WHERE id=?',(order_id,))[1][0][0] == 'Оплачен'

        win = dialog(app)
        next(widgets(win, ttk.Combobox)).current(0)
        add_part(win, 'BS-002')
        button(win,'В заявку').invoke()
        root.update()
        assert root.grab_current() is win and 'Создать заявку' in win.title()
        assert list(next(widgets(win,ttk.Treeview)).get_children()) == ['2']
        button(win,'Сохранить заявку').invoke()
        assert app.tree is anchor and app.t == 'orders'

        app.table('product_request')
        anchor = app.tree
        win = dialog(app)
        next(widgets(win, ttk.Combobox)).current(0)
        add_part(win, 'BS-002')
        button(win,'Сохранить заявку').invoke()
        assert app.tree is anchor and app.t == 'product_request'
        assert anchor.selection()
        win = dialog(app,'Выдать по заявке')
        next(widgets(win, ttk.Combobox)).current(0)
        button(win,'Создать заказ и выдать').invoke()
        assert not win.winfo_exists() and app.tree is anchor and app.t == 'product_request'
        assert app.db.query('SELECT COUNT(*) FROM orders')[1][0][0] == initial+2

        app.table('supply')
        anchor = app.tree
        win = dialog(app)
        supplier, cell, *_ = widgets(win, ttk.Combobox)
        supplier.current(0);cell.current(0)
        add_part(win, 'BS-001')
        button(win,'Принять товар').invoke()
        assert not win.winfo_exists() and app.tree is anchor and app.t == 'supply'
        assert anchor.selection()

        app.table('customer')
        anchor = app.tree
        win = dialog(app)
        button(win,'Отмена').invoke()
        assert app.tree is anchor
        app.apply_preferences({**app.preferences,'navigation':NAVIGATION_MODES[1]})
        root.update()
        assert isinstance(app.nav_buttons['group:2'],tk.Button)
        assert 'work' not in app.nav_buttons
        assert app.tree is anchor
        app.nav_buttons['group:2'].invoke()
        root.update()
        assert any(w.cget('text') == 'Заказы' for w in widgets(app.body,ttk.Label))

        for login in ('ivanov','sorokina','lebedeva','orlova','reader1'):
            demo(app,login,conn)
            assert 'work' not in app.nav_sections
            for table, action in (('orders','sale'),('product_request','request'),('supply','receipt')):
                visible=any('table:'+table==k for _,items in app.nav_sections.values() for k,_,_ in items)
                assert visible == app.db.allowed(table,'R'),(login,table)
                if visible and not app.ops.can(action):
                    app.table(table)
                    assert button(app.body,'Добавить').instate(('disabled',)), (login,table)
        assert not errors,errors
    finally:
        root.destroy()
        conn.close()


if __name__ == '__main__':
    with patch.object(messagebox,'askyesno',return_value=True),patch.object(messagebox,'showinfo'):
        test_workflow_and_navigation()
    print('PASS GUI: modal create/cancel, order, request, fulfillment, receipt, navigation and five roles')
