import struct
data=open(r"D:\hz\apex_payload.img","rb").read()
sb=1024; blkszbits=data[sb+12]; blksz=1<<blkszbits
root_nid=struct.unpack_from("<H",data,sb+14)[0]
meta_blkaddr=struct.unpack_from("<I",data,sb+40)[0]
def iloc(nid): return meta_blkaddr*blksz + (nid<<5)
def inode(nid):
    off=iloc(nid); fmt=struct.unpack_from("<H",data,off)[0]; ver=fmt&1
    xic=struct.unpack_from("<H",data,off+2)[0]
    i_mode=struct.unpack_from("<H",data,off+4)[0]
    i_u=struct.unpack_from("<I",data,off+16)[0]
    if ver==0:
        i_size=struct.unpack_from("<I",data,off+8)[0]; ilen=32
    else:
        i_size=struct.unpack_from("<Q",data,off+8)[0]; ilen=64
    return dict(off=off,ver=ver,layout=(fmt>>1)&3,mode=i_mode,size=i_size,u=i_u,ilen=ilen,xic=xic)
def fdata(i):
    if i["layout"]==2:
        start=i["off"]+i["ilen"]
        return data[start:start+i["size"]]
    start=i["u"]*blksz
    return data[start:start+i["size"]]
def parse_dir(nid):
    i=inode(nid); buf=fdata(i); nb=len(buf)
    d=[]; pos=0
    while pos+12<=nb:
        n=struct.unpack_from("<Q",buf,pos)[0]
        no=struct.unpack_from("<H",buf,pos+8)[0]
        ft=buf[pos+10]
        if d and no<pos+12: break
        d.append((n,no,ft)); pos+=12
    ents=[]
    for k,(n,no,ft) in enumerate(d):
        end = d[k+1][1] if k+1<len(d) else nb
        nm=buf[no:end].rstrip(b"\0")
        try: nm=nm.decode()
        except: nm="<bin>"
        ents.append((nm,n,ft))
    return ents
r=parse_dir(root_nid)
print("ROOT (%d):"%len(r))
for nm,n,ft in r: print("  %-12s nid=%d type=%d"%(nm,n,ft))
