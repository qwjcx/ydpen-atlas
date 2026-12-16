$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $PSScriptRoot))
$evRoot = Join-Path $root 'evidence'
$rx = [regex]'falcon://(\d{16})/([A-Za-z][A-Za-z0-9_-]*)'
$map = @{}
$files = Get-ChildItem -Path $evRoot -Directory -Filter 'L5-*' | ForEach-Object { Get-ChildItem -Path $_.FullName -Recurse -File -Include '*atom*.json','*cross_app*.json' -ErrorAction SilentlyContinue }
foreach ($f in $files) {
  $bucket = ($f.FullName.Substring($evRoot.Length + 1) -split '[\\/]')[0]
  $txt = Get-Content -Raw -LiteralPath $f.FullName
  foreach ($m in $rx.Matches($txt)) {
    $key = $m.Groups[1].Value + '/' + $m.Groups[2].Value
    if (-not $map.ContainsKey($key)) { $map[$key] = New-Object 'System.Collections.Generic.HashSet[string]' }
    [void]$map[$key].Add($bucket)
  }
}
$rows = @()
foreach ($k in ($map.Keys | Sort-Object)) {
  $parts = $k -split '/', 2
  $rows += [pscustomobject]@{ appid = $parts[0]; service = $parts[1]; client_bucket_count = $map[$k].Count; client_buckets = (($map[$k] | Sort-Object) -join ',') }
}
$out = [pscustomobject]@{
  note = 'Aggregated from evidence/L5-*/*atom*.json + *cross_app*.json; falcon://<16-digit appid>/<service> literals only; counts are distinct L5 buckets, lexical not runtime.'
  scanned_files = $files.Count
  distinct_targets = $rows.Count
  targets = $rows | Sort-Object @{Expression='client_bucket_count';Descending=$true}, service
}
$out | ConvertTo-Json -Depth 6 | Set-Content -Encoding UTF8 -LiteralPath (Join-Path (Split-Path -Parent $PSScriptRoot) 'cross_app_services.json')
Write-Output ('files=' + $files.Count + ' targets=' + $rows.Count)
$out.targets | Select-Object -First 40 | ForEach-Object { "$($_.client_bucket_count)`t$($_.appid)/$($_.service)`t$($_.client_buckets)" }
