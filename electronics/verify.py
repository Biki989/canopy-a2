"""Compare exported schematic wires and PCB connections to the expected pin map.
Requires kiutils. These are consistency checks, not a substitute for ERC/DRC.
"""
from pathlib import Path
from collections import defaultdict
from kiutils.board import Board
from kiutils.schematic import Schematic
from link import runs
import csv
base=Path(__file__).resolve().parent
sch=Schematic().from_file(str(base/'Link-A2.kicad_sch'))
pcb=Board().from_file(str(base/'Link-A2.kicad_pcb'))
expected={'GND':{'J1.3','J2.3'},'PI_TX':{'J1.1','R1.1'},'PI_RX':{'J1.2','R2.1'},
'MID_TX':{'R1.2','LK1.1'},'MID_RX':{'R2.2','LK2.1'},'FC_RX':{'LK1.2','J2.1'},'FC_TX':{'LK2.2','J2.2'}}
def xy(x,y):return round(x,3),round(y,3)
def pos(p):return xy(p.X,p.Y)
graph=defaultdict(set)
for item in sch.graphicalItems:
    if getattr(item,'type','')!='wire':continue
    a,b=map(pos,item.points);graph[a].add(b);graph[b].add(a)
pins={}
for symbol in sch.schematicSymbols:
    lib=next(t for t in sch.libSymbols if t.entryName==symbol.entryName)
    for pin in lib.units[1].pins:
        pt=xy(symbol.position.X+pin.position.X,symbol.position.Y-pin.position.Y)
        assert pt in graph and pt not in pins,pt
        pins[pt]=symbol.properties[0].value+'.'+pin.number
actual={}
for label in sch.labels:
    start=pos(label.position)
    seen=set();todo=[start]
    while todo:
        p=todo.pop();seen.add(p);todo.extend(graph[p]-seen)
    actual[label.text]={pins[k] for k in seen if k in pins}
assert expected==actual,actual
layout=defaultdict(set)
for part in pcb.footprints:
    for pad in part.pads:
        if pad.net:
            layout[pad.net.name].add(part.graphicItems[0].text+'.'+pad.number)
assert layout==expected,layout
segments=[(n,w,xy(a[0]+100,a[1]+80),xy(b[0]+100,b[1]+80)) for n,w,p in runs for a,b in zip(p,p[1:])]
assert segments==[(t.net,t.width,pos(t.start),pos(t.end)) for t in pcb.traceItems]

assert sum(x.dnp for x in sch.schematicSymbols)==2
print('Seven nets match all 14 pins and pads. Two DNI components. Seven routes match.')
