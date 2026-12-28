# Builds the patches for 17559 shadowboot images (files on the HDD).
# Output: patches_sb_10375.bin, patches_sd_12611.bin and patches_17559.bin (HV and kernel) in output

$ErrorActionPreference = 'Stop'

$repo = Join-Path $PSScriptRoot 'xbox360_xebuild_patches'
$outputDir = Join-Path $PSScriptRoot 'output'

$patches = [ordered]@{
    'patches_sb_10375.bin' = 'src\2BL\10375\sb_shadowboot.S'
    'patches_sd_12611.bin' = 'src\4BL\12611\sd_shadowboot.S'
    'patches_17559.bin'    = 'src\KHV\17559\khv_17559_shadowboot.S'
}

New-Item -ItemType Directory -Force $outputDir | Out-Null

# Don't leave old files behind if the build fails
foreach ($name in $patches.Keys) {
    Remove-Item (Join-Path $outputDir $name) -Force -ErrorAction Ignore
}

foreach ($name in $patches.Keys) {
    $source = Join-Path $repo $patches[$name]
    $output = Join-Path $outputDir $name
    $object = "$output.o"

    try {
        & "$repo\bin\xenon-as.exe" $source -I "$repo\include" -I "$(Split-Path $source)\inc" -o $object
        if ($LASTEXITCODE -ne 0) { throw "xenon-as failed on $source with exit code $LASTEXITCODE" }

        & "$repo\bin\xenon-objcopy.exe" -O binary $object $output
        if ($LASTEXITCODE -ne 0) { throw "xenon-objcopy failed on $source with exit code $LASTEXITCODE" }
    }
    finally {
        Remove-Item $object -Force -ErrorAction Ignore
    }

    "Built $output"
    "  Size:   $((Get-Item $output).Length) bytes"
    "  SHA256: $((Get-FileHash $output -Algorithm SHA256).Hash)"
}
