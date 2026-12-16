import csv,collections,statistics as st
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import os; R=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
B1,B2='#257de0','#f47230'; INK,INK2='#191919','#666666'
plt.rcParams.update({'font.family':'serif','font.serif':['Times New Roman','Times','DejaVu Serif'],'font.size':8,
 'axes.edgecolor':INK2,'axes.labelcolor':INK,'xtick.color':INK2,'ytick.color':INK2,'pdf.fonttype':42})
def load(b):
    g=collections.defaultdict(list)
    for r in csv.DictReader(open(f'{R}/{b}/medicoes.csv')):
        if r['status']=='ok': g[r['condicao']].append(r)
    m=lambda c,k: st.mean(float(r[k]) for r in g[c])
    return g,m
g,m=load('destino')
conds=['600/35','roi:600/35','800/45','roi:800/45','1200/70','roi:1200/70','1600/85','roi:1600/85']
lab=lambda c: ('ROI '+c[4:]) if c.startswith('roi:') else c
# Fig A: stacked horizontal bars
fig,ax=plt.subplots(figsize=(3.5,2.5))
y=list(range(len(conds)))[::-1]
p=[m(c,'t_processamento_s') for c in conds]; t=[m(c,'t_transferencia_s') for c in conds]
ax.barh(y,p,height=0.62,color=B1,edgecolor='white',linewidth=1)
ax.barh(y,t,left=p,height=0.62,color=B2,edgecolor='white',linewidth=1)
for yi,pi,ti in zip(y,p,t): ax.text(pi+ti+3,yi,f'{(pi+ti):.0f} s',va='center',color=INK,fontsize=7)
ax.set_yticks(y); ax.set_yticklabels([lab(c) for c in conds])
ax.set_xlabel('Delivery time (s)'); ax.set_xlim(0,235)
ax.grid(axis='x',color='#e6e6e6',linewidth=0.6); ax.set_axisbelow(True)
for s in ['top','right']: ax.spines[s].set_visible(False)
ax.legend(handles=[Patch(color=B1,label='Report preparation'),Patch(color=B2,label='Transfer')],
          loc='upper right',frameon=False,fontsize=7)
fig.tight_layout(); fig.savefig('figura_novos_tempo.pdf'); fig.savefig('figura_novos_tempo.png',dpi=200)
# Fig B: size vs total delivery, log-log
fig,ax=plt.subplots(figsize=(3.5,2.4))
allc=['original']+conds
for kind,col,mk in [('uni',B1,'o'),('roi',B2,'s')]:
    cs=[c for c in allc if c.startswith('roi:')==(kind=='roi')]
    xs=[m(c,'tamanho_bytes')/1048576 for c in cs]; ys=[m(c,'t_total_s')/60 for c in cs]
    ax.scatter(xs,ys,s=26,marker=mk,color=col,edgecolor='white',linewidth=1,zorder=3,
               label='Uniform' if kind=='uni' else 'ROI')
    for c,x,yv in zip(cs,xs,ys):
        if c=='original': ax.annotate('original\n(36.9 min)',(x,yv),xytext=(-58,-4),textcoords='offset points',fontsize=7,color=INK)
xx=[3,900]; ax.plot(xx,[s*8.388608/2.82/60 for s in xx],color=INK2,linewidth=0.8,linestyle='--',zorder=1)
ax.text(120,1.6,'transfer only,\n2.82 Mbit/s',fontsize=6.5,color=INK2)
ax.set_xscale('log'); ax.set_yscale('log')
from matplotlib.ticker import FuncFormatter
fmt=FuncFormatter(lambda v,_: f'{v:g}')
ax.xaxis.set_major_formatter(fmt); ax.yaxis.set_major_formatter(fmt)
ax.set_xticks([5,10,50,100,500]); ax.set_yticks([0.5,1,5,10,30])
ax.set_xlabel('Report package size (MB)'); ax.set_ylabel('Delivery time (min)')
ax.grid(color='#e6e6e6',linewidth=0.6,which='major'); ax.set_axisbelow(True)
for s in ['top','right']: ax.spines[s].set_visible(False)
ax.legend(frameon=False,fontsize=7,loc='upper left')
fig.tight_layout(); fig.savefig('figura_novos_tamanho.pdf'); fig.savefig('figura_novos_tamanho.png',dpi=200)
