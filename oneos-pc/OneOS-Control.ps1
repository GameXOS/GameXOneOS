# Read-only Windows inventory. No installation or changes to firmware or disks.
[CmdletBinding()]
param([switch]$Json, [string]$MediaRoot, [string]$Iso, [string]$ExpectedSHA256)
$ErrorActionPreference = 'Stop'
function Read-Optional([scriptblock]$Query) {
    try { & $Query } catch { 'Unavailable' }
}
function Test-Source {
    if ($Iso) {
        if ($ExpectedSHA256 -notmatch '^[0-9a-fA-F]{64}$') {throw 'Trusted SHA256 required'}
        $isoFile = Get-Item -LiteralPath $Iso
        if ($isoFile.Extension -ne '.iso' -or $isoFile.Length -lt 1 -or (Get-FileHash -LiteralPath $isoFile.FullName -Algorithm SHA256).Hash -ne $ExpectedSHA256) {throw 'ISO hash mismatch'}
        $volume = @(Get-DiskImage -ImagePath $isoFile.FullName | Get-Volume)
        if ($volume.Count -ne 1 -or !$volume[0].DriveLetter) {throw 'Mount this ISO read-only first'}
        $MediaRoot = "$($volume[0].DriveLetter):\"
    }
    if (!$MediaRoot) {return 'No media supplied'}
    $efi = Join-Path $MediaRoot 'efi\boot\bootaa64.efi'
    $reader = [IO.BinaryReader]::new([IO.File]::OpenRead($efi))
    try {
        if ($reader.ReadUInt16() -ne 0x5A4D) {throw 'Invalid DOS header'}
        $reader.BaseStream.Position=60
        $reader.BaseStream.Position=$reader.ReadUInt32()
        if ($reader.ReadUInt32() -ne 0x4550 -or $reader.ReadUInt16() -ne 0xaa64) {throw 'ARM64 loader required'}
        $reader.BaseStream.Position+=18
        if ($reader.ReadUInt16() -ne 0x20b) {throw 'PE32+ required'}
        $reader.BaseStream.Position+=66
        if ($reader.ReadUInt16() -ne 10) {throw 'EFI application required'}
    } finally { $reader.Dispose() }
    if ((Get-AuthenticodeSignature -LiteralPath $efi).Status -ne 'Valid') {throw 'Untrusted EFI signature'}
    $images = @('install.wim','install.esd' | ForEach-Object { Join-Path $MediaRoot "sources\$_" } | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf })
    if ($images.Count -ne 1) { throw 'Expected one Windows install image' }
    foreach ($path in @((Join-Path $MediaRoot 'sources\boot.wim'),$images[0])) {
        $indices = @(Get-WindowsImage -ImagePath $path)
        if (!$indices.Count) { throw 'No Windows images' }
        foreach ($index in $indices) {
            $detail=Get-WindowsImage -ImagePath $path -Index $index.ImageIndex
            if ([string]$detail.Architecture -notin @('12','ARM64') -or ([version]$detail.Version).Build -lt 22000) { throw 'Unexpected Windows architecture or build' }
        }
    }
    [ordered]@{Architecture="ARM64";IsoSHA256=if ($Iso) {$ExpectedSHA256.ToLowerInvariant()} else {$null};IsoHashChecked=[bool]$Iso;LoaderHash=(Get-FileHash -LiteralPath $efi).Hash;ImageHash=(Get-FileHash -LiteralPath $images[0]).Hash;InstallationAllowed=$false}
}
function Get-Inventory {
    $pc=Get-CimInstance Win32_ComputerSystem
    $os=Get-CimInstance Win32_OperatingSystem
    $cpu=Get-CimInstance Win32_Processor | Select-Object -First 1
    $pnp=Get-CimInstance Win32_PnPEntity
    [ordered]@{
        InstallationAllowed=$false
        Reason='No approved tablet UEFI, ACPI, Windows drivers or physical boot tests'
        Model=$pc.Model; CPU=$cpu.Name; NativeArm64=($cpu.Architecture -eq 12)
        Windows=$os.Caption; Build=$os.BuildNumber; RAMGiB=[math]::Round($pc.TotalPhysicalMemory/1GB,1)
        Firmware=(Get-CimInstance Win32_BIOS).SMBIOSBIOSVersion
        SecureBoot=Read-Optional {Confirm-SecureBootUEFI}
        TPM=Read-Optional {(Get-CimInstance -Namespace root/cimv2/security/microsofttpm -ClassName Win32_Tpm).SpecVersion}
        BitLocker=Read-Optional {Get-BitLockerVolume | Select-Object MountPoint,VolumeStatus,ProtectionStatus}
        Disks=Read-Optional {Get-Disk | Select-Object Number,FriendlyName,BusType,Size,HealthStatus,IsBoot,IsSystem,PartitionStyle,LargestFreeExtent}
        Partitions=Read-Optional {Get-Partition | Select-Object DiskNumber,PartitionNumber,Type,Size,Offset,IsSystem}
        USB=@($pnp | Where-Object { $_.PNPDeviceID -match '^USB\\' } | ForEach-Object {
            [ordered]@{Class=$_.PNPClass;Hardware=($_.PNPDeviceID -split '\\')[1];Error=$_.ConfigManagerErrorCode}
        })
        Faults=@($pnp | Where-Object {$_.ConfigManagerErrorCode -gt 0} | Select-Object PNPClass,ConfigManagerErrorCode)
        Drivers=Read-Optional {Get-CimInstance Win32_PnPSignedDriver | Select-Object DeviceClass,DriverVersion,DriverProviderName,IsSigned}
        Networks=Read-Optional {Get-NetAdapter | Select-Object InterfaceDescription,Status,LinkSpeed}
        Display=Read-Optional {Get-CimInstance Win32_VideoController | Select-Object Name,CurrentHorizontalResolution,CurrentVerticalResolution}
        Battery=Read-Optional {Get-CimInstance Win32_Battery | Select-Object BatteryStatus,EstimatedChargeRemaining}
    }
}
$source=Test-Source
function Get-Report {
    $report=Get-Inventory
    $report['Media']=$source
    $report | ConvertTo-Json -Depth 6
}
if ($Json) { Get-Report; exit 0 }
Add-Type -AssemblyName System.Windows.Forms
$form=New-Object Windows.Forms.Form
$form.Text='OneOS PC | Device Center - Development'
$form.Width=850; $form.Height=680
$panel=New-Object Windows.Forms.FlowLayoutPanel
$panel.Dock='Top'; $panel.Height=50
$view=New-Object Windows.Forms.TextBox
$view.Multiline=$true; $view.ScrollBars='Both'; $view.Dock='Fill'; $view.ReadOnly=$true
$view.Font=New-Object Drawing.Font('Consolas',11)
$form.Controls.Add($view); $form.Controls.Add($panel)
foreach ($title in 'Refresh','Export JSON') {
    $button=New-Object Windows.Forms.Button
    $button.Text=$title; $button.Width=150; $button.Height=40
    $panel.Controls.Add($button)
}
$panel.Controls[0].Add_Click({$view.Text=(Get-Report)})
$panel.Controls[1].Add_Click({
    $save=New-Object Windows.Forms.SaveFileDialog
    $save.Filter='Diagnostics (*.json)|*.json'; $save.FileName='oneos-diagnostics.json'
    if ($save.ShowDialog() -eq 'OK') { [IO.File]::WriteAllText($save.FileName,$view.Text) }
})
$timer=New-Object Windows.Forms.Timer
$timer.Interval=5000
function Get-UsbState { (Get-CimInstance Win32_PnPEntity -Filter "PNPDeviceID LIKE 'USB%'" | Sort-Object PNPDeviceID | ForEach-Object {$_.PNPDeviceID}) -join ';' }
$script:prior=Get-UsbState
$timer.Add_Tick({
    $current=Get-UsbState
    if ($script:prior -ne $current) { $script:prior=$current; $view.Text=(Get-Report) }
})
$form.Add_Shown({$view.Text=(Get-Report);$timer.Start()})
try { [void]$form.ShowDialog() } finally { $timer.Dispose(); $form.Dispose() }
