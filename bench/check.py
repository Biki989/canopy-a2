from observe import crc8,decode
from canopy import mask,compare,here,np,features
assert crc8(bytes([0xbe,0xef]))==0x92
assert decode(bytes([0,0,129,0,0,129]))=={'temperature_C':-45.0,'humidity_pct':0}
try:decode(bytes([0,1,129,0,0,129]))
except ValueError:pass
else:raise AssertionError('Corrupted read accepted')
assert mask(np.array([[[20,47,20],[25,48,36],[25,48,37],[255,0,255],[0,255,0]]])).tolist()==[[False,True,False,False,True]]
a,b=here/'baseline.png',here/'revisit.png'
assert compare(a,a)['flag']=='below threshold'
assert compare(a,b)['flag']=='review'
try:features(np.zeros((3,3),bool),np.zeros((3,3),bool))
except ValueError:pass
else:raise AssertionError('Blank image accepted')
print('Pixel, sensor decoding, corrupt read, dark frame and sample classifications passed.')
