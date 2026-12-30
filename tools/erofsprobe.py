data=open(r"D:\hz\apex_payload.img","rb").read()
print("size",len(data))
print("magic@1024:",data[1024:1028].hex())
# erofs superblock fields (little-endian)
import struct
sb=1024
magic,checksum,feature_compat=struct.unpack_from("<III",data,sb)
blkszbits=data[sb+12]
root_nid=struct.unpack_from("<H",data,sb+14)[0]
inos=struct.unpack_from("<Q",data,sb+16)[0]
blocks=struct.unpack_from("<I",data,sb+36)[0]
meta_blkaddr=struct.unpack_from("<I",data,sb+40)[0]
xattr_blkaddr=struct.unpack_from("<I",data,sb+44)[0]
print("magic",hex(magic),"blkszbits",blkszbits,"root_nid",root_nid,"inos",inos,"blocks",blocks,"meta_blkaddr",meta_blkaddr,"xattr_blk",xattr_blkaddr)
print("volname",data[sb+64:sb+80])
# ELF scan
idx=0; found=[]
while True:
    i=data.find(b"\x7fELF",idx)
    if i<0: break
    found.append(i); idx=i+1
print("ELF count",len(found),"first10",found[:10])
# linker64 string
li=data.find(b"linker64")
print("linker64 str at",li)
