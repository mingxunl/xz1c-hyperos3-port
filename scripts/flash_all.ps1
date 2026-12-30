# 设备回 fastboot 后的一键流程（用前先确认 fastboot devices 有 BH907DTYB5）
$fb = "C:\Users\limingxun\Desktop\搞机工具\Source\ThirdParty\Google\Android\fastboot.exe"
$adb = "C:\Users\limingxun\Desktop\xz1chapper\adb_tools\adb.exe"
$B = "D:\hz\boot_build"

Write-Host "=== 1. flash h47 (sagit kernel + lilac DT + ramoops cmdline) ==="
& $fb flash boot "$B\boot_h47.img"
& $fb continue
Start-Sleep 25

Write-Host "=== 2. wait fastboot back, then flash h50 (TWRP) ==="
for ($i = 0; $i -lt 20; $i++) {
    Start-Sleep 3
    $d = & $fb devices
    if ($d -match "BH907DTYB5") { break }
}
& $fb flash boot "$B\boot_h50.img"
& $fb continue

Write-Host "=== 3. wait TWRP (up to 120s) ==="
for ($i = 0; $i -lt 40; $i++) {
    Start-Sleep 3
    $d = & $adb devices
    if ($d -match "recovery") { break }
}
& $adb devices

Write-Host "=== 4. read pstore ==="
& $adb shell "ls -la /sys/fs/pstore/"
& $adb shell "cat /sys/fs/pstore/console-ramoops-0" 2>&1 | Tee-Object -FilePath D:\hz\pstore_console.txt
& $adb shell "cat /sys/fs/pstore/dmesg-ramoops-0" 2>&1 | Tee-Object -FilePath D:\hz\pstore_dmesg.txt
Write-Host "saved to D:\hz\pstore_console.txt / pstore_dmesg.txt"
