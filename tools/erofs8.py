import struct, os
data=open(r"D:\hz\apex_payload.img","rb").read()
out=r"D:\hz\apexlib"; os.makedirs(out,exist_ok=True)
idx=0; res=[]
while True:
    i=data.find(b"\x7fELF",idx)
    if i<0: break
    idx=i+1
    if data[i+4]!=2 or data[i+5]!=1: continue
    e_phoff=struct.unpack_from("<Q",data,i+32)[0]
    e_phentsize=struct.unpack_from("<H",data,i+54)[0]
    e_phnum=struct.unpack_from("<H",data,i+56)[0]
    if e_phnum==0 or e_phentsize<56: continue
    maxend=0; ok=True
    ph=i+e_phoff
    for k in range(e_phnum):
        p=ph+k*e_phentsize
        if p+56>len(data): ok=False; break
        p_type=struct.unpack_from("<I",data,p)[0]
        p_offset=struct.unpack_from("<Q",data,p+8)[0]
        p_filesz=struct.unpack_from("<Q",data,p+32)[0]
        if p_type==1:  # PT_LOAD
            maxend=max(maxend,p_offset+p_filesz)
    if not ok or maxend==0: continue
    if i+maxend>len(data): maxend=len(data)-i
    blob=data[i:i+maxend]
    has_l64=b"linker64" in blob[:300000]
    has_lc=b"libc.so" in blob[:300000]
    res.append((i,maxend,has_l64,has_lc,blob))
print("ELF files:",len(res))
for n,(i,sz,l64,lc,blob) in enumerate(res):
    tag=(" LINKER64" if l64 else "")+(" LIBC?" if lc else "")
    print("off=%8d size=%8d%s"%(i,sz,tag))
    open(os.path.join(out,"elf_%02d_%d.bin"%(n,i)),"wb").write(blob)
