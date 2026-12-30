# SPDX-License-Identifier: GPL-3.0-or-later
# Installs Blender AgX for DaVinci Resolve and After Effects. Started by install.cmd.
# Finds the programs by itself and asks for their folders when it cannot.
#
# With folders given by hand:  install.ps1 -AfterEffects "D:\Adobe After Effects 2027" -Resolve "D:\DaVinci Resolve"
param(
    [string[]]$AfterEffects,   # After Effects folders, searched for when empty
    [string]$Resolve,          # DaVinci Resolve folder, searched for when empty
    [string]$Aces,             # The "ACES Transforms" folder of this Windows user
    [switch]$NoAsk,            # No questions, no waiting at the end
    [string]$Elevated          # For the tool itself: the list of jobs that need administrator rights
)
$ErrorActionPreference = 'Stop'
$version = '@VERSION@'
$files = Join-Path $PSScriptRoot 'files'
$turkish = (Get-UICulture).TwoLetterISOLanguageName -eq 'tr'

# The text in the language of Windows: Turkish or English.
function T($english, $inTurkish) { if ($turkish) { $inTurkish } else { $english } }

function Copy-One($source, $folder) {
    New-Item -ItemType Directory -Force $folder | Out-Null
    $target = Join-Path $folder (Split-Path $source -Leaf)
    if (Test-Path -LiteralPath $target) {
        if ((Get-FileHash -LiteralPath $source).Hash -eq (Get-FileHash -LiteralPath $target).Hash) { return }
        try { Copy-Item -LiteralPath $source $target -Force; return } catch {
            # A file that is in use cannot be overwritten, but it can be renamed.
            Rename-Item -LiteralPath $target ('replaced_{0}.old' -f (Get-Date -Format 'yyyyMMdd_HHmmss'))
        }
    }
    Copy-Item -LiteralPath $source $target
}

function Install-Job($job) {
    foreach ($file in Get-ChildItem -LiteralPath $job.From -File) { Copy-One $file.FullName $job.To }
    Get-ChildItem -LiteralPath $job.To -Filter 'replaced_*.old' | Remove-Item -ErrorAction SilentlyContinue
}

# --- The second copy, with administrator rights: does the jobs on the list and nothing else ---
if ($Elevated) {
    $jobs = Get-Content -LiteralPath $Elevated -Raw -Encoding UTF8 | ConvertFrom-Json
    $errors = foreach ($job in $jobs) { try { Install-Job $job } catch { "$($job.To): $_" } }
    if ($errors) { $errors | Out-File "$Elevated.txt" -Encoding utf8; exit 1 }
    exit 0
}

# --- Recognizing the folders, whichever level of the program was chosen ---
function Get-PluginFolder($folder) {
    foreach ($sub in 'Support Files\Plug-ins', 'Plug-ins', '..\Plug-ins') {
        $p = Join-Path $folder $sub
        if ((Test-Path -LiteralPath $p) -and (Test-Path -LiteralPath (Join-Path $p '..\AfterFX.exe'))) { return (Resolve-Path -LiteralPath $p).ProviderPath }
    }
    if ((Split-Path $folder -Leaf) -eq 'Plug-ins' -and (Test-Path -LiteralPath (Join-Path $folder '..\AfterFX.exe'))) { return $folder.TrimEnd('\') }
}

function Get-LutFolder($folder) {
    if ((Split-Path $folder -Leaf) -eq 'LUT') { return $folder.TrimEnd('\') }
    foreach ($sub in 'Support\LUT', 'LUT') {
        $p = Join-Path $folder $sub
        if (Test-Path -LiteralPath $p) { return (Resolve-Path -LiteralPath $p).ProviderPath }
    }
    # Resolve keeps its LUTs in ProgramData, wherever the program itself is.
    if (Test-Path -LiteralPath (Join-Path $folder 'Resolve.exe')) { return Join-Path $env:ProgramData 'Blackmagic Design\DaVinci Resolve\Support\LUT' }
}

function Find-AfterEffects {
    $found = @()
    foreach ($key in 'HKLM:\SOFTWARE\Adobe\After Effects', 'HKLM:\SOFTWARE\WOW6432Node\Adobe\After Effects') {
        foreach ($v in Get-ChildItem $key -ErrorAction SilentlyContinue) {
            $path = (Get-ItemProperty $v.PSPath).InstallPath
            if ($path) { $found += $path }
        }
    }
    foreach ($drive in [IO.DriveInfo]::GetDrives() | Where-Object { $_.DriveType -eq 'Fixed' -and $_.IsReady }) {
        foreach ($parent in 'Program Files\Adobe', 'Adobe', '') {
            $found += Get-ChildItem -LiteralPath (Join-Path $drive.Name $parent) -Directory -Filter 'Adobe After Effects*' -ErrorAction SilentlyContinue | ForEach-Object FullName
        }
    }
    @($found | Where-Object { $_ } | ForEach-Object { Get-PluginFolder $_ } | Where-Object { $_ } | Sort-Object -Unique)
}

function Find-Resolve {
    $lut = Join-Path $env:ProgramData 'Blackmagic Design\DaVinci Resolve\Support\LUT'
    if (Test-Path -LiteralPath $lut) { return $lut }
    foreach ($drive in [IO.DriveInfo]::GetDrives() | Where-Object { $_.DriveType -eq 'Fixed' -and $_.IsReady }) {
        $p = Join-Path $drive.Name 'Program Files\Blackmagic Design\DaVinci Resolve'
        if (Test-Path -LiteralPath (Join-Path $p 'Resolve.exe')) { return Get-LutFolder $p }
    }
}

# Asks for the folder. Returns nothing when the user refuses, the program is skipped then.
function Request-Folder($name, $hint, [scriptblock]$recognize) {
    if ($NoAsk) { return }
    Add-Type -AssemblyName System.Windows.Forms
    $owner = New-Object Windows.Forms.Form -Property @{ TopMost = $true }
    $text = T "$name was not found.`n`nDo you want to show its folder?`n($hint)`n`nNo: $name is skipped." "$name bulunamadı.`n`nKurulu olduğu klasör gösterilsin mi?`n($hint)`n`nHayır: $name atlanır."
    while ([Windows.Forms.MessageBox]::Show($owner, $text, "Blender AgX $version", 'YesNo', 'Question') -eq 'Yes') {
        $dialog = New-Object Windows.Forms.FolderBrowserDialog -Property @{ Description = (T "Folder of ${name}: $hint" "$name klasörü: $hint"); ShowNewFolderButton = $false }
        if ($dialog.ShowDialog($owner) -ne 'OK') { return }
        $result = & $recognize $dialog.SelectedPath
        if ($result) { return $result }
        $text = T "$name is not in this folder:`n$($dialog.SelectedPath)`n`nChoose another folder?`n($hint)" "Bu klasörde $name yok:`n$($dialog.SelectedPath)`n`nBaşka bir klasör seçilsin mi?`n($hint)"
    }
}

Write-Host "`nBlender AgX $version" -ForegroundColor Cyan
Write-Host (T "Blender's AgX picture for DaVinci Resolve and After Effects`n" "Blender'ın AgX görüntüsü, DaVinci Resolve ve After Effects için`n")

$plugins = if ($AfterEffects) { @($AfterEffects | ForEach-Object { Get-PluginFolder $_ } | Where-Object { $_ }) } else { @(Find-AfterEffects) }
if (-not $plugins) { $plugins = @(Request-Folder 'After Effects' (T 'the one with "Support Files" in it' 'içinde "Support Files" olan klasör') { param($f) Get-PluginFolder $f }) | Where-Object { $_ } }
$lut = if ($Resolve) { Get-LutFolder $Resolve } else { Find-Resolve }
if (-not $lut) { $lut = Request-Folder 'DaVinci Resolve' (T 'the one with "Resolve.exe" in it' 'içinde "Resolve.exe" olan klasör') { param($f) Get-LutFolder $f } }
if (-not $Aces) { $Aces = Join-Path $env:APPDATA 'Blackmagic Design\DaVinci Resolve\Support\ACES Transforms' }

$jobs = @()
foreach ($p in $plugins) { $jobs += [pscustomobject]@{ Kind = 'AfterEffects'; Name = "After Effects"; From = "$files\after_effects"; To = Join-Path $p 'Blender AgX' } }
if ($lut) {
    $jobs += [pscustomobject]@{ Kind = 'Resolve'; Name = 'DaVinci Resolve'; From = "$files\resolve"; To = Join-Path $lut 'Blender AgX' }
    foreach ($kind in 'IDT', 'ODT') { $jobs += [pscustomobject]@{ Kind = 'Resolve'; Name = "DaVinci Resolve ACES $kind"; From = "$files\resolve\ACES Transforms\$kind"; To = Join-Path $Aces $kind } }
}

$admin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
$failed = @()
$later = @()
foreach ($job in $jobs) {
    try { Install-Job $job } catch { if ($admin) { $failed += "$($job.To): $_" } else { $later += $job } }
}
if ($later) {
    Write-Host (T 'Windows will ask for administrator rights to write into the program folder...' 'Program klasörüne yazmak için Windows yönetici izni soracak...')
    # The administrator does not see network and cloud drives, so the files go to a temporary folder first.
    $temp = Join-Path $env:TEMP ('blender_agx_' + [guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory $temp | Out-Null
    Copy-Item -LiteralPath $PSCommandPath "$temp\install.ps1"
    $n = 0
    $list = foreach ($job in $later) {
        $n++
        New-Item -ItemType Directory "$temp\$n" | Out-Null
        Get-ChildItem -LiteralPath $job.From -File | Copy-Item -Destination "$temp\$n"
        [pscustomobject]@{ Kind = $job.Kind; From = "$temp\$n"; To = $job.To }
    }
    ConvertTo-Json @($list) | Out-File -LiteralPath "$temp\jobs.json" -Encoding utf8
    try {
        $p = Start-Process powershell -Verb RunAs -WindowStyle Hidden -Wait -PassThru -ArgumentList '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$temp\install.ps1`"", '-Elevated', "`"$temp\jobs.json`""
        if ($p.ExitCode -ne 0) { $failed += if (Test-Path "$temp\jobs.json.txt") { Get-Content "$temp\jobs.json.txt" -Encoding UTF8 } else { (T "Error code $($p.ExitCode)" "Hata kodu $($p.ExitCode)") } }
    } catch { $failed += (T 'No administrator rights, not installed: ' 'Yönetici izni verilmedi, kurulamayan yer: ') + (($later | ForEach-Object To) -join ', ') }
    Remove-Item -LiteralPath $temp -Recurse -ErrorAction SilentlyContinue
}

foreach ($job in $jobs) {
    $ok = -not (Get-ChildItem -LiteralPath $job.From -File | Where-Object {
        $t = Join-Path $job.To $_.Name
        -not (Test-Path -LiteralPath $t) -or (Get-FileHash -LiteralPath $t).Hash -ne (Get-FileHash -LiteralPath $_.FullName).Hash })
    if (-not $ok -and -not $failed) { $failed += (T "$($job.To): files are missing" "$($job.To): dosyalar yerinde değil") }
    Write-Host ("  {0}  {1}" -f $(if ($ok) { T 'Installed ' 'Kuruldu   ' } else { T 'FAILED    ' 'KURULAMADI' }), $job.Name) -ForegroundColor $(if ($ok) { 'Green' } else { 'Red' })
    Write-Host "              $($job.To)" -ForegroundColor DarkGray
}
if (-not $plugins) { Write-Host (T '  Skipped     After Effects' '  Atlandı     After Effects') -ForegroundColor Yellow }
if (-not $lut) { Write-Host (T '  Skipped     DaVinci Resolve' '  Atlandı     DaVinci Resolve') -ForegroundColor Yellow }
$failed | ForEach-Object { Write-Host "`n$_" -ForegroundColor Red }
if ($jobs) { Write-Host (T "`nRestart After Effects or Resolve if they are open." "`nAçık olan After Effects ya da DaVinci yeniden başlatılınca yeni sürüm görünür.") }
if (-not $NoAsk) { Read-Host (T "`nPress Enter to close" "`nKapatmak için Enter") | Out-Null }
exit $(if ($failed) { 1 } else { 0 })
