# SPDX-License-Identifier: GPL-2.0-only
# Based on build360: https://github.com/kmx360/build360

"""Extracts the system files from a NAND image: output/filesystem"""

import argparse
import shutil
import struct
import sys
from pathlib import Path

# Every page is followed by metadata
PAGE_SIZE = 0x200
RAW_PAGE_SIZE = PAGE_SIZE + 0x10
PAGES_PER_BLOCK = 32
RAW_BLOCK_SIZE = RAW_PAGE_SIZE * PAGES_PER_BLOCK
IMAGE_SIZE = RAW_BLOCK_SIZE * 1024

FILESYSTEM_ROOT = 0x30
DELETED = 5


def read_pages(image, block):
    """Read the pages of a block, without their metadata"""
    start = block * RAW_BLOCK_SIZE
    return [image[page : page + PAGE_SIZE] for page in range(start, start + RAW_BLOCK_SIZE, RAW_PAGE_SIZE)]


def read_filesystem(image):
    """Get the files of a NAND image by name"""
    # The metadata starts with the block number on the oldest consoles, and one byte later on the others
    shift = 0 if image[RAW_BLOCK_SIZE + PAGE_SIZE] == 1 else 1

    blocks = {}
    roots = {}
    for i in range(1024):
        metadata = image[i * RAW_BLOCK_SIZE + PAGE_SIZE :][:0x10]
        if metadata[5] != 0xFF:
            continue  # bad block, its replacement is at the end of the image with the same number
        number = metadata[shift] | (metadata[shift + 1] & 0xF) << 8
        blocks[number] = i
        if metadata[12] & 0x3F == FILESYSTEM_ROOT:
            version = bytes([metadata[6], metadata[4], metadata[3], metadata[0 if shift else 2]])
            roots[version] = i

    if not roots:
        sys.exit("error: this NAND image doesn't have a filesystem")

    # The pages of the root alternate between the block table and the file table
    pages = read_pages(image, roots[max(roots)])
    next_block = struct.unpack(">4096H", b"".join(pages[0::2]))

    files = {}
    for name, block, size in struct.iter_unpack(">22sHI4x", b"".join(pages[1::2])):
        if name[0] in (0, DELETED):
            continue
        data = bytearray()
        while block in blocks and len(data) < size:
            data += b"".join(read_pages(image, blocks[block]))
            block = next_block[block] & 0x7FFF
        if len(data) < size:
            sys.exit("error: this NAND image is damaged")
        files[name.rstrip(b"\0").decode("latin-1")] = data[:size]
    return files


parser = argparse.ArgumentParser(description="Extracts the system files from a NAND image")
parser.add_argument("nand", type=Path, help="16 MB NAND image")
args = parser.parse_args()

image = args.nand.read_bytes()
if len(image) != IMAGE_SIZE:
    sys.exit("error: only 16 MB NAND images are supported")

files = read_filesystem(image)

output = Path(__file__).resolve().parent / "output/filesystem"
# Don't mix the files of different images
shutil.rmtree(output, ignore_errors=True)
output.mkdir(parents=True)
for name, data in files.items():
    # The .bin files are specific to the console, and the kernel only reads them from the NAND
    if name.endswith(".bin"):
        continue
    # The patches use update slot 1, but the console may use slot 2
    if name.endswith((".xexp2", ".xttp2")):
        name = name[:-1] + "1"
    # RGLoader has files with a path in their name
    (output / Path(name).name).write_bytes(data)
