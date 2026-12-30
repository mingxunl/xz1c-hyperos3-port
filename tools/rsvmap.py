import struct
d=open(r"D:\hz\lilac_dtb.bin","rb").read()
magic,total,off_struct,off_strings,off_rsv,ver,lastc,bootcpu,size_str,size_struct=struct.unpack_from(">10I",d,0)
def getstr(off):
    e=d.index(b"\x00",off_strings+off)
    return d[off_strings+off:e].decode("latin1")
pos=off_struct; stack=[]; depth=0; cur=None; info={}
while pos+4<=len(d):
    tok=struct.unpack_from(">I",d,pos)[0]; pos+=4
    if tok==1:
        e=d.index(b"\x00",pos); name=d[pos:e].decode("latin1"); pos=e+1; pos=(pos+3)&~3
        stack.append(name); depth+=1
        cur="/".join([x for x in stack if x])
        if cur.startswith("reserved-memory/"):
            info[cur]={}
    elif tok==2:
        if stack: stack.pop()
        depth-=1
    elif tok==3:
        ln,noff=struct.unpack_from(">II",d,pos); pos+=8
        nm=getstr(noff); val=d[pos:pos+ln]; pos+=ln; pos=(pos+3)&~3
        if cur and cur.startswith("reserved-memory/") and nm in ("reg","phandle","no-map","compatible","size"):
            info[cur][nm]=val.hex()
    elif tok==4: pass
    elif tok==9: break
    else: break
for k,v in info.items():
    if "reg" in v:
        b=bytes.fromhex(v["reg"])
        if len(b)==16:
            a,s=struct.unpack(">QQ",b)
            print("%-55s addr=%08x size=%8x (%d KB) ph=%s"%(k,a,s,s//1024,v.get("phandle")))
