# Notes

## Setup

- Download the submodules:
  ```
  git submodule update --init
  ```
- Install [Go](https://go.dev/dl/) 1.25.4 or later. The first build downloads [lzx-go](https://github.com/kukrimate/lzx-go), which does the LZX compression.
- Add these files. They belong to Microsoft, so they aren't in the repository. The build checks that they are the expected ones.

  | File | Source | SHA256 |
  | - | - | - |
  | `keys\1BL_key.bin` | `XECRYPT_1BL_KEY` in `XeCrypt.py` from [Xbox-360-Crypto](https://github.com/GoobyCorp/Xbox-360-Crypto), as 16 raw bytes | `D59238767D1BDE5B98C35C6BB48A4F5A48FC7E0D2D187A0715B897AA86AF8BC1` |
  | `bootloaders\SB_10375.bin` | XeBuild, from J-Runner with Extras | `EDBA20DEFE5EDD2252B836F91D5E72018C56848DA40381373C7D0FBFB0329304` |
  | `bootloaders\sc_17489.bin` | SC 17489 for slim consoles, also found in the RGLoader 17559 shadowboot image. `SC_17489.bin` from XeBuild is the one for phat consoles. | `370840C7ED1A75919BD4EEA45D1A919FE66D70ABA7F7D8F865C27A7BAF6AB391` |
  | `bootloaders\SD_12611.bin` | XeBuild, from J-Runner with Extras | `3D5E2281F21F22C24D82803EF0E3371AC95DA3565C11DA3088DFD0043CE134CB` |
  | `kernel\hv_17559.bin` | First 0x40000 bytes of the output of xenon-bltool, from `ce_1888.bin` and `xboxupd.bin` | `225D1C6907651126182E8A2CE74D7DF59E7970C0086848114DE20C35268609F5` |
  | `kernel\kernel_17559.bin` | The rest of that output | `E1D1C87DBCBEC01C71C5400CC129A462FA46738D267E29151A91C5354BDF6CB8` |

## Build workflow

- Build the patches and the shadowboot image, the output file will be in `output\xboxromw2d.bin`:
  ```
  go run .
  ```
- Copy the shadowboot image to the console:
  ```
  & "$env:XEDK\bin\win32\xbcp.exe" /y ".\output\xboxromw2d.bin" "xE:\DevShadowBoot"
  ```

## Settings

The shadowboot image keeps its settings in `HDD:\Filesystems\17559\Mobile?.dat`, the dev OS keeps its own in flash. If they get corrupted (480p instead of 1080p for example), delete these files and the settings will be read from flash again.

`patches\settings_hdd_fix.S` changes one instruction of a patch from `xbox360_xebuild_patches`. After updating the submodule, check that its address is still right. If upstream has fixed the bug, remove this patch.

## Tested images

Building again from the same commit gives the same image.

| Date | xbox360_xebuild_patches | SHA256 of `xboxromw2d.bin` | Result |
| - | - | - | - |
| 2026-12-28 | `6791c74` | `166B9A2A95A943B23E8D2C500E875426E5EA25AF538FC80F16CA5ABBF2936AFC` | Reaches the dashboard, DashLaunch loads, retail XEXs start. Compressed with the LZX DLLs from Xbox-360-Crypto, before the switch to lzx-go. |
| 2026-12-28 | `6791c74` | `D00493B015ECFADCCAB102B9A371779B437733055A3CED1B349C4057490C285D` | First image compressed with lzx-go. Reaches the dashboard, but `MobileB.dat` gets corrupted on the second boot, like with the previous image. |
| 2026-12-28 | `6791c74` | `07DC25179717D1818B4906791A7BDADA7B58BB5703ECE0843922A12B740939D7` | Adds `patches\settings_hdd_fix.S`. Settings are kept after several boots and `MobileB.dat` isn't corrupted. DashLaunch loads, unsigned retail XEXs start. |

## License

The code in this repository is MIT, see `LICENSE`. Two exceptions:

- The parts of `image.go` based on Xbox-360-Crypto use the BSD 3-Clause License, see `LICENSE.Xbox-360-Crypto`.
- The `xbox360_xebuild_patches` submodule has its own MIT license.

lzx-go is GPL-2.0-only and gets linked into the program, so a compiled executable can only be shared under the GPL-2.0, with its source code.
