$ErrorActionPreference = 'Stop'
$bucketDir = Split-Path -Parent $PSScriptRoot
$desc = [ordered]@{
  'README.md' = '证据包说明：对象/锚定哈希/复现命令/期望值/限制与脱敏'
  'permission_surfaces.tsv' = '16 行权限面矩阵（域/对象/机制/默认/证据/置信），供卡片与 L8-04 复用'
  'manifest_perm_scan.json' = 'rootfs_x 39 个预设 .amr 的 manifest 键统计（permissions=0、sign 类键=0）'
  'libfalcon_perm_model.json' = 'libfalcon.so 权限模型静态分析：checkPermission/pm/startService 授权/SharedPreferences permissionIds/JSAPI 装载/cfg.json'
  'jsapi_export_capability.json' = '系统 JSAPI 导出面：module_init 符号、*Proxy 类、permission 子串命中=0、setAdbEnable'
  'app_permissions_live.txt' = '笔上只读探针：miniapp 凭据/挂载/目录与文件模式/世界可写计数/SUID/socket/cfg'
  'cross_app_services.json' = 'evidence/L5-* 原子表 falcon://<appid>/<service> 词法聚合（按桶去重，词法下界）'
  'scripts/collect_manifest_perms_remote.py' = '复现 manifest_perm_scan.json 的服务器只读脚本（参数：rootfs_x）'
  'scripts/libfalcon_perm_model_remote.py' = '复现 libfalcon_perm_model.json 的服务器只读脚本（参数：libfalcon.so）'
  'scripts/jsapi_exports_remote.py' = '复现 jsapi_export_capability.json 的服务器只读脚本（参数：core/secondary .so）'
  'scripts/probe_pen.sh' = '复现 app_permissions_live.txt 的笔上只读脚本（ssh sh -s stdin）'
  'scripts/aggregate_cross_app.ps1' = '复现 cross_app_services.json 的本地 PowerShell 聚合脚本'
  'scripts/build_manifest.ps1' = '生成本 manifest.json 的脚本（sha256 -> E-id）'
}
$entries = @()
$files = Get-ChildItem -LiteralPath $bucketDir -Recurse -File | Where-Object { $_.Name -ne 'manifest.json' } | Sort-Object FullName
foreach ($f in $files) {
  $rel = $f.FullName.Substring($bucketDir.Length + 1).Replace('\','/')
  if (-not $desc.Contains($rel)) { Write-Warning ('no description for ' + $rel); continue }
  $h = (Get-FileHash -Algorithm SHA256 -LiteralPath $f.FullName).Hash.ToLowerInvariant()
  $entries += [ordered]@{
    id = 'E-' + $h.Substring(0,12)
    sha256 = $h
    path = $rel
    bytes = $f.Length
    description = $desc[$rel]
    tier = 'Tier 1'
    replay = $true
  }
}
$manifest = [ordered]@{
  bucket = 'L8-01'
  title = '权限模型审计（rubric F）'
  rubric = 'F'
  snapshot = 'SNAP-2026-12-15'
  generated = '2026-12-16'
  source = [ordered]@{
    static = 'rootfs_x（system_a.img erofs 解包树；只读）'
    libfalcon = [ordered]@{ rootfs_rel = 'usr/lib/libfalcon.so'; bytes = 10559696; sha256 = '96f5b1f99c4c69edf8237ffe9f0bd64dfca74a0d34f2b81a6b7b5b4316fcb7e5'; in_repo = $false }
    jsapi = [ordered]@{ core_sha256 = '88ed844a911d7c0b318808fb6109fd8159563ebfba36978ecab678167c572535'; secondary_sha256 = 'ad52c12f83c15a077e3f2521432b0d11d41aed4c2c78d2c008f24ca43cc7a4fb' }
    live_probe = '2026-12-16 14:20 CST 单次只读 ssh 探针（uptime 22333 s，内核 5.10.160）；补充证据，非 SNAP 镜像'
    cross_app = 'evidence/L5-*/ 原子表与 cross_app*.json（W5-W8 既有公开证据）'
  }
  toolchain = [ordered]@{ server = 'python3.12.3 + pyelftools 0.33 + capstone 5.0.7'; local = 'PowerShell 5.1' }
  redaction = @('不含二进制/固件/amr/so 本体','不含完整 SN、密钥/凭据值','不含内网地址或主机名','不含本机绝对路径与构建路径','脚本以参数/相对路径定位')
  entries = $entries
}
$manifest | ConvertTo-Json -Depth 8 | Set-Content -Encoding UTF8 -LiteralPath (Join-Path $bucketDir 'manifest.json')
$entries | ForEach-Object { "$($_.id)  $($_.bytes)  $($_.path)" }
Write-Output ('entries=' + $entries.Count)
