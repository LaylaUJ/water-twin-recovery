# Post hoc descriptive sensitivity to distributional shape, not service-pool uncertainty.
import csv,numpy as np
from collections import defaultdict
rng=np.random.default_rng(131313)
d=defaultdict(dict)
for r in csv.DictReader(open('units.csv')):
 if r['source']=='replay' and r['group']=='X25519MLKEM768':
  d[r['network'],r['regime'],r['family'],r['seed']][r['method']]=r
tests=list(csv.DictReader(open('tests.csv')))
with open('bootstrap.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow('network metric comparator factor mean percentile025 percentile975'.split())
 for net in ['C-Town','KY4']:
  for metric,b,factor in [('exposure','D',1.05),('plan','D',.8),('exposure','T',1),('exposure','D',1),('exposure','N',1),('exposure','F',1)]:
   x=defaultdict(list)
   for (n,k,family,s),rows in d.items():
    if n==net:x[k,family].append(float(rows['Q'][metric])-factor*float(rows[b][metric]))
   Z=np.array(list(x.values()));assert Z.size==96
   A=np.mean([rng.choice(z,(20000,len(z)),replace=True).mean(1) for z in Z],axis=0)
   row=next(r for r in tests if r['network']==net and r['source']=='replay' and r['subset']=='all' and r['group']=='X25519MLKEM768' and r['metric']==metric and r['comparator']==b and float(r['factor'])==factor)
   assert abs(Z.mean()-float(row['mean']))<1e-9
   w.writerow([net,metric,b,factor,Z.mean(),*np.quantile(A,[.025,.975])])
