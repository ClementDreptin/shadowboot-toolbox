# The system files on the hard drive use update slot 1 (.xexp1 and .xttp1), but neither the
# upstream patches nor the programs that start the image (DevShadowBoot and ExShadowBoot)
# set the flag for it.
#
# Temporary: delete this file once the upstream patches set the flag.

.include "macros.S"

# The kernel gets the slot from the flags in the HV's header.
MAKEPATCH 0x4
0:
	.short 0x0000	# QFE (unchanged)
	.short 0x1000	# flags
9:
