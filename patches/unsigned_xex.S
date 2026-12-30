# Starts unsigned retail XEXs without DashLaunch, idea from FreeMyXe.
#
# When the signature of a XEX is invalid, the upstream patch at 0x29B08 always uses
# the devkit AES key, which is wrong for unsigned retail XEXs. Check the signature
# with the public key of the SDK instead of the retail one, to know which AES key to use:
# - valid: signed by the SDK, use the devkit AES key
# - invalid: use the retail AES key

.include "macros.S"

.set XeCryptBnQwBeSigVerify, 0x20680
.set VerifySignatureCall, 0x29B04	# where the HV checks the signature of a XEX
.set VerifySdkSignature, 0x2E890	# our function, in the unused space after the code

MAKEHOOKL VerifySignatureCall, VerifySdkSignature

MAKEPATCH VerifySdkSignature
0:
	# Save the return address and make room on the stack
	mflr %r12
	std %r12, -8(%r1)
	stdu %r1, -0x60(%r1)

	# 4th argument: the public key. The other ones are already set by the HV
	bl 1f	# puts the address of the next line in lr
1:
	mflr %r6
	addi %r6, %r6, sdk_public_key - 1b

	MAKEBRANCHL XeCryptBnQwBeSigVerify

	# Invert the result: the upstream patch uses the devkit AES key when it's 0
	xori %r3, %r3, 1

	# Restore the stack and return
	addi %r1, %r1, 0x60
	ld %r12, -8(%r1)
	mtlr %r12
	blr

sdk_public_key:
	.long 0x00000020, 0x00000003, 0x00000000, 0x00000000
	.long 0xC91C3577, 0xC8BFA06B, 0x642F4E6C, 0x7399ACE5
	.long 0x84E7AB2E, 0xE4DBAE1E, 0x3E067062, 0x4AA2AD99
	.long 0xE1767061, 0xE6BE9327, 0x6D5D97FD, 0x7330763A
	.long 0xB8705CC0, 0xBE8F1B3D, 0x4C5D8565, 0x988C4C6B
	.long 0xCCBED0C5, 0xA743AA6C, 0x56910FF8, 0xE8BD904D
	.long 0xB8D9A3F1, 0x3B6E71DB, 0xB0E0F51A, 0x8E8039C2
	.long 0x4E3A8142, 0xC56EB949, 0x44F48DC5, 0x8451C81B
	.long 0x7DBC4559, 0xD0E3F297, 0xEFA039EA, 0x1CF94866
	.long 0x664E8BD0, 0x22ABDB90, 0x1EBCD83D, 0x91A7897C
	.long 0x7207DA63, 0xAAF33EED, 0xD587667B, 0xF2289CB3
	.long 0x40542265, 0x44102AD2, 0xB0484CF9, 0x9E6FA476
	.long 0x9F18D04D, 0xADA56EFC, 0x9EC2A4CF, 0xB3ECC805
	.long 0xED8C08ED, 0x2513CCBB, 0x16601A8A, 0xC74B6893
	.long 0x7F95271A, 0xCC7BAC29, 0xD4B7419B, 0x0A996002
	.long 0xA6E9A7C2, 0x78F5C0B8, 0xBB9D8816, 0x71648107
	.long 0x2C5B33E5, 0x1CFA0002, 0xD7492F13, 0xB1C17FBF
9:
