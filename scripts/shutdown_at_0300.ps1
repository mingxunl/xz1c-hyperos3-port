param([datetime]$Target = (Get-Date -Hour 3 -Minute 0 -Second 0))
while ((Get-Date) -lt $Target) { Start-Sleep -Seconds 30 }
$log = "D:\hz\shutdown_log.txt"
$t = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
try {
  shutdown.exe /s /f /t 0
  Add-Content -LiteralPath $log -Value "shutdown issued ok=$($LASTEXITCODE -eq 0) at $t"
} catch {
  Add-Content -LiteralPath $log -Value "shutdown failed: $($_.Exception.Message) at $t"
}
