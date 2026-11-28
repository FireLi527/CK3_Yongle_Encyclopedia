from pathlib import Path
exec(Path('inspect_army_engine.py').read_text(encoding='utf-8-sig').split('for word in')[0])
def fileoff(address):
 r=address-ib
 for _,rv,raw,sz in sections:
  if rv<=r<rv+sz:return raw+r-rv

td=va(0x5843130-16)-ib
for hit in re.finditer(re.escape(struct.pack('<I',td)),data):
 col=hit.start()-12
 if col>=0 and struct.unpack_from('<3I',data,col)==(1,0,0):
  cv=va(col);print('COL',hex(cv))
  for v in re.finditer(re.escape(struct.pack('<Q',cv)),data):
   off=v.start()+8;print('VT',hex(va(off)))
   for k in range(14):
    addr=struct.unpack_from('<Q',data,off+8*k)[0]
    ff=fileoff(addr)
    if ff is None or not (ib+tr<=addr<ib+tr+tl):break
    print('METHOD',k,hex(addr))
    for ins in md.disasm(data[ff:ff+190],addr):
     extra=''
     if ins.mnemonic=='lea' and 'rip +' in ins.op_str:
      disp=struct.unpack_from('<i',ins.bytes,len(ins.bytes)-4)[0];tar=fileoff(ins.address+ins.size+disp)
      if tar is not None:extra=repr(data[tar:tar+65].split(b'\0')[0])
     print(ins.mnemonic,ins.op_str,extra)
