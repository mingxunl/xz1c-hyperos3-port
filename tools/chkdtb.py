import struct
def walk(path):
    d=open(path,"rb").read()
    magic,total,off_struct,off_strings,off_rsv,ver,lastc,bootcpu,size_str,size_struct=struct.unpack_from(">10I",d,0)
    assert magic==0xd00dfeed, hex(magic)
    assert total==len(d), (total,len(d))
    def getstr(off):
        e=d.index(b"\x00",off_strings+off)
        return d[off_strings+off:e].decode("latin1")
    pos=off_struct; stack=[]; depth=0; out=[]
    while pos+4<=len(d):
        tok=struct.unpack_from(">I",d,pos)[0]; pos+=4
        if tok==1:
            e=d.index(b"\x00",pos); name=d[pos:e].decode("latin1"); pos=e+1; pos=(pos+3)&~3
            stack.append(name); depth+=1
            out.append(("NODE",depth,"/".join([x for x in stack if x])))
        elif tok==2:
            if stack: stack.pop()
            depth-=1
        elif tok==3:
            ln,noff=struct.unpack_from(">II",d,pos); pos+=8
            nm=getstr(noff); val=d[pos:pos+ln]; pos+=ln; pos=(pos+3)&~3
            out.append(("PROP",depth,stack[-1] if stack else "",nm,val.hex()))
        elif tok==4: pass
        elif tok==9: out.append(("FINISH",0,"")); break
        else: raise SystemExit("bad token %x at %d"%(tok,pos-4))
    return out
for name,p in [("orig",r"D:\hz\lilac_dtb.bin"),("new",r"D:\hz\lilac_dtb_rmp.bin")]:
    o=walk(p)
    print("===",name,"items",len(o))
    for r in o:
        if r[0]=="NODE" and "ramoops" in r[2]: print("   NODE",r[2])
        if r[0]=="PROP" and "ramoops" in (r[2] or ""): print("      ",r[3],r[4])
    print("   last:",o[-1][:2])
