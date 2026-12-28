# Notes

## Setup

- Download the submodules:
  ```
  git submodule update --init
  ```
- Install Python 3 (64-bit), no packages are needed.
- Add these files. They belong to Microsoft, so they aren't in the repository. `build_image.py` checks that they are the expected ones.

  | File | Source | SHA256 |
  | - | - | - |
  | `keys\1BL_key.bin` | `XECRYPT_1BL_KEY` in `XeCrypt.py` from [Xbox-360-Crypto](https://github.com/GoobyCorp/Xbox-360-Crypto), as 16 raw bytes | `D59238767D1BDE5B98C35C6BB48A4F5A48FC7E0D2D187A0715B897AA86AF8BC1` |
  | `bootloaders\SB_10375.bin` | XeBuild, from J-Runner with Extras | `EDBA20DEFE5EDD2252B836F91D5E72018C56848DA40381373C7D0FBFB0329304` |
  | `bootloaders\sc_17489.bin` | SC 17489 for slim consoles, also found in the RGLoader 17559 shadowboot image. `SC_17489.bin` from XeBuild is the one for phat consoles. | `370840C7ED1A75919BD4EEA45D1A919FE66D70ABA7F7D8F865C27A7BAF6AB391` |
  | `bootloaders\SD_12611.bin` | XeBuild, from J-Runner with Extras | `3D5E2281F21F22C24D82803EF0E3371AC95DA3565C11DA3088DFD0043CE134CB` |
  | `kernel\hv_17559.bin` | First 0x40000 bytes of the output of xenon-bltool, from `ce_1888.bin` and `xboxupd.bin` | `225D1C6907651126182E8A2CE74D7DF59E7970C0086848114DE20C35268609F5` |
  | `kernel\kernel_17559.bin` | The rest of that output | `E1D1C87DBCBEC01C71C5400CC129A462FA46738D267E29151A91C5354BDF6CB8` |

The DLLs in `lzx` come from Xbox-360-Crypto, see `lzx\LICENSE`.

## Build workflow

- Build the SB, SD, HV and kernel patches, the output files will be in `output`:
  ```
  .\build_patches.ps1
  ```
- Build the shadowboot image, the output file will be in `output\xboxromw2d.bin`:
  ```
  python .\build_image.py
  ```
- Copy the shadowboot image to the console:
  ```
  & "$env:XEDK\bin\win32\xbcp.exe" /y ".\output\xboxromw2d.bin" "xE:\DevShadowBoot"
  ```

## Tested images

Building again from the same commit gives the same image.

| Date | xbox360_xebuild_patches | SHA256 of `xboxromw2d.bin` | Result |
| - | - | - | - |
| 2026-12-28 | `6791c74` | `166B9A2A95A943B23E8D2C500E875426E5EA25AF538FC80F16CA5ABBF2936AFC` | Reaches the dashboard, DashLaunch loads, retail XEXs start |

## License

MIT, see `LICENSE`. The parts of `build_image.py` based on Xbox-360-Crypto and the DLLs in `lzx` use the BSD 3-Clause License, see `lzx\LICENSE`. The `xbox360_xebuild_patches` submodule has its own MIT license.
