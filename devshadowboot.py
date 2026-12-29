"""Builds DevShadowBoot and copies it to the console: xE:\\DevShadowBoot\\DevShadowBoot.xex"""

import os
import subprocess
import sys
from pathlib import Path

SDK = os.environ["XEDK"]
TOOLS = f"{SDK}/bin/win32"

os.chdir(Path(__file__).resolve().parent)

obj = Path("output/DevShadowBoot.obj")
exe = Path("output/DevShadowBoot.exe")

obj.parent.mkdir(exist_ok=True)

try:
    subprocess.run([f"{TOOLS}/cl.exe", "/nologo", "/O1", "/D_XBOX", f"/I{SDK}/include/xbox", "ExShadowBoot/DevShadowBoot/DevShadowBoot.cpp", f"/Fo{obj}", f"/Fe{exe}", "/link", f"/LIBPATH:{SDK}/lib/xbox", "/XEX:NO"], check=True)
    subprocess.run([f"{TOOLS}/imagexex.exe", "/nologo", "/out:output/DevShadowBoot.xex", exe], check=True)

    # /t creates the folder if it doesn't exist
    subprocess.run([f"{TOOLS}/xbcp.exe", "/y", "/t", r"output\DevShadowBoot.xex", r"xE:\DevShadowBoot\DevShadowBoot.xex"], check=True)
except subprocess.CalledProcessError as error:
    sys.exit(f"error: {error}")
finally:
    for file in Path("output").glob("DevShadowBoot.*"):
        if file.suffix != ".xex":
            file.unlink()
