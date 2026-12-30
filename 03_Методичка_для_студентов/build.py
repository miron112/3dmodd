"""Витязь • учебная мастерская Blender 4.5.3. Единицы — метры."""
import bpy as b, sys, math, random, json, zlib, struct
from math import sin,cos,pi,sqrt
from mathutils import Vector as V
from pathlib import Path
import numpy as np
out=Path(sys.argv[sys.argv.index('--')+1]).resolve()
if out.exists() and any(out.iterdir()): raise ValueError('Нужна пустая папка')
model,tex,art,anim,engine=[out/x for x in ('Modeling','Texturing','Render','Animation','Engine')]
for p in (model,tex,art,anim,engine): p.mkdir(parents=True,exist_ok=True)
b.ops.wm.read_factory_settings(use_empty=True)
sc=b.context.scene
random.seed(38)
# Цвет sRGB, металличность, шероховатость
palette=dict(steel=('74889b',1,.34),edge=('c3d4dc',1,.24),black=('273244',1,.38),
 gold=('d59a50',1,.3),ember=('ffbd54',0,.23),cloth=('86142a',0,.76),
 velvet=('501324',0,.85),boot=('38232a',0,.6),strap=('754134',0,.55),
 pants=('292938',0,.87),mail=('444859',1,.52),skin=('b9785b',0,.53),
 hair=('c4bcb0',0,.71),snow=('e2dfd8',0,.6),ash=('837b77',0,.65),
 enamel=('186575',1,.24),lip=('773932',0,.6),char=('100f17',0,.7))
palette.update(ivory=('dbcabc',0,.33),iris=('337f85',0,.18),scar=('8e4743',0,.54),brow=('55403b',0,.72),copper=('b56145',1,.37))
parts=[];studs=[]
def tube(a,c,r,m='steel',bone='Spine',n=16,profile=None,depth=1,fold=0):
 a,c=V(a),V(c)
 w=(c-a).normalized()
 x=V((0,1,0)).cross(w)
 if x.length<.01:x=V((1,0,0))
 x.normalize()
 y=w.cross(x)
 if profile is None:profile=[(0,.88),(.035,1),(.965,1),(1,.88)]
 def make(N):
  rings=[]
  for t,k in profile:
   ring=[]
   for j in range(N):
    q=2*pi*j/N
    rad=r*k*(1+fold*sin(12*q+2*t))
    if m in ('cloth','velvet'):
     rad*=1+.022*sin(14*q+4*t)+.013*sin(23*q-3*t)
    if m in ('boot','strap'):rad*=1+.011*sin(9*q+5*t)
    ring.append(a.lerp(c,t)+rad*(-sin(q)*x+cos(q)*depth*y))
   rings.append(ring)
  # Крышки с отдельными вершинами полюсов
  return [[a]]+rings+[[c]]
 parts.append((make,n,len(profile)*2,m,bone,False))
def orb(p,d,m='gold',bone='Spine',n=12,h=7):
 x,y,z=p
 tube((x,y,z-d[2]),(x,y,z+d[2]),d[0],m,bone,n,
 [((1-cos(pi*i/h))/2,sin(pi*i/h)) for i in range(1,h)],d[1]/d[0])
def line(a,c,r,m='gold',bone='Spine',n=8):
 tube(a,c,r,m,bone,n,[(0,1),(1,1)])
def band(z,r,d,m='gold',bone='Spine',h=.014,x=0,y=0):
 tube((x,y,z-h/2),(x,y,z+h/2),r,m,bone,32,depth=d/r)
def gem(x,y,z,r,bone='Spine'):
 for a,k,m in [(0,1,'black'),(-.009,.88,'gold'),(-.016,.71,'enamel'),(-.022,.42,'ember')]:
  tube((x,y+a+.009,z),(x,y+a-.008,z),r*k,m,bone,12 if k>.5 else 4)
# Панцирь и пояс
tube((0,0,.91),(0,0,1.57),.307,'mail',n=36,profile=[(0,.86),(.14,.83),(.34,.68),(.62,.85),(.91,1),(1,.56)],depth=.61)
tube((0,0,1.13),(0,0,1.605),.328,n=44,profile=[(0,.62),(.13,.72),(.39,.92),(.68,1),(.88,.96),(1,.45)],depth=.63)
for i in range(3):
 band(1.115+.047*i,.237+i*.011,.158+i*.008,'black',h=.053)
 band(1.10+.047*i,.24+i*.011,.161+i*.008,'edge',h=.009)
band(1.05,.269,.182,'boot',h=.103)
for z in [1.01,1.09]:band(z,.27,.184,'strap')
gem(0,-.183,1.05,.061)
for s in [-1,1]:
 for j in range(1,6):
  q=j*.32
  orb((s*.269*sin(q),-.183*cos(q),1.05),(.012,.009,.012))
 for m,r,y in [('black',.024,0),('gold',.015,-.012),('ember',.006,-.022)]:
  pts=[(0,-.191+y,1.266),(s*.13,-.186+y,1.385),(s*.183,-.174+y,1.39),(s*.25,-.127+y,1.49)]
  for a,c in zip(pts,pts[1:]):line(a,c,r,m)
 for j in range(3):
  line((s*(.04+j*.027),-.206,1.45),(s*(.09+j*.027),-.201,1.505),.0025,'edge')
gem(0,-.211,1.436,.067)
# Плащ с расшитым подолом и складками
for m,t0,t1,off in [('cloth',0,1,0),('gold',.035,.045,.004),('gold',.087,.094,.004),('velvet',.05,.081,.003)]:
 def cloak(N,t0=t0,t1=t1,off=off):
  grid=[]
  for j in range(25 if t1==1 else 3):
   t=t0+(t1-t0)*j/(24 if t1==1 else 2)
   row=[]
   for i in range(N+1):
    u=2*i/N-1
    # Складки расходятся от застёжек. Плечевая кромка лежит под воротом.
    f=min(1,max(0,(t-.57)/.43))
    e=f*f*(3-2*f)
    x=u*(.65-.35*t-.057*e)+.18*(1-t)**2
    y=.16+.26*(1-t)-.14*u*u+.049*sin(24*u+3*t)*(1.3-t)+off
    y=(1-e)*y+e*(.236+.16*(1-t)-.071*u*u+.014*sin(24*u+3*t)+off)
    z=.245+1.385*t+.052*cos(8*u)*(1-t)-.081*e
    row.append(V((x,y,z)))
   grid.append(row)
  return grid
 parts.append((cloak,68,48 if t1==1 else 4,m,'Cape',True))
# Перекрывающиеся пластины на поясе, бронзовые заклёпки и подвесы
for side in [-1,1]:
 for j in range(3):
  x=side*(.053+.091*j);y=-.18+.017*j*j
  for k in range(3):
   z=.857+.054*k
   tube((x,y-.023,z-.044),(x,y,z+.04),.054,'black' if k%2 else 'steel','Thigh.L' if side>0 else 'Thigh.R',8,depth=.34)
   line((x-.042,y-.04,z-.025),(x+.042,y-.04,z-.025),.004,'gold','Thigh.L' if side>0 else 'Thigh.R',6)
  orb((x,y-.03,.995),(.01,.01,.01))
 for j in range(6):
  studs.append(len(parts))
  q=.35+.33*j
  orb((side*(.327+.118*cos(q)),-.175*sqrt(1-(.118*cos(q)/.149)**2-(.066*sin(q)/.095)**2),1.486+.066*sin(q)),(.009,.009,.009),'gold','Upper.L' if side>0 else 'Upper.R',7,5)
for j in range(4):
 band(1.535+j*.041,.356-j*.046,.24-j*.022,'cloth' if j!=2 else 'velvet',h=.084)
for s in [-1,1]:
 gem(s*.226,-.186,1.561,.052)
 # Ромбовая вышивка
 for i in range(4):
  q=.12+i*.22
  pts=[(s*.36*sin(q+u),-.244*cos(q+u),1.539+v) for u,v in [(0,.021),(.096,0),(0,-.021),(-.096,0),(0,.021)]]
  for a,c in zip(pts,pts[1:]):line(a,c,.0036,'gold',n=5)
# Голова, маска и лицо
H='Head'
# Профиль головы. Смещения в миллиметровом масштабе задают скулы, надбровье, глазницы.
def head(N):
 rows=[[V((0,-.045,1.606))]]
 for j in range(1,41):
  z=1.606+.36*j/41
  rz=np.interp(z,[1.606,1.64,1.71,1.76,1.82,1.88,1.93,1.966],[.025,.086,.124,.139,.137,.134,.10,.01])
  ry=np.interp(z,[1.606,1.64,1.71,1.76,1.82,1.88,1.93,1.966],[.035,.112,.148,.149,.146,.14,.103,.015])
  row=[]
  for i in range(N):
   q=2*pi*i/N;x=-rz*sin(q);y=ry*cos(q)
   def g(cx,cz,sx,sz):return math.exp(-((abs(x)-cx)/sx)**2-((z-cz)/sz)**2)
   if cos(q)<0:
    y+=.016*g(.055,1.79,.037,.021)-.014*g(.052,1.824,.05,.019)-.014*g(.077,1.752,.037,.02)-.02*g(0,1.7,.067,.039)
    y-=.033*g(0,1.767,.022,.046)
    for dz in [1.847,1.858,1.867]:
     y+=.0016*g(0,dz+.004*cos(x*40),.09,.0038)
   row.append(V((x,y,z)))
  rows.append(row)
 return rows+[[V((0,0,1.966))]]
head_id=len(parts)
parts.append((head,50,80,'skin',H,False))
orb((0,-.177,1.742),(.025,.031,.023),'skin',H,12,8)
for s in (-1,1):
 orb((.022*s,-.165,1.735),(.016,.017,.011),'skin',H,9,6)
 orb((.015*s,-.196,1.731),(.007,.005,.0032),'brow',H,7,5)
 orb((.137*s,-.002,1.76),(.026,.023,.052),'skin',H,10,8)
 orb((.146*s,-.019,1.763),(.012,.008,.031),'scar',H,8,6)
 orb((.151*s,-.021,1.739),(.008,.009,.012),'gold',H,8,5)
 x=.054*s
 orb((x,-.133,1.792),(.029,.012,.008),'ivory',H,13,8)
 orb((x,-.148,1.792),(.008,.002,.008),'iris',H,9,7)
 orb((x,-.15,1.792),(.005,.0015,.006),'char',H,8,6)
 orb((x-.003,-.152,1.796),(.0018,.001,.0018),'snow',H,6,4)
 for k in range(8):
  def lash(j,up):
   t=j/8
   return V((s*(.022+.066*t),-.135-.011*sin(pi*t)+.014*t**3,1.788+.008*t+up*.011*sin(pi*t)))
  for up in (-1,1):
   line(lash(k,up),lash(k+1,up),.0042 if up>0 else .0033,'skin',H,6)
  def brow(j):
   t=j/8
   return V((s*(.018+.083*t),-.158+.053*t*t,1.804+.018*sin(2.5*t)))
  line(brow(k),brow(k+1),.008-.004*k/8,'brow',H,7)
# След рассечения и медные скобы на соответствующей стороне шлема
for j in range(5):
 def wound(k):return (.065+.004*k,-.146+.0027*k,1.777-.007*k)
 line(wound(j),wound(j+1),.0017,'scar',H,6)
orb((0,-.165,1.699),(.048,.011,.007),'lip',H,12)
orb((0,-.166,1.688),(.043,.008,.008),'skin',H,12)
helmet_start=len(parts)
tube((0,0,1.756),(0,0,2.008),.165,'steel',H,40,[(0,.98),(.1,1),(.42,.99),(.58,.93),(.75,.79),(.91,.49),(.99,.16)],.99)
band(1.807,.169,.165,'black',H,.067)
band(1.847,.169,.166,'gold',H,.013)
for s in [-1,1]:
 for m,r,y in [('black',.024,-.152),('ember',.009,-.174),('gold',.004,-.18)]:
  line((s*.021,y,1.792),(s*.114,y+.032,1.818),r,m,H)
 line((s*.015,-.174,1.826),(s*.139,-.10,1.866),.012,'edge',H)
 tube((s*.126,-.074,1.697),(s*.127,-.061,1.844),.051,'black',H,8,depth=1.38)
 line((s*.103,-.126,1.711),(s*.113,-.132,1.809),.009,'gold',H)
 gem(s*.144,-.118,1.742,.023,H)
 for j in range(4):
  q=.24+j*.32
  orb((s*.166*sin(q),-.165*cos(q),1.866),(.008,.008,.008),'gold',H,8,5)
line((0,-.188,1.737),(0,-.166,1.856),.021,'steel',H)
for i in range(10):
 def arc(j):return (0,-.165*cos(.154*j),1.851+.161*sin(.154*j))
 line(arc(i),arc(i+1),.012,'gold',H)
gem(0,-.175,1.88,.027,H)
for j in range(3):
 x=.076+.009*j
 line((x-.012,-.158+.005*j,1.872+.018*j),(x+.002,-.147+.005*j,1.86+.018*j),.0035,'copper',H,6)
helmet_stop=len(parts)
orb((0,-.129,1.656),(.104,.063,.098),'ash',H,22)
# Конечности и наручи
bones={'Root':((0,0,.93),(0,0,1.07),None),'Spine':((0,0,1.07),(0,0,1.62),'Root'),'Head':((0,0,1.62),(0,0,1.96),'Spine'),'Cape':((0,.15,1.58),(0,.33,.32),'Spine')}
for s,L in [(-1,'.R'),(1,'.L')]:
 hip=(s*.143,0,.959);knee=(s*.198,-.075,.555);foot=(s*.246,.034,.135)
 sh=(s*.316,0,1.49);el=(s*.449,-.055,1.19);hand=(s*.405,-.357,1.071) if s<0 else (.509,-.15,.924)
 U,F,D,T,S,B=[x+L for x in ['Upper','Fore','Hand','Thigh','Shin','Foot']]
 bones.update({U:(sh,el,'Spine'),F:(el,hand,U),D:(hand,V(hand)+V((0,-.04,-.125)),F),T:(hip,knee,'Root'),S:(knee,foot,T),B:(foot,(foot[0],-.15,.05),S)})
 def sleeve(a,c,r,bone,m):
  tube(a,c,r,m,bone,20,[(i/16,(1-.24*i/16)*(.96+.058*sin(i*2.7))) for i in range(17)],fold=.045)
 sleeve(hip,knee,.153,T,'pants')
 sleeve(sh,el,.115,U,'pants')
 for i in range(3):
  z=1.37+.058*i
  orb((s*(.359-.016*i),0,z),(.149,.177,.095),'black' if i==1 else 'steel',U,20)
  band(z,.151,.18,'gold' if i==2 else 'edge',U,.013,s*(.359-.016*i))
 for a,c,bone,r in [(el,hand,F,.091),(knee,foot,S,.112)]:
  a,c=V(a),V(c)
  orb(a,(r,r,r),'mail',bone)
  tube(a,c,r,'boot',bone,18,[(0,.95),(.3,1),(.9,.67),(1,.7)])
  tube(a.lerp(c,.13),a.lerp(c,.87),r*1.14,'steel',bone,12,[(0,.95),(.11,1),(.86,.74),(1,.73)])
  for t,m in [(.15,'gold'),(.23,'black'),(.78,'black'),(.86,'gold')]:
   tube(a.lerp(c,t-.024),a.lerp(c,t+.024),r*(1.235-.433*t),m,bone,14)
  for m,d in [('black',.019),('ember',.007)]:
   v=V((0,-1,0));v=(v-v.project(c-a)).normalized()
   line(a.lerp(c,.26)+v*r*1.117,a.lerp(c,.76)+v*r*.866,d,m,bone)
 x,y,z=knee
 orb((x,y-.068,z),(.114,.077,.124),'black',S,16)
 gem(x,y-.144,z,.067,S)
 x=foot[0]
 orb((x,-.053,.091),(.115,.211,.091),'boot',B,20)
 band(.035,.12,.215,'char',B,.07,x,-.054)
 orb((x,-.165,.086),(.116,.115,.074),'steel',B,16)
 for j in range(3):band(.141+j*.028,.099,.108,'strap' if j==1 else 'boot',S,.029,x,.026)
 x,y,z=hand
 orb(hand,(.076,.071,.089),'boot',D,16)
 for j in range(4):
  orb((x,y-.052,z+.031-j*.026),(.058,.034,.018),'strap',D,12)
 orb((x-s*.044,y-.043,z+.038),(.032,.035,.053),'boot',D)
 for j in range(2):
  x=s*(.166+j*.076)
  tube((x,-.156,.887),(x,-.156,1.064),.049,'boot' if j else 'steel',T,8)
  for z in [.914,1.034]:band(z,.051,.051,'gold',T,.018,x,-.156)
# Пряжка на левом предплечье и три зарубки кампаний
for j in range(3):
 z=.955+.015*j
 line((.418,-.221,z),(.446,-.235,z+.009),.0032,'copper','Fore.L',6)
sword_start=len(parts)
# Клинок
def blade(t):return V((-.405,-.389,1.07))+V((.716,-.165,.678))*t
for t,u,r,m in [(-.24,.185,.025,'boot'),(-.26,-.205,.044,'gold'),(.105,.18,.044,'gold'),(.172,1.12,.054,'edge'),(.19,1.108,.029,'ember')]:
 shift=V((0,-.026,0)) if m=='ember' else V((0,0,0))
 tube(blade(t)+shift,blade(u)+shift,r,m,'Hand.R',8,[(0,1),(.85,.91),(1,.025)] if u>1 else None,.45 if u>1 else 1)
line(blade(.16)-V((.12,0,-.126)),blade(.16)+V((.12,0,-.126)),.024,'gold','Hand.R')
gem(*tuple(blade(.16)+V((0,-.027,0))),.05,'Hand.R')


# Плашки трёх форм — борода, бакенбарды и усы
sword_end=len(parts)
def card(j):
 u=(j%20-9.5)/10
 layer=j//20
 typ=layer%3
 phase=random.random()*6
 def create(n):
  rows=[]
  for k in range(11):
   t=k/10
   z=1.717-.006*layer-(.194-.095*abs(u)+.026*sin(phase))*t
   x=.116*u*(1-.61*t)+.009*sin(7*t+phase)+.005*sin(11*t+phase)
   y=-.177+.087*u*u-.008*layer-.045*sin(t*pi)-.012*t
   if typ==1:x*=1.11;z+=.018
   if typ==2:
    x=(1 if u>0 else -1)*(.008+.089*t+.013*abs(u))
    y=-.217+.05*t-.006*layer
    z=1.706-.066*t*t-.013*abs(u)
   rows.append([V((x+(i/5-.5)*.029*(1-.94*t),y+.002*cos(i),z+.003*sin(i)+.008*sin(phase))) for i in range(6)])
  return rows
 return create,5,20,['ash','hair','snow','hair','snow','hair'][layer],H,True
# Динамический баланс полигонов при добавлении портрета
# Бюджет меняем числом сегментов поперечного сечения
factor=(72800-sum(n*k for f,n,k,m,bn,g in parts if g))/sum(n*k for f,n,k,m,bn,g in parts if not g)
pieces=[]
for idx,(fn,n,k,m,bn,g) in enumerate(parts+[card(i) for i in range(120)]):
 N=n if g else max(5,round(n*factor))
 grid=fn(N)
 faces=[];coords=[];vs=sum(grid,[])
 start=0
 for j,(row,nextrow) in enumerate(zip(grid,grid[1:])):
  for i in range(N):
   a=i if len(row)>1 else 0
   c=(i+1)%len(row)
   ids=[start+a,start+c,start+len(row)+(i+1)%len(nextrow),start+len(row)+i%len(nextrow)]
   uv=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]
   if len(row)==1:ids.pop(0);uv.pop(0);uv[0]=(i+.5,j)
   if len(nextrow)==1:ids.pop();uv.pop();uv[-1]=(i+.5,j+1)
   faces.append(ids);coords.append([(x/N,y/(len(grid)-1)) for x,y in uv])
  start+=len(row)
 area=sum((vs[f[i]]-vs[f[0]]).cross(vs[f[i+1]]-vs[f[0]]).length/2 for f in faces for i in range(1,len(f)-1))
 # Распределяем V по площади полос, включая треугольники на полюсах
 lengths=[]
 for j in range(len(grid)-1):
  strip=faces[j*N:(j+1)*N]
  lengths.append(sum((vs[f[i]]-vs[f[0]]).cross(vs[f[i+1]]-vs[f[0]]).length/2 for f in strip for i in range(1,len(f)-1))*(2 if len(strip[0])==3 else 1))
 levels=np.cumsum([0]+lengths)/sum(lengths)
 coords=[[(u,float(levels[round(v*(len(grid)-1))])) for u,v in face] for face in coords]
 cover=area/sum(lengths)
 pieces.append(dict(idx=idx,v=vs,f=faces,uv=coords,m=m,bn=bn,area=area,w=area/cover,cover=cover,hair=idx>=len(parts)))
print('budget',factor,[sum(len(f)-2 for p in pieces if p['hair']==h for f in p['f']) for h in (False,True)],flush=True)
tiles=[[] for i in range(7)]
for p in sorted(pieces,key=lambda p:-p['w']):
 if p['idx'] in studs[6:]:continue
 tile=tiles[6] if p['hair'] else min(tiles[:6],key=lambda t:sum(q['w'] for q in t))
 tile.append(p)
def pack(group,x=0,y=0,w=1,h=1):
 if len(group)==1:
  p=group[0];pad=.011 if p['hair'] else .022
  p['box']=(x+w*pad,y+h*pad,w*(1-2*pad),h*(1-2*pad))
  return
 total=sum(p['w'] for p in group)
 i=1;r=group[0]['w']/total
 while i<len(group)-1 and r<.43:r+=group[i]['w']/total;i+=1
 if w>=h:pack(group[:i],x,y,w*r,h);pack(group[i:],x+w*r,y,w*(1-r),h)
 else:pack(group[:i],x,y,w,h*r);pack(group[i:],x,y+h*r,w,h*(1-r))
def png(path,im):
 def chunk(tag,data):return struct.pack('>I',len(data))+tag+data+struct.pack('>I',zlib.crc32(tag+data))
 h,w=im.shape[:2]
 data=b''.join(b'\0'+row.tobytes() for row in im[::-1])
 path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>2I5B',w,h,8,2 if im.ndim==3 else 0,0,0,0))+chunk(b'IDAT',zlib.compress(data,2))+chunk(b'IEND',b''))
def maps(tile,size,num):
 s=size
 color=np.zeros((s,s,3),np.uint8)
 metal,rough,ao,opacity=[np.zeros((s,s),np.uint8) for i in range(4)]
 normal=color.copy();em=color.copy();opacity[:]=255
 rng=np.random.default_rng(num)
 for p in tile:
  x,y,w,h=p['box']; m=p['m'];col,mt,ro=palette[m];rgb=np.array(list(bytes.fromhex(col)),dtype='f')
  i,j=max(0,int(x*s)-2),max(0,int(y*s)-2)
  a,c=min(s,int((x+w)*s)+3),min(s,int((y+h)*s)+3)
  Y,X=np.mgrid[j:c,i:a].astype('f')
  U=(X-x*s)/(w*s);T=(Y-y*s)/(h*s)
  sl=np.s_[j:c,i:a]
  grain=rng.normal(size=(64,64)).astype('f')[Y.astype(int)%64,X.astype(int)%64]
  ridges=np.cos(6.283*U*8+np.sin(9*T))
  detail=.025*grain
  if mt:detail+=.045*np.sin(U*43)+.19*((np.sin(132*U+48*T)>.992)&(grain>.5))
  if m in ['cloth','pants','velvet']:detail+=.055*np.sin(X*2.7)*np.cos(Y*2.7)+.06*ridges
  if m in ['boot','strap','skin']:detail+=.07*np.sin(23*U+np.sin(14*T))*np.cos(T*29)+grain*.023
  if m=='skin':
   detail+=.017*np.sin(134*U+np.cos(50*T))*np.sin(105*T)+.018*grain
   if p['idx']==head_id:
    detail-=.19*np.exp(-((U-.5)**2/.004+(T-.56)**2/.002))
  if p['hair']:
   strands=np.sin(47*U+2*np.sin(T*8)+.4*grain)
   detail+=.19*ridges+.18*strands-.15*(1-T)
   opacity[sl]=np.where(((strands<-.48)&(T>.11))|((U-.5)**2>.21-.075*T),0,255)
  # Неравномерное истирание выступов, поры и нити вышивки
  pigment=np.zeros_like(T)
  if m in ('gold','edge','steel','black'):
   wear=np.exp(-np.minimum(abs(T),abs(1-T))*25)
   scratches=(np.abs(np.sin(39*U+13*T+.12*np.sin(23*T)))<.03)&(np.sin(17*T+7*U)>.42)
   detail+=wear*(.12+.09*grain)+scratches*.52
   detail-=.075*(np.sin(33*U+4*np.sin(17*T))>.86)*(grain>.25)
  if m in ('boot','strap'):
   detail+=.26*((np.abs(T-.23)<.023)|(np.abs(T-.78)<.023))*(np.cos(92*U)>.1)
   detail-=.17*(np.abs(np.sin(68*U+np.sin(28*T)))<.073)
  if m in ('cloth','velvet'):
   # Ромбическая кайма с вписанной восьмилучевой розеткой
   A=np.abs((U*18)%1-.5);B=np.abs((T*8)%1-.5)
   motif=(abs(A+B-.39)<.05)|(abs(A+B-.22)<.036)
   pigment=np.where(motif&((T<.14)|(T>.86)),.9,0).astype('f')
   if p['bn']=='Cape' and p['area']>.4:
    P=(U-.5)*1.48;Q=T-.56
    R=np.sqrt(P*P+Q*Q);angle=np.arctan2(Q,P)
    star=np.minimum(np.maximum(abs(P),abs(Q)),(abs(P)+abs(Q))*.7071)
    pigment+=.85*((abs(star-.127)<.006)|(abs(star-.087)<.003)|(abs(R-.206)<.004)|(abs(R-.222)<.003)|(abs(R-.05-.024*np.cos(8*angle))<.006))
   detail+=pigment*.14
  if p['idx']==head_id:
   # Неровная пигментация и шрам на скуле
   detail+=.044*np.cos(U*67+np.sin(51*T))*np.cos(T*52)
   detail-=.25*np.exp(-((U-.579+.10*(T-.48))/.0025)**2)*((T>.38)&(T<.51))
  if m=='edge' and sword_start<=p['idx']<sword_end:
   detail-=.55*(np.sin(U*42+T*91)>.975)*(T>.72)
  if m=='cloth' and p['area']>.4:
   mend=(abs(U-.263-.033*np.sin(T*21))<.014)&(T>.11)&(T<.28)
   pigment[mend&(np.sin(T*530)>.13)]=.9
   detail[mend]-=.22
  shade=1-.21*np.exp(-np.minimum(abs(T),abs(T-1))*16)
  color[sl]=np.clip(rgb*(1+detail[:,:,None]),0,255)
  if m in ('cloth','velvet'):
   color[sl]=np.clip(color[sl]*(1-pigment[:,:,None])+pigment[:,:,None]*np.array([231,162,69],dtype='f'),0,255)
  metal[sl]=mt*255;rough[sl]=np.clip(255*(ro+detail),0,255)
  ao[sl]=255*shade
  if m=='ember':em[sl]=[255,112,12]
  dy,dx=np.gradient(detail)
  normal[sl]=np.stack([128-95*dx,128-95*dy,255-45*(dx*dx+dy*dy)],axis=2).clip(0,255)
 mat=b.data.materials.new('Tile'+str(num));mat.use_nodes=True
 nt=mat.node_tree;bs=nt.nodes.get('Principled BSDF')
 def node(kind,x,y):
  o=nt.nodes.new('ShaderNode'+kind);o.location=(x,y);return o
 for k,(name,img) in enumerate(zip(['BaseColor','Metal','Roughness','Normal','AO','Emissive','Opacity'],[color,metal,rough,normal,ao,em,opacity])):
  path=tex/f'{name}.{num}.png';png(path,img)
  o=node('TexImage',-970,800-k*315);o.image=b.data.images.load(str(path));o.image.filepath=str(path)
  if name not in ('BaseColor','Emissive'):o.image.colorspace_settings.name='Non-Color'
  val=o.outputs[0]
  if k==0:
   mul=node('MixRGB',-480,500);mul.blend_type='MULTIPLY';mul.inputs[0].default_value=1
   nt.links.new(val,mul.inputs[1]);val=mul.outputs[0]
  if k==4:nt.links.new(val,mul.inputs[2]);continue
  if k==3:
   n=node('NormalMap',-420,-100);nt.links.new(val,n.inputs['Color']);val=n.outputs[0]
  if k==6 and num!=1007:continue
  nt.links.new(val,bs.inputs[['Base Color','Metallic','Roughness','Normal','','Emission Color','Alpha'][k]])
 bs.inputs['Emission Strength'].default_value=4
 return mat
stats={};mats=[]
for i,tile in enumerate(tiles):
 pack(tile)
 fill=sum(p['box'][2]*p['box'][3]*p['cover'] for p in tile)
 area=sum(p['area'] for p in tile)
 size=math.ceil((2680 if i==6 else 2048)*sqrt(area/fill))
 stats[1001+i]=[size,round(fill,5),round(size*sqrt(fill/area)/100,4)]
 print(i,stats[1001+i],flush=True)
 for p in tile:p['tile']=i
 mats.append(maps(tile,size,1001+i))
for source,dest in zip(studs[:6],studs[6:]):
 for key in ['tile','box']:pieces[dest][key]=pieces[source][key]
with (engine/'Swatches.csv').open('w',encoding='utf8') as fp:
 for m in palette:
  choices=[p for p in pieces if p['m']==m]
  if choices:
   p=max(choices,key=lambda p:p['area'])
   fp.write(','.join(map(str,[m,1001+p['tile'],*p['box']]))+'\n')
def mesh(hair):
 vs=[];fs=[];uv=[];slots=[];weights={}
 for p in pieces:
  if p['hair']!=hair:continue
  i=len(vs);p['first']=i;vs.extend(p['v']);weights.setdefault(p['bn'],[]).extend(range(i,len(vs)))
  fs.extend([[i+j for j in face] for face in p['f']])
  x,y,w,h=p['box'];k=p['tile']
  uv.extend((k+x+w*u,y+h*v) for face in p['uv'] for u,v in face)
  slots.extend([0 if hair else k]*len(p['f']))
 name='Hair' if hair else 'Major'
 me=b.data.meshes.new(name);me.from_pydata(vs,[],fs);me.update()
 assert not me.validate()
 for m in (mats[-1:] if hair else mats[:-1]):me.materials.append(m)
 me.polygons.foreach_set('material_index',slots)
 me.polygons.foreach_set('use_smooth',[True]*len(fs))
 me.uv_layers.new().data.foreach_set('uv',np.asarray(uv,dtype='f').ravel())
 # Каждое расхождение UV-координат по ребру отмечаем как шов
 seen={}
 for f in me.polygons:
  for i in f.loop_indices:
   j=f.loop_start+(i+1-f.loop_start)%f.loop_total
   a,c=me.loops[i],me.loops[j]
   pair=(uv[i],uv[j]) if a.vertex_index<c.vertex_index else (uv[j],uv[i])
   if seen.setdefault(a.edge_index,pair)!=pair:me.edges[a.edge_index].use_seam=True
 o=b.data.objects.new(name,me);sc.collection.objects.link(o)
 for key,ids in weights.items():o.vertex_groups.new(name=key).add(ids,1,'REPLACE')
 return o
major,hair=mesh(False),mesh(True)
def vertices(p):return range(p['first'],p['first']+len(p['v']))
major.vertex_groups.new(name='SharedStuds').add([v for j in studs[6:] for v in vertices(pieces[j])],1,'REPLACE')
# Локтевые корректоры поворачиваются на половину угла предплечья
for side in ['.L','.R']:
 end=V(bones['Upper'+side][1])
 parent='Fore'+side
 bones['Elbow'+side]=(end,V(bones[parent][1]),'Upper'+side)
 vg=major.vertex_groups.new(name='Elbow'+side)
 for p in pieces:
  if p['bn'] not in ['Upper'+side,parent] or p['m'] not in ('mail','pants','boot'):continue
  for i in vertices(p):
   v=major.data.vertices[i];x=(v.co-end).length
   w=.74*max(0,1-(x/.156)**2)
   if w>.0001:
    vg.add([i],w,'REPLACE');major.vertex_groups[p['bn']].add([i],1-w,'REPLACE')

# Градиенты веса на подоле и у подбородка
def gradient(obj,base,child,top,bottom):
 group=obj.vertex_groups[base]
 target=obj.vertex_groups.new(name=child)
 for v in obj.data.vertices:
  if not any(g.group==group.index for g in v.groups):continue
  t=max(0,min(1,(top-v.co.z)/(top-bottom)))
  w=t*t*(3-2*t)
  if w>0:
   target.add([v.index],w,'REPLACE')
   if w==1:group.remove([v.index])
   else:group.add([v.index],1-w,'REPLACE')
gradient(major,'Cape','Hem',1.18,.43)
gradient(hair,'Head','Beard',1.70,1.535)
bones['Hem']=((0,.26,.88),(0,.43,.28),'Cape')
bones['Beard']=((0,-.17,1.71),(0,-.19,1.51),'Head')
for side in ['.L','.R']:
 ankle=V(bones['Shin'+side][1])
 bones['IK'+side]=(ankle,ankle+V((0,-.17,0)),None)
def rig():
 arm=b.data.armatures.new('Guard')
 ob=b.data.objects.new('GuardRig',arm);sc.collection.objects.link(ob)
 b.context.view_layer.objects.active=ob;ob.select_set(True)
 b.ops.object.mode_set(mode='EDIT')
 for name,(a,c,parent) in bones.items():
  bone=arm.edit_bones.new(name);bone.head=a;bone.tail=c
  if parent:bone.parent=arm.edit_bones[parent]
  if name.startswith('IK'):bone.use_deform=False
 b.ops.object.mode_set(mode='OBJECT')
 for side in ['.L','.R']:
  follow=ob.pose.bones['Elbow'+side].constraints.new('COPY_ROTATION')
  follow.name='Half bend';follow.target=ob;follow.subtarget='Fore'+side
  follow.target_space='LOCAL';follow.owner_space='LOCAL';follow.influence=.5
  shin=ob.pose.bones['Shin'+side]
  ik=shin.constraints.new('IK');ik.name='Foot plant';ik.target=ob;ik.subtarget='IK'+side
  ik.chain_count=2;ik.use_stretch=False;ik.iterations=80
  shin.ik_stretch=0;shin.lock_ik_y=True;shin.lock_ik_z=True
  shin.use_ik_limit_x=True;shin.ik_min_x=-.41;shin.ik_max_x=1.89
  limit=ob.pose.bones['Fore'+side].constraints.new('LIMIT_ROTATION')
  limit.owner_space='LOCAL';limit.use_limit_x=True;limit.min_x=-.7;limit.max_x=.85
 for obj in [major,hair]:
  obj.parent=ob;obj.modifiers.new('Skin','ARMATURE').object=ob
 sc.frame_start=1;sc.frame_end=151;sc.render.fps=30
 def pose(name,v,f):
  p=ob.pose.bones[name];p.rotation_mode='XYZ';p.rotation_euler=v;p.keyframe_insert('rotation_euler',frame=f)
 for f in range(1,152,5):
  t=(f-1)*pi/75
  root=ob.pose.bones['Root']
  root.location=(.017*sin(t),-.009*(1-cos(2*t)),0);root.keyframe_insert('location',frame=f)
  pose('Hem',(.086*sin(2*t-1.08),.09*cos(t-.65),.14*sin(t-1.21)),f)
  pose('Beard',(.058*sin(2*t-.65),.045*cos(t),.075*sin(t-.76)),f)
  pose('Head',(.05*cos(2*t),.55*sin(t),.047*sin(2*t)),f)
  pose('Spine',(.035*sin(2*t),.078*sin(t),.064*sin(t)),f)
  pose('Cape',(.086*sin(2*t-.55),.09*cos(t),.085*sin(t-.7)),f)
  for s,l in [(1,'.L'),(-1,'.R')]:
   pose('Upper'+l,(.056*sin(t*s),0,.05*sin(2*t)),f)
   pose('Hand'+l,(.026*sin(2*t-.94),.038*cos(t-.65),.027*sin(t-.7)),f)
   pose('Fore'+l,(.052*sin(2*t-.52),0,.033*cos(t)),f)
 ob.animation_data.action.name='Idle'
 sc.frame_set(1)
 return ob
arm=rig()
for o in [major,hair,arm]:o.select_set(True)
b.ops.export_scene.fbx(filepath=str(anim/'Idle.fbx'),use_selection=True,add_leaf_bones=False,bake_anim_simplify_factor=0,bake_anim_use_all_actions=False,bake_anim_use_nla_strips=False,path_mode='STRIP')
sc.frame_end=150
import shutil
shutil.copyfile(anim/'Idle.fbx',engine/'Guard.fbx')
def look(o,at):o.rotation_euler=(V(at)-o.location).to_track_quat('-Z','Y').to_euler()
def light(name,co,power,col,size):
 d=b.data.lights.new(name,'AREA');d.energy=power;d.color=col;d.shape='DISK';d.size=size
 o=b.data.objects.new(name,d);sc.collection.objects.link(o);o.location=co;look(o,(0,0,1.3))
light('Softbox',(-2,-3,3.8),290,(1,.82,.62),2.3)
light('Ice',(1.5,1.3,2.4),460,(.34,.63,1),1.6)
light('Fire',(-1.7,.8,1.5),260,(1,.24,.1),1.3)
light('Fill',(2,-3,1.6),130,(.6,.79,1),2.4)
sc.world=b.data.worlds.new('Night');sc.world.color=(.024,.033,.063)
cam=b.data.objects.new('Camera',b.data.cameras.new('Portrait'));sc.collection.objects.link(cam);sc.camera=cam
sc.render.engine='CYCLES';sc.cycles.samples=7;sc.cycles.use_denoising=True
sc.render.resolution_percentage=100;sc.render.use_simplify=False;sc.render.use_stamp_filename=False;sc.render.image_settings.file_format='PNG'
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
sc.use_nodes=True;nt=sc.node_tree;nt.nodes.clear()
rl=nt.nodes.new('CompositorNodeRLayers');gl=nt.nodes.new('CompositorNodeGlare');gl.glare_type='FOG_GLOW';gl.quality='HIGH'
nt.links.new(rl.outputs[0],gl.inputs[0]);nt.links.new(gl.outputs[0],nt.nodes.new('CompositorNodeComposite').inputs[0])
def camera(portrait):
 cam.location=(.76,-2.61,1.91) if portrait else (-2.46,-5.24,1.58)
 look(cam,(0,-.04,1.669) if portrait else (0,0,1.014))
 cam.data.lens=88 if portrait else 83
 sc.render.resolution_x=1080;sc.render.resolution_y=1320
camera(False)
for screen in b.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':
   region=area.spaces.active.region_3d;region.view_distance=3;region.view_location=(0,0,1);region.view_perspective='CAMERA'
   area.spaces.active.overlay.show_overlays=False
b.context.preferences.filepaths.save_version=0
def save(name):b.ops.wm.save_as_mainfile(filepath=str(model/name),compress=True,relative_remap=True)
sc.render.filepath='//../Render/Idle'
save('Guard.blend')
(out/'metrics.json').write_text(json.dumps(stats,indent=2))
def render(portrait):
 camera(portrait);sc.render.filepath=str(art/('Portrait.png' if portrait else 'Action.png'))
 b.ops.render.render(write_still=True)
o=major
sub=o.modifiers.new('Fine surface','SUBSURF');sub.levels=2;sub.render_levels=2
grain=b.data.textures.new('Hammered','CLOUDS');grain.noise_scale=.012
d=o.modifiers.new('Micro relief','DISPLACE');d.texture=grain;d.strength=.0015
# Углубления и чеканка на твёрдой поверхности
for name,kind,scale,amount,materials in [('Leather pores','VORONOI',.007,.0018,['strap','boot']),('Drape','CLOUDS',.084,.015,['velvet','cloth','pants']),('Forging','VORONOI',.026,.00085,['steel','edge','gold'])]:
 vg=o.vertex_groups.new(name=name);start=0;ids=[]
 for p in pieces:
  if p['hair']:continue
  if p['m'] in materials:ids.extend(range(start,start+len(p['v'])))
  start+=len(p['v'])
 vg.add(ids,1,'REPLACE')
 stamp=b.data.textures.new(name,kind);stamp.noise_scale=scale
 mod=o.modifiers.new(name,'DISPLACE');mod.texture=stamp;mod.strength=amount;mod.vertex_group=name
# У каждой маски свой масштаб, глубина и группа влияния.
directory=model/'Alphas';directory.mkdir(exist_ok=True)
yy,xx=np.mgrid[0:512,0:512]/512
rand=np.random.default_rng(42)
relief=np.full_like(xx,.5)
for u,v,r in rand.uniform(0,1,(115,3)):
 relief-=.41*np.exp(-((xx-u)**2+(yy-v)**2)/(.001+.015*r)**2)
hide=.46+.23*np.sin(43*xx+np.sin(38*yy)*3)*np.cos(51*yy+np.sin(35*xx))+.075*rand.standard_normal(xx.shape)
dents=.5-.39*np.exp(-((xx-.5)**2/.027+(yy-.49)**2/.015))+.18*np.exp(-((np.hypot(xx-.5,yy-.5)-.21)/.021)**2)
weave=.5+.3*np.sin(32*pi*xx)*np.sin(32*pi*yy)+.11*np.sin(64*pi*yy)
alpha_names=[]
for name,field,selection,scale,power in [
 ('Pores',relief,('skin',),.043,.00084),('Hide',hide,('boot','strap'),.041,.0017),
 ('Dents',dents,('steel','edge'),.092,.0026),('Weave',weave,('cloth','velvet','pants'),.082,.00135)]:
 maskfile=directory/(name+'.png');png(maskfile,np.clip(field*255,0,255).astype('uint8'))
 label='Alpha '+name;alpha_names.append(label)
 vg=o.vertex_groups.new(name=label);vg.add([i for p in pieces if not p['hair'] and p['m'] in selection for i in vertices(p)],1,'REPLACE')
 mask=b.data.textures.new(label,'IMAGE');mask.image=b.data.images.load(str(maskfile))
 mask.image.colorspace_settings.name='Non-Color';mask.image.filepath='//Alphas/'+maskfile.name
 mask.extension='REPEAT';mask.repeat_x=mask.repeat_y=round(1/scale)
 mod=o.modifiers.new(label,'DISPLACE');mod.texture=mask;mod.strength=power;mod.vertex_group=label;mod.texture_coords='LOCAL'
save('Guard_HP.blend')
for label in alpha_names:
 o.modifiers.remove(o.modifiers[label]);o.vertex_groups.remove(o.vertex_groups[label])
for name in ['Leather pores','Drape','Forging']:
 o.modifiers.remove(o.modifiers[name]);o.vertex_groups.remove(o.vertex_groups[name])
o.modifiers.remove(d);o.modifiers.remove(sub)



sc.frame_set(28)
render(True)
# Съёмный шлем. Прячем только пластины и визор.
mask=major.vertex_groups.new(name='Visor')
mask.add([i for p in pieces[helmet_start:helmet_stop] for i in vertices(p)],1,'REPLACE')
openface=major.modifiers.new('Open visor','MASK');openface.vertex_group='Visor';openface.invert_vertex_group=True
sc.frame_set(1)
cam.location=(.22,-1.69,1.81);look(cam,(0,-.045,1.756));cam.data.lens=107
sc.render.filepath='//../Render/Face.png'
save('Face.blend')
b.ops.render.render(write_still=True)
major.modifiers.remove(openface);major.vertex_groups.remove(mask)
# Выпуск контрольной копии оружия для осмотра отдельно от Major.
import bmesh
minor=b.data.objects.new('Minor',major.data.copy())
bm=bmesh.new();bm.from_mesh(minor.data);bm.verts.ensure_lookup_table()
keep={i for p in pieces[sword_start:sword_end] for i in vertices(p)}
bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.index not in keep],context='VERTS')
bm.to_mesh(minor.data);bm.free()
for ob in (major,hair,arm):sc.collection.objects.unlink(ob)
sc.collection.objects.link(minor);b.context.view_layer.objects.active=minor;minor.select_set(True)
cam.location=(-.06,-3.15,1.46);look(cam,blade(.42));cam.data.lens=65
sc.render.filepath='//../Render/Blade.png'
save('Blade.blend')
b.ops.render.render(write_still=True)
sc.collection.objects.unlink(minor)
for ob in (major,hair,arm):sc.collection.objects.link(ob)
b.context.view_layer.objects.active=arm
sc.frame_set(115)
arm.animation_data_clear()
for key,v in {'Spine':(.16,-.32,-.13),'Head':(-.14,.28,.1),'Upper.L':(.23,.2,.39),'Cape':(.4,-.17,.23),'Thigh.R':(.39,0,-.1),'Shin.R':(-.55,0,.1)}.items():
 arm.pose.bones[key].rotation_euler=v
for side in ['.L','.R']:
 arm.pose.bones['Shin'+side].constraints[0].influence=0
b.context.view_layer.update()
# Только зафиксированные поверхности без скелета и постамента
b.ops.object.select_all(action='DESELECT')
copies=[]
for source in (major,hair):
 geo=b.data.meshes.new_from_object(source.evaluated_get(b.context.evaluated_depsgraph_get()))
 obj=b.data.objects.new(source.name+'_Action',geo);sc.collection.objects.link(obj)
 obj.select_set(True);copies.append(obj)
b.ops.export_scene.fbx(filepath=str(engine/'Action.fbx'),use_selection=True,bake_anim=False,path_mode='STRIP')
for obj in copies:b.data.objects.remove(obj,do_unlink=True)
b.context.view_layer.objects.active=arm
b.ops.mesh.primitive_cylinder_add(vertices=96,radius=1.09,depth=.104,location=(0,0,-.053))
base=b.context.object;base.name='Basalt'
stone=b.data.materials.new('Basalt');stone.diffuse_color=(.038,.052,.082,1);stone.metallic=.42;stone.roughness=.38
base.data.materials.append(stone)
bev=base.modifiers.new('Rim','BEVEL');bev.width=.025;bev.segments=3
camera(False)
sc.render.filepath='//../Render/Action.png'
save('Action.blend')
render(False)


