# Notes

## Setup

- Download the submodules:
  ```
  git submodule update --init
  ```
- Install Python 3.10 or later.
- Install the Xbox 360 SDK, to build DevShadowBoot and copy files to the console.
- Install WSL with `gcc` and `make`, to build [xenon-bltool](https://github.com/InvoxiPlayGames/xenon-bltool). It doesn't compile with Visual Studio.
- Add these files. They belong to Microsoft, so they aren't in the repository. ShadowBuilder checks the bootloaders and the key.

  | File | Source | SHA256 |
  | - | - | - |
  | `keys\1blkey.txt` | `XECRYPT_1BL_KEY` in `XeCrypt.py` from [Xbox-360-Crypto](https://github.com/GoobyCorp/Xbox-360-Crypto), as 32 hex digits | |
  | `bootloaders\sb.bin` | `SB_10375.bin` from XeBuild, in J-Runner with Extras | `EDBA20DEFE5EDD2252B836F91D5E72018C56848DA40381373C7D0FBFB0329304` |
  | `bootloaders\sc.bin` | SC 17489 for slim consoles, also found in the RGLoader 17559 shadowboot image. `SC_17489.bin` from XeBuild is the one for phat consoles. | `370840C7ED1A75919BD4EEA45D1A919FE66D70ABA7F7D8F865C27A7BAF6AB391` |
  | `bootloaders\sd.bin` | `SD_12611.bin` from XeBuild, in J-Runner with Extras | `3D5E2281F21F22C24D82803EF0E3371AC95DA3565C11DA3088DFD0043CE134CB` |
  | `bootloaders\ce_1888.bin` | `common` folder of XeBuild, from J-Runner with Extras | `D3AFD03378F4CE503690A8F228C1F02614A080EAADAAE33DDF515FFDDA8620DB` |
  | `bootloaders\xboxupd.bin` | Inside `17559\su20076000_00000000` from XeBuild. It's an STFS package (`PIRS`), any tool that opens those can extract it. | `2F85E912775B12F0740DD86AB518D303C7BA6FE837A05CAD7D951C433376D537` |

## HV and kernel

Microsoft only released the retail 17559 HV and kernel as an update to 1888.

- Apply the update, this only has to be done once:
  ```
  python kernel.py
  ```

| Output | Content |
| - | - |
| `bootloaders\ce_17559.bin` | HV and kernel, decompressed and without patches. Used to build the shadowboot image. CE is the fifth bootloader (5BL) of retail systems, SE is the one of developer systems. |
| `output\hv_17559.bin` | HV, to load in IDA at address 0 |
| `output\xboxkrnl_17559.exe` | Kernel, to load in IDA as a PE file. In `ce_17559.bin` it's laid out like in memory, which IDA doesn't load correctly. |

## Build workflow

- Build the patches and the shadowboot image, and copy it to `xE:\DevShadowBoot` on the default console. The image is also in `output\xboxromw2d.bin`, even if the copy fails:
  ```
  python build.py
  ```

The image is for a console with a retail CPU: the SB is patched because the original one only accepts devkit CPUs. The patched SB doesn't check the signature of the SD, so the signing key from the SDK isn't needed.

## DevShadowBoot

DevShadowBoot starts the shadowboot image from the dev OS. It's part of [ExShadowBoot](https://codeberg.org/hax360/ExShadowBoot).

- Build it and copy it to `xE:\DevShadowBoot` on the default console:
  ```
  python devshadowboot.py
  ```

It loads `xboxromw2d.bin` from its own folder. The dev OS has to be 17489, or RGLoader, which says it's 17559.

## Settings

The shadowboot image keeps its settings in `HDD:\Filesystems\17559\Mobile?.dat`, the dev OS keeps its own in flash. If they get corrupted (480p instead of 1080p for example), delete these files and the settings will be read from flash again.

## Tested images

ShadowBuilder uses random nonces, so the SHA256 changes with every build. The first three images were made by the previous builders, written in Python and then Go (last version in `2a62de6`).

| Date | xbox360_xebuild_patches | SHA256 of `xboxromw2d.bin` | Result |
| - | - | - | - |
| 2026-12-28 | `6791c74` | `166B9A2A95A943B23E8D2C500E875426E5EA25AF538FC80F16CA5ABBF2936AFC` | Reaches the dashboard, DashLaunch loads, retail XEXs start. Compressed with the LZX DLLs from Xbox-360-Crypto, before the switch to lzx-go. |
| 2026-12-28 | `6791c74` | `D00493B015ECFADCCAB102B9A371779B437733055A3CED1B349C4057490C285D` | First image compressed with lzx-go. Reaches the dashboard, but `MobileB.dat` gets corrupted on the second boot, like with the previous image. |
| 2026-12-28 | `6791c74` | `07DC25179717D1818B4906791A7BDADA7B58BB5703ECE0843922A12B740939D7` | Adds a fix for `settings_hdd.S`, which is part of `xbox360_xebuild_patches` since `68b5303` and gives the same image. Settings are kept after several boots and `MobileB.dat` isn't corrupted. DashLaunch loads, unsigned retail XEXs start. |
| 2026-12-29 | `68b5303` | `604780385650F5706EE396F71DEFC53BBF07F5288374E622536E6A950923DCA4` | First image from ShadowBuilder (`a444051`). Reaches the dashboard in 1080p, settings are kept after a reboot. DashLaunch loads, signed and unsigned retail XEXs start. |
| 2026-12-29 | `68b5303` | `F2A66AE9D2C00A0212C87027DEE3B2C830F48DBA037797929960208229E02410` | ShadowBuilder `6fe93a2`, made from the decompressed kernel. The kernel stage is now a CE instead of an SE. Reaches the dashboard in 1080p, also after a second shadowboot. DashLaunch loads, unsigned retail XEXs start. |

## License

MIT, see `LICENSE`. The submodules are separate projects: `xbox360_xebuild_patches` has its own MIT license, `xenon-bltool` is GPL-2.0, `ShadowBuilder` and `ExShadowBoot` don't have one yet.
