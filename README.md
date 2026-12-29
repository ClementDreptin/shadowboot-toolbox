# Xbox 360 shadowboot toolbox

Scripts to build a shadowboot image that starts the retail 17559 kernel, with freeboot patches, on a retail Xbox 360 running the developer OS. The system files are loaded from the hard drive, so nothing is written to the NAND.

## Requirements

**On the console**

- A retail console running the 17489 developer OS, or RGLoader
- A hard drive

**On the PC**

- Windows, with Python 3.10 or later
- The Xbox 360 SDK, with your console set as the default one in Xbox 360 Neighborhood
- WSL, with `gcc` and `make`

## Setup

### 1. Get the code

```
git clone --recurse-submodules <url>
```

If you already cloned it without the submodules, run `git submodule update --init`.

### 2. Add the bootloaders and the key

These files belong to Microsoft, so they aren't included. The bootloaders are in the `xeBuild` folder of [J-Runner with Extras](https://github.com/Octal450/J-Runner-with-Extras), copy and rename them.

| File | Where to find it | SHA256 |
| - | - | - |
| `bootloaders\sb.bin` | `common\SB_10375.bin` | `EDBA20DEFE5EDD2252B836F91D5E72018C56848DA40381373C7D0FBFB0329304` |
| `bootloaders\sc.bin` | `XDKbuild\trinity.bin` | `370840C7ED1A75919BD4EEA45D1A919FE66D70ABA7F7D8F865C27A7BAF6AB391` |
| `bootloaders\sd.bin` | `common\SD_12611.bin` | `3D5E2281F21F22C24D82803EF0E3371AC95DA3565C11DA3088DFD0043CE134CB` |
| `bootloaders\ce_1888.bin` | `common\ce_1888.bin` | `D3AFD03378F4CE503690A8F228C1F02614A080EAADAAE33DDF515FFDDA8620DB` |
| `bootloaders\xboxupd.bin` | Inside `17559\su20076000_00000000`, which any tool that opens STFS packages can extract | `2F85E912775B12F0740DD86AB518D303C7BA6FE837A05CAD7D951C433376D537` |
| `keys\1blkey.txt` | The 1BL key as 32 hex digits, `XECRYPT_1BL_KEY` in `XeCrypt.py` from [Xbox-360-Crypto](https://github.com/GoobyCorp/Xbox-360-Crypto) | |

### 3. Copy the system files to the console

Copy the system files of a retail 17559 console, for example extracted from a freeboot NAND image, to `HDD:\Filesystems\17559`. The names of the update files have to end with `1`, like `aac.xexp1` and `xenonclatin.xttp1`.

To start unsigned games and homebrew, you also need DashLaunch in that folder: `lhelper.xex`, and a `launch.xex` patched to work from the hard drive. The official `launch.xex` only works from the NAND.

## Usage

Run these from the root of the repository, with the console turned on:

1. Build the kernel. You only need to do this once.
   ```
   python kernel.py
   ```
2. Build DevShadowBoot, the program that starts the image, and copy it to the console. You only need to do this once.
   ```
   python devshadowboot.py
   ```
3. Build the shadowboot image and copy it to the console. Do this again whenever the patches change.
   ```
   python build.py
   ```
4. On the console, start `HDD:\DevShadowBoot\DevShadowBoot.xex`. The console goes to the retail dashboard.

To go back to the developer OS, restart the console.

The scripts also leave everything they build in `output`. `hv_17559.bin` and `xboxkrnl_17559.exe` are only there to be opened in a disassembler.

## Troubleshooting

| Problem | Solution |
| - | - |
| The console shows E79 | The system files are missing from `HDD:\Filesystems\17559`, or incomplete |
| The resolution or other settings are wrong | Delete `Mobile?.dat` from `HDD:\Filesystems\17559`, the settings are then read from the NAND again |
| Unsigned games and homebrew don't start | `launch.xex` is missing, or it's the official version |

## Credits

- [xbox360_xebuild_patches](https://github.com/mitchellwaite/xbox360_xebuild_patches) and [ShadowBuilder](https://github.com/mitchellwaite/ShadowBuilder) by mitchellwaite
- [ExShadowBoot](https://codeberg.org/hax360/ExShadowBoot) by hax360, which includes DevShadowBoot
- [xenon-bltool](https://github.com/InvoxiPlayGames/xenon-bltool) by InvoxiPlayGames

## License

MIT, see `LICENSE`. The submodules are separate projects with their own licenses. ShadowBuilder and ExShadowBoot don't have one yet.
