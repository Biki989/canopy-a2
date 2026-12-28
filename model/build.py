"""Canopy One / Blender 5.3. Run in a fresh background Blender process."""
import bpy as b, math, sys, os
from math import pi,cos,sin,radians
from mathutils import Vector as V
from pathlib import Path
OUT=Path(__file__).resolve().parent
b.ops.wm.read_factory_settings(use_empty=True)
S=b.context.scene
S.unit_settings.system='METRIC'
S.unit_settings.length_unit='MILLIMETERS'
def rgb(code):
    def linear(a):
        a=int(a,16)/255
        return a/12.92 if a<=.04045 else ((a+.055)/1.055)**2.4
    return (*[linear(code[i:i+2]) for i in (0,2,4)],1)
def mat(n,code,met=0,rough=.38,emit=0):
    m=b.data.materials.new(n)
    m.diffuse_color=rgb(code)
    p=m.node_tree.nodes.get('Principled BSDF') if m.node_tree else None
    if not p:
        m.use_nodes=True
        p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=rgb(code)
    p.inputs['Metallic'].default_value=met
    p.inputs['Roughness'].default_value=rough
    if emit:
        p.inputs['Emission Color'].default_value=rgb(code)
        p.inputs['Emission Strength'].default_value=emit
    return m
shell=mat('Ceramic | chalk','EBEDE3',.15,.29)
shade=mat('Ceramic | mist','BECBC8',.18,.32)
rub=mat('TPU | charcoal','171F26',0,.52)
frame=mat('Graphite | composite','313C45',.28,.34)
black=mat('Jet | anodized','101820',.4,.28)
alu=mat('Titanium | bead blast','6B7D88',.75,.27)
silver=mat('Steel | nickel','ABBDC6',.86,.22)
orange=mat('Signal | persimmon','FF5921',.17,.26)
copper=mat('Winding | enamel','D57439',.66,.23)
gold=mat('ENIG | pads','F5B041',.7,.27)
blade=mat('Prop | smoke','242F37',.26,.24)
glass=mat('Optics | AR','0B4050',.60,.10)
lens=mat('Optics | black glass','061326',.46,.075)
led=mat('Mode | ice','6BFFE3',.12,.24,2.4)
pcb=mat('PCB | jade','086155',.24,.33)
rear=mat('Aft | amber','FF5919',.1,.26,1.6)
floor=mat('Studio | cool grey','B4C1C5',0,.64)
groups={}; objects=[]; cache={}
def group(title):
    global root,col
    if title not in groups:
        col=b.data.collections.new(title)
        S.collection.children.link(col)
        root=b.data.objects.new(title,None)
        col.objects.link(root); root.scale=(.001,)*3
        root.empty_display_size=1
        groups[title]=(root,col)
    root,col=groups[title]
def obj(n,data,pos=(0,0,0),rot=(0,0,0)):
    o=b.data.objects.new(n,data)
    col.objects.link(o);o.parent=root;o.location=pos;o.rotation_euler=rot;objects.append(o)
    return o
def mesh(n,verts,faces,m,pos=(0,0,0),soft=True,key=None):
    if key and key in cache: return obj(n,cache[key],pos)
    d=b.data.meshes.new(n); d.from_pydata(verts,[],faces); d.update(); d.materials.append(m)
    if soft: d.polygons.foreach_set('use_smooth',[True]*len(faces))
    if key: cache[key]=d
    return obj(n,d,pos)
def bevel(o,r,steps=3):
    if r:
        a=o.modifiers.new('Edge roll','BEVEL');a.width=r;a.segments=steps;a.limit_method='ANGLE';a.harden_normals=True
        w=o.modifiers.new('Weighted faces','WEIGHTED_NORMAL');w.keep_sharp=True
    return o
def box(n,p,s,m,r=0,rot=(0,0,0)):
    x,y,z=[e/2 for e in s]
    verts=[(i*x,j*y,k*z) for k in (-1,1) for j in (-1,1) for i in (-1,1)]
    o=mesh(n,verts,[(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)],m,p,False,('box',s,m.name))
    o.rotation_euler=rot
    return bevel(o,r,5 if r>2 else 3)
def beam(n,a,h,w,d,m,r=0):
    a,h=V(a),V(h);o=box(n,(a+h)/2,(w,d,(a-h).length),m,r)
    o.rotation_euler=(h-a).to_track_quat('Z','Y').to_euler()
    return o
def ring(n,p,profile,m,start=0,end=2*pi,count=88,rot=(0,0,0),soft=True):
    l=len(profile); closed=end-start>2*pi-.00001; cnt=count if closed else count+1
    verts=[];f=[]
    for i in range(cnt):
        t=start+(end-start)*i/count
        verts.extend([(cos(t)*r,sin(t)*r,z) for r,z in profile])
        if i<count:
            j=(i+1)%cnt
            for k in range(l):
                q=(k+1)%l
                f.append((i*l+k,j*l+k,j*l+q,i*l+q))
    if not closed: f+=[tuple(range(l)),tuple(range(count*l,(count+1)*l))[::-1]]
    o=mesh(n,verts,f,m,p,soft,('ring',tuple(profile),m.name,start,end,count,soft));o.rotation_euler=rot;return o
def cyl(n,p,r,h,m,be=.15,N=40,rot=(0,0,0)):
    vs=[(r*cos(i*2*pi/N),r*sin(i*2*pi/N),z) for z in (-h/2,h/2) for i in range(N)]
    fs=[tuple(range(N))[::-1],tuple(range(N,2*N))]+[(i,(i+1)%N,(i+1)%N+N,i+N) for i in range(N)]
    o=mesh(n,vs,fs,m,p,False,('cyl',r,h,N,m.name))
    o.rotation_euler=rot
    return bevel(o,be,2)
def bolt(x,y,z,r=1.8):
    cyl('Fastener',(x,y,z),r,.9,alu,.24,20)
    cyl('Socket',(x,y,z+.45),r*.46,.075,black,0,6)
def cable(n,pts,d,m):
    c=b.data.curves.new(n,'CURVE');c.dimensions='3D';c.resolution_u=8;c.bevel_depth=d;c.bevel_resolution=3
    s=c.splines.new('BEZIER');s.bezier_points.add(len(pts)-1)
    for bp,p in zip(s.bezier_points,pts):
        bp.co=p;bp.handle_left_type='AUTO';bp.handle_right_type='AUTO'
    c.materials.append(m);return obj(n,c)
font=b.data.fonts.load('C:/Windows/Fonts/arialbd.ttf')
def label(t,p,d,m,rot=(0,0,0)):
    c=b.data.curves.new('Mark','FONT');c.body=t;c.font=font;c.align_x='CENTER';c.align_y='CENTER';c.size=d;c.extrude=.025;c.resolution_u=5;c.materials.append(m)
    return obj(t,c,p,rot)
def signpow(v,e): return math.copysign(abs(v)**e,v)
def loft(n,seq,m,exp=.62):
    N=64; vs=[];fs=[]
    for j,(y,w,a,h) in enumerate(seq):
        for i in range(N):
            t=2*pi*i/N
            vs.append((w*signpow(cos(t),exp),y,(h+a)*.5+(h-a)*.5*signpow(sin(t),exp)))
            if j:
                k=j*N+i; q=j*N+(i+1)%N
                fs.append((k-N,k,q,q-N))
    fs.extend([tuple(range(N)),tuple(range(len(vs)-N,len(vs)))[::-1]])
    o=mesh(n,vs,fs,m);u=o.modifiers.new('Surface continuity','SUBSURF');u.levels=2;u.render_levels=2
    return o
# 218 x 158 motor spacing. Prop plane at 68 mm.
group('01_Chassis')
box('Keel',(0,0,35),(77,116,13),frame,6)
for ix in [-1,1]:
 for iy in [-1,1]:
    x,y=ix*109,iy*79; t=math.atan2(y,x)
    beam('Composite spar',(ix*18,iy*14,36),(x,y,36),21,9,frame,3)
    beam('Arm spine',(ix*28,iy*21,40.5),(x*.94,y*.94,40.5),13,1.4,alu,.65)
    for a in [-1,0,1]:
        cable('Phase lead',[(x*k-a*sin(t)*2.3,y*k+a*cos(t)*2.3,z) for k,z in ((.29,44),(.46,42),(.73,42),(.89,43),(.98,46))],.97,black)
    for k in [.56,.81]:
        box('Harness clip',(x*k,y*k,40.9),(5,20,4),rub,1,(0,0,t))
    cyl('Motor seat',(x,y,36.6),16.4,8.8,frame,1.6)
    for a in [t-pi*.39,t+pi*.39,t]:
        endx,endy=x+71*cos(a),y+71*sin(a)
        beam('Guard web',(x+9*cos(a),y+9*sin(a),36),(endx,endy,56),5.7,4.8,frame,1.9)
        beam('Underbrace',(x+48*cos(a),y+48*sin(a),48),(endx,endy,57),6.6,4.8,shade,1.4)
    # Landing shoes
    beam('Landing strut',(x*.66,y*.66,34),(ix*80,iy*61,5.5),12,9,frame,2)
    box('Cushion',(ix*80,iy*61,4.05),(14,28,8.1),rub,3.9)
    box('Retainer',(ix*80,iy*61,8.1),(14.3,23.8,4.3),orange,2)
    for u in (-6,0,6): box('Siping',(ix*80,iy*61+u,3.5),(14.1,1,3),black,.36)
    p=(x,y,68)
    ring('Guard | pressure lip',p,[(68.8,-9.5),(69,-11.8),(69.5,-13),(71,-13),(72.3,-12.5),(73,-10),(73,5.2),(72.8,6.7),(71.9,7.5),(70,7.5),(69.1,7.1),(68.8,6.3)],frame,count=144)
    ring('Elastomer | bumper',p,[(73,-9),(73.6,-8.4),(73.6,-5),(73,-4.7)],rub,count=144)
    ring('Lip | ceramic',p,[(68.74,5.8),(73.02,5.8),(73.03,6.95),(72.5,7.9),(71.8,8.24),(69.8,8.24),(68.8,7.6)],shade,count=144)
    profile=[(72.75,-2.6),(73.38,-2.6),(73.38,6.9),(72.93,7.6),(72.35,8.1),(71.6,8.42),(69.3,8.42),(68.62,7.6),(68.62,6.3),(72.75,6.3)]
    for a,c,span in [(t,orange,.34),(t+pi,black,.21),(t+.43,orange,.026),(t+.52,orange,.026),(t-.43,black,.018)]:
        ring('Sector',p,profile,c,a-span,a+span,max(3,int(60*span)))
    for k in [-1,1]:
        a=t+k*.79
        ring('Locator surround',p,[(73,-4),(73.44,-4),(73.44,3.5),(73,3.5)],black,a-.165,a+.165,15)
        ring('Position lamp',p,[(73.25,-1.6),(73.58,-1.6),(73.58,1.1),(73.25,1.1)],led if iy==-1 else rear,a-.115,a+.115,12)
    for a in [t-.2,t+.2,t+pi]:
        bolt(x+70.85*cos(a),y+70.85*sin(a),76.52,1.18)
    group('02_Propulsion')
    cyl('Stator foot',(x,y,43.1),13,4.35,black,.75)
    cyl('Lamination stack',(x,y,49),11.6,9,alu,.45)
    for j in range(12):
        a=j*pi/6
        box('Copper winding',(x+10.8*cos(a),y+10.8*sin(a),50.7),(4.2,4.6,9.7),copper,1.6,(0,0,a))
    ring('Brushless bell',(x,y,53),[(13,-5),(13.9,-5),(14.1,-4.6),(14.1,4.8),(13.7,6),(12,7),(11.7,5),(12.6,4)],black)
    ring('Anodized trim',(x,y,57),[(14,-.8),(14.2,-.8),(14.2,.7),(14,.7)],orange)
    cyl('Bell hub',(x,y,59),6.9,5,alu,.7)
    for j in range(6):
        a=j*pi/3
        beam('Bell spoke',(x+5*cos(a),y+5*sin(a),60),(x+13*cos(a+.23),y+13*sin(a+.23),58.8),3,1.8,black,.6)
    cyl('Standoff',(x,y,62.9),6.8,3.5,orange,.48)
    cyl('Propeller hub',p,8.8,7.4,blade,.95)
    cyl('Prop washer',(x,y,72.1),6.2,1,alu,.2)
    cyl('Locknut',(x,y,74.55),5.15,4.7,orange,.54,6)
    cyl('Shaft',(x,y,77),2.5,1.4,black,.25)
    cyl('Dimple',(x,y,77.7),1,.2,alu,.04)
    for j in range(3):
        d=ix*iy; a=2*j*pi/3+(.33*ix+.64*iy)
        sections=[(5,0,4.3,2.0,.21),(12,0,5.8,1.55,.57),(22,-1,8.6,1.36,.55),(35,-2,10.1,1.25,.4),(50,-.8,9,1,.30),(56,.4,8.3,.89,.265),(59,1,7.9,.8,.24),(61.3,1.3,6.4,.66,.23),(62.6,1.6,4,.48,.21),(63.2,1.75,.65,.18,.19)]
        vs=[];fs=[];N=16
        for k,(r,s,w,h,beta) in enumerate(sections):
            for i in range(N):
                v=2*pi*i/N;u=cos(v)
                yz=d*(s+w*cos(beta)*u)
                vs.append((r,yz,h*sin(v)+w*u*sin(beta)+.7*(1-u*u)))
                if k:
                    q=k*N+i;f=k*N+(i+1)%N; face=(q-N,f-N,f,q)
                    fs.append(face if d>0 else face[::-1])
        o=mesh('Prop | 127 mm class',vs,fs,blade,p,True,('prop',d));o.rotation_euler.z=a
        if len(o.data.materials)==1:
            o.data.materials.append(orange)
            for f in o.data.polygons:
                if f.index//N==5:f.material_index=1
        u=o.modifiers.new('Airfoil','SUBSURF');u.levels=1;u.render_levels=1
    group('01_Chassis')
# A battery cradle and two removable shells
loft('Lower housing',[(-86,20,37,54),(-82,28,28,57),(-63,33,24,58),(-35,40,21,58),(0,44,20,58),(37,39,21,58),(65,29,25,58),(82,23,31,56),(86,16,39,55)],frame)
for i in [-1,1]:
    beam('Bumper rail',(i*36,-35,31),(i*36,35,31),5,7,shade,2)
    for j in [-1,1]:
        box('Arm mount',(i*36,j*28,43.4),(16,20,10),rub,3,(0,0,i*j*.65))
        bolt(i*41,j*31,48.7)
box('Service hatch seal',(0,0,21.5),(43,88,6.5),black,3.1)
box('Battery door',(0,0,19.9),(40,85,4.1),frame,1.95)
for i in [-1,1]:
    box('Slide latch',(0,i*32,17.7),(17,7,1.7),orange,.8)
    for j in [-1,1]:
        cyl('Captive screw',(i*15,j*36,17.9),1.75,.7,alu,.2)
        cyl('Hex recess',(i*15,j*36,17.5),.8,.18,black,0,6)
    for k in range(7):
        box('Door fluting',(i*12,(k-3)*5,17.75),(11,2,.75),black,.35,(0,0,i*.22))
label('A  0  2',(0,0,17.78),4.6,shade,(pi,0,pi/2))
group('03_Energy')
box('4S | fit envelope',(0,0,39),(39,84,29),rub,4.5)
for y in [-29,29]:
    box('Pack band',(0,y,39),(40,11,30),orange,1.6)
label('4S   /   2.2 Ah',(0,0,53.65),4.3,shell,(0,0,pi/2))
for i in [-1,1]:
    cable('Battery lead',[(i*4,41,43),(i*4,52,46),(i*4,58,59)],1.9,orange if i==1 else black)
box('Power connector',(0,58,60),(17,9,13),orange,1.3)
def board(n,p,w,h,color):
    x,y,z=p
    box(n,p,(w,h,1.55),color,.67)
    for i in [-1,1]:
        for j in [-1,1]:
            cyl('Plated hole',(x+i*(w/2-3),y+j*(h/2-3),z+.8),2.4,.18,gold,.05,16)
            cyl('Bore',(x+i*(w/2-3),y+j*(h/2-3),z+.9),1.42,.13,black,.02,16)
    for j in range(int(h/2.54)-6):
        for k in [0,1]:
            xx=x-w/2+2.2+2.54*k;yy=y+2.54*(j-(int(h/2.54)-7)/2)
            cyl('Through pad',(xx,yy,z+.83),.92,.2,gold,.03,12)
            cyl('Drill',(xx,yy,z+.95),.5,.055,black,0,10)
    box('SoC',(x+1,y,z+1.75),(w*.4,h*.32,1.9),black,.4)
    for i in range(7):
        box('Passive',(x+w*.33,y+(i-3)*2.3,z+1.4),(2.6,1.3,1),alu,.17)
group('04_Avionics')
board('4 in 1 ESC',(0,17,57),45.6,44,black)
box('6C Mini | lower',(0,7,73.75),(39,54.3,10.5),frame,2.4)
box('6C Mini | seal',(0,7,78.6),(38.8,54,1.7),orange,.7)
box('6C Mini | cover',(0,7,81.9),(39,54.3,7.2),black,2.6)
for i in [-1,1]:
    for j in range(4):
        box('JST GH socket',(i*18.8,-12+12.4*j,78),(3,9.6,4.6),shell,.7)
        box('Mouth',(i*20.35,-12+12.4*j,78),(.2,7.2,2.8),rub,.09)
label('6C   MINI',(0,6,85.7),4.2,shell)
for i in range(4):cyl('Status',(-6+4*i,-10,85.6),.88,.3,led if i<2 else orange,.1,18)
for i in [-1,1]:
    for j in [-1,1]:
        cyl('Damping post',(i*15.25,17+j*15.25,65),2.45,18,rub,.24)
        bolt(i*15.25,17+j*15.25,74)
    for j in range(5):
        box('FET bank',(i*10,17+(j-2)*5.5,60),(6,4.2,2.5),alu,.42)

cyl('Input capacitor',(0,47,66),6.5,21,black,.65,36,(0,pi/2,0))
board('RP1',(0,65,61),13,11,pcb)
cable('Antenna feed',[(0,66,64),(0,83,69),(0,97,75)],1.25,black)
beam('ELRS dipole',(-31,97,75),(31,97,75),3.6,3.6,rub,1.6)
box('Dipole collar',(0,97,75),(10,6,6),orange,1.9)
group('05_Vision')
board('Pi 4B',(0,0,91),56,85,pcb)
for i in range(3):
    x=-18+18*i
    box('LAN and USB',(x,34,99),(15,17,14.5),silver,.8)
    box('Connector mouth',(x,42.4,99),(13,1.1,11),black,.35)
    for j in [-1,1]:box('Contact block',(x,43,99+j*3),(10.4,.65,1),pcb if i else shade,.1)
for j in range(10):
    box('Heat sink fin',(-9+j*2.05,-3,98),(1.3,18,7),frame,.45)
box('Heat spreader',(0,-3,94.7),(20,19,2),alu,.65)
box('MIPI CSI connector',(0,-20,93),(22,2,2),black,.4)
board('5 V regulator',(-12,-37,66),17.8,20.3,pcb)
box('Inductor',(-12,-37,70),(8,8,5.2),frame,.7)
group('08_Link')
box('LINK A2 | FR4',(31,0,72),(1.6,34,20),pcb,.3)
for k in [-1,1]:
    for z in (68,72,76):
        cyl('PTH land',(31.87,k*13,z),.94,.2,gold,.04,18,(0,pi/2,0))
        cyl('Drill',(32.02,k*13,z),.51,.21,black,0,15,(0,pi/2,0))
    for z in (76,72):
        for side in (-1,1):box('0603 land',(31.93,4*k+side*.8,z),(.15,.9,.9),silver,.06)
for z in (76,72):
    box('330R',(32.14,-4,z),(.55,1.18,.86),black,.09)
for y in [-14.5,14.5]:
    for z in [64.5,79.5]:
        cyl('M2',(31.85,y,z),1.1,.2,black,.02,16,(0,pi/2,0))
group('09_Flow')
box('Flow mount',(0,0,17.75),(40,41,3),orange,1.4)
box('Downward range and flow module',(0,0,11.5),(36,36,11.4),rub,3.4)
box('Flow mask',(0,0,6.45),(32,32,2.8),frame,1.3)
for x in [-12,12]:
    for y in [-12,12]:cyl('Underside cap',(x,y,5.15),1.57,.74,silver,.24,16)
for i in [-1,1]:
    cyl('Flow aperture',(i*7,0,5),5.0,2.15,black,.6)
    cyl('Lens',(i*7,0,3.92),3.73,.46,glass,.16)
    cyl('Stop',(i*7,0,3.71),2.16,.33,lens,.14)
box('Illuminator',(0,9,4.82),(5,2,.85),led,.34)
# Forward vent pod and fixed-focus-axis camera
group('06_Optics')
front=(pi/2,0,0)
box('Sensor bay',(0,-76,52),(56,34,43),black,10)
box('Mask | gasket',(0,-90,52),(52,13,40),rub,6.3)
box('Faceplate',(0,-94.8,52),(49,6,37),frame,2.95)
box('Camera PCB',(0,-90,52),(25,1.4,24),pcb,.65)
for i in [-1,1]:
    for j in [-1,1]:
        cyl('Bezel screw',(i*20,-97.94,52+j*13),1.45,.55,alu,.13,18,front)
        cyl('Bezel socket',(i*20,-98.25,52+j*13),.73,.12,black,0,6,front)
    box('Light well',(i*20,-97.95,52),(3,.7,15),black,.34)
    box('Light pipe',(i*20,-98.35,52),(1.35,.55,10),led,.27)
for r,y,d,m in [(16,-98,3.7,black),(15,-100.1,1.6,orange),(14.5,-101.6,2.4,black),(13.3,-103,1.3,alu),(12.9,-103.7,1.75,black),(11.5,-104.6,.6,glass),(9,-105,.55,lens),(6,-105.35,.46,glass),(4.9,-105.65,.35,lens)]:
    cyl('Imaging barrel',(0,y,52),r,d,m,.19,60,front)
for j in range(34):
    a=j*pi/17
    box('Focus texture',(14.46*cos(a),-101.7,52+14.46*sin(a)),(.57,1.85,.45),frame,.14,(0,-a,0))
ring('Aperture glint',(0,-105.9,52),[(3.4,0),(3.67,0),(3.67,.15),(3.4,.15)],alu,.6,2.3,18,front)
box('Ambient pod',(0,-71,26),(35,22,11),shade,4)
box('Canopy Sense A1',(0,-71,25),(28,16,1.6),pcb,.5)
for i in range(8):
    box('Air inlet',((i-3.5)*3.5,-81.87,26),(1.65,1.2,5.8),black,.54)
group('07_Cowl')
profile=[(-89,18,61,68),(-88,24,57,75),(-81,28.5,54,83),(-67,33,52,97),(-48,39.8,51,114),(-30,43,51,120),(0,44.5,51,121),(36,42,51,120),(52,38,52,114),(69,31,53,94),(82,23,54,74),(86,15,60,65)]
loft('Shell split',[(y*.989,w-.16,z-2.6,z+9) for y,w,z,h in profile],black,.45)
loft('Aeroshell',profile,shell,.63)
box('A2 dorsal mount',(0,0,117),(62,63,11),frame,5.3)
box('Scan head isolator',(0,0,122.3),(59,59,3.2),orange,1.55)
for j in range(5):
    y=38+j*4.6;z=118.52-j*1.25-j*j*.36
    box('Thermal exhaust',(0,y,z),(32-j,2.8,4.6),frame,1.14,(-.45,0,0))
box('Nose plaque',(0,-55,107.35),(36,18,4.5),black,1.65,(.755,0,0))
label('C A N O P Y   /   A 2',(0,-56.7,109.1),3.25,shell,(.755,0,0))
group('10_Lidar')
box('C1 | base',(0,0,135.45),(55.6,55.6,23.1),frame,5.0)
box('C1 | aluminium trim',(0,0,129),(55.7,55.7,2.35),alu,1.16)
cyl('C1 | turret',(0,0,147),25.36,4.3,black,1.2,72)
cyl('C1 | optical band',(0,0,153.5),25,11.5,lens,1.05,96)
cyl('C1 | upper gasket',(0,0,159),25.35,1.7,orange,.5,80)
cyl('C1 | top',(0,0,162.1),25.4,6.0,shell,2.2,80)
cyl('C1 | dial',(0,0,165.04),18.2,.35,black,.13,80)
for j in range(48):
    t=2*pi*j/48
    box('Index mark',(16*cos(t),16*sin(t),165.25),(2.1 if j%6==0 else .83,.44,.12),orange if j%6==0 else alu,.04,(0,0,t))
for j in [-1,1]:
    for k in [-1,1]:bolt(21.5*j,21.5*k,146.92,1.6)
for t in [-1.5,-.23,1.1,2.7]:
    ring('Scan glint',(0,0,154),[(24.98,-.51),(25.06,-.51),(25.06,.5),(24.98,.5)],glass,t,t+.55,18)
box('Scanner telemetry',(0,-27.76,137),(30,1.5,5),black,.7)
for j in range(5):box('Scanner indicator',(-10+5*j,-28.54,137),(3.4,.46,1.35),led if j<4 else frame,.22)
label('360',(0,0,165.3),13.2,shell)
group('07_Cowl')
for i in [-1,1]:
    box('Nose graphic',(i*11,-73.2,91.8),(3,14,1.4),orange,.35,(.82,0,-i*.22))
    for j in range(5):
        y=-12+6*j
        box('Side intake',(i*(42.85-.0025*y*y),y,69),(2.4,3.4,16),frame,1.16,(-.33,0,0))
    box('Lateral insert',(i*43.37,0,59.5),(2.6,33,3.5),orange,1.25)
    for j in [-1,1]:
        y=j*37
        box('Lid catch',(i*38.75,y,56),(3.4,10.5,10.2),frame,1.66,(0,0,i*j*.195))
        cyl('Lock pin',(i*40.42,y,56),2,.85,orange,.23,16,(0,pi/2,0))
# Freeze text as original outline meshes so no external font is needed.
b.ops.object.select_all(action='DESELECT')
for o in objects:
    if o.type in {'FONT','CURVE'}:
        o.select_set(True);b.context.view_layer.objects.active=o
b.ops.object.convert(target='MESH')
b.data.fonts.remove(font,do_unlink=True)
b.ops.object.select_all(action='DESELECT')
S.world=b.data.worlds.new('Softbox');S.world.use_nodes=True
S.world.node_tree.nodes.get('Background').inputs[0].default_value=(.58,.68,.8,1)
S.world.node_tree.nodes.get('Background').inputs[1].default_value=.5
S.render.engine='CYCLES'
S.view_settings.view_transform='AgX'
S.view_settings.look='AgX - Medium High Contrast'
S.render.resolution_x=2400;S.render.resolution_y=1680;S.render.resolution_percentage=100
S.render.image_settings.file_format='PNG';S.cycles.samples=32;S.cycles.use_denoising=True
S.cycles.max_bounces=5
S.render.film_transparent=False
try:
    prefs=b.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type='CUDA';prefs.get_devices()
    for d in prefs.devices:d.use=d.type=='CUDA'
    if any(d.use for d in prefs.devices): S.cycles.device='GPU'
except Exception as e: print('GPU',e)
def aim(o,t):o.rotation_euler=(V(t)-o.location).to_track_quat('-Z','Y').to_euler()
cam=b.data.cameras.new('Product 72');S.camera=b.data.objects.new('Hero',cam);S.collection.objects.link(S.camera)
cam.lens=72;cam.clip_start=.003;cam.clip_end=50
S.camera.location=(.512,-.852,.607);aim(S.camera,(0,0,.061))
def light(n,p,w,d,pwr,c):
    data=b.data.lights.new(n,'AREA');data.energy=pwr;data.color=c;data.shape='RECTANGLE';data.size=w;data.size_y=d
    l=b.data.objects.new(n,data);S.collection.objects.link(l);l.location=p;aim(l,(0,0,.045))
light('Sun silk',(-.38,-.45,.68),.56,.46,9,(1,.9,.77))
light('Edge strip',(.24,.44,.36),.49,.14,6,(.74,.89,1))
light('Lens bounce',(.26,-.38,.19),.24,.21,1.6,(.85,.93,1))
light('Side scrim',(-.5,.16,.255),.18,.23,2.3,(1,.99,.93))
if '--final' in sys.argv:
    for o in objects:
        if o.name in b.data.objects:o.select_set(True)
    for r,_ in groups.values():r.select_set(True)
    b.ops.export_scene.gltf(filepath=str(OUT/'Canopy-A2.glb'),export_format='GLB',use_selection=True,export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    b.ops.object.select_all(action='DESELECT')
group('Studio')
ground=box('Studio cyclorama',(0,0,-3),(12000,12000,6),floor)
ground.hide_set(True)
if '--under' in sys.argv:
    ground.hide_render=True; S.camera.location=(-.36,.82,-.52);aim(S.camera,(0,0,.05))
    light('lower',(-.18,.4,-.56),.5,.4,10,(1,1,1))
for scr in b.data.screens:
    for area in scr.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active;space.clip_start=.001;space.overlay.show_overlays=False
            space.shading.color_type='MATERIAL'
            reg=space.region_3d;reg.view_distance=.61;reg.view_location=(0,0,.047);reg.view_rotation=S.camera.rotation_euler.to_quaternion()
if '--final' in sys.argv:
    S.render.filepath='//Canopy-A2.png'
    b.context.preferences.filepaths.save_version=0;b.ops.file.pack_all();b.ops.wm.save_as_mainfile(filepath=str(OUT/'Canopy-A2.blend'))
else:
    S.render.resolution_percentage=38;S.cycles.samples=8;S.render.filepath=str(OUT.parent/'work'/('under.png' if '--under' in sys.argv else 'preview.png'))
b.ops.render.render(write_still=True)





