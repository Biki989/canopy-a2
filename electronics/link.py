"""Generate A2 Link review files. No output to actuators. Both series links unpopulated."""
from pathlib import Path
from uuid import NAMESPACE_URL,uuid5
out=Path(__file__).resolve().parent
def uid(tag):return str(uuid5(NAMESPACE_URL,'urn:canopy:a2:'+tag))
nets=['','PI_TX','PI_RX','MID_TX','MID_RX','FC_RX','FC_TX','GND']
pads={};parts={};runs=[]
holes=[(x,y) for x in (2.5,31.5) for y in (2.5,17.5)]
for x,ref,m in [(4,'J1',[1,2,7]),(30,'J2',[5,6,7])]:
    pads[ref]=[(x,y,1.88,1.88,n) for y,n in zip([6,10,14],m)]
    parts[ref]=('Wire3','Pi 4 UART' if x==4 else 'TELEM2',(x,6),(x,4.35))
for k,y in enumerate([6,10],1):
    for x,p,v,n in [(13,'R','330R',k),(21,'LK','DNP 0R',k+2)]:
        ref=p+str(k)
        parts[ref]=('R0603',v,(x,y),(x,y-1.47))
        pads[ref]=[(x-.8,y,.89,.95,n),(x+.8,y,.89,.95,n+2)]
    for x1,x2,n in [(4,12.2,k),(13.8,20.2,k+2),(21.8,30,k+4)]:runs.append((n,.25,[(x1,y),(x2,y)]))
runs.append((7,.5,[(4,14),(30,14)]))
def write_board():
    s=['''(kicad_pcb (version 20221018) (generator canopy_sense)
 (general (thickness 1.6)) (paper "A4")
 (layers (0 "F.Cu" signal) (31 "B.Cu" signal)
 (34 "B.Paste" user "b.paste") (35 "F.Paste" user "f.paste")
 (36 "B.SilkS" user "b.silkscreen") (37 "F.SilkS" user "f.silkscreen")
 (38 "B.Mask" user "b.mask") (39 "F.Mask" user "f.mask")
 (44 "Edge.Cuts" user) (48 "B.Fab" user) (49 "F.Fab" user))
 (setup (pad_to_mask_clearance 0))''']
    for n,name in enumerate(nets):s.append(f' (net {n} "{name}")')
    for ref,(fp,val,(x,y),(tx,ty)) in parts.items():
        s.append(f''' (footprint "Canopy:{fp}" (layer "F.Cu") (tstamp {uid('pcb'+ref)}) (at {100+x} {80+y})
 (path "/{uid(ref)}") (attr {"through_hole" if ref.startswith('J') else "smd"})
 (fp_text reference "{ref}" (at {tx-x:.3f} {ty-y:.3f}) (layer "F.SilkS") (effects (font (size 0.72 0.72)(thickness 0.13))))
 (fp_text value "{val}" (at 0 0) (layer "F.Fab") hide (effects (font (size 0.7 0.7)(thickness 0.1))))''')
        for pin,(px,py,w,h,net) in enumerate(pads[ref],1):
            p=('thru_hole rect' if pin==1 else 'thru_hole circle') if ref.startswith('J') else 'smd rect'
            d='(drill 1.0) (layers "*.Cu" "*.Mask")' if ref.startswith('J') else '(layers "F.Cu" "F.Paste" "F.Mask")'
            s.append(f' (pad "{pin}" {p} (at {px-x:.3f} {py-y:.3f}) (size {w} {h}) {d} (net {net} "{nets[net]}") (tstamp {uid(ref+str(pin))}))')
        s.append(' )')
    for i,(x,y) in enumerate(holes):
        s.append(f''' (footprint "Canopy:M2" (layer "F.Cu") (tstamp {uid('hole'+str(i))}) (at {x+100} {y+80}) (attr exclude_from_pos_files exclude_from_bom board_only)
 (fp_text reference "H{i+1}" (at 0 0)(layer "F.SilkS") hide (effects(font(size 1 1)(thickness 0.15))))
 (fp_text value "NPTH" (at 0 0)(layer "F.Fab") hide (effects(font(size 1 1)(thickness 0.15))))
 (pad "" np_thru_hole circle (at 0 0) (size 2.2 2.2) (drill 2.2) (layers "*.Cu" "*.Mask")))''')
    for n,w,pts in runs:
        for (x,y),(a,h) in zip(pts,pts[1:]):
            s.append(f' (segment (start {100+x:.3f} {80+y:.3f})(end {100+a:.3f} {80+h:.3f})(width {w})(layer "F.Cu")(net {n}))')

    for x,y,t in [(17,2,'CANOPY  LINK  A2'),(17,17.3,'3V3 DATA    LK1 / LK2 OPEN'),(6.6,6,'TX'),(6.6,10,'RX'),(6.6,14,'G'),(27.5,6,'RX'),(27.5,10,'TX'),(27.5,14,'G')]:
        s.append(f' (gr_text "{t}" (at {x+100} {y+80})(layer "F.SilkS")(effects(font(size 0.75 0.75)(thickness 0.14))))')
    s.append('(gr_rect (start 100 80)(end 134 100)(stroke(width 0.05)(type solid))(fill none)(layer "Edge.Cuts")))')
    (out/'Link-A2.kicad_pcb').write_text('\n'.join(s).replace('(', ' ('))
def write_schematic():
    top=uid('sheet');s=['(kicad_sch (version 20230121)(generator canopy_a2)',f'(uuid {top})(paper "A4")(lib_symbols']
    def props(ref,x,y,lib):
        fp,v,*_=parts[ref]
        vals=[ref.rstrip('12') if lib else ref,v,'Canopy:'+fp,'']
        z=18 if ref.startswith('J') else 8
        return ''.join(f'(property "{t}" "{vals[j]}" (at {x} {y+(1 if lib else -1)*(z-j*3):.2f} 0)(effects(font(size 1.27 1.27)) {"hide" if j>1 else ""}))' for j,t in enumerate(['Reference','Value','Footprint','Datasheet']))
    loc={'J1':(45.72,83.82),'J2':(213.36,83.82),'R1':(101.6,71.12),'R2':(101.6,83.82),'LK1':(160.02,71.12),'LK2':(160.02,83.82)}
    for ref,(x,y) in loc.items():
        name='Link_'+ref
        s.append(f'(symbol "Canopy:{name}" (pin_names(offset 1))(in_bom yes)(on_board yes)'+props(ref,0,0,True)+f'(symbol "{name}_0_1"')
        if ref.startswith('J'):
            d=1 if ref=='J1' else -1
            ps=[(d*12.7,12.7-i*12.7,180 if d>0 else 0,nets[p[-1]]) for i,p in enumerate(pads[ref])]
            a,h=7.62,15.24
        else:
            ps=[(-10.16,0,0,'~'),(10.16,0,180,'~')];a,h=5.08,1.85
        s.append(f'(rectangle(start {-a} {h})(end {a} {-h})(stroke(width 0.254)(type default))(fill(type background))))(symbol "{name}_1_1"')
        for j,(u,v,t,pn) in enumerate(ps,1):
            s.append(f'(pin passive line(at {u} {v} {t})(length 5.08)(name "{pn}"(effects(font(size 1.27 1.27))))(number "{j}"(effects(font(size 1.27 1.27)))))')
        s.append('))')
    s.append(')')
    for ref,(x,y) in loc.items():
        flag='yes' if ref.startswith('LK') else 'no'
        s.append(f'(symbol(lib_id "Canopy:Link_{ref}")(at {x} {y} 0)(unit 1)(in_bom yes)(on_board yes)(dnp {flag})(uuid {uid(ref)})'+props(ref,x,y,False))
        for j in range(len(pads[ref])):s.append(f'(pin "{j+1}"(uuid {uid("pin"+ref+str(j))}))')
        s.append(f'(instances(project "Link-A2"(path "/{top}"(reference "{ref}")(unit 1)))))')
    def wire(a,b,y,n):
        for k,(u,v) in enumerate([(a,a+7.62),(a+7.62,b)]):
            s.append(f'(wire(pts(xy {u:.2f} {y})(xy {v:.2f} {y}))(stroke(width 0)(type default))(uuid {uid("wire"+str(n)+str(k))}))')
        s.append(f'(label "{nets[n]}" (at {a+7.62:.2f} {y} 0)(effects(font(size 1.27 1.27))(justify left bottom))(uuid {uid("label"+str(n))}))')
    for i,y in enumerate([71.12,83.82],1):
        wire(58.42,91.44,y,i);wire(111.76,149.86,y,i+2);wire(170.18,200.66,y,i+4)
    wire(58.42,200.66,96.52,7)
    for y,t in [(43,'CANOPY A2     /     LINK BOARD     /     BENCH REVIEW'),(115,'LK1 and LK2 are normally unpopulated. Common ground is always connected.'),(122,'J1 to Pi pins 8, 10 and 6. J2 to Pixhawk TELEM2 pins 3, 2 and 6. No VCC connection.'),(129,'No level translation or galvanic isolation. Verify safe power sequencing before integration.')]:
        s.append(f'(text "{t}"(at 36 {y} 0)(effects(font(size 1.65 1.65))(justify left bottom))(uuid {uid(t)}))')
    s.append('(sheet_instances(path "/"(page "1"))))')
    (out/'Link-A2.kicad_sch').write_text('\n'.join(s).replace('(', ' ('))
if __name__=='__main__':write_board();write_schematic()


