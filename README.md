# Xbox 360 shadowboot toolbox

Collection of existing tools to build a shadowboot image that starts the retail 17559 kernel, with freeboot patches, on a retail Xbox 360 running the developer OS. The system files are loaded from the hard drive, so nothing is written to the NAND.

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

These files belong to Microsoft, so they aren't included. The bootloaders must be decrypted and unpatched.

| File | What it is |
| - | - |
| `bootloaders\sb.bin` | SB (2BL) 10375 |
| `bootloaders\sc.bin` | SC (3BL), any version |
| `bootloaders\sd.bin` | SD (4BL) 12611 |
| `bootloaders\ce_1888.bin` | CE (5BL) 1888 |
| `bootloaders\xboxupd.bin` | 17559 system update file inside the STFS package `su20076000_00000000` (downloadable on Microsoft's website) |
| `keys\1blkey.txt` | The 1BL key as 32 hex digits |

### 3. Copy the system files to the console

Copy the system files of a retail 17559 console, for example extracted from a freeboot NAND image, to `HDD:\Filesystems\17559`.

> [!IMPORTANT]
> If the update files end with 2 (like `aac.xexp2` or `xenonclatin.xttp2`), rename them to end with 1.

To start unsigned games and homebrew, you also need DashLaunch in that folder: `lhelper.xex`, and a `launch.xex` patched to work from the hard drive. The official `launch.xex` only works from the NAND.

## Usage

Run these from the root of the repository, with the console turned on:

1. Build `ce_17559.bin` from `ce_1888.bin` and `xboxupd.bin`. You only need to do this once.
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
4. On the console, start `xE:\DevShadowBoot\DevShadowBoot.xex` (same as `HDD:\DEVKIT\DevShadowBoot\DevShadowBoot.xex`). The console goes to the retail dashboard.

The scripts also leave everything they build in `output`. `hv_17559.bin` and `xboxkrnl_17559.exe` are only there to be opened in a disassembler if needed.

## Troubleshooting

| Problem | Solution |
| - | - |
| The console shows E79 | The system files are missing from `HDD:\Filesystems\17559`, or incomplete |
| Unsigned games and homebrew don't start | `launch.xex` is missing, or it's the official version |

## Credits

- [xenon-bltool](https://github.com/InvoxiPlayGames/xenon-bltool): Builds `ce_17559.bin` from the base CE and the update.
- [xbox360_xebuild_patches](https://github.com/mitchellwaite/xbox360_xebuild_patches): The HV and kernel patches.
- [ShadowBuilder](https://github.com/mitchellwaite/ShadowBuilder): Builds the shadowboot image from `ce_17559.bin` and the patches.
- [ExShadowBoot](https://codeberg.org/hax360/ExShadowBoot): Runs the shadowboot image on the console for testing.

## License

MIT, see `LICENSE`. The submodules are separate projects with their own licenses. ShadowBuilder and ExShadowBoot don't have one yet.
