1..11 | ForEach-Object {
  Start-Sleep 4
  $ids = Get-CimInstance Win32_Process -Filter "Name='msedge.exe'" | Where-Object { $_.CommandLine -match 'studio-drive-' } | ForEach-Object ProcessId
  $sum = 0; $shared = 0
  foreach ($s in (Get-Counter '\GPU Process Memory(*)\Dedicated Usage','\GPU Process Memory(*)\Shared Usage' -ErrorAction SilentlyContinue).CounterSamples) {
    if ($s.InstanceName -match 'pid_(\d+)_' -and $ids -contains [int]$Matches[1]) { if ($s.Path -match 'dedicated') { $sum += $s.CookedValue } else { $shared += $s.CookedValue } } }
  (Get-Date -f HH:mm:ss) + ' {0} processes, graphics memory {1:N0} MB, shared {2:N0} MB' -f @($ids).Count, ($sum/1MB), ($shared/1MB)
}
