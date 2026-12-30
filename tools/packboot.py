import struct, sys, os
sys.path.insert(0, r'D:\hz')
from hybrid import read_header


def extract_parts(path):
    h = read_header(path)
    page = h['page_size']
    off = page
    kern = h['data'][off:off + h['kernel_size']]
    off += ((h['kernel_size'] + page - 1) // page) * page
    rd = h['data'][off:off + h['ramdisk_size']]
    return h, kern, rd


def pack(out, kernel_bytes, ramdisk_bytes, cmdline, extra=b'', page=4096,
         kernel_addr=0x8000, ramdisk_addr=0x1000000, tags_addr=0x100,
         os_version=0x200001a8):
    hdr = bytearray(1632)
    hdr[0:8] = b'ANDROID!'
    struct.pack_into('<10I', hdr, 8,
                     len(kernel_bytes), kernel_addr, len(ramdisk_bytes), ramdisk_addr,
                     0, 0, tags_addr, page, 0, os_version)
    hdr[64:64 + min(len(cmdline), 511)] = cmdline[:511]
    hdr[608:608 + min(len(extra), 1023)] = extra[:1023]

    def pad(b):
        r = len(b) % page
        return b + b'\x00' * (page - r) if r else b

    data = pad(bytes(hdr)) + pad(kernel_bytes) + pad(ramdisk_bytes)
    open(out, 'wb').write(data)
    print('wrote', out, len(data), 'kernel', len(kernel_bytes), 'ramdisk', len(ramdisk_bytes))


if __name__ == '__main__':
    LH, lkern, lrd = extract_parts(r'F:\hyperos3_port\a16\lineage-23.2-20261206-r2-boot-lilac.img')
    OH, okern, ord_ = extract_parts(r'C:\Users\limingxun\Desktop\xz1chapper\OrangeFox-R12.0-16.0-20261126-Unofficial-lilac.img')

    # 1) lineage 内核 + 橙狐 ramdisk
    pack(r'D:\hz\boot_build\boot_hyb.img', lkern, ord_, LH['cmdline'], LH['extra_cmdline'],
         os_version=LH['os_version'])
    # 2) 橙狐 内核 + 橙狐 ramdisk（原样，作为打包器自检基准）
    pack(r'D:\hz\boot_build\boot_ofox_re.img', okern, ord_, OH['cmdline'], OH['extra_cmdline'],
         os_version=OH['os_version'])
    # 3) 橙狐 内核 + lineage ramdisk（反向对照）
    pack(r'D:\hz\boot_build\boot_rev.img', okern, lrd, OH['cmdline'], OH['extra_cmdline'],
         os_version=OH['os_version'])
