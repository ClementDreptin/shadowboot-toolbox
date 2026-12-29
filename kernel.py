"""Builds the retail 17559 HV and kernel from the 1888 ones and Microsoft's update

Output:
  bootloaders/ce_17559.bin    HV and kernel, used by build.py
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

bltool = Path("output/xenon-bltool")
new_ce = Path("output/ce_17559.bin")

new_ce.parent.mkdir(exist_ok=True)

try:
    # xenon-bltool doesn't compile with Visual Studio
    subprocess.run(["wsl", "make", "-s", "-C", "xenon-bltool", "CFLAGS=-w", "TARGET=../output/xenon-bltool"], check=True)
    subprocess.run(["wsl", "./output/xenon-bltool", "xboxupd", "bootloaders/xboxupd.bin", "bootloaders/ce_1888.bin", "output/ce_17559.bin"], check=True)

    ce = new_ce.read_bytes()
    if hashlib.sha256(ce).hexdigest() != CE_HASH:
        sys.exit("error: ce_17559.bin isn't the expected file")

    Path("output/hv_17559.bin").write_bytes(ce[:HV_SIZE])
    Path("output/xboxkrnl_17559.exe").write_bytes(memory_to_file(ce[HV_SIZE:]))
    new_ce.replace("bootloaders/ce_17559.bin")
except subprocess.CalledProcessError as error:
    sys.exit(f"error: {error}")
finally:
    bltool.unlink(missing_ok=True)
    new_ce.unlink(missing_ok=True)
