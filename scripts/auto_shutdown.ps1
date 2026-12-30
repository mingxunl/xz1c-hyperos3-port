$end = [datetime]"2026-12-30 03:00:00"
while ((Get-Date) -lt $end) { Start-Sleep -Seconds 60 }
$ok = $false
for ($i=0; $i -lt 600; $i++) {
  try { & shutdown.exe /s /f /t 5 2>$null; $ok = $true; break } catch { Start-Sleep -Seconds 20 }
  Start-Sleep -Seconds 20
}
"shutdown attempted ok=$ok at $(Get-Date)" | Out-File D:\hz\shutdown_log.txt -Encoding UTF8
