import struct,os
def elf(p):
    d=open(p,"rb").read()
    if d[:4]!=b"\x7fELF": return "not ELF"
    ei_class=d[4]; ei_data=d[5]; 
    machine=struct.unpack_from("<H",d,18)[0]
    etype=struct.unpack_from("<H",d,16)[0]
    e_phoff=struct.unpack_from("<Q",d,32)[0]
    e_phentsize=struct.unpack_from("<H",d,54)[0]
    e_phnum=struct.unpack_from("<H",d,56)[0]
    interp=None; has_dynamic=False; needed_text=[]
    strings_at=[]; needed_off=None
    for i in range(e_phnum):
        o=e_phoff+i*e_phentsize
        ptype=struct.unpack_from("<I",d,o)[0]
        if ptype==3: interp=struct.unpack_from("<Q",d,o+8)[0]
        if ptype==2:
            has_dynamic=True
            p_off=struct.unpack_from("<Q",d,o+8)[0]; p_fsz=struct.unpack_from("<Q",d,o+32)[0]
            base=p_off; end=p_off+p_fsz
            j=base
            while j<end:
                tag,val=struct.unpack_from("<qQ",d,j)
                if tag==0: break
                if tag==1: needed_off=needed_off or []; needed_off.append(val)
                j+=16
    name={183:"AARCH64",62:"x86_64",40:"ARM",3:"x86"}.get(machine,str(machine))
    typ={2:"EXEC(静态)",3:"DYN(PIE)"}.get(etype,str(etype))
    outs="machine=%s type=%s"%(name,typ)
    if interp is not None:
        s=d[interp:d.index(b"\0",interp)].decode()
        outs+=" INTERP=%s"%s
    else: outs+=" 无INTERP(静态)"
    if has_dynamic: outs+=" 有PT_DYNAMIC"
    return outs
for p in [r"D:\hz\harness\bash", r"D:\hz\harness\init_lineage", r"D:\hz\harness\system_bin_toybox"]:
    print(os.path.basename(p), os.path.getsize(p), elf(p) if os.path.exists(p) else "MISSING")
