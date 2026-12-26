import numpy as np,csv,sys
from collections import defaultdict
sys.path.insert(0,'../phase6/deps')
from scipy.stats import t
data=defaultdict(list)
for r in csv.DictReader(open('measured.csv')):
 data[r['profile'],int(r['block']),r['group']].append(float(r['elapsed']))
assert len(data)==96 and all(len(v)==14 for v in data.values())
with open('paired_transport.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow('profile pairs classical hybrid difference lo95 hi95'.split())
 for p in ['reference','queue','retry']:
  a,b=np.array([[np.mean(data[p,n,j]) for n in range(16)] for j in ['X25519','X25519MLKEM768']])
  u=b-a;err=t.ppf(.975,15)*u.std(ddof=1)/4
  w.writerow([p,16,a.mean(),b.mean(),u.mean(),u.mean()-err,u.mean()+err])
