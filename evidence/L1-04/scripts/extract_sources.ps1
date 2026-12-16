# Re-extract selected snapshot files from fw_dump/rootfs.tar (relative to this script).
# The upstream tar is truncated after ./sys (observed: bsdtar 'Truncated input file');
# etc/* files listed below extract fine. usr/bin scripts come from the server rootfs_x
# tree (command template in EVIDENCE.md).
param(
  [string]$RootfsTar = (Join-Path $PSScriptRoot '..\..\..\..\fw_dump\rootfs.tar'),
  [string]$Dest = (Join-Path $PSScriptRoot '..\sources\rootfs')
)
$ErrorActionPreference='Continue'
New-Item -ItemType Directory -Force -Path $Dest | Out-Null
$members = @(
 'etc/fstab','etc/fstab_userdisk','etc/inittab','etc/init.d/rcS',
 'etc/init.d/S01systeminit','etc/init.d/S20blocklink','etc/init.d/S21mountall.sh',
 'etc/init.d/S99input-event-daemon','etc/init.d/S50launcher',
 'etc/hosts','etc/input-event-daemon.conf','etc/asound.conf','etc/asound.conf.VOrange-dvt'
)
& tar.exe -xf $RootfsTar -C $Dest @members
Write-Output ('tar exit=' + $LASTEXITCODE + ' (truncation at archive tail is expected)')
Get-ChildItem -Recurse -File $Dest | ForEach-Object { '{0}  {1}' -f $_.Length, (Get-FileHash -Algorithm SHA256 $_.FullName).Hash.Substring(0,12) }