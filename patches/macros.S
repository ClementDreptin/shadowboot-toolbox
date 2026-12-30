# Temporary: upstream's macros.S can't be included twice yet.
# Once it can, delete this file and the patches will use upstream's directly.
.ifndef MACROS_INCLUDED
.set MACROS_INCLUDED, 1
.include "xbox360_xebuild_patches/include/macros.S"
.endif
