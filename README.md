# Xbox 360 shadowboot toolbox

Collection of existing tools to build a shadowboot image that starts the retail 17559 kernel, with freeboot patches, on an Xbox 360 running the developer OS or the retail OS. The system files are loaded from the hard drive, so nothing is written to the NAND.

## Requirements

**On the console**

- One of these consoles:
  - A devkit running the 17489 developer OS
  - A retail console running the 17489 developer OS with RGLoader or XDKBuild
  - A retail console running the 17559 retail OS, with freeboot patches (RGH or JTAG)
- XBDM, to copy the files from the PC. Without it, the scripts stop at the copy, but the files are in `output` and you can copy them yourself.
- A hard drive

**On the PC**

- Windows, with Python 3.10 or later
- The Xbox 360 SDK, with your console set as the default one in Xbox 360 Neighborhood
- Visual Studio, with the "Desktop development with C++" workload and the "C++ Clang tools for Windows" component

## Setup

### 1. Get the code

```
git clone --recurse-submodules https://github.com/ClementDreptin/shadowboot-toolbox
```

If you already cloned it without the submodules, run `git submodule update --init`.

### 2. Add the bootloaders and the key

These files belong to Microsoft, so they aren't included. The bootloaders must be decrypted and unpatched.

| File | What it is |
| - | - |
| `bootloaders\sb.bin` | SB (2BL) 10375 |
| `bootloaders\sc.bin` | SC (3BL), any version |
| `bootloaders\sd.bin` | SD (4BL) 12611 |
| `bootloaders\ce_1888.bin` | CE (5BL) 1888 |
| `bootloaders\xboxupd.bin` | 17559 system update file inside the STFS package `su20076000_00000000` (downloadable on Microsoft's website) |
| `keys\1blkey.txt` | The 1BL key as 32 hex digits |
| `keys\SB_priv.bin` | The Xbox 360 SDK's signing key, only required for devkits |

### 3. Copy the system files to the console

Extract the system files from a 16 MB NAND image of a console running the 17559 retail OS, with or without freeboot patches:

```
python filesystem.py path\to\nand.bin
```

Then copy the files from `output\filesystem` to `HDD:\Filesystems\17559` on the console.

DashLaunch is optional, unsigned games and homebrew start without it. To use it, you need two more files in `HDD:\Filesystems\17559`: `lhelper.xex`, and a `launch.xex` patched to work from the hard drive. The official `launch.xex` only works from the NAND.

> [!WARNING]
> If the NAND image has freeboot patches, `output\filesystem` contains the official `launch.xex`. Don't replace your patched one with it.

## Usage

Run these from the root of the repository, with the console turned on:

1. Build `ce_17559.bin` from `ce_1888.bin` and `xboxupd.bin`. You only need to do this once.
   ```
   python kernel.py
   ```
2. Build the programs that start the image, and copy them to the console. You only need to do this once.
   ```
   python exshadowboot.py
   ```
3. Build the shadowboot image and copy it to the console. Do this again whenever the patches change.
   ```
   python build.py
   ```
   On real devkit hardware, add `--devkit`. Don't use it on a retail console, even if it runs the developer OS with RGLoader or XDKBuild.
4. On the console, start the program for the OS it's running. Both are in `xE:\ExShadowBoot` (same as `HDD:\DEVKIT\ExShadowBoot`). The console goes to the retail dashboard.
   - Developer OS: `DevShadowBoot.xex`
   - Retail OS: `ExShadowBoot.xex`, which needs `HvxShadowBoot.bin` next to it

The scripts also leave everything they build in `output`. `hv_17559.bin` and `xboxkrnl_17559.exe` are only there to be opened in a disassembler if needed.

## Custom patches

Add your patches to `patches\main.S`, before the last line. You can write them in other files in `patches`, and include them there. You can also include the optional patches from `xbox360_xebuild_patches\src\KHV\17559`.

To rebuild your patches, run `python build.py` again.

## Troubleshooting

| Problem | Solution |
| - | - |
| The console shows E79 | The system files are missing from `HDD:\Filesystems\17559`, or incomplete |
| DashLaunch doesn't load | `launch.xex` is missing, or it's the official version |

## Credits

- [xenon-bltool](https://github.com/InvoxiPlayGames/xenon-bltool): Builds `ce_17559.bin` from the base CE and the update.
- [xbox360_xebuild_patches](https://github.com/mitchellwaite/xbox360_xebuild_patches): The HV and kernel patches.
- [FreeMyXe](https://github.com/FreeMyXe/FreeMyXe): The idea behind the patch that starts unsigned games without DashLaunch.
- [build360](https://github.com/kmx360/build360): `filesystem.py` is based on it.
- [ShadowBuilder](https://github.com/mitchellwaite/ShadowBuilder): Builds the shadowboot image from `ce_17559.bin` and the patches.
- [ExShadowBoot](https://codeberg.org/hax360/ExShadowBoot): Runs the shadowboot image on the console for testing.

## License

MIT, see `LICENSE`, except for `filesystem.py`, which is under GPL 2.0, see `LICENSE-GPL-2.0`. The submodules are separate projects with their own licenses. ShadowBuilder and ExShadowBoot don't have one yet.
