param(
  [string]$Boot = "D:\hz\boot_build\boot_vA.img",
  [int]$WaitSec = 90
)
$ErrorActionPreference = "Stop"
$fb = "C:\Users\limingxun\Desktop\搞机工具\Source\ThirdParty\Google\Android\fastboot.exe"
$adb = "C:\Users\limingxun\Desktop\xz1chapper\adb_tools\adb.exe"
$log = "D:\hz\flash_log_$(Get-Date -Format 'MMdd_HHmm').txt"
function W($m) { $t = "[{0}] {1}" -f (Get-Date -Format "HH:mm:ss"), $m; $t; $t | Out-File -Append -Encoding utf8 $log }

W "目标镜像 $Boot"
if (-not (Test-Path $Boot)) { W "镜像不存在，退出"; exit 1 }
W ("镜像 {0:N0} 字节" -f (Get-Item $Boot).Length)

$dev = & $fb devices 2>&1
W ("fastboot devices -> " + ($dev -join " | "))
if (-not ($dev -match "fastboot")) { W "设备不在 fastboot，退出（请手动进 fastboot 后重跑）"; exit 2 }

W "刷写 boot ..."
$r = & $fb flash boot $Boot 2>&1
W ("flash -> " + ($r -join " | "))
if ($r -match "FAILED|error") { W "刷写失败"; exit 3 }

W "重启 ..."
& $fb reboot 2>&1 | Out-Null
$t0 = Get-Date
$saw = $false
while (((Get-Date) - $t0).TotalSeconds -lt $WaitSec) {
  Start-Sleep -Seconds 3
  $a = & $adb devices 2>&1
  $line = ($a | Where-Object { $_ -match "\tdevice$|\trecovery$|\tsideload$" })
  if ($line) { $saw = $true; W ("adb 上线：" + ($line -join " | ")); break }
}
if (-not $saw) { W "adb 未上线（$WaitSec 秒内），可能仍在重启循环" }

if ($saw) {
  Start-Sleep -Seconds 8
  W "尝试读 logfs ..."
  $sh = @(
    "su -c 'mkdir -p /tmp/lg; mount -t ext4 /dev/block/sda46 /tmp/lg' 2>/dev/null || mount -t ext4 /dev/block/sda46 /tmp/lg",
    "ls -l /tmp/lg"
  )
  foreach ($c in $sh) { W ("adb shell -> " + ((& $adb shell $c 2>&1) -join " | ")) }
  $pull = "D:\hz\pulled_kmsg_$(Get-Date -Format 'HHmm').txt"
  & $adb pull /tmp/lg/kmsg.txt $pull 2>&1 | ForEach-Object { W ("pull -> " + $_) }
  if (Test-Path $pull) { W ("已取回 {0}（{1:N0} 字节）" -f $pull, (Get-Item $pull).Length) }
  & $adb shell "dmesg" 2>&1 | Out-File -Append -Encoding utf8 $log
}
W "结束，日志：$log"
