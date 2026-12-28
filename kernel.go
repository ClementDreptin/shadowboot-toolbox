// SPDX-License-Identifier: GPL-2.0-only
// Copyright (c) 2026 Clément Dreptin

package main

// Builds the 17559 HV and kernel from Microsoft's files, like the console does:
//   - ce_1888.bin has the 1888 HV and kernel, compressed
//   - xboxupd.bin updates them to 17559. It's made of CF, which has the key of CG,
//     and CG, which has the changes.

import (
	"bytes"
	"crypto/sha1"
	"encoding/binary"
	"errors"
	"fmt"
	"slices"

	"github.com/kukrimate/lzx-go/lzxd"
)

const (
	stageSizeOffset = 0xC
	cfNonceOffset   = 0x20
	cfDataOffset    = 0x30
	cfKeyOffset     = 0x330 // key of CG

	deltaWindowSize = 0x8000
)

// Follows the CG header
type cgInfo struct {
	OldSize uint32
	OldHash [20]byte
	NewSize uint32
	NewHash [20]byte
}

type cgBlock struct {
	OldAddress, NewAddress           uint32
	UncompressedSize, CompressedSize uint16
}

// The files have to be the expected ones, their sizes and offsets aren't checked
func makeHVKernel(ce, update, key []byte) ([]byte, error) {
	size := binary.BigEndian.Uint32(ce[stageSizeOffset:])
	old, err := decompress(ce[stageHeaderSize+seInfoSize : size])
	if err != nil {
		return nil, err
	}

	cf := update[:binary.BigEndian.Uint32(update[stageSizeOffset:])]
	cg := update[len(cf):]
	cg = cg[:binary.BigEndian.Uint32(cg[stageSizeOffset:])]

	key = nextKey(cf, key, cf[cfNonceOffset:cfDataOffset])
	cfData := crypt(key, cf[cfDataOffset:])
	key = nextKey(cg, cfData[cfKeyOffset-cfDataOffset:][:16], cg[nonceOffset:stageHeaderSize])
	r := bytes.NewReader(crypt(key, cg[stageHeaderSize:]))

	var info cgInfo
	if err := binary.Read(r, binary.BigEndian, &info); err != nil {
		return nil, err
	}
	if len(old) != int(info.OldSize) || sha1.Sum(old) != info.OldHash {
		return nil, errors.New("the 1888 HV and kernel don't match the update")
	}

	// The changes are applied in place, so a block can use the result of the previous ones
	data := make([]byte, info.NewSize)
	copy(data, old)
	for r.Len() > 0 {
		var block cgBlock
		if err := binary.Read(r, binary.BigEndian, &block); err != nil {
			return nil, err
		}
		oldData := data[block.OldAddress:][:block.UncompressedSize]
		newData := data[block.NewAddress:][:block.UncompressedSize]

		switch block.CompressedSize {
		case 0:
			clear(newData)
		case 1:
			copy(newData, oldData)
		default:
			compressed := make([]byte, block.CompressedSize)
			if _, err := r.Read(compressed); err != nil {
				return nil, err
			}
			if err := decompressDelta(oldData, compressed, newData); err != nil {
				return nil, fmt.Errorf("update block for 0x%X: %w", block.NewAddress, err)
			}
		}
	}

	if sha1.Sum(data) != info.NewHash {
		return nil, errors.New("the 17559 HV and kernel don't match the update")
	}
	return data, nil
}

// Decompresses data that can refer to the old data, as if it was right before it.
// lzx-go can't do this directly, so give it the old data as an uncompressed block first.
func decompressDelta(old, compressed, out []byte) error {
	first := slices.Concat(
		[]byte{0x08, 0x30, 0x00, 0x00},             // no E8 translation, uncompressed block of 0x8000 bytes
		[]byte{1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0}, // default repeated offsets
		make([]byte, deltaWindowSize-len(old)),
		old,
	)
	d := lzxd.NewDecompressor(deltaWindowSize)
	if err := d.DecompressChunk(first, make([]byte, deltaWindowSize)); err != nil {
		return err
	}

	// Only the first block of a stream starts with the E8 translation bit, so remove
	// it here. The stream is made of 16-bit little endian words.
	if len(compressed)%2 != 0 || compressed[1]&0x80 != 0 {
		return errors.New("LZX: unsupported delta data")
	}
	shifted := make([]byte, len(compressed))
	carry := uint16(0)
	for i := len(compressed) - 2; i >= 0; i -= 2 {
		word := binary.LittleEndian.Uint16(compressed[i:])
		binary.LittleEndian.PutUint16(shifted[i:], word<<1|carry)
		carry = word >> 15
	}
	return d.DecompressChunk(shifted, out)
}
