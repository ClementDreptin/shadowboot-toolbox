# The system files on the hard drive use update slot 1 (.xexp1 and .xttp1).
# The kernel gets the slot from the flags in the HV's header.
.long 0x4, 1		# Address, number of values
.long 0x00001000	# Flags

.include "khv_17559_shadowboot.S"
