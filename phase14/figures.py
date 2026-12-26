from pathlib import Path
import sys,csv
sys.path.insert(0,'../phase7/plotdeps')
import matplotlib as mpl
mpl.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.patches import FancyBboxPatch
import numpy as np
mpl.rcParams.update({'font.size':9,'pdf.fonttype':42,'font.family':'DejaVu Sans','axes.spines.top':False,'axes.spines.right':False})
navy='#193655';teal='#006D68';red='#AB4619';grey='#496078'
def output(fig,stem):
 for e in ('pdf','png','svg'):fig.savefig(stem+'.'+e,dpi=300,bbox_inches='tight',pad_inches=.05)
 plt.close(fig)
def csvrows(f):return list(csv.DictReader(open(f+'.csv')))
fig,ax=plt.subplots(figsize=(10.2,3.8));ax.set(xlim=(0,100),ylim=(0,38));ax.axis('off')
def box(x,y,w,h,title,sub,col=navy,bg='#f0f4f8'):
 ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=.15,rounding_size=.8',facecolor=bg,edgecolor=col,lw=.95))
 ax.text(x+w/2,y+h*.72,title,weight='bold',ha='center',va='center',color=col,fontsize=10.6)
 ax.text(x+w/2,y+h*.32,sub,ha='center',va='center',linespacing=1.15,fontsize=9.4,color='#152a3a')
def link(x,y,X,Y):
 ax.annotate('',(X,Y),(x,y),arrowprops=dict(arrowstyle='-|>',lw=1.2,color=grey,shrinkA=1,shrinkB=1,mutation_scale=12))
box(.3,26,27,11,'1   Simulate in EPANET','192 schedules • 2 networks\n6 endpoints • 2 gaps')
box(33,26,31,11,'2   Forecast before recovery','Noisy history → 14 local filters\nRank by prior risk per unit time')
box(70,26,29.5,11,'3   Admit one publisher','Cold TLS → MQTT QoS 1\nConfirm receipt and ACK')
link(27.5,31.5,32.8,31.5);link(64.2,31.5,69.8,31.5)
box(.3,12.7,27,9.6,'Measured service','3 profiles • 2 TLS groups\n16 pairs per profile',red,'#fff5ec')
box(33,12.7,31,9.6,'4   Rank the remaining 13','Fixed T   •   update once Q\nDynamic D revises repeatedly',teal,'#e8f6f2')
box(70,12.7,29.5,9.6,'Read the innovation','Reading minus forecast\nOne channel corrected',teal,'#e8f6f2')
link(84.75,25.8,84.75,22.5);link(69.8,17.5,64.2,17.5)
box(.3,.3,27,8.9,'5a   Paired replay','Shared channel times\n6,912 cases • 5 policies')
box(33,.3,31,8.9,'5b   Live check','24 schedules • 288 bursts\n3 policies • measured times')
box(70,.3,29.5,8.9,'6   Test by network','Schedule-level averages\nCompare Q with D, then Q with T',teal,'#e8f6f2')
link(14,12.5,14,9.45);link(48.5,12.5,48.5,9.45);link(34,12.5,26,9.45)
link(64.2,5,69.8,5)
ax.plot([14,14,85],[.15,-2.2,-2.2],lw=1.1,color=grey,clip_on=False);link(85,-2.2,85,.2)
ax.set_ylim(-2.5,38)
output(fig,'workflow')
fig,(a,b)=plt.subplots(1,2,figsize=(9.6,3.2),gridspec_kw={'width_ratios':[1,1.08]})
A={d['arm']:float(d['mean_ms']) for d in csvrows('history') if d['stage']=='4'}
for j,k in enumerate(['TwinMax','MaxCost','EnsembleMax','RiskFrozen','Dynamic']):
 a.barh(4-j,A[k],height=.58,color=teal if j==4 else navy if j==3 else '#99b3c6')
 a.text(A[k]+2,4-j,f'{A[k]:.2f}',va='center')
a.set(yticks=range(5),yticklabels=['Dynamic','RiskFrozen','Ensemble max','Cost-adjusted max','TwinMax'],xlim=(0,128),xlabel='Exposure (ms per sensor)')
a.set_title('A   Combined queue in development',loc='left',weight='bold',fontsize=10)
b.axvspan(-5,5,color='#e4f3ed');b.axvline(0,color=grey,lw=.7)
for r in csvrows('equivalence'):
 j=['C-Town','Net3','Net2','Net1'].index(r['network']);s=r['stage']=='6'
 l,u,v=[100*(float(r[k])-1) for k in ['lo90','hi90','ratio']]
 b.errorbar(v,j+(.12 if s else -.12),xerr=[[v-l],[u-v]],fmt='o' if s else 's',color=navy if s else red,capsize=3,ms=4,label=('Replay' if s else 'Live') if j==0 else None)
b.set(yticks=range(4),yticklabels=['C-Town','Net3','Net2','Net1'],xlim=(-6,8),ylim=(-.5,3.95),xlabel='Frozen relative to Dynamic (%)')
b.legend(loc='upper left',frameon=False,ncol=2,fontsize=8)
b.set_title('B   Separate queues and 90% intervals',loc='left',weight='bold',fontsize=10)
for z in [a,b]:z.spines['left'].set_visible(False);z.tick_params(length=0)
fig.tight_layout(w_pad=1.5);output(fig,'baseline')
Z=csvrows('../phase13/results');S=csvrows('../phase13/measured')
fig,(a,b,c)=plt.subplots(1,3,figsize=(10.5,3.55),gridspec_kw={'width_ratios':[1.2,1,1]})
for i,g in enumerate(['X25519','X25519MLKEM768']):
 for j,p in enumerate(['reference','queue','retry']):
  x=np.sort([float(r['elapsed']) for r in S if r['group']==g and r['profile']==p])
  a.step(x,np.arange(1,len(x)+1)/len(x),color=[grey,teal,red][j],ls='-' if i else '--',lw=1.3,label=p.title() if i else None)
a.set(xlabel='Service per publisher (ms)',ylabel='Cumulative fraction',xlim=(0,400),ylim=(0,1.03))
a.set_title('A   Measured service',loc='left',fontsize=10,weight='bold');a.legend(loc='lower right',frameon=False,fontsize=8)
for k,(z,net) in enumerate(zip([b,c],['C-Town','KY4'])):
 for j,p in enumerate(['reference','queue','retry']):
  vals=[float(next(r['late'] for r in Z if r['source']=='replay' and r['network']==net and r['group']==g and r['subset']==p and r['method']=='Q'))*100 for g in ['X25519','X25519MLKEM768']]
  for u,v in enumerate(vals):
   z.bar(j+(u-.5)*.37,v,.35,color=navy if not u else teal,label=('Hybrid' if u else 'Classical') if not j else None)
   z.text(j+(u-.5)*.37,v+1.3,f'{v:.1f}',ha='center',fontsize=8)
 z.set(xticks=[0,1,2],xticklabels=['Ref.','Queue','Retry'],ylim=(0,87),ylabel='Bursts over 2 s (%)')
 z.set_title(('B   ' if not k else 'C   ')+net+' replay',loc='left',fontsize=10,weight='bold')
 z.legend(loc='upper left',frameon=False,fontsize=8)
for z in (a,b,c):z.tick_params(length=0);z.grid(axis='y',alpha=.2);z.set_axisbelow(True)
fig.tight_layout(w_pad=1.25);output(fig,'service')

