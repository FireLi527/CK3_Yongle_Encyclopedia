from pathlib import Path
import sys,struct,re
sys.path.insert(0,'analysis-tools')
from capstone import *
data=Path(r'E:\Steam\steamapps\common\Crusader Kings III\binaries\ck3.exe').read_bytes()
pe=struct.unpack_from('<I',data,0x3c)[0];n=struct.unpack_from('<H',data,pe+6)[0];sz=struct.unpack_from('<H',data,pe+20)[0];opt=pe+24;ib=struct.unpack_from('<Q',data,opt+24)[0]
sections=[]
for i in range(n):
 a=opt+sz+i*40;name=data[a:a+8].rstrip(b'\0').decode();vsz,rva,rsz,raw=struct.unpack_from('<4I',data,a+8);sections.append((name,rva,raw,rsz))
def va(off):
 for _,rva,raw,sz in sections:
  if raw<=off<raw+sz:return ib+rva+off-raw
text=next(x for x in sections if x[0]=='.text');_,tr,tf,tl=text
md=Cs(CS_ARCH_X86,CS_MODE_64)
for word in (b'maa_regiment',b'include_hired'):
 literal=data.find(b'\0'+word+b'\0')+1;addr=va(literal);print('\nLITERAL',word,hex(addr))
 for h in re.finditer(rb'[\x48\x49\x4c\x4d]\x8d[\x05\x0d\x15\x1d\x25\x2d\x35\x3d]....',data[tf:tf+tl],re.S):
  off=tf+h.start();target=va(off)+7+struct.unpack_from('<i',data,off+3)[0]
  if target==addr:
   print('XREF',hex(va(off)))
   start=max(tf,off-150);pad=data.rfind(b'\xcc\xcc',start,off)
   if pad>=0:start=pad+2
   for ins in md.disasm(data[start:off+180],va(start)):print(hex(ins.address),ins.mnemonic,ins.op_str)
