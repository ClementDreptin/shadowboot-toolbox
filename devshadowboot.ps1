# Builds DevShadowBoot and copies it to the console: xE:\DevShadowBoot\DevShadowBoot.xex

$ErrorActionPreference = 'Stop'

$sdk = $env:XEDK
$tools = "$sdk\bin\win32"

function Invoke-Tool([string]$Tool, [string[]]$Arguments) {
    & $Tool @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Tool failed" }
}

Push-Location $PSScriptRoot
try {
    New-Item -ItemType Directory -Force output | Out-Null

    Invoke-Tool "$tools\cl.exe" '/nologo', '/O1', '/D_XBOX', "/I$sdk\include\xbox", 'ExShadowBoot\DevShadowBoot\DevShadowBoot.cpp', '/Fooutput\DevShadowBoot.obj', '/Feoutput\DevShadowBoot.exe', '/link', "/LIBPATH:$sdk\lib\xbox", '/XEX:NO'
    Invoke-Tool "$tools\imagexex.exe" '/nologo', '/out:output\DevShadowBoot.xex', 'output\DevShadowBoot.exe'

    # /t creates the folder if it doesn't exist
    Invoke-Tool "$tools\xbcp.exe" '/y', '/t', 'output\DevShadowBoot.xex', 'xE:\DevShadowBoot'
} finally {
    Remove-Item 'output\DevShadowBoot.*' -Exclude '*.xex' -ErrorAction Ignore
    Pop-Location
}
