import sys,numpy as np
sys.path.insert(0,'..')
from zaxxon.cabinet import Game
from zaxxon.config import DEFAULTS
from zaxxon.memory import *
case=sys.argv[1]
a=np.fromfile(case+'.bin','u1').reshape(-1,3968)
from pathlib import Path
from zaxxon.assets import prepare
g=Game(prepare(Path('..')),DEFAULTS)
rgb=np.memmap(case+'.rgb',dtype='<u4',mode='r').reshape(-1,224,256)
errors=[]
idle=np.fromfile(case+'.idle','<u2')
# First random call subtracts FF from the idle count and adds the borrow.
m[RANDOM]=(int(idle[3])+2) & 255
prev=None
log=[]
for n,row in enumerate(a,1):
 if n<4:continue
 if n>4:
  m[SPINS]=int(idle[n-1])
  held=set()
  if n==302 or (case=='five' and n in (222,242,262,282)) or n==362 and case=='two':held.add('coin')
  if case!='five' and 332<=n<337 or case=='two' and 402<=n<407:held.add('start2')
  if case in ('one','five') and 402<=n<407:held.add('start1')
  if 502<=n<702 and (n-2)%12<5:held.add('fire')
  if 522<=n<542:held.add('right')
  g.controls(held if case!='demo' else set())
  g.tick()

 b=np.frombuffer(m[0x6000:0x6b00]+m[0x8000:0x8400]+m[0xa000:0xa080],'u1')
 diff=b!=row
 log.append([n,diff[[5,6,7,10,18,112]].sum(),diff[2816:3840].sum(),diff[3840:].sum(),diff[11]])
 k=b[[5,6,7,10,18,112]].tolist()
 if k!=prev and n>300:print(n,k)
 prev=k
 if n<len(a):
  count=np.count_nonzero(g.video.draw()[::-1]!=(rgb[n]&0xffffff))
  if count:errors.append((n+1,count))
d=np.array(log)
for j in range(1,5):
 q=d[d[:,j]!=0];print(j,len(q),q[:8,0],q[-5:,0])
print('Columns 1-4 above count differing frames for state, text, sprites and RNG respectively.')
print('RGB errors',len(errors),errors[:15])
