"""Independent geometric checks of design sources. Requires shapely 2."""
from link import pads,holes,runs,nets
from shapely.geometry import box,LineString,Point
from shapely.ops import unary_union
from itertools import combinations
board=box(.3,.3,33.7,19.7)

cu={n:[] for n in range(1,8)}
for ref,items in pads.items():
    for i,(x,y,w,h,n) in enumerate(items):
        rect=box(x-w/2,y-h/2,x+w/2,y+h/2)
        cu[n].append(rect if not ref.startswith('J') or i==0 else Point(x,y).buffer(w/2))
for n,w,p in runs:
    track=LineString(p).buffer(w/2)
    assert w>=.2
    cu[n].append(track)
for n,geoms in cu.items():
    shape=unary_union(geoms)
    assert shape.geom_type=='Polygon',nets[n]+' split'
    assert board.contains(shape)
    assert all(shape.distance(Point(x,y))>1.4 for x,y in holes)
    cu[n]=shape
minimum=min(cu[x].distance(cu[y]) for x,y in combinations(cu,2))
assert minimum>=.1999
print(f'Source geometry OK. Seven continuous nets, {minimum:.3f} mm minimum unlike-net gap.')
