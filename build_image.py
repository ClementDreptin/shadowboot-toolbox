"""Builds the 17559 shadowboot image from the bootloaders, HV, kernel and patches.

Output: output/xboxromw2d.bin

Based on shadowboot.py from https://github.com/GoobyCorp/Xbox-360-Crypto
Copyright (c) 2022, GoobyCorp, BSD 3-Clause License, see lzx/LICENSE

Image layout, all big endian:
  flash header, then the SB, SC, SD and SE stages, padded to 0x1000

Each stage starts with a 0x20 byte header: magic, build, QFE, flags, entry
point, size and a nonce. Everything after that is encrypted. SE holds the HV and
kernel, compressed.
"""

import ctypes
import hashlib
import hmac
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "output/xboxromw2d.bin"

BUILD = 17559
QFE = 0x8000

# These aren't in the repository, see notes.md for where to get them
INPUTS = {
	"keys/1BL_key.bin": "D59238767D1BDE5B98C35C6BB48A4F5A48FC7E0D2D187A0715B897AA86AF8BC1",
	"bootloaders/SB_10375.bin": "EDBA20DEFE5EDD2252B836F91D5E72018C56848DA40381373C7D0FBFB0329304",
	"bootloaders/sc_17489.bin": "370840C7ED1A75919BD4EEA45D1A919FE66D70ABA7F7D8F865C27A7BAF6AB391",
	"bootloaders/SD_12611.bin": "3D5E2281F21F22C24D82803EF0E3371AC95DA3565C11DA3088DFD0043CE134CB",
	"kernel/hv_17559.bin": "225D1C6907651126182E8A2CE74D7DF59E7970C0086848114DE20C35268609F5",
	"kernel/kernel_17559.bin": "E1D1C87DBCBEC01C71C5400CC129A462FA46738D267E29151A91C5354BDF6CB8",
}

FLASH_HEADER = struct.Struct(">4H 2I 64s 16x 2I 2H 5I")
STAGE_HEADER = struct.Struct(">2s 3H 2I 16s")
SE_INFO = struct.Struct(">8x I 4x")  # uncompressed size, follows the SE header
BLOCK_HEADER = struct.Struct(">2H")  # compressed size, uncompressed size

LZX_WINDOW_SIZE = 0x20000
LZX_BLOCK_SIZE = 0x8000


class BuildError(Exception):
	pass


def align(size, boundary):
	return (size + boundary - 1) & ~(boundary - 1)


# ============================================================================
# Inputs
# ============================================================================

def read_file(name):
	path = ROOT / name
	if not path.is_file():
		raise BuildError(f"Missing file: {path}")
	return path.read_bytes()


def read_input(name):
	data = read_file(name)
	sha256 = hashlib.sha256(data).hexdigest().upper()
	if sha256 != INPUTS[name]:
		raise BuildError(f"{ROOT / name} isn't the expected file, its SHA256 is {sha256}")
	return data


def apply_patches(name, data, patches):
	"""Each patch is an address, a length in dwords and the data. 0xFFFFFFFF ends the list."""
	data = bytearray(data)
	pos = 0
	count = 0
	try:
		while True:
			(address,) = struct.unpack_from(">I", patches, pos)
			pos += 4
			if address == 0xFFFFFFFF:
				break
			(length,) = struct.unpack_from(">I", patches, pos)
			pos += 4
			patch = patches[pos:pos + length * 4]
			if len(patch) != length * 4:
				raise BuildError(f"{name}: the patch for 0x{address:X} is truncated")
			if address + len(patch) > len(data):
				raise BuildError(f"{name}: the patch for 0x{address:X} is outside of the file")
			data[address:address + len(patch)] = patch
			pos += len(patch)
			count += 1
	except struct.error:
		raise BuildError(f"{name}: the patch file is truncated") from None
	if pos != len(patches):
		raise BuildError(f"{name}: the patch file has extra data at the end")
	print(f"{name}: applied {count} patches")
	return bytes(data)


# ============================================================================
# LZX compression, done by the DLLs
# ============================================================================

class LzxConfig(ctypes.Structure):
	# The second value is the partition size to compress, or the CPU type to decompress
	_fields_ = [("window_size", ctypes.c_int32), ("option", ctypes.c_int32)]


HANDLE = ctypes.c_int64
ULONG_PTR = ctypes.POINTER(ctypes.c_uint32)
OUTPUT_CALLBACK = ctypes.CFUNCTYPE(
	ctypes.c_int32, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int32, ctypes.c_int32)


def load_lzx(name, functions):
	path = ROOT / "lzx" / name
	if not path.is_file():
		raise BuildError(f"Missing file: {path}")
	dll = ctypes.CDLL(str(path))
	for function, argtypes in functions.items():
		getattr(dll, function).argtypes = argtypes
		getattr(dll, function).restype = ctypes.c_int32
	return dll


def check_lzx(result, action):
	if result != 0:
		raise BuildError(f"LZX: failed to {action}, error {result}")


def compress(data):
	dll = load_lzx("LZXCompression.dll", {
		"LCICreateCompression": [
			ULONG_PTR, ctypes.POINTER(LzxConfig), ULONG_PTR, ctypes.POINTER(HANDLE), OUTPUT_CALLBACK, ctypes.c_void_p],
		"LCICompress": [HANDLE, ctypes.c_char_p, ctypes.c_int32, ctypes.c_void_p, ctypes.c_int32, ULONG_PTR],
		"LCIFlushCompressorOutput": [HANDLE],
		"LCIDestroyCompression": [HANDLE],
	})
	output = bytearray()

	# The compressed blocks go through this callback, not LCICompress's buffer
	@OUTPUT_CALLBACK
	def on_block(_, block, compressed_size, uncompressed_size):
		output.extend(BLOCK_HEADER.pack(compressed_size, uncompressed_size))
		output.extend(ctypes.string_at(block, compressed_size))
		return 0

	handle = HANDLE()
	buffer_size = ctypes.c_uint32()
	check_lzx(dll.LCICreateCompression(
		ctypes.c_uint32(LZX_BLOCK_SIZE), LzxConfig(LZX_WINDOW_SIZE, LZX_BLOCK_SIZE),
		buffer_size, handle, on_block, None), "start compressing")
	try:
		buffer = ctypes.create_string_buffer(buffer_size.value)
		for pos in range(0, len(data), LZX_BLOCK_SIZE):
			block = data[pos:pos + LZX_BLOCK_SIZE]
			check_lzx(dll.LCICompress(
				handle, block, len(block), buffer, len(buffer), ctypes.c_uint32()), "compress")
		check_lzx(dll.LCIFlushCompressorOutput(handle), "finish compressing")
	finally:
		dll.LCIDestroyCompression(handle)
	return bytes(output)


def decompress(data):
	dll = load_lzx("LZXDecompression.dll", {
		"LDICreateDecompression": [ULONG_PTR, ctypes.POINTER(LzxConfig), ULONG_PTR, ctypes.POINTER(HANDLE)],
		"LDIDecompress": [HANDLE, ctypes.c_char_p, ctypes.c_int32, ctypes.c_void_p, ULONG_PTR],
		"LDIDestroyDecompression": [HANDLE],
	})
	output = bytearray()
	handle = HANDLE()
	check_lzx(dll.LDICreateDecompression(
		ctypes.c_uint32(LZX_BLOCK_SIZE), LzxConfig(LZX_WINDOW_SIZE, 1),
		ctypes.c_uint32(), handle), "start decompressing")
	try:
		pos = 0
		while pos < len(data):
			compressed_size, uncompressed_size = BLOCK_HEADER.unpack_from(data, pos)
			pos += BLOCK_HEADER.size
			block = data[pos:pos + compressed_size]
			pos += compressed_size
			buffer = ctypes.create_string_buffer(uncompressed_size)
			size = ctypes.c_uint32(uncompressed_size)
			check_lzx(dll.LDIDecompress(handle, block, len(block), buffer, size), "decompress")
			output += buffer.raw[:size.value]
	finally:
		dll.LDIDestroyDecompression(handle)
	return bytes(output)


# ============================================================================
# Encryption
# ============================================================================

def rc4(key, data):
	state = list(range(256))
	j = 0
	for i in range(256):
		j = (j + state[i] + key[i % len(key)]) & 0xFF
		state[i], state[j] = state[j], state[i]

	output = bytearray(data)
	i = j = 0
	for pos in range(len(output)):
		i = (i + 1) & 0xFF
		a = state[i]
		j = (j + a) & 0xFF
		b = state[j]
		state[i] = b
		state[j] = a
		output[pos] ^= state[(a + b) & 0xFF]
	return bytes(output)


def next_key(magic, previous_key, nonce):
	# Each stage uses the key of the previous one, starting with 1BL, but SC uses a blank key
	base = bytes(16) if magic == b"SC" else previous_key
	return hmac.digest(base, nonce, "sha1")[:16]


def make_nonce(stage):
	# Any value works. Using a hash gives the same image for the same inputs.
	return hashlib.sha1(stage).digest()[:16]


# ============================================================================
# Image
# ============================================================================

def make_se(hv_kernel):
	compressed = compress(hv_kernel)
	size = STAGE_HEADER.size + SE_INFO.size + len(compressed)
	header = STAGE_HEADER.pack(b"SE", BUILD, QFE, 0, 0, size, bytes(16))
	stage = header + SE_INFO.pack(len(hv_kernel)) + compressed
	return stage.ljust(align(size, 16), b"\0")


def make_image(stages, key):
	body = bytearray()
	for stage in stages:
		nonce = make_nonce(stage)
		key = next_key(stage[:2], key, nonce)
		body += stage[:0x10] + nonce + rc4(key, stage[0x20:])

	size = align(FLASH_HEADER.size + len(body), 0x1000)
	header = FLASH_HEADER.pack(
		0xFF4F, BUILD, QFE, 0,
		FLASH_HEADER.size,  # offset of SB
		0,
		b"\xA9 2005-2023 Microsoft Corporation. All rights reserved",
		0,                  # keyvault size
		size,               # offset of the first patch slot
		2,                  # number of patch slots
		0x712,              # keyvault version
		0x4000,             # keyvault offset
		0x10000,            # patch slot size
		0,                  # SMC config offset
		0,                  # SMC size
		0x1000,             # SMC offset
	)
	return (header + body).ljust(size, b"\0")


def verify_image(image, stages, hv_kernel, key):
	"""Read the image back like the bootloaders would, and compare it with the inputs."""
	pos = FLASH_HEADER.unpack_from(image)[4]
	for expected in stages:
		magic, _, _, _, _, size, nonce = STAGE_HEADER.unpack_from(image, pos)
		end = pos + align(size, 16)
		key = next_key(magic, key, nonce)
		stage = rc4(key, image[pos + 0x20:end])
		if image[pos:pos + 0x10] != expected[:0x10] or stage != expected[0x20:]:
			raise BuildError(f"{expected[:2].decode()} is wrong in the final image")
		pos = end

	# the last stage is SE
	(uncompressed_size,) = SE_INFO.unpack_from(stage)
	compressed = stage[SE_INFO.size:size - STAGE_HEADER.size]
	if uncompressed_size != len(hv_kernel) or decompress(compressed) != hv_kernel:
		raise BuildError("The HV and kernel are wrong in the final image")


def main():
	# Don't leave an old image behind if the build fails
	OUTPUT.unlink(missing_ok=True)

	key_1bl = read_input("keys/1BL_key.bin")
	sb = read_input("bootloaders/SB_10375.bin")
	sc = read_input("bootloaders/sc_17489.bin")
	sd = read_input("bootloaders/SD_12611.bin")
	hv_kernel = read_input("kernel/hv_17559.bin") + read_input("kernel/kernel_17559.bin")

	sb = apply_patches("SB", sb, read_file("output/patches_sb_10375.bin"))
	sd = apply_patches("SD", sd, read_file("output/patches_sd_12611.bin"))
	hv_kernel = apply_patches("HV and kernel", hv_kernel, read_file("output/patches_17559.bin"))

	stages = [sb, sc, sd, make_se(hv_kernel)]
	image = make_image(stages, key_1bl)
	verify_image(image, stages, hv_kernel, key_1bl)
	OUTPUT.write_bytes(image)

	print(f"Built {OUTPUT}")
	print(f"Size:   {len(image)} bytes")
	print(f"SHA256: {hashlib.sha256(image).hexdigest().upper()}")


if __name__ == "__main__":
	try:
		main()
	except BuildError as error:
		sys.exit(f"ERROR: {error}")
