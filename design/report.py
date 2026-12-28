"""Make the review booklet from project root. Uses ReportLab and the original renders."""
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit
import sys, csv
from PIL import Image
from sources import links
sys.path.insert(0,'electronics')
from link import pads,holes,runs,nets
for name,file in [('R','segoeui'),('B','seguisb'),('H','segoeuib'),('M','consola'),('J','consolab')]:
    fm.registerFont(TTFont(name,'C:/Windows/Fonts/'+file+'.ttf'))
W,H=960,660
c=Canvas('A2-Flight-Report.pdf',pagesize=(W,H),pageCompression=1)
c.setTitle('Canopy A2   /   Autonomy and hardware report');c.setAuthor('Canopy One')
ink='#132e34';deep='#10282e';teal='#06726e';aqua='#7be1ce';muted='#426268';light='#e2edea';bg='#f7f9f6';white='#ffffff';orange='#fd5c28';ember='#bd401b';rule='#cbdcd8';smoke='#bdd4d1';blue='#346495'
def fill(col):c.setFillColor(HexColor(col))
def rect(x,y,w,h,col,r=0):
    fill(col);c.roundRect(x,H-y-h,w,h,r,stroke=0,fill=1)
def dot(x,y,r,col):
    fill(col);c.circle(x,H-y,r,fill=1,stroke=0)
def line(x,y,X,Y,col=rule,w=1):
    c.setStrokeColor(HexColor(col));c.setLineWidth(w);c.line(x,H-y,X,H-Y)
def path(points,col=ink,w=1.4):
    for a,b in zip(points,points[1:]):line(*a,*b,col,w)
def txt(x,y,s,size=13,font='R',col=ink,align='l'):
    c.setFont(font,size);fill(col)
    getattr(c,{'l':'drawString','c':'drawCentredString','r':'drawRightString'}[align])(x,H-y,s)
def mono(x,y,t,col=teal,size=11):txt(x,y,t,size,'J',col)
def para(x,y,s,w,size=13.6,col=muted,l=1.42,font='R'):
    for a in simpleSplit(s,font,size,w):
        txt(x,y,a,size,font,col);y+=size*l
    return y
def image(src,x,y,w,h):
    c.drawImage(src,x,H-y-h,w,h,mask='auto')
def subject(name,x,y,w):
    src='work/fig-'+name+'.png'
    im=Image.open(src);a,b,d,e=im.getbbox();scale=w/(d-a)
    image(src,x-a*scale,y-b*scale,im.width*scale,im.height*scale)
def mark(x,y):
    for i,w in [(0,16),(20,6)]:
        p=c.beginPath();p.moveTo(x+i,H-y);p.lineTo(x+i+w,H-y);p.lineTo(x+i+w-5,H-y-10);p.lineTo(x+i-5,H-y-10);p.close();fill(orange);c.drawPath(p,fill=1,stroke=0)
def page(n,k,title,desc):
    c.showPage();rect(0,0,W,H,bg);mark(51,30)
    mono(92,39,'CANOPY A2    /   '+k,ink)
    txt(910,39,'VIRTUAL FLIGHT    /    A2',11,'J',muted,'r')
    txt(48,97,title,35,'H');txt(50,125,desc,14,'R',muted)
    line(50,608,910,608);mono(50,632,'CONCEPT   /   PENDING HARDWARE VERIFICATION',muted,10)
    txt(910,632,f'{n:02}    /    08',11,'J',teal,'r')
def card(x,y,w,title,body,h=94,sz=13.5):
    rect(x,y,w,h,light,8);txt(x+16,y+26,title,15,'B');para(x+16,y+48,body,w-30,sz)
def table(x,y,widths,heads,rows,step=36,sz=12.5):
    w=sum(widths);rect(x,y,w,30,ink,4)
    for j,s in enumerate(heads):mono(x+12+sum(widths[:j]),y+20,s,white,10.5)
    for i,row in enumerate(rows):
        top=y+30+i*step
        if i%2==0:rect(x,top,w,step,'#eaf1ed')
        for j,s in enumerate(row):
            font='B' if j==0 else 'R';wt=fm.stringWidth(s,font,sz)
            if wt>widths[j]-18:print('Wide',round(wt-widths[j]+18),s)
            txt(x+12+sum(widths[:j]),top+step*.5+sz*.35,s,sz,font,ink if j==0 else muted)
    line(x,y+30+len(rows)*step,x+w,y+30+len(rows)*step)
def block(x,y,w,h,title,sub,dark=False):
    rect(x,y,w,h,ink if dark else white,6)
    txt(x+w/2,y+h*.43,title,14,'B',white if dark else ink,'c')
    txt(x+w/2,y+h*.73,sub,11.2,'R',smoke if dark else muted,'c')
def section(x,y,n,t,body,w=350):
    mono(x,y,n,ember,12);txt(x+36,y,t,16,'B')
    return para(x+36,y+23,body,w-36,13.3)

# 1
rect(0,0,W,H,deep);image('model/Canopy-A2.png',0,-52,960,672)
rect(0,490,W,170,deep);mark(53,35);mono(94,44,'FIELD ROBOTICS  /  AUTONOMY',ink)
txt(910,44,'SIMULATOR REPORT     02',12,'J',ink,'r')
txt(48,561,'Canopy A2',55,'H',white)
txt(51,601,'Autonomous greenhouse survey',20,'R',aqua)
para(517,533,'The virtual aircraft visits three plants, confirms each with a neural detector and returns to the launch pad. Fault trials test when to give up the survey and land.',392,15,white)
mono(517,621,'168 FINAL RUNS     /     SOFTWARE SIMULATION ONLY',smoke)
# 2
page(2,'MISSION','One flight through the test bay','A 10 × 8 m virtual room contains three sample stations, five posts and a known perimeter. The planner starts without a map of the posts.')
image('design/ui-wide.png',50,156,525,345)
mono(50,524,'REPLAY     /     WIDE VIEW     /     SEED 42',teal)
para(50,550,'The green line follows the aircraft. Orange shows the remaining plan. The camera panel displays the synthetic RGB frames used for detection.',521,13.3)
section(601,174,'01','Climb and map','Take off from a known origin. Use noisy flow and gyro increments with reflector observations to update the pose and map.',308)
section(601,292,'02','Inspect each station','Hover at a preset standoff. Require four centred detections in eight camera frames and a current detection before logging a synthetic climate sample.',308)
section(601,429,'03','Return or stop','Return after the survey, low charge or failed confirmation. A lost scan triggers braking and a local landing on the assumed clear floor.',308)
# 3
page(3,'RESULTS','168 of 168 expected outcomes','Each scenario ran on 16 development seeds and 12 new seeds. An abort only counts in the corresponding fault test.')
import json
load=lambda n:json.loads(Path(n).read_text())
dev=load('runs/results.json');test=load('runs/holdout/results.json');total=dev+test
assert len(total)==168 and all(m['passed'] for m in total)
rows=[]
for case,name in zip(['survey','detour','gust','reserve','lidar','camera'],['Survey','Extra post','Crosswind','Low battery','Lidar loss','No camera']):
    r=[i for i in total if i['case']==case]
    rows.append((name,r[0]['outcome'],str(sum(i['passed'] for i in r))+' / 28',f"{sum(i['seconds'] for i in r)/28:.1f} s",f"{min(i['min_gap_m'] for i in r):.3f} m"))
table(50,157,[171,194,141,173,181],['SCENARIO','OUTCOME','PASSED','MEAN DURATION','SMALLEST GAP'],rows,36,13.5)
para(51,431,'84 completed surveys. 56 early returns. 28 local landings. No modelled collisions. The largest home offset on a return was 3.7 cm. Run-level planar position RMSE ranged from 0.7 to 4.0 cm. The highest touchdown speed was 0.279 m/s.',847,13.5)
card(50,489,861,'What failed in development','The first crosswind trial left its corridor and stopped early. Seven of the next 60 runs ended early after missed confirmations or lateral oscillation. Velocity feedback, drift correction, smoother avoidance and a moving detection window resolved these cases in the final software. Earlier results remain in runs/initial.json and runs/iteration.json.',103,12.8)
# 4
page(4,'AUTONOMY','What the software actually controls','The simulator integrates rigid-body motion at 100 Hz. Mapping and guidance run at 10 Hz. The camera detector runs at 5 Hz.')
section(51,169,'01','Learning to see','A small PyTorch CNN predicts class, centre and height in a 96 × 64 RGB image. It was trained on 2,200 generated images. On 320 held-out images it found 399 of 413 objects, with 14 misses and zero false alarms under the synthetic matching rule.',412)
section(51,316,'02','Mapping and avoidance','EKF-SLAM jointly estimates a planar pose and initially unknown reflector positions. Unlabelled returns are matched by proximity. The 144-beam scan fills an endpoint grid. A* replans every 0.5 s with a 0.54 m centre-clearance threshold.',412)
section(51,460,'03','Choosing speed','Tabular Q-learning trained for 9,000 one-dimensional approach episodes. A distance and clearance table selects a speed. Geometric braking, velocity control and the mission state machine can override that selection.',412)
section(492,169,'04','Flying and stopping','Four lagged motor forces drive translation and rotation. The model includes drag and a sampled disturbance, with idealised attitude feedback. The inner controller is custom Python. PX4 firmware and physical I/O are outside this test.',414)
section(492,316,'05','Explaining the mission','The read-only assistant matches a question to examples with TF-IDF weighting and answers from the current record. It can describe the flight, battery, map and observations. It cannot issue commands or perform open-ended reasoning.',414)
section(492,460,'06','Knowing the limits','The detector ran at a median 0.666 ms on the test PC. The synthetic check matches class, centre within 7 pixels and height ratio 0.55 to 1.6. Camera realism, Pi speed and real greenhouse accuracy are unknown.',414)
# 5
page(5,'INTEGRATION','A2 power and signal paths','Conceptual interconnect. Red carries battery power, green regulated power and blue data. The CSV shows individual conductors and returns.')
rect(50,152,860,276,light,8)
path([(199,279),(220,279),(220,202),(273,202)],ember,2.3)
path([(220,279),(220,369),(274,369)],ember,2.3)
line(220,279,274,279,ember,2.3);dot(220,279,3,ember)
line(406,202,486,202,blue,2);mono(418,191,'3 PHASE',blue,9.4)
path([(365,230),(365,241),(558,241),(558,257)],blue,1.6)
line(406,279,486,279,teal,2.4);mono(424,272,'POWER1',teal,10)
line(406,369,486,369,teal,2.4);mono(427,362,'USB-C',teal,10)
line(624,270,741,270,blue,2);line(624,294,741,294,blue,2)
line(624,355,741,355,blue,2);line(624,389,741,389,blue,2)
mono(644,261,'TELEM1 / RC',blue,10);mono(653,289,'CAN1',blue,10);mono(642,348,'USB + CSI',blue,10);mono(648,384,'I2C',blue,10)
block(72,248,127,64,'4S target','protected split',True)
block(274,174,132,56,'ESC','BLS 55A')
block(486,174,138,56,'4 motors','2207 candidates')
block(274,252,132,56,'Power module','part pending')
block(486,252,138,56,'Pixhawk','6C Mini · Model A',True)
block(274,341,132,56,'5 V regulator','D24V50F5')
block(486,341,138,56,'Pi 4B','companion',True)
block(741,241,146,45,'RP1 V2','CRSF candidate')
block(741,288,146,42,'H-Flow','flow + range')
block(741,333,146,43,'C1 + camera','two interfaces')
block(741,379,146,42,'Sense A1','3.3 V only')
line(552,308,552,318,blue,2);line(552,331,552,341,blue,2)
dot(552,318,2.4,blue);dot(552,331,2.4,blue)
mono(561,327,'LINK A2  /  OPEN',ember,10)
mono(73,407,'FUSE AND WIRE RATINGS PENDING',ember,10)
txt(50,463,'Flight side   [1–3, 9–11, 13–15]',16,'B')
para(50,487,'Use a verified flight power module and a custom ESC signal harness. The old FC cable is incompatible with this design. Confirm pin order, output levels, protocol, CAN termination and RC support. The Pixhawk and motors have not been integrated.',404,13.3)
txt(493,463,'Payload side   [4–8, 12]',16,'B')
para(493,487,'Check the 5 V supply under simultaneous load. The C1 specifies 4.8–5.2 V at the scanner, 150 mV maximum ripple and 800 mA typical startup current. Verify USB margin and cooling. A shared pack can still propagate brownouts.',410,13.3)
# 6
page(6,'LINK A2','Passive companion interface','A 34 × 20 mm carrier connects the two 3.3 V UART harnesses. LK1 and LK2 are unpopulated. Ground remains common.   [5, 8, 9]')
rect(50,156,381,224,'#12524e',8)
X=lambda x:50+x*11.2
Y=lambda y:156+y*11.2
for n,w,pts in runs:path([(X(x),Y(y)) for x,y in pts],smoke,11.2*w)
for ref,items in pads.items():
    for j,(x,y,w,h,n) in enumerate(items):
        rect(X(x-w/2),Y(y-h/2),w*11.2,h*11.2,'#e4bd76',1)
        if ref.startswith('J'):dot(X(x),Y(y),5.6,deep)
    if not ref.startswith('J'):mono(X(items[0][0]-.35),Y(items[0][1]-1.05),ref,white,10)
for x,y in holes:dot(X(x),Y(y),12.3,bg)
mono(169,184,'CANOPY   /   LINK A2',white)
mono(168,355,'3V3   /   LK1 LK2 OPEN',white,10)
for x,name in [(4,'J1'),(30,'J2')]:mono(X(x-.46),Y(4.3),name,white,10)
for i,(a,b) in enumerate([('TX','RX'),('RX','TX'),('G','G')]):
    mono(X(5.5),Y(5.6+4*i),a,white,10);mono(X(27),Y(5.6+4*i),b,white,10)
rect(457,156,453,224,light,8)
mono(477,186,'J1    PI 4B',ink);mono(774,186,'J2    TELEM2',ink)
for i,(a,b) in enumerate([('1   TX','RX   1'),('2   RX','TX   2'),('3   GND','GND  3')]):
    y=222+i*54;mono(478,y+4,a);mono(835,y+4,b)
    line(538,y,821,y,ink,1.65)
    if i<2:
        rect(583,y-7,51,14,white,2);txt(608,y+3.6,'330 R',10,'J',ink,'c')
        rect(719,y-5,24,10,light)
        for x in [719,743]:dot(x,y,2.7,ink)
        mono(600,y-12,'R'+str(i+1),ink,10);mono(702,y-12,'LK'+str(i+1)+'  DNP',ember,10)
mono(519,362,'NO VCC    /    NO LEVEL SHIFT    /    NO ISOLATION',muted,10)
table(50,406,[135,168,238,319],['J1 → J2','PI HEADER','PIXHAWK TELEM2','BOARD PATH'],[
('1 → 1','8 · GPIO14 TX','3 · UART5 RX input','R1 → LK1 open'),
('2 → 2','10 · GPIO15 RX','2 · UART5 TX output','R2 → LK2 open'),
('3 → 3','6 · ground','6 · ground','Common return')],30,12.6)
para(51,554,'Seven nets, fourteen pads and seven routed segments matched the exported files. The minimum source-geometry gap was 0.71 mm. KiCad ERC, DRC, powered-off signal behaviour and manufacturing checks remain open.',850,13)
# 7
page(7,'TEST BOUNDARY','What needs a physical prototype','The A2 revision adds payload volume and mass. All three-dimensional parts remain visual envelopes with unresolved internal interference.')
image('design/ui-explode.png',50,156,440,276)
para(51,460,'The lidar base is 55.6 mm square with a nominal 41.3 mm total height. The companion envelope is 56 × 85 mm. The downward sensor needs more ground-clearance review. Do not fabricate the illustrated props.',424,13.2)
mono(51,570,'10 ASSEMBLIES   /   367 × 305 mm PLAN FOOTPRINT',teal)
section(513,172,'01','Confirm the environment','The virtual pad, initial pose, perimeter and sample coordinates are known. Reflector returns are idealised. The 2D map cannot see low or overhead hazards. Local landing assumes a clear flat floor.',396)
section(513,315,'02','Confirm the hardware','Measure actual mass, centre of gravity, thrust, braking, heat and current. Check noise, cable fit, vibration and brownouts. Test the RC override and loss of control with props removed. Observe battery maker limits. [15, 16]',396)
section(513,467,'03','Validate the integration','The controller has no hardware transport. Check the PCB and hardware independently, then test with the actual firmware in the loop. The 0.86 kg model and energy curve are assumptions.',396)
# 8
page(8,'SOURCES','Manufacturer and project references','Select a row to open its documentation. Trial statistics come from the local simulator.')
for i,(title,maker,url) in enumerate(links):
    y=147+i*27.35
    if i%2==0:rect(50,y,860,27.35,light,3)
    mono(65,y+18,f'{i+1:02}',teal,11);txt(106,y+18,maker,12.2,'B')
    txt(278,y+18,title,12.2,'R',muted);mono(813,y+18,'OPEN DOC  >',teal,10.3)
    c.linkURL(url,(50,H-y-27,910,H-y),relative=0,thickness=0)
c.save()


