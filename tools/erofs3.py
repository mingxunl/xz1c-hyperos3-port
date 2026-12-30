import struct
data=open(r"D:\hz\apex_payload.img","rb").read()
sb=1024; blkszbits=data[sb+12]; blksz=1<<blkszbits
root_nid=struct.unpack_from("<H",data,sb+14)[0]
meta_blkaddr=struct.unpack_from("<I",data,sb+40)[0]
def iloc(nid): return meta_blkaddr*blksz + (nid<<5)
def inode(nid,ext_ok=True):
    off=iloc(nid); fmt=struct.unpack_from("<H",data,off)[0]
    ver=fmt&1
    if ver==0:
        xic=struct.unpack_from("<H",data,off+2)[0]
        i_mode=struct.unpack_from("<H",data,off+4)[0]
        i_size=struct.unpack_from("<I",data,off+8)[0]
        i_u=struct.unpack_from("<I",data,off+16)[0]
        i_ino=struct.unpack_from("<I",data,off+20)[0]
        ilen=32
    else:
        xic=struct.unpack_from("<H",data,off+2)[0]
        i_mode=struct.unpack_from("<H",data,off+4)[0]
        i_size=struct.unpack_from("<Q",data,off+8)[0]
        i_u=struct.unpack_from("<I",data,off+16)[0]
        i_ino=struct.unpack_from("<I",data,off+20)[0]
        ilen=64
    xsz=0 if xic==0 else (xic-1)*4
    return dict(off=off,ver=ver,layout=(fmt>>1)&3,mode=i_mode,size=i_size,u=i_u,ino=i_ino,ilen=ilen,xsz=xsz)
def dir_data(nid):
    i=inode(nid)
    if i["layout"]==2:
        start=i["off"]+i["ilen"]+i["xsz"]
        return data[start:start+i["size"]]
    # flat plain
    start=i["u"]*blksz
    return data[start:start+i["size"]]
def parse_dir(nid,prefix=""):
    buf=dir_data(nid); out=[]
    nb=len(buf)
    pos=0
    off_used=0
    while pos+12<=nb:
        n_id=struct.unpack_from("<Q",buf,pos)[0]
        nameoff=struct.unpack_from("<H",buf,pos+8)[0]
        ftype=buf[pos+10]
        pos+=12
        off_used=pos
        # name from nameoff to next entry's nameoff (we'll fix after)
        out.append([n_id,nameoff,ftype])
        # break when nameoff < pos? erofs 目录：dirent 连续，nameoff 从 block 末尾开始? 
        if nameoff<pos:
            pass
    # 重新计算：erofs 目录 name 区在 dirent 之后，nameoff 是 block 内偏移
    ents=[]
    for k,(n_id,nameoff,ftype) in enumerate(out):
        if k+1<len(out): end=out[k+1][1]
        else: end=nb
        if nameoff>=nb: continue
        nm=buf[nameoff:end].rstrip(b"\0").decode("utf-8","replace")
        ents.append((nm,n_id,ftype))
    return ents
ents=parse_dir(root_nid)
print("root entries:",len(ents))
for nm,nid,ft in ents:
    print(" ",nm,nid,ft)
