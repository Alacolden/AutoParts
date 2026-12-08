"""Dashboard rendering: full chart cards, readable labels and value annotations."""
from datetime import date
from textwrap import fill
from matplotlib.ticker import FuncFormatter, MaxNLocator
from matplotlib.dates import AutoDateLocator, ConciseDateFormatter
from ui_theme import PALETTES
PALETTE=['#176b87','#287e8e','#4d9a9b','#7eb5b0','#a2c9c2','#c4dbd6']
STATUS={'Выполнен':'#16836e','Оплачен':'#356fc2','В обработке':'#d39831','Новый':'#8293a9','Отменен':'#c05661','Отменён':'#c05661'}

def number(v):
    return (f'{v:,.0f}' if abs(v-round(v))<1e-8 else f'{v:,.2f}').replace(',',' ').replace('.',',')
def short(v,_=None):
    if abs(v)>=1e6:return f'{v/1e6:g}'.replace('.',',')+' млн'
    if abs(v)>=1e3:return f'{v/1e3:g}'.replace('.',',')+' тыс.'
    return f'{v:g}'.replace('.',',')

def render(fig, datasets, period, focus=False, *, palette=None):
    c=palette if palette is not None else PALETTES['Светло-синий']
    BG, INK, MUTED, BORDER, ACCENT = c.page, c.ink, c.muted, c.line, c.accent
    fig.clear();fig.set_facecolor(BG)
    # Fixed generous geometry, so exporting and zooming preserve the same card layout.
    n=len(datasets); cols=1 if n==1 else 2; rows=max(1,(n+cols-1)//cols)
    fig.set_layout_engine(None)
    fig.text(.035,.975,'Аналитика магазина',fontsize=23,fontweight='bold',color=INK,va='top')
    fig.text(.035,.935,f'Период: {period[0]} — {period[1]}  •  остатки на текущий момент',fontsize=11,color=MUTED,va='top')
    top=.90;bottom=.045;gapx=.024;gapy=.024;left=.035;right=.965
    cw=(right-left-gapx*(cols-1))/cols;ch=(top-bottom-gapy*(rows-1))/rows
    if not n:fig.text(.5,.5,'Нет доступных графиков',ha='center',color=MUTED,fontsize=15);return
    for j,(name,kind,data) in enumerate(datasets):
        x=left+(j%cols)*(cw+gapx);y=top-(j//cols+1)*ch-(j//cols)*gapy
        from matplotlib.patches import FancyBboxPatch
        card=FancyBboxPatch((x,y),cw,ch,boxstyle='round,pad=0.006,rounding_size=0.009',transform=fig.transFigure,facecolor=c.surface,edgecolor=BORDER,linewidth=.8,zorder=-1);fig.add_artist(card)
        labels=[str(r[0]) for r in data];vals=[float(r[1] or 0) for r in data]
        unit='руб.' if 'руб.' in name else 'шт.'
        title=name.replace(', руб.','').replace(', шт.','')
        fig.text(x+.025*cw,y+ch*.94,title,color=INK,fontweight='bold',fontsize=14 if not focus else 17,va='top')
        subtitle=('Всего заказов: '+number(sum(vals)) if kind=='pie' else (('По показанным поставщикам: ' if 'поставщикам' in name else 'Итого: ')+number(sum(vals))+' '+unit if kind!='barh' or 'Топ-10' not in name else '10 лидеров по количеству реализации'))
        fig.text(x+.025*cw,y+ch*.84,subtitle,color=MUTED,fontsize=10,va='top')
        if not data or (kind=='pie' and not sum(vals)):
            fig.text(x+cw/2,y+ch*.43,'Нет данных за выбранный период',color=MUTED,ha='center',fontsize=12);continue
        if kind=='pie':
            ax=fig.add_axes([x+cw*.02,y+ch*.08,cw*.48,ch*.65]);ax.set_aspect('equal')
            colors=[STATUS.get(l,PALETTE[i%len(PALETTE)]) for i,l in enumerate(labels)]
            wedges,_=ax.pie(vals,colors=colors,startangle=90,counterclock=False,wedgeprops={'width':.32,'edgecolor':c.surface,'linewidth':2})
            ax.text(0,.07,number(sum(vals)),ha='center',va='center',fontsize=23,fontweight='bold',color=INK);ax.text(0,-.23,'заказов',ha='center',color=MUTED,fontsize=9)
            ax.legend(wedges,[f'{l}  ·  {number(v)}  ({v/sum(vals):.1%})'.replace('.',',') for l,v in zip(labels,vals)],loc='center left',bbox_to_anchor=(1.02,.5),frameon=False,fontsize=9 if not focus else 12,labelspacing=1.2,labelcolor=INK)
            continue
        if kind=='barh':
            ax=fig.add_axes([x+cw*.38,y+ch*.13,cw*.56,ch*.64]);p=list(range(len(vals)));colors=[ACCENT if k==0 else '#71aab5' for k in p]
            bars=ax.barh(p,vals,height=.64,color=colors,zorder=3);ax.invert_yaxis();ax.set_yticks(p,[fill(l,29,break_long_words=True) for l in labels],fontsize=8 if not focus else 11);ax.tick_params(axis='y',pad=7,length=0)
            ax.set_xlim(0,max(max(vals)*1.32,1));ax.bar_label(bars,labels=[number(v) for v in vals],padding=4,fontsize=9 if not focus else 12,color=INK)
            ax.xaxis.set_major_locator(MaxNLocator(nbins=4,integer=unit=='шт.'));ax.xaxis.set_major_formatter(FuncFormatter(short));ax.grid(axis='x',color=c.divider,zorder=0);ax.set_xlabel(unit,color=MUTED,fontsize=9,labelpad=4)
        else:
            ax=fig.add_axes([x+cw*.13,y+ch*.15,cw*.81,ch*.62]);dates=[date.fromisoformat(m+'-01') for m in labels];ax.plot(dates,vals,marker='o',markersize=5,color=ACCENT,linewidth=2,zorder=3);ax.fill_between(dates,vals,0,color=ACCENT,alpha=.09);ax.set_ylim(bottom=0,top=max(max(vals)*1.18,1));loc=AutoDateLocator(minticks=3,maxticks=6);ax.xaxis.set_major_locator(loc);ax.xaxis.set_major_formatter(ConciseDateFormatter(loc));ax.yaxis.set_major_formatter(FuncFormatter(short));ax.grid(axis='y',color=c.divider);ax.set_ylabel('руб.',color=MUTED,fontsize=9);idx=vals.index(max(vals));ax.annotate(number(vals[idx]),(dates[idx],vals[idx]),xytext=(0,8),textcoords='offset points',ha='center',color=INK,fontsize=9,fontweight='bold');fig.text(x+cw*.13,y+ch*.035,'Показаны месяцы с зарегистрированной реализацией',color=MUTED,fontsize=8)
        ax.set_facecolor(c.surface);ax.set_axisbelow(True);ax.tick_params(axis='both',colors=MUTED,labelsize=9,length=0);ax.spines[['top','right','left','bottom']].set_visible(False)
