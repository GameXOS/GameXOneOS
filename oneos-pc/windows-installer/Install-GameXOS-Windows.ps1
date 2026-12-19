# Windows ARM64 offline deployment to a NEW VHDX file only.
[CmdletBinding(DefaultParameterSetName='Inspect')]
param(
    [Parameter(Mandatory)][string]$ImageFile,
    [Parameter(Mandatory)][ValidatePattern('^[0-9A-Fa-f]{64}$')][string]$ExpectedSHA256,
    [ValidateRange(1,1024)][int]$Index=1,
    [Parameter(Mandatory,ParameterSetName='Stage')][switch]$CreateLabDisk,
    [Parameter(Mandatory,ParameterSetName='Stage')][string]$OutputDirectory,
    [Parameter(ParameterSetName='Stage')][ValidateRange(80,256)][int]$VirtualSizeGiB=96
)
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
Import-Module (Join-Path $PSScriptRoot 'VirtualDisk.psm1') -Force
$source=Assert-PlainPath $ImageFile
if ([IO.Path]::GetExtension($source) -notin @('.wim','.esd')) {throw 'A genuine local Windows install.wim or install.esd is required'}
if ((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash -ne $ExpectedSHA256) {throw 'Media SHA256 mismatch'}
$detail=Get-WindowsImage -ImagePath $source -Index $Index -ErrorAction Stop
if ([string]$detail.Architecture -notin @('12','ARM64') -or ([version]$detail.Version).Build -lt 22000 -or
    [string]$detail.InstallationType -ne 'Client') {throw 'Windows 11 ARM64 client media required'}
if ([uint64]$detail.ImageSize -lt 1GB) {throw 'Incomplete Windows installation image'}
$media=[ordered]@{architecture='ARM64';version=[string]$detail.Version;index=$Index;image_size=[uint64]$detail.ImageSize;sha256=$ExpectedSHA256.ToLowerInvariant()}
if (!$CreateLabDisk) {
    [ordered]@{status='media-verified';media=$media;device='SM-X610';physical_installation_allowed=$false;vm_image_prepared=$false}|ConvertTo-Json -Depth 4
    return
}
$principal=[Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())
if (!$principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {throw 'Authorized administrator context required to mount a VHDX'}
$parent=Assert-PlainPath $OutputDirectory -Directory
if ([uint64]$detail.ImageSize+8GB -gt ([uint64]$VirtualSizeGiB*1GB)) {throw 'Virtual disk too small for image'}
$drive=Get-Volume -DriveLetter $parent[0] -ErrorAction Stop
if ($drive.FileSystem -ne 'NTFS' -or [uint64]$drive.SizeRemaining -lt ([uint64]$detail.ImageSize+8GB)) {throw 'Insufficient local NTFS output capacity'}
# Fresh directory; never attach a user-supplied existing VHD or open a physical target.
$stage=Join-Path $parent ('GameXOS-ARM64-Lab-'+[guid]::NewGuid().ToString('N'))
[void](New-Item -ItemType Directory -Path $stage -ErrorAction Stop)
$partial=Join-Path $stage 'GameXOS-Windows.partial.vhdx'
$size=[uint64]$VirtualSizeGiB*1GB
$layout=$null
$prepared=$false
function Assert-Arm64Efi([string]$File) {
    $f=[IO.BinaryReader]::new([IO.File]::OpenRead($File))
    try {
        if ($f.ReadUInt16() -ne 0x5a4d -or $f.BaseStream.Length -lt 128) {throw 'Invalid EFI header'}
        $f.BaseStream.Position=60
        $off=$f.ReadUInt32()
        if ($off -gt $f.BaseStream.Length-96) {throw 'Invalid PE offset'}
        $f.BaseStream.Position=$off
        if ($f.ReadUInt32() -ne 0x4550 -or $f.ReadUInt16() -ne 0xaa64) {throw 'ARM64 EFI application required'}
        $f.BaseStream.Position=$off+24
        if ($f.ReadUInt16() -ne 0x20b) {throw 'PE32+ required'}
        $f.BaseStream.Position=$off+24+68
        if ($f.ReadUInt16() -ne 10) {throw 'EFI application required'}
    } finally {$f.Dispose()}
    $sig=Get-AuthenticodeSignature -LiteralPath $File
    if ($sig.Status -ne 'Valid' -or $null -eq $sig.SignerCertificate -or $sig.SignerCertificate.Subject -notmatch 'Microsoft') {throw 'Trusted Microsoft-signed EFI required'}
}
try {
    $layout=New-GameXVirtualLayout $partial $size
    $win=Get-GameXPartitionRoot $partial $size $layout.Windows ([guid]'ebd0a0a2-b9e5-4433-87c0-68b6b72699c7')
    $esp=Get-GameXPartitionRoot $partial $size $layout.Esp ([guid]'c12a7328-f81f-11d2-ba4b-00a0c93ec93b')
    # DISM writes only to the newly created VHDX Windows partition.
    & "$env:SystemRoot\System32\dism.exe" /English /Apply-Image "/ImageFile:$source" "/Index:$Index" "/ApplyDir:$win" /CheckIntegrity /Verify "/LogPath:$(Join-Path $stage 'dism.log')"
    if ($LASTEXITCODE -ne 0) {throw 'DISM apply failed'}
    if ((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash -ne $ExpectedSHA256) {throw 'Source changed during apply'}
    $win=Get-GameXPartitionRoot $partial $size $layout.Windows ([guid]'ebd0a0a2-b9e5-4433-87c0-68b6b72699c7')
    $esp=Get-GameXPartitionRoot $partial $size $layout.Esp ([guid]'c12a7328-f81f-11d2-ba4b-00a0c93ec93b')
    $offlineBoot=Join-Path $win 'Windows\Boot\EFI\bootmgfw.efi'
    Assert-Arm64Efi $offlineBoot
    if (!(Test-Path -LiteralPath (Join-Path $win 'Windows\System32\Config\SYSTEM') -PathType Leaf)) {throw 'Windows hive missing'}
    # /s explicitly targets the VHDX ESP and prevents adding firmware NVRAM entries.
    & "$env:SystemRoot\System32\bcdboot.exe" (Join-Path $win 'Windows') /s ($esp.Substring(0,2)) /f UEFI /c
    if ($LASTEXITCODE -ne 0) {throw 'BCDBoot failed (host/tool architecture may be incompatible)'}
    $esp=Get-GameXPartitionRoot $partial $size $layout.Esp ([guid]'c12a7328-f81f-11d2-ba4b-00a0c93ec93b')
    $manager=Join-Path $esp 'EFI\Microsoft\Boot\bootmgfw.efi'
    Assert-Arm64Efi $manager
    $fallback=Join-Path $esp 'EFI\Boot\bootaa64.efi'
    if (!(Test-Path -LiteralPath $fallback -PathType Leaf)) {
        [void](New-Item -ItemType Directory -Path (Split-Path -Parent $fallback) -Force)
        Copy-Item -LiteralPath $manager -Destination $fallback -ErrorAction Stop
    }
    Assert-Arm64Efi $fallback
    $bcd=Join-Path $esp 'EFI\Microsoft\Boot\BCD'
    if (!(Test-Path -LiteralPath $bcd -PathType Leaf)) {throw 'Virtual BCD missing'}
    & "$env:SystemRoot\System32\bcdedit.exe" /store $bcd /enum all | Set-Content -LiteralPath (Join-Path $stage 'virtual-bcd.txt') -Encoding UTF8
    if ($LASTEXITCODE -ne 0) {throw 'Virtual BCD validation failed'}
    $prepared=$true
} finally {
    if ($null -ne $layout) {
        Dismount-DiskImage -ImagePath $partial -ErrorAction Stop | Out-Null
        if ((Get-DiskImage -ImagePath $partial).Attached) {throw 'Virtual disk failed to detach'}
    }
}
if (!$prepared) {throw 'Virtual deployment incomplete'}
$final=Join-Path $stage 'GameXOS-Windows-ARM64.vhdx'
Move-Item -LiteralPath $partial -Destination $final -ErrorAction Stop
$report=[ordered]@{status='offline-vm-image-prepared';media=$media;vhdx=[IO.Path]::GetFileName($final);vhdx_sha256=(Get-FileHash -LiteralPath $final -Algorithm SHA256).Hash.ToLowerInvariant();windows_boot_tested=$false;physical_dualboot_tested=$false;physical_installation_allowed=$false;device='SM-X610';note='Windows ARM64 offline VM staging only. No OneOS/Android installation or board drivers included.'}
$report | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $stage 'manifest.json') -Encoding UTF8
$report | ConvertTo-Json -Depth 5
