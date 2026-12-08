"""Treeview with lightweight visible cell separators, including during scrolling.
Native Treeview selection, sorting, keyboard and column resizing remain intact.
"""
import tkinter as tk
from tkinter import ttk

class GridTree(ttk.Treeview):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self._lines=[];self._pending=None
        self.row_line='#e2eaf4';self.column_line='#e8eef7'
        for event in ('<Configure>','<Expose>','<B1-Motion>','<ButtonRelease-1>','<<TreeviewSelect>>'):
            self.bind(event,self.schedule_grid,add='+')
        self.bind('<Destroy>',self._cleanup,add='+')
    def set_palette(self,colors):
        self.row_line=colors.line
        self.column_line=colors.divider
        self.tag_configure('even',background=colors.surface)
        self.tag_configure('odd',background=colors.stripe)
        self.schedule_grid()
    def _cleanup(self,event):
        if event.widget is self and self._pending is not None:
            try:self.after_cancel(self._pending)
            except tk.TclError:pass
            self._pending=None
    def schedule_grid(self,*_):
        if self._pending is None:
            self._pending=self.after_idle(self._draw_grid)
    def insert(self,*a,**kw):
        result=super().insert(*a,**kw);self.schedule_grid();return result
    def delete(self,*a):
        result=super().delete(*a);self.schedule_grid();return result
    def move(self,*a):
        result=super().move(*a);self.schedule_grid();return result
    def _draw_grid(self):
        self._pending=None
        if not self.winfo_exists() or not self.winfo_ismapped():return
        width,height=self.winfo_width(),self.winfo_height()
        # identify_row may return an off-screen row during scrolling. Its bbox
        # is then empty, even though the row identifier is nonempty.
        first=None;rowbox=None
        if width>=5 and height>=5:
            for y in range(1,height-1):
                candidate=self.identify_row(y)
                if not candidate:continue
                b=self.bbox(candidate)
                if len(b)==4 and b[3]>0 and b[1]<=y<b[1]+b[3]:
                    first,rowbox=candidate,b;break
        positions=[]
        if first and rowbox:
            top=max(1,rowbox[1]);rowheight=rowbox[3]
            for col in self['columns'][:-1]:
                b=self.bbox(first,col)
                if b:
                    x=b[0]+b[2]-1
                    if 1<x<width-1:positions.append((x,top,1,height-top-1,self.column_line))
            y=rowbox[1]+rowheight-1
            while y<height-1:
                candidate=self.identify_row(y)
                b=self.bbox(candidate) if candidate else ()
                if len(b)!=4 or not (b[1]<=y<b[1]+b[3]):break
                if y>=top:positions.append((1,y,width-2,1,self.row_line))
                y+=rowheight
        # Filter before enumeration so the reusable widget indices stay contiguous.
        positions=[p for p in positions if p[2]>0 and p[3]>0]
        for i,(x,y,w,h,color) in enumerate(positions):
            if i==len(self._lines):
                line=tk.Frame(self,bd=0,highlightthickness=0,takefocus=0)
                for event in ('<Button-1>','<Double-Button-1>','<Button-4>','<Button-5>','<MouseWheel>'):
                    line.bind(event,lambda e,seq=event:self._forward(e,seq))
                self._lines.append(line)
            line=self._lines[i];line.configure(bg=color);line.place(x=x,y=y,width=w,height=h);line.lift()
        for line in self._lines[len(positions):]:line.place_forget()
    def _forward(self,event,seq):
        x=event.x_root-self.winfo_rootx();y=event.y_root-self.winfo_rooty()
        if seq=='<Double-Button-1>':return 'break'
        kwargs={'x':x,'y':y,'state':event.state}
        if seq=='<MouseWheel>':kwargs['delta']=event.delta
        self.event_generate(seq,**kwargs);return 'break'
