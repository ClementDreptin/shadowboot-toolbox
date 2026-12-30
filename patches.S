# The system files on the hard drive use update slot 1 (.xexp1 and .xttp1).
# The kernel gets the slot from the flags in the HV's header.
.long 0x4, 1            # Address, number of 4-byte values
.short 0x0000, 0x1000   # QFE (unchanged), flags

.include "khv_17559_shadowboot.S"
