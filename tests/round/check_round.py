from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from zaxxon.cabinet import Game,STICK
from zaxxon.memory import m,SPINS,RANDOM,sounds
from zaxxon.config import DEFAULTS
from zaxxon.assets import prepare
root=Path(str(Path(__file__).resolve().parents[2]))
case=sys.argv[1] if len(sys.argv)>1 else 'full'
a=np.fromfile(case+'.bin','u1').reshape(-1,3968)
rgb=np.memmap(case+'.rgb',dtype='<u4',mode='r').reshape(-1,224,256)
idle=np.fromfile(case+'.idle','<u2')
from zaxxon.replay import Replay
replay=Replay(Path('.'),case)
g=Game(prepare(root),DEFAULTS,initial_spins=replay.idle[4])
ports=[]
results=[]
keys=[5,6,7,10,18,0x67,0x6f,0x70,0x28a,0x28b,0x2b1,0x2b4,0x2b5,0x32,0x33,0x34]
for n in range(4,len(a)):
 row=a[n-1]
 if n>4:
  replay.advance(g)
 ports.extend((n,p,v) for p,v in sounds)
 b=np.frombuffer(m[0x6000:0x6b00]+m[0x8000:0x8400]+m[0xa000:0xa080],'u1')
 diff=b!=row

 pic=g.video.draw()[::-1]
 count=np.count_nonzero(pic!=(rgb[n]&0xffffff))
 results.append([n,count,diff[keys].sum(),diff[2816:3840].sum(),diff[3840:].sum(),diff[11],diff[14],diff[13]])
 if diff[keys].any() and sum(1 for l in results[-10:] if l[2])==1:print(n,[(hex(k),int(row[k]),int(b[k])) for k in keys if diff[k]])
d=np.array(results)
np.savetxt(case+'.check',d,fmt='%d')
for j,k in enumerate(['RGB','state','text','sprites','rng','stick','clock'],1):
 q=d[d[:,j]!=0];print(k,len(q),'of',len(d),q[:12,0],q[-5:,0])
p=[tuple(map(int,l.split())) for l in open(case+'.ports')][3:]
p=[v for v in p if v[0]<len(a)]
print('port writes',len(p),len(ports),p==ports)
print('first differing pair',next(((v,w) for v,w in zip(p,ports) if v!=w),None))
