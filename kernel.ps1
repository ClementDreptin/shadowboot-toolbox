# Builds the retail 17559 HV and kernel from the 1888 ones and Microsoft's update
#
# Output:
#   bootloaders\ce_17559.bin    HV and kernel, used by build.ps1
#   output\hv_17559.bin         HV, to load in IDA at address 0
#   output\xboxkrnl_17559.exe   kernel, to load in IDA as a PE file

$ErrorActionPreference = 'Stop'

$hash = '951EF69619FB0C6940480C245B999A014F9310E1D723F2A4FD6F83A77298F41C'
$hvSize = 0x40000

function Invoke-Tool([string]$Tool, [string[]]$Arguments) {
    & $Tool @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Tool failed" }
}

# The kernel is laid out like in memory, move its sections to where a PE file has them
function ConvertTo-PeFile([byte[]]$Memory) {
    $pe = [BitConverter]::ToInt32($Memory, 0x3C)
    $sectionCount = [BitConverter]::ToUInt16($Memory, $pe + 6)
    $firstSection = $pe + 24 + [BitConverter]::ToUInt16($Memory, $pe + 20)
    $headersSize = [BitConverter]::ToInt32($Memory, $pe + 84)

    $file = New-Object IO.MemoryStream
    $file.Write($Memory, 0, $headersSize)
    for ($i = 0; $i -lt $sectionCount; $i++) {
        $section = $firstSection + 40 * $i
        $address = [BitConverter]::ToInt32($Memory, $section + 12)
        $size = [BitConverter]::ToInt32($Memory, $section + 16)
        $file.Position = [BitConverter]::ToInt32($Memory, $section + 20)
        $file.Write($Memory, $address, $size)
    }
    , $file.ToArray()
}

Push-Location $PSScriptRoot
try {
    New-Item -ItemType Directory -Force output | Out-Null

    # xenon-bltool doesn't compile with Visual Studio
    Invoke-Tool 'wsl' 'make', '-s', '-C', 'xenon-bltool', 'CFLAGS=-w', 'TARGET=../output/xenon-bltool'
    Invoke-Tool 'wsl' './output/xenon-bltool', 'xboxupd', 'bootloaders/xboxupd.bin', 'bootloaders/ce_1888.bin', 'output/ce_17559.bin'
    if ((Get-FileHash 'output\ce_17559.bin').Hash -ne $hash) { throw "ce_17559.bin isn't the expected file" }

    $ce = [IO.File]::ReadAllBytes("$PSScriptRoot\output\ce_17559.bin")
    $hv = New-Object byte[] $hvSize
    $kernel = New-Object byte[] ($ce.Length - $hvSize)
    [Array]::Copy($ce, 0, $hv, 0, $hv.Length)
    [Array]::Copy($ce, $hvSize, $kernel, 0, $kernel.Length)
    [IO.File]::WriteAllBytes("$PSScriptRoot\output\hv_17559.bin", $hv)
    [IO.File]::WriteAllBytes("$PSScriptRoot\output\xboxkrnl_17559.exe", (ConvertTo-PeFile $kernel))

    Move-Item -Force 'output\ce_17559.bin' 'bootloaders\ce_17559.bin'
} finally {
    Remove-Item 'output\xenon-bltool', 'output\ce_17559.bin' -ErrorAction Ignore
    Pop-Location
}
