import struct, os, glob
data=open(r"D:\hz\apex_payload.img","rb").read()
out=r"D:\hz\apexlib2"; os.makedirs(out,exist_ok=True)
idx=0; n=0
while True:
    i=data.find(b"\x7fELF",idx)
    if i<0: break
    idx=i+1
    if data[i+4]!=2 or data[i+5]!=1: continue
    e_phoff=struct.unpack_from("<Q",data,i+32)[0]; e_phentsize=struct.unpack_from("<H",data,i+54)[0]; e_phnum=struct.unpack_from("<H",data,i+56)[0]
    e_shoff=struct.unpack_from("<Q",data,i+40)[0]; e_shentsize=struct.unpack_from("<H",data,i+58)[0]; e_shnum=struct.unpack_from("<H",data,i+60)[0]
    if e_phnum==0: continue
    load_end=0
    for k in range(e_phnum):
        o=e_phoff+k*e_phentsize
        if o+56>len(data): break
        t=struct.unpack_from("<I",data,o)[0]
        if t==1:
            po=struct.unpack_from("<Q",data,o+8)[0]; pfs=struct.unpack_from("<Q",data,o+32)[0]
            load_end=max(load_end,po+pfs)
    sh_end=e_shoff+e_shentsize*e_shnum if e_shnum>0 else 0
    total=max(load_end, sh_end)
    if total==0 or i+total>len(data): 
        continue
    blob=data[i:i+total]
    # 读这道 ELF 自身的 SONAME，看是不是我们要的库
    # 简单：直接全部输出，用 SONAME 脚本再判
    open(os.path.join(out,"e_%02d_%d.bin"%(n,i)),"wb").write(blob)
    print("off=%d total=%d load_end=%d sh_end=%d"%(i,total,load_end,sh_end))
    n+=1
print("total files:",n)
