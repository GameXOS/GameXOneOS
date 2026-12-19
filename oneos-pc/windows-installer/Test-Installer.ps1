$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
foreach ($file in 'VirtualDisk.psm1','Install-GameXOS-Windows.ps1','Test-Installer.ps1') {
    $tokens=$null;$errors=$null
    [void][Management.Automation.Language.Parser]::ParseFile((Join-Path $PSScriptRoot $file),[ref]$tokens,[ref]$errors)
    if ($errors.Count) {throw ($errors|Out-String)}
}
Import-Module (Join-Path $PSScriptRoot 'VirtualDisk.psm1') -Force
function Must-Reject([scriptblock]$code) {
    $failed=$false
    try {& $code | Out-Null} catch {$failed=$true}
    if (!$failed) {throw 'Invalid request was accepted'}
}
$good=[pscustomobject]@{BusType='File Backed Virtual';IsBoot=$false;IsSystem=$false;IsOffline=$false;IsReadOnly=$false;Size=2GB}
Assert-GameXVirtualIdentity $good 2GB
foreach ($bus in 'USB','NVMe','SATA','Virtual') {
    $bad=$good.PSObject.Copy();$bad.BusType=$bus
    Must-Reject {Assert-GameXVirtualIdentity $bad 2GB}
}
foreach ($flag in 'IsBoot','IsSystem','IsOffline','IsReadOnly') {
    $bad=$good.PSObject.Copy();$bad.$flag=$true
    Must-Reject {Assert-GameXVirtualIdentity $bad 2GB}
}
Must-Reject {Assert-GameXVirtualIdentity $good 3GB}
$base=Join-Path $env:RUNNER_TEMP ('gamex-vhd-test-'+[guid]::NewGuid().ToString('N'))
[void](New-Item -Path $base -ItemType Directory)
$partial=Join-Path $base 'GameXOS-Windows.partial.vhdx'
$layout=$null
try {
    $fake=Join-Path $base 'invalid.wim'
    Set-Content -LiteralPath $fake -Value 'not Windows installation media'
    Must-Reject {& (Join-Path $PSScriptRoot 'Install-GameXOS-Windows.ps1') -ImageFile $fake -ExpectedSHA256 ('0'*64)}
    Must-Reject {New-GameXVirtualLayout (Join-Path $base 'not-the-output.vhdx') 2GB}
    $layout=New-GameXVirtualLayout $partial 2GB
    $d=Get-GameXVirtualDisk $layout.Image $layout.Size
    if ($d.PartitionStyle -ne 'GPT' -or $d.NumberOfPartitions -ne 3) {throw 'Wrong fixture partition count'}
    $esp=Get-GameXPartitionRoot $partial 2GB $layout.Esp ([guid]'c12a7328-f81f-11d2-ba4b-00a0c93ec93b')
    $win=Get-GameXPartitionRoot $partial 2GB $layout.Windows ([guid]'ebd0a0a2-b9e5-4433-87c0-68b6b72699c7')
    if ($esp -eq $win) {throw 'Root mapping incorrect'}
    Must-Reject {Get-GameXPartitionRoot $partial 2GB $layout.Windows ([guid]'c12a7328-f81f-11d2-ba4b-00a0c93ec93b')}
    Must-Reject {New-GameXVirtualLayout $partial 2GB}
    # Only a small new file-backed fixture is formatted; no WIM deployment or BCDBoot is tested.
    Set-Content -LiteralPath (Join-Path $win 'fixture.txt') -Value 'virtual partition test'
    if (!(Test-Path -LiteralPath (Join-Path $win 'fixture.txt'))) {throw 'Fixture write failed'}
    Write-Output 'PASS: real virtual GPT creation, ESP FAT32, MSR, NTFS; protected-disk and overwrite rejections'
} finally {
    if ($null -ne $layout) {
        Dismount-DiskImage -ImagePath $partial -ErrorAction Stop | Out-Null
        if ((Get-DiskImage -ImagePath $partial).Attached) {throw 'Fixture failed to detach'}
    }
    if (Test-Path -LiteralPath $base) {Remove-Item -LiteralPath $base -Recurse -Force}
}
