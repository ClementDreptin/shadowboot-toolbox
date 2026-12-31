"""Builds the retail 17559 HV and kernel from the 1888 ones and Microsoft's update

Output:
  output/xenon-bltool.exe     applies the update, only compiled if it isn't there
  output/ce_17559.bin         HV and kernel, used by build.py
  output/hv_17559.bin         HV, to load in IDA at address 0
  output/xboxkrnl_17559.exe   kernel, to load in IDA as a PE file
"""

import hashlib
import os
import struct
import subprocess
import sys
from pathlib import Path

CE_HASH = "951ef69619fb0c6940480c245b999a014f9310e1d723f2a4fd6f83a77298f41c"
HV_SIZE = 0x40000

VSWHERE = os.path.expandvars(r"%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe")


def memory_to_file(memory):
    """The kernel is laid out like in memory, move its sections to where a PE file has them"""
    pe = struct.unpack_from("<I", memory, 0x3C)[0]
    section_count = struct.unpack_from("<H", memory, pe + 6)[0]
    first_section = pe + 24 + struct.unpack_from("<H", memory, pe + 20)[0]
    headers_size = struct.unpack_from("<I", memory, pe + 84)[0]

    file = bytearray(memory[:headers_size])
    for i in range(section_count):
        address, size, offset = struct.unpack_from("<III", memory, first_section + 40 * i + 12)
        file.extend(bytes(max(0, offset + size - len(file))))
        file[offset : offset + size] = memory[address : address + size]
    return file


os.chdir(Path(__file__).resolve().parent)

bltool = Path("output/xenon-bltool.exe")
ce_file = Path("output/ce_17559.bin")

ce_file.parent.mkdir(exist_ok=True)

try:
    if not bltool.exists():
        clang = subprocess.run([VSWHERE, "-latest", "-products", "*", "-find", r"VC\Tools\Llvm\x64\bin\clang.exe"], check=True, capture_output=True, text=True).stdout.strip()
        if not clang:
            sys.exit("error: Clang isn't installed in Visual Studio")

        folders = ["source", "3rdparty/excrypt", "3rdparty/mspack"]
        includes = [f"-Ixenon-bltool/{folder}" for folder in ["include", *folders]]
        sources = [f"xenon-bltool/{folder}/*.c" for folder in folders]
        # Windows has strcasecmp under another name
        subprocess.run([clang, "-w", "-Dstrcasecmp=_stricmp", *includes, *sources, "-o", bltool], check=True)

    subprocess.run([bltool, "xboxupd", "bootloaders/xboxupd.bin", "bootloaders/ce_1888.bin", ce_file], check=True)

    ce = ce_file.read_bytes()
    if hashlib.sha256(ce).hexdigest() != CE_HASH:
        ce_file.unlink()
        sys.exit("error: ce_17559.bin isn't the expected file")

    Path("output/hv_17559.bin").write_bytes(ce[:HV_SIZE])
    Path("output/xboxkrnl_17559.exe").write_bytes(memory_to_file(ce[HV_SIZE:]))
except subprocess.CalledProcessError as error:
    sys.exit(f"error: {error}")
