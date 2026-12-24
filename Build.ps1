param([switch]$TestIntegration,[switch]$TestRumble)
# Compile the self-contained WPF launcher with the Windows .NET Framework tools.
$ErrorActionPreference = 'Stop'
$source = Join-Path $PSScriptRoot 'windows'
$deck = Join-Path $PSScriptRoot 'SC-Deck'
$bin = Join-Path $PSScriptRoot 'Build'
New-Item -ItemType Directory -Force -Path $bin | Out-Null
$fx = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319'
$wpf = Join-Path $fx 'WPF'
$assets = @('Missions.json','StrikeCommander.png','changes.bin','moves.bin','Controls.html','CD.html','Manual.html','History.html','Designer.jpg','Routes.jpg','Campaign comparison.html','Campaign shots.csv','1A.INV','1B.INV','10C.INV','12B.INV','14B.INV','15A.INV')
$name = 'Flight Deck.exe'
$library = Join-Path $bin 'Library'
New-Item -ItemType Directory -Path $library -Force | Out-Null
foreach ($image in 'header.png','hero.jpg','portrait.png','logo.png','icon.png') {
    Copy-Item -LiteralPath (Join-Path $deck "Library/flight-$image") -Destination $library -Force
}
$flags = @('/nologo','/target:winexe','/platform:anycpu','/optimize+','/codepage:65001',"/win32icon:$source\Badge.ico",
   "/out:$bin\$name","/r:$wpf\PresentationCore.dll","/r:$wpf\PresentationFramework.dll",
   "/r:$wpf\WindowsBase.dll","/r:$fx\System.Xaml.dll","/r:$fx\System.Windows.Forms.dll",
   "/r:$fx\System.Net.Http.dll","/r:$fx\System.Management.dll","/r:$fx\System.Web.Extensions.dll","/r:$fx\System.IO.Compression.dll","/r:$fx\System.IO.Compression.FileSystem.dll","/resource:$source\Extreme.map,Extreme.map","/resource:$source\Sunset.jpg,Sunset.jpg","/resource:$source\Flight.xaml,Flight.xaml")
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
$studio = Join-Path $PSScriptRoot 'studio'
foreach ($asset in 'index.html','studio.css','studio.js','cinema.css','cinema.js','music.js','music.css','score.js','media.js','theatre.js','player.js','munt.wasm','opl.wasm','maps.css','maps.js','objects.css','objects.js','workshop.css','workshop.js','designer.js','designer.css','compiler.js','radio.js','inbound.js','brief-view.js','brief-view.css','campaign.js','campaigns.js','campaigns.css','squadron.js','stats.json') {
   $flags += "/resource:$studio\$asset,Studio/$asset"
}
$flags += "/resource:$studio\Ridge Patrol.json,Studio/ridge.json"
$flags += "/resource:$studio\Silent Relay II.json,Studio/relay.json"
$flags += "/resource:$PSScriptRoot\site\mark.svg,Studio/mark.svg"
foreach ($file in (Get-ChildItem -LiteralPath "$PSScriptRoot\docs\assets\fonts" -Filter "*.woff2")) {
   $flags += "/resource:$($file.FullName),Studio/fonts/$($file.Name)"
}
foreach ($file in 'Studio','ExportTools','StudioMedia','StudioFlight','StudioScenario','StudioRadio','Scenery','Operations','Practice','Bonus','OriginalCD','Extreme','Devices','Engine','Controller','Steering','Stick','Calibration','ProfileSwitch','SteamShortcuts','SteamArt','SteamIntegration','SteamPanel','Navigation','Updates','Couch','Neo','NeoPane','Flight') {
   $flags += "$source\$file.cs"
}
& py -3 tools/fixer.py --report
if ($LASTEXITCODE -ne 0) { throw "Could not embed the diagnostic viewer" }
$flags += @("$source\RumbleLab.cs","/resource:$source\RumbleLab.xaml,rumble-ui","/resource:$PSScriptRoot\support\pulses.csv,pulses","$source\Diagnostics.cs","/resource:$bin\Fixer\report.html,fixer-report")
if ($TestIntegration) {
   $name='IntegrationTests.exe'
   $flags = @($flags | Where-Object {$_ -notlike '/out:*' -and $_ -ne '/target:winexe'})
   $flags = @('/target:exe','/main:IntegrationTests',"/out:$bin\$name","$PSScriptRoot\tests\Integration.cs") + $flags
}
if ($TestRumble) {
   $name='RumbleTests.exe'
   $flags = @($flags | Where-Object {$_ -notlike '/out:*' -and $_ -ne '/target:winexe'})
   $flags = @('/target:exe','/main:RumbleChecks',"/out:$bin\$name","$PSScriptRoot\tests\RumbleLab.cs") + $flags
}
& (Join-Path $fx 'csc.exe') @flags
if ($LASTEXITCODE -ne 0) { throw "Build failed for $name" }
Write-Output "Built $name"
if ($TestRumble) { & (Join-Path $bin $name); if ($LASTEXITCODE -ne 0) { throw "Rumble checks failed" } }
if ($TestIntegration) { & (Join-Path $bin $name); if ($LASTEXITCODE -ne 0) { throw "Integration checks failed" } }
