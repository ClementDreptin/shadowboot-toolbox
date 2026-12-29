"""Builds the 17559 shadowboot image and copies it to the console: xE:\\DevShadowBoot\\xboxromw2d.bin"""

import os
import subprocess
import sys
from pathlib import Path

PATCHES = "xbox360_xebuild_patches"
SOURCE = f"{PATCHES}/src/KHV/17559"
XBCP = f"{os.environ['XEDK']}/bin/win32/xbcp.exe"

os.chdir(Path(__file__).resolve().parent)

obj = Path("output/patches.o")
patches = Path("output/patches.bin")
image = Path("output/xboxromw2d.bin")

image.parent.mkdir(exist_ok=True)
# Don't leave an old image behind if the build fails
image.unlink(missing_ok=True)

try:
    subprocess.run([Path(PATCHES, "bin/xenon-as.exe"), f"{SOURCE}/khv_17559_shadowboot.S", "-I", f"{PATCHES}/include", "-I", f"{SOURCE}/inc", "-o", obj], check=True)
    subprocess.run([Path(PATCHES, "bin/xenon-objcopy.exe"), "-O", "binary", obj, patches], check=True)

    # ShadowBuilder looks for the bootloaders and keys in the current folder
    # The console has a retail CPU, so it needs a patched SB
    subprocess.run(
        [sys.executable, "-B", "-m", "shadowbuilder", "bootloaders/ce_17559.bin", "--patches", patches, "--patch-sb", "-o", image],
        env={**os.environ, "PYTHONPATH": "ShadowBuilder"},
        check=True,
    )

    # /t creates the folder if it doesn't exist
    subprocess.run([XBCP, "/y", "/t", image, r"xE:\DevShadowBoot\xboxromw2d.bin"], check=True)
except subprocess.CalledProcessError as error:
    sys.exit(f"error: {error}")
finally:
    obj.unlink(missing_ok=True)
    patches.unlink(missing_ok=True)
