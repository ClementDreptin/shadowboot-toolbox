# Builds the 17559 shadowboot image: output\xboxromw2d.bin
#
# -Copy also copies it to the console

param([switch]$Copy)

$ErrorActionPreference = 'Stop'

$patches = 'xbox360_xebuild_patches'
$source = "$patches\src\KHV\17559"
$image = 'output\xboxromw2d.bin'

function Invoke-Tool([string]$Tool, [string[]]$Arguments) {
    & $Tool @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Tool failed" }
}

Push-Location $PSScriptRoot
$oldPythonPath = $env:PYTHONPATH
try {
    New-Item -ItemType Directory -Force output | Out-Null
    # Don't leave an old image behind if the build fails
    if (Test-Path $image) { Remove-Item $image }

    Invoke-Tool "$patches\bin\xenon-as.exe" "$source\khv_17559_shadowboot.S", '-I', "$patches\include", '-I', "$source\inc", '-o', 'output\patches.o'
    Invoke-Tool "$patches\bin\xenon-objcopy.exe" '-O', 'binary', 'output\patches.o', 'output\patches.bin'

    # ShadowBuilder looks for the bootloaders and keys in the current folder
    $env:PYTHONPATH = 'ShadowBuilder'
    # The console has a retail CPU, so it needs a patched SB
    Invoke-Tool 'python' '-B', '-m', 'shadowbuilder', 'kernel\CE_17559_decompressed.bin', '--patches', 'output\patches.bin', '--patch-sb', '-o', $image

    if ($Copy) {
        Invoke-Tool "$env:XEDK\bin\win32\xbcp.exe" '/y', $image, 'xE:\DevShadowBoot'
    }
} finally {
    $env:PYTHONPATH = $oldPythonPath
    Pop-Location
}
