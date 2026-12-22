param([switch]$TestIntegration)
# Compile the self-contained WPF launcher with the Windows .NET Framework tools.
$ErrorActionPreference = 'Stop'
$source = Join-Path $PSScriptRoot 'windows'
$deck = Join-Path $PSScriptRoot 'SC-Deck'
$bin = Join-Path $PSScriptRoot 'Build'
New-Item -ItemType Directory -Force -Path $bin | Out-Null
$fx = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319'
$wpf = Join-Path $fx 'WPF'
$assets = @('Missions.json','StrikeCommander.png','changes.bin','moves.bin','Controls.html','Manual.html','History.html','Campaign comparison.html','Campaign shots.csv','1A.INV','1B.INV','10C.INV','12B.INV','14B.INV','15A.INV')
$name = 'Flight Deck.exe'
$flags = @('/nologo','/target:winexe','/platform:anycpu','/optimize+','/codepage:65001',"/win32icon:$source\Badge.ico",
   "/out:$bin\$name","/r:$wpf\PresentationCore.dll","/r:$wpf\PresentationFramework.dll",
   "/r:$wpf\WindowsBase.dll","/r:$fx\System.Xaml.dll","/r:$fx\System.Windows.Forms.dll",
   "/r:$fx\System.Net.Http.dll","/r:$fx\System.Management.dll","/r:$fx\System.Web.Extensions.dll","/resource:$source\Flight.xaml,Flight.xaml")
if (Test-Path -LiteralPath "$bin\Steering\SDL.dll") {
   $fingerprint = (Get-FileHash -LiteralPath "$bin\Steering\SDL.dll" -Algorithm SHA256).Hash
   [IO.File]::WriteAllText("$bin\steering.sha256",$fingerprint)
   $flags += "/resource:$bin\steering.sha256,steering.sha256"
}
$scene=Join-Path $bin 'Scenery\Engine'
if (Test-Path -LiteralPath "$scene\Air.exe") {
    $parts = Get-ChildItem -LiteralPath $scene -File | Sort-Object Name | ForEach-Object { (Get-FileHash -LiteralPath $_.FullName).Hash.ToLowerInvariant()+' '+$_.Name }
    [IO.File]::WriteAllLines("$bin\scenery.sha256",[string[]]$parts)
    $flags += "/resource:$bin\scenery.sha256,scenery.sha256"
}
foreach ($item in $assets) { $flags += "/resource:$deck\$item,$item" }
foreach ($layout in (Get-ChildItem -LiteralPath "$deck\Layouts" -Filter 'SC_Flight_*.vdf' -File)) {
   $flags += "/resource:$($layout.FullName),$($layout.Name)"
}
foreach ($file in 'Scenery','Operations','Practice','Engine','Controller','Steering','Stick','Calibration','ProfileSwitch','SteamShortcuts','SteamArt','SteamIntegration','SteamPanel','Navigation','Updates','Flight') {
   $flags += "$source\$file.cs"
}
if ($TestIntegration) {
   $name='IntegrationTests.exe'
   $flags = @($flags | Where-Object {$_ -notlike '/out:*' -and $_ -ne '/target:winexe'})
   $flags = @('/target:exe','/main:IntegrationTests',"/out:$bin\$name","$PSScriptRoot\tests\Integration.cs") + $flags
}
& (Join-Path $fx 'csc.exe') @flags
if ($LASTEXITCODE -ne 0) { throw "Build failed for $name" }
Write-Output "Built $name"
if ($TestIntegration) { & (Join-Path $bin $name); if ($LASTEXITCODE -ne 0) { throw "Integration checks failed" } }
