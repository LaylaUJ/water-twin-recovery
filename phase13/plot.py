import sys,csv
sys.path.insert(0,'../phase7/plotdeps')
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
mpl.rcParams.update({'font.size':9,'pdf.fonttype':42})
R=list(csv.DictReader(open('tests.csv')))
fig,axes=plt.subplots(2,3,figsize=(10,5.3),sharey=True)
names=['All profiles','Reference','Queue','Retry','Fronts','Pulses']
for row,net in enumerate(['C-Town','KY4']):
 for col,(m,title) in enumerate([('D','Update once vs Dynamic'),('T','Update once vs fixed'),('classical Q','Hybrid vs classical')]):
  ax=axes[row,col];ax.axvline(0,color='#6a7686',lw=1)
  ax.axhspan(4.56,5.44,color='#e6eff2',lw=0)
  for j,k in enumerate(['all','reference','queue','retry','front','pulse']):
   group='hybrid-classical' if col==2 else 'X25519MLKEM768'
   a=next(d for d in R if d['network']==net and d['source']=='replay' and d['subset']==k and d['group']==group and d['metric']=='exposure' and d['comparator']==m and float(d['factor'])==1)
   x,l,h=[float(a[u]) for u in ['mean','lo95','hi95']]
   ax.errorbar(x,5-j,xerr=[[x-l],[h-x]],color=['#135965','#345199','#914b17'][col],ms=5 if j==0 else 4,fmt='D' if not j else 'o',capsize=3)
  ax.set(yticks=range(6),yticklabels=names[::-1],ylim=(-.55,5.55))
  ax.spines[['top','right','left']].set_visible(False);ax.tick_params(length=0,pad=5);ax.xaxis.set_major_locator(mpl.ticker.MaxNLocator(4));ax.set_axisbelow(True);ax.grid(axis='y',color='#f0f2f3',lw=.8)
  if not col:ax.set_ylabel(net,weight='bold',labelpad=10)
  if not row:ax.set_title(title,weight='bold',pad=9)
fig.supxlabel('Mean exposure difference (ms per sensor) with 95% paired intervals',fontsize=10,y=.02)
fig.tight_layout(rect=(0,.055,1,1),w_pad=1.4,h_pad=1.7)
for suffix in ['png','pdf','svg']:fig.savefig('validation.'+suffix,dpi=280)
