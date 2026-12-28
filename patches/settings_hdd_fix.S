# ============================================================================
#	Fix the corrupted settings on the HDD
#
# The kernel reads the whole MobileB.dat file before changing a setting. When a
# read reaches the end of a file, the file system skips its cache and the HDD
# writes directly to the caller's buffer. That buffer is in the kernel's .data
# section, which seems to be encrypted in RAM, so the kernel reads back garbage
# and saves it to the file.
#
# FILE_RANDOM_ACCESS makes the file system always use its cache.
#
# This changes OpenSettings from settings_hdd.S in xbox360_xebuild_patches, so
# check that the address is still right after updating the submodule.
# ============================================================================
.include "macros.S"

# OpenSettings: options for NtCreateFile
KMAKEPATCH 0x80166D74
0:
	li %r11, 0x820           # FILE_SYNCHRONOUS_IO_NONALERT | FILE_RANDOM_ACCESS
9:

.long 0xFFFFFFFF
