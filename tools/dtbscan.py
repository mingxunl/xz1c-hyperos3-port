import struct
d=open(r"D:\hz\boot_build\boot_h35.img","rb").read()
m,ks,kaddr,rs,raddr,ss,saddr,tags,ps,hv,osv=struct.unpack_from("<8s10I",d,0)
k=d[ps:ps+ks]
# 定位 dtb 区（gz 后）
import zlib
z=zlib.decompressobj(16+zlib.MAX_WBITS); raw=z.decompress(k); used=len(k)-len(z.unused_data)
dtb=k[used:]
print("dtb region", len(dtb), "first magic", hex(struct.unpack_from(">I",dtb,0)[0]))
# 扫描 FDT 头（可能多份）
pos=0; n=0
while pos+40<=len(dtb):
    if dtb[pos:pos+4]==b"\xd0\x0d\xfe\xed":
        total=struct.unpack_from(">I",dtb,pos+4)[0]
        print("  fdt@%d total=%d"%(pos,total))
        pos+=total; n+=1
        if n>6: break
    else:
        print("  non-fdt at",pos,dtb[pos:pos+8].hex()); break
print("count",n,"consumed",pos,"of",len(dtb))
