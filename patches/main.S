.include "macros.S"

# The system files on the hard drive use update slot 1 (.xexp1 and .xttp1).
# The kernel gets the slot from the flags in the HV's header.
MAKEPATCH 0x4
0:
	.short 0x0000	# QFE (unchanged)
	.short 0x1000	# flags
9:

.include "unsigned_xex.S"

# Must stay last: the assembler ignores anything after it
.include "khv_17559_shadowboot.S"
