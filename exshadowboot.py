"""Builds the programs that start the shadowboot image and copies them to the console: xE:\\ExShadowBoot

Output:
  output/DevShadowBoot.xex    for the developer OS
  output/ExShadowBoot.xex     for the retail OS
  output/HvxShadowBoot.bin    HV code, loaded by ExShadowBoot.xex
"""

import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

SDK = os.environ["XEDK"]
TOOLS = f"{SDK}/bin/win32"
BINUTILS = Path("xbox360_xebuild_patches/bin")


def build_xex(name, temp):
    sources = Path("ExShadowBoot", name).glob("*.cpp")
    exe = f"{temp}/{name}.exe"
    subprocess.run([f"{TOOLS}/cl.exe", "/nologo", "/O1", "/D_XBOX", f"/I{SDK}/include/xbox", *sources, f"/Fo{temp}/", f"/Fe{exe}", "/link", f"/LIBPATH:{SDK}/lib/xbox", "/XEX:NO"], check=True)
    subprocess.run([f"{TOOLS}/imagexex.exe", "/nologo", f"/out:output/{name}.xex", exe], check=True)


os.chdir(Path(__file__).resolve().parent)

Path("output").mkdir(exist_ok=True)

try:
    with TemporaryDirectory() as temp:
        build_xex("DevShadowBoot", temp)
        build_xex("ExShadowBoot", temp)

        obj = f"{temp}/HvxShadowBoot.o"
        subprocess.run([BINUTILS / "xenon-as.exe", "ExShadowBoot/HvxShadowBoot.asm", "-o", obj], check=True)
        subprocess.run([BINUTILS / "xenon-objcopy.exe", "-O", "binary", obj, "output/HvxShadowBoot.bin"], check=True)

    for file in ("DevShadowBoot.xex", "ExShadowBoot.xex", "HvxShadowBoot.bin"):
        # /t creates the folder if it doesn't exist
        subprocess.run([f"{TOOLS}/xbcp.exe", "/y", "/t", rf"output\{file}", rf"xE:\ExShadowBoot\{file}"], check=True)
except subprocess.CalledProcessError as error:
    sys.exit(f"error: {error}")
