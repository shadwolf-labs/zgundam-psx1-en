"""python tools/survey_mem.py DUMP.ram : which parts of 0x801A0000-0x801F0000 still hold work/pattern.bin"""
import sys
p=open('work/pattern.bin','rb').read()
for f in sys.argv[1:]:
    d=open(f,'rb').read()[0x1a0000:0x1f0000]; r=[];st=None
    for i in range(0,len(p),256):
        ok=d[i:i+256]==p[i:i+256]
        if ok and st is None: st=i
        if not ok and st is not None: r.append((hex(0x801a0000+st),hex(0x801a0000+i)));st=None
    if st is not None: r.append((hex(0x801a0000+st),'0x801f0000'))
    print(f,[x for x in r if int(x[1],16)-int(x[0],16)>=0x400])
