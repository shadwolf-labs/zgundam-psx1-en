"""python -X utf8 tools/disasm.py FILE ADDR N [BASE]  disassemble N instructions (BASE = address of file byte 0; default: PS-X EXE)"""
import struct,sys,capstone
md=capstone.Cs(capstone.CS_ARCH_MIPS,capstone.CS_MODE_MIPS32+capstone.CS_MODE_LITTLE_ENDIAN)
d=open(sys.argv[1],'rb').read()
base=int(sys.argv[4],16) if len(sys.argv)>4 else struct.unpack_from('<I',d,24)[0]-0x800
a=int(sys.argv[2],16)
for k in range(int(sys.argv[3])):
    o=a-base+k*4; w=d[o:o+4]; i=list(md.disasm(w,a+k*4))
    print('%08x %s'%(a+k*4,(i[0].mnemonic+' '+i[0].op_str) if i else '.word '+w[::-1].hex()))
