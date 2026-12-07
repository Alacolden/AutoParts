import tkinter as tk,sys,time,tempfile
from pathlib import Path
from PIL import ImageGrab
from app import App
from db import DB
root=tk.Tk();app=App(root);root.geometry('1160x780+20+20');out=Path(__file__).parent/'screenshots'
def shot(name,w=root):
 root.update_idletasks();root.update();time.sleep(.25);root.update();x=w.winfo_rootx();y=w.winfo_rooty();ImageGrab.grab(bbox=(x,y,x+w.winfo_width(),y+w.winfo_height())).save(out/(name+'.png'))
app.demo.set(True);shot('01_login');
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'demo.db';app.db=DB(True,'','','','ivanov','Demo2026!',p);app.main();shot('02_director');app.table('part');shot('03_parts');w=app.form();shot('04_add',w);w.destroy();app.documents();app.report.set('Инвентаризационная ведомость');app.run_report();shot('05_documents');app.analytics();shot('06_analytics');app.fig.savefig(out/'analytics.png',dpi=150);app.logout();app.db=DB(True,'','','','lebedeva','Demo2026!',p);app.main();app.table('order_item');shot('07_client');app.logout();app.db=DB(True,'','','','reader1','Demo2026!',p);app.main();app.table('country');shot('08_reader');app.close()
