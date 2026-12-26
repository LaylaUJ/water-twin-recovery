import csv
def get(file):
 return list(csv.DictReader(open(file+'.csv')))
def show(r,nums):return ' '.join(str(round(float(r[k]),6)) if r[k] else '-' for k in nums.split())
for row in get('results'):
 if row['subset']=='all' and (row['group']=='X25519MLKEM768' or row['method']=='Q'):
  print(row['source'],row['network'],row['method'],row['group'][:7],show(row,'positive positive_units p95 exposure plan finish late equal'))
for r in get('tests'):
 if r['subset']=='all' and r['group']!='X25519' and (r['metric']=='exposure' or r['factor']=='0.8'):
  print(r['source'],r['network'],r['metric'],r['comparator'],show(r,'factor ratio mean lo95 hi95 upper95'))
for r in get('results'):
 if r['source']=='replay' and r['method']=='Q' and r['group']=='X25519MLKEM768' and r['subset']!='all':
  print(r['network'],r['subset'],show(r,'positive_units exposure finish late'))
