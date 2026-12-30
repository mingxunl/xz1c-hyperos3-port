# XZ1C → HyperOS 3（澎湃 OS 3，Android 16）移植实验记录

> 把小米 6（sagit，同为骁龙 835 / msm8998）的澎湃 OS 3 系统镜像，移植到索尼 Xperia XZ1 Compact（lilac / G8441）上的完整实验工程与踩坑记录。
>
> **状态：尚未成功开机。** 仓库保留全部结论、脚本与失败证据，便于后来者接力。

## 1. 设备与目标

| 项目 | 值 |
| --- | --- |
| 机型 | Sony Xperia XZ1 Compact（lilac / G8441） |
| SoC | 高通骁龙 835（msm8998），4×Kryo 280 + 4×Kryo 280，Adreno 540 |
| 内核 | 4.4.302 |
| Bootloader | 已解锁，`1306-5035_X_Boot_MSM8998_LA2.0_P_110` |
| 目标系统 | HyperOS 3 / 澎湃 3，`OS3.0.315.0.WPBCNXM`，Android 16（sdk36，plat 版本 202607） |
| 分区改造 | GPT 已重排，`system` 扩到 10 GiB、`vendor` 1.5 GiB，`userdata` F2FS |

移植思路与硬约束（不做「只塞 system」的假移植）：

- 内核（boot）、vendor、system 三者必须同代匹配，只换 system 必然起不来；
- 参考小米 6 的澎湃 3 第三方包（同 SoC），但**不能整份搬它机的 vendor**；
- 动手前全分区备份，先离线校验镜像结构，再刷机。

## 2. 当前进展与最好成绩

失败过程是「修掉一个错误、前进到下一个错误」，并非在逼近成功：

| 阶段 | 现象 | 判读 |
| --- | --- | --- |
| lineage A16 内核 + 澎湃 3 system，SELinux enforcing | 约 4 秒重启回 fastboot | plat 策略版本不匹配（vendor 202504 / system 202607） |
| 同上，`androidboot.selinux=disabled` | 约 57 秒 | 说明 4 秒点确实卡在 SELinux 初始化 |
| 伪造 vendor 三个 sha256 | 约 9 秒 | 绕过校验但没解决策略本体 |
| sagit 内核 + lilac 单 DT + A16 ramdisk（h41） | **约 15 秒**（目前最好） | 内核换对了方向，但装配仍有问题 |
| 最近的 h47 一批 | 4 秒 / 长时间重启循环 | **见下方「关键发现」** |

### 关键发现（2026-12-30，纠正了此前判断）

把 `boot_h47.img` 的 ramdisk 解开逐条列举（`tools/shim_inspect.py`）后确认：其中的 `/init` 只有 1,060 字节、是个 shell 脚本，且同时存在 `twres/`、`init.recovery.lilac.rc`、`system/bin/recovery`、`system/bin/mke2fs`、`twrp_ramdisk-timestamp`。

也就是说 **h47 用的根本不是 Android 16 的 first-stage ramdisk，而是 TWRP 的 ramdisk**。TWRP 的 ramdisk 只会引导进 recovery 或直接失败，永远进不了澎湃 3 的 system。因此「h47 起不来」不能用来证明内核 erofs 或 SELinux 的结论——那一批实验的镜像本身装错了部件。

真正的 lineage A16 ramdisk 极简（`tools/inspect_a16.py` 输出）：只有 8 个条目，`/init` 是 3,465,344 字节的 ELF，没有 `twres/`，boot 镜像内也没有 DT 段。

### 已经验证过的技术结论

- **erofs 能力**：sagit（小米 6 澎湃 3）内核 `vmlinux` 中能搜到 42 处 erofs 字符串；lineage lilac A16 内核 **0 处**。而澎湃 3 的 apex 是 erofs 格式（`apex_payload.img` magic `0xe0f5e1e2`），所以 lineage A16 内核必然挂不上 apex。
- **设备树**：sagit 的 DT 不能用在 lilac 上（无索尼 logo 循环重启）；lineage A16 内核不接受单个裸 DT 打包（挂死）。
- **SELinux 三方版本互斥**：sagit vendor plat 202404（只有 sha 校验文件，无 `precompiled_sepolicy` 本体）、lineage/lilac vendor plat 202504（`precompiled_sepolicy` 完整 1,385,819 B）、澎湃 3 system plat 202607。社区目前没有 202607 的 msm8998 vendor。
- **日志采集**：`/sys/fs/pstore/` 在 lilac 上长期为空（ramoops 保留区在 DT 里是 2 MB，但没落下记录）；内核无 fbcon、无 `/dev/mem`，不能把 dmesg 直接打到屏幕。

### 已知走不通的路（勿重复浪费时间）

1. 只替换 system；2. 整份搬他机 vendor；3. `exec 1>>/dev/block/...` 重定向做日志；4. `fastboot flash vbmeta`（不允许）；5. `fastboot boot <img>`（索尼机型不可靠）；6. 屏幕直出 kernel log；7. `dd if=/dev/kmsg bs=512` 直接写裸分区（只落 3 行、其余全 0）；8. 7-Zip 读 erofs/ext4；9. lineage A16 内核 `mount -t erofs` / loop 挂载（`No such device`）；10. `sagit` DT 用在 lilac；11. 单 DT 喂给 A16 内核。

## 3. 日志外壳（shim）方案

真机崩溃点抓不到日志，是因为原来的 init 外壳写法有三个硬错误：

1. `dd if=/dev/kmsg bs=512` 的读语义错了——`/dev/kmsg` 是记录流，一次 `read()` 只返回一条记录，短读即 EOF，`dd` 会在第一条之后停下；
2. 后台抓日志进程是 init 外壳的 shell 子进程，`exec /init.real` 之后 PID 1 变更，子进程被连带杀掉；
3. 把整块裸分区当文本 dump，没写到的区域全是 0 字节，于是「6 MB 文件只有 3 行可读」。

修正后的做法（`tools/make_shim.py` 生成，`scripts/` 里是配套实测脚本）：

- 用**静态 aarch64 busybox**（Alpine `busybox-static`，无 `PT_INTERP`，已在 TWRP 内实测 305 个 applet）作为外壳解释器；
- 外壳自己 `mkdir /dev/block` + `mknod`（init 之前没有 ueventd，设备节点不存在），挂载 ext4 的 `logfs` 记录分区，失败回退到 `cache`，再失败回退 tmpfs；
- 先 `dmesg` 取缓冲区全量，再用 `setsid` 起独立会话持续 `cat /dev/kmsg`（从头读，能拿到开机早期消息）并周期 `sync`；
- 最后 `exec /init.real`，日志写在**文件系统内的文件**里，不再写裸分区。

## 4. 工具说明

| 脚本 | 作用 |
| --- | --- |
| `tools/shim_inspect.py` | 解析 boot 镜像头 + 解 gzip ramdisk + 逐条列出 cpio（用来核对「到底装了什么」） |
| `tools/inspect_a16.py` | 同上，专看 lineage A16 boot（确认 `/init` 是 ELF 还是脚本、有无 DT 段） |
| `tools/make_shim.py` | 构建带日志外壳的 ramdisk 与 boot 镜像，自带逐项校验（cpio 条目、busybox 哈希、内核 gunzip 完整性） |
| `tools/mkboot5.py` | boot 镜像解包/重打包（page_size 4096，cmdline@64、name@48、page@36、osv@44） |
| `tools/bootsim.py` / `bootsim2.py` | 离线模拟启动链路，先验证再刷机 |
| `tools/ext4x.py` | 不依赖 7-Zip 的 ext4 只读解析 |
| `tools/sdat2img2.py` | `system.new.dat(.br)` → raw 镜像 |
| `tools/erofs*.py`、`erofsprobe.py` | erofs 超级块/apex 探测 |
| `tools/chkdtb.py`、`dtbscan.py`、`rsvmap.py`、`fdt_add_ramoops.py` | 设备树解析与 ramoops 节点注入 |
| `tools/patch_fstab.py`、`patch_fstab` 系列 | 按目标机分区名改写 fstab |
| `scripts/probe.sh` | 在 TWRP 里探测分区/文件系统/挂载能力 |
| `scripts/logfs_test.sh`、`kmsg_perm.sh`、`bbtest.sh` | logfs 可写性、`/dev/kmsg` 可读性与 busybox 可执行性实测 |
| `scripts/flash_all.ps1`、`auto_shutdown.ps1` | 刷机与无人值守收尾 |

## 5. 怎么用

```powershell
# 1) 核对一个 boot 镜像到底装了什么
python tools/shim_inspect.py path\to\boot.img

# 2) 构建带日志外壳的 boot（需要先准备静态 busybox 与 A16 boot 模板）
python tools/make_shim.py

# 3) 离线预检，再刷机
python tools/bootsim.py  path\to\boot.img
python tools/bootsim2.py path\to\boot.img path\to\system.img

# 4) 刷入（fastboot 在 fastboot 模式下）
fastboot flash boot path\to\boot.img
fastboot continue
```

取回日志：进 TWRP，`mkdir -p /tmp/log; mount -t ext4 /dev/block/sda46 /tmp/log`，然后 `adb pull /tmp/log/kmsg.txt`。

## 6. 数据与镜像不在仓库内

仓库**只包含代码、文档与小体积日志**（总计几百 KB）。以下内容因体积或版权原因不入库，需自备：

- 澎湃 3 / MIUI 官方 system、vendor 镜像（6.1 GB 级）；
- lineage A16 lilac 的 boot/vendor 编译产物；
- 内核 `vmlinux`、设备树 blob、TWRP 镜像、厂商二进制与 apk。

`.gitignore` 已排除 `*.img`、`*.bin`、`*.apk`、`*.cpio*`、`*.vmlinux` 等。

## 7. 免责声明

- 本项目是**个人学习性质的技术实验记录**，与索尼、小米、高通均无关联，未获任何授权或认可。
- 仓库不包含、也不再分发任何厂商专有镜像或二进制；文中出现的版本号仅用于标识测试对象。
- 刷机会清空数据、可能导致设备变砖、失去保修。**风险自负**，请先完整备份。
- 所有结论均为本机实测，不保证在其他机器、其他版本上可复现。

## 8. 致谢

lineageOS（lilac A16 设备树与 vendor blobs）、TWRP（whatawurst 维护的 lilac 版本）、Alpine Linux（静态 busybox），以及酷安、XDA 上关于小米 6 / msm8998 移植的公开讨论。

## License

MIT，见 [LICENSE](LICENSE)。文档与结论可自由引用，请注明来源。
