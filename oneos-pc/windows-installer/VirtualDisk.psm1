# All writes are scoped to a newly created file-backed virtual disk.
# This module deliberately provides no physical-disk or firmware operations.
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Assert-PlainPath([string]$Path, [switch]$Directory) {
    $item=Get-Item -LiteralPath $Path -Force -ErrorAction Stop
    if ($item.PSProvider.Name -ne 'FileSystem' -or $item.PSIsContainer -ne $Directory.IsPresent) {throw 'Expected local file/directory'}
    if ($item.FullName -notmatch '^[A-Za-z]:\\' -or ($item.FullName -match '["\r\n]')) {throw 'Local drive path required'}
    $cursor=$item
    while ($null -ne $cursor) {
        if ($cursor.Attributes -band [IO.FileAttributes]::ReparsePoint) {throw 'Links and reparse points are not supported'}
        if ($cursor -is [IO.DirectoryInfo]) {$cursor=$cursor.Parent} else {$cursor=$cursor.Directory}
    }
    return $item.FullName
}
function Assert-GameXVirtualIdentity($Disk,[uint64]$ExpectedSize) {
    if ([string]$Disk.BusType -notin @('File Backed Virtual','FileBackedVirtual','15') -or $Disk.IsBoot -ne $false -or
        $Disk.IsSystem -ne $false -or $Disk.IsOffline -ne $false -or $Disk.IsReadOnly -ne $false -or
        [uint64]$Disk.Size -ne $ExpectedSize) {throw 'Refusing nonmatching or protected virtual disk'}
}
function Get-GameXVirtualDisk([string]$Image,[uint64]$Size) {
    $full=Assert-PlainPath $Image
    $mounted=Get-DiskImage -ImagePath $full -ErrorAction Stop
    if (!$mounted.Attached -or $mounted.ImagePath -ne $full) {throw 'Virtual disk association missing'}
    $disks=@($mounted | Get-Disk -ErrorAction Stop)
    if ($disks.Count -ne 1) {throw 'Ambiguous virtual disk association'}
    Assert-GameXVirtualIdentity $disks[0] $Size
    return $disks[0]
}
function Require-Partition([string]$Image,[uint64]$Size,[int]$Number,[guid]$Type) {
    $disk=Get-GameXVirtualDisk $Image $Size
    $p=Get-Partition -DiskNumber $disk.Number -PartitionNumber $Number -ErrorAction Stop
    if ([guid]$p.GptType -ne $Type -or $p.DiskNumber -ne $disk.Number) {throw 'Partition identity mismatch'}
    return $p
}
function Get-GameXPartitionRoot([string]$Image,[uint64]$Size,[int]$Number,[guid]$Type) {
    $p=Require-Partition $Image $Size $Number $Type
    if (!$p.DriveLetter -or $p.DriveLetter -notmatch '^[A-Z]$') {throw 'Partition drive letter unavailable'}
    $byLetter=Get-Partition -DriveLetter $p.DriveLetter -ErrorAction Stop
    if ($byLetter.DiskNumber -ne $p.DiskNumber -or $byLetter.PartitionNumber -ne $p.PartitionNumber) {throw 'Drive-letter association changed'}
    return "$($p.DriveLetter):\"
}
function New-GameXVirtualLayout([string]$Image,[uint64]$Size) {
    if ($Size -lt 2GB -or $Size -gt 256GB -or $Size % 1MB) {throw 'Invalid virtual disk size'}
    $dir=Assert-PlainPath ([IO.Path]::GetDirectoryName($Image)) -Directory
    $path=[IO.Path]::Combine($dir,[IO.Path]::GetFileName($Image))
    if ($path -match '[^ -~]' -or [IO.Path]::GetFileName($path) -ne 'GameXOS-Windows.partial.vhdx' -or (Test-Path -LiteralPath $path)) {throw 'New dedicated partial VHDX required'}
    $cmdFile=Join-Path $dir 'create-vhdx.txt'
    if (Test-Path -LiteralPath $cmdFile) {throw 'Existing disk creation file'}
    $espType=[guid]'c12a7328-f81f-11d2-ba4b-00a0c93ec93b'
    $msrType=[guid]'e3c9e316-0b5c-4db8-817d-f92df00215ae'
    $dataType=[guid]'ebd0a0a2-b9e5-4433-87c0-68b6b72699c7'
    $attached=$false
    try {
        # Only file creation: no SELECT DISK, CLEAN, FORMAT or other diskpart commands.
        [IO.File]::WriteAllText($cmdFile,(('create vdisk file="{0}" maximum={1} type=expandable' -f $path,($Size/1MB))+[Environment]::NewLine),[Text.Encoding]::ASCII)
        $result=& "$env:SystemRoot\System32\diskpart.exe" /s $cmdFile
        if ($LASTEXITCODE -ne 0 -or !(Test-Path -LiteralPath $path -PathType Leaf)) {throw "Virtual file creation failed: $result"}
        $fs=[IO.File]::OpenRead($path)
        try {
            $bytes=New-Object byte[] 8
            if ($fs.Read($bytes,0,8) -ne 8 -or [Text.Encoding]::ASCII.GetString($bytes) -ne 'vhdxfile') {throw 'Invalid VHDX header'}
        } finally {$fs.Dispose()}
        Mount-DiskImage -ImagePath $path -StorageType VHDX -Access ReadWrite -NoDriveLetter -ErrorAction Stop | Out-Null
        $attached=$true
        $disk=Get-GameXVirtualDisk $path $Size
        if ($disk.PartitionStyle -ne 'RAW' -or $disk.NumberOfPartitions -ne 0) {throw 'Virtual disk is not blank'}
        Initialize-Disk -InputObject $disk -PartitionStyle GPT -ErrorAction Stop | Out-Null
        $disk=Get-GameXVirtualDisk $path $Size
        $esp=New-Partition -DiskNumber $disk.Number -Size 512MB -GptType "{$espType}" -AssignDriveLetter -ErrorAction Stop
        $esp=Require-Partition $path $Size $esp.PartitionNumber $espType
        Format-Volume -Partition $esp -FileSystem FAT32 -NewFileSystemLabel 'GameXUEFI' -Confirm:$false -ErrorAction Stop | Out-Null
        $disk=Get-GameXVirtualDisk $path $Size
        $reserved=@(Get-Partition -DiskNumber $disk.Number | Where-Object { [guid]$_.GptType -eq $msrType })
        if ($reserved.Count -gt 1) {throw 'Unexpected reserved partition count'}
        if ($reserved.Count -eq 0) {
            $msr=New-Partition -DiskNumber $disk.Number -Size 16MB -GptType "{$msrType}" -ErrorAction Stop
        } else {$msr=$reserved[0]}
        $msr=Require-Partition $path $Size $msr.PartitionNumber $msrType
        # Windows can reserve an MSR slightly below nominal size (alignment/GPT overhead),
        # or a larger MSR automatically when initializing GPT.
        # Preserve that partition rather than deleting/rearranging it.
        if ($msr.Size -lt 15MB -or $msr.Size -gt 128MB) {throw "Unexpected MSR size: $($msr.Size) bytes"}
        Write-Verbose "MSR: $($msr.Size) bytes"
        $disk=Get-GameXVirtualDisk $path $Size
        $win=New-Partition -DiskNumber $disk.Number -UseMaximumSize -GptType "{$dataType}" -AssignDriveLetter -ErrorAction Stop
        $win=Require-Partition $path $Size $win.PartitionNumber $dataType
        Format-Volume -Partition $win -FileSystem NTFS -NewFileSystemLabel 'GameXWindows' -Confirm:$false -ErrorAction Stop | Out-Null
        $disk=Get-GameXVirtualDisk $path $Size
        $partitions=@(Get-Partition -DiskNumber $disk.Number -ErrorAction Stop)
        if ($partitions.Count -ne 3 -or $disk.PartitionStyle -ne 'GPT') {throw 'Unexpected virtual GPT'}
        $espRoot=Get-GameXPartitionRoot $path $Size $esp.PartitionNumber $espType
        $winRoot=Get-GameXPartitionRoot $path $Size $win.PartitionNumber $dataType
        if ($espRoot -eq $winRoot) {throw 'Duplicate partition mount'}
        if ((Get-Volume -DriveLetter $espRoot[0]).FileSystem -ne 'FAT32' -or
            (Get-Volume -DriveLetter $winRoot[0]).FileSystem -ne 'NTFS') {throw 'Unexpected virtual file systems'}
        return [pscustomobject]@{Image=$path;Size=$Size;Esp=$esp.PartitionNumber;Windows=$win.PartitionNumber;Msr=$msr.PartitionNumber}
    } catch {
        if ($attached) {Dismount-DiskImage -ImagePath $path -ErrorAction Continue | Out-Null}
        throw
    } finally {Remove-Item -LiteralPath $cmdFile -Force -ErrorAction SilentlyContinue}
}
Export-ModuleMember -Function Assert-PlainPath,Assert-GameXVirtualIdentity,Get-GameXVirtualDisk,New-GameXVirtualLayout,Get-GameXPartitionRoot
