"""One manual, stationary observation on a Raspberry Pi. No motor commands."""
import argparse, json, time, subprocess
from datetime import datetime, timezone
from pathlib import Path
def crc8(data):
    value=0xFF
    for byte in data:
        value ^= byte
        for i in range(8):
            value=((value<<1) ^ (0x31 if value&0x80 else 0)) & 0xff
    return value
def decode(buf):
    if len(buf)!=6 or crc8(buf[:2])!=buf[2] or crc8(buf[3:5])!=buf[5]:
        raise ValueError('SHT40 bad length or checksum')
    t=-45+175*int.from_bytes(buf[:2],'big')/65535
    rh=-6+125*int.from_bytes(buf[3:5],'big')/65535
    return {'temperature_C':round(t,2),'humidity_pct':round(min(100,max(0,rh)),2)}
def climate():
    from smbus2 import SMBus, i2c_msg
    with SMBus(1) as bus:
        bus.i2c_rdwr(i2c_msg.write(0x44,[0xfd]))
        time.sleep(.012)
        msg=i2c_msg.read(0x44,6)
        bus.i2c_rdwr(msg)
        return decode(bytes(msg))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('new_folder',type=Path)
    p.add_argument('--baseline',type=Path)
    args=p.parse_args()
    args.new_folder.mkdir(parents=True,exist_ok=False)
    photo=args.new_folder/'view.jpg'
    row={'utc':datetime.now(timezone.utc).isoformat(),**climate()}
    subprocess.run(['rpicam-still','--nopreview','--timeout','2500','--width','1280','--height','960','-o',str(photo)],check=True,timeout=30)
    if args.baseline:
        from canopy import compare
        try:row.update(compare(args.baseline,photo))
        except ValueError as exc:row['invalid_frame']=str(exc)
    report=json.dumps(row,indent=2)
    (args.new_folder/'reading.json').write_text(report)
    print(report)
