# Compile the self-contained WPF launchers with the Windows .NET Framework tools.
$ErrorActionPreference = 'Stop'
$source = Join-Path $PSScriptRoot 'windows'
$deck = Join-Path $PSScriptRoot 'SC-Deck'
$bin = Join-Path $PSScriptRoot 'Build'
New-Item -ItemType Directory -Force -Path $bin | Out-Null
$fx = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319'
$wpf = Join-Path $fx 'WPF'
$assets = @('StrikeCommander.png','changes.bin','moves.bin','Controls.html','Manual.html','Campaign comparison.html','Campaign shots.csv','1A.INV','1B.INV','10C.INV','12B.INV','14B.INV','15A.INV')
foreach ($variant in 'digital','analogue') {
    $folder = Join-Path $source $variant
    $name = if ($variant -eq 'digital') {'Flight Deck.exe'} else {'Flight Deck Analogue.exe'}
    $flags = @('/nologo','/target:winexe','/platform:anycpu','/optimize+',"/win32icon:$source\Badge.ico",
       "/out:$bin\$name","/r:$wpf\PresentationCore.dll","/r:$wpf\PresentationFramework.dll",
       "/r:$wpf\WindowsBase.dll","/r:$fx\System.Xaml.dll","/r:$fx\System.Windows.Forms.dll",
       "/resource:$folder\Flight.xaml,Flight.xaml")
    foreach ($item in $assets) { $flags += "/resource:$deck\$item,$item" }
    $flags += @("$source\Practice.cs","$folder\Engine.cs","$folder\Flight.cs")
    if ($variant -eq 'analogue') { $flags += "$folder\Controller.cs" }
    & (Join-Path $fx 'csc.exe') @flags
    if ($LASTEXITCODE -ne 0) { throw "Build failed for $name" }
    Write-Output "Built $name"
}
