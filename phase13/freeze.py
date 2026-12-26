import hashlib,json
from pathlib import Path
paths='protocol.md gate.py base.py voi.py trial.py generate_all.py model.json calibration.csv mqtt.js transport.py'.split()
for k in ['ct','early','late']:
 paths.extend(k+'/'+p for p in ['core.py','generate.py']+[f'c0_{i}.npz' for i in range(32)])
with open('lock.json','x') as f:json.dump({p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in paths},f,indent=2)

