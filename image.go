// SPDX-License-Identifier: GPL-2.0-only
// Copyright (c) 2026 Clément Dreptin

// Based on shadowboot.py from https://github.com/GoobyCorp/Xbox-360-Crypto, which
// has this license:
//
// BSD 3-Clause License
//
// Copyright (c) 2022, GoobyCorp
// All rights reserved.
//
// Redistribution and use in source and binary forms, with or without
// modification, are permitted provided that the following conditions are met:
//
// 1. Redistributions of source code must retain the above copyright notice, this
//    list of conditions and the following disclaimer.
//
// 2. Redistributions in binary form must reproduce the above copyright notice,
//    this list of conditions and the following disclaimer in the documentation
//    and/or other materials provided with the distribution.
//
// 3. Neither the name of the copyright holder nor the names of its
//    contributors may be used to endorse or promote products derived from
//    this software without specific prior written permission.
//
// THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
// AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
// IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
// DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE
// FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
// DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR
// SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER
// CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY,
// OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
// OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.

package main

// Image layout, all big endian:
//   flash header, then the SB, SC, SD and SE stages, padded to 0x1000
//
// Each stage starts with a 0x20 byte header. Everything after that is encrypted.
// SE holds the HV and kernel, compressed.

import (
	"bytes"
	"crypto/hmac"
	"crypto/rc4"
	"crypto/sha1"
	"encoding/binary"
	"errors"
	"fmt"

	"github.com/kukrimate/lzx-go/lzxc"
	"github.com/kukrimate/lzx-go/lzxd"
)

const (
	buildNumber = 17559
	qfe         = 0x8000

	flashHeaderSize = 0x80
	stageHeaderSize = 0x20
	nonceOffset     = 0x10
	seInfoSize      = 0x10 // follows the SE header, has the uncompressed size at 0x8

	lzxWindowSize = 0x20000
)

type flashHeader struct {
	Magic, Build, QFE, Flags uint16
	SBOffset                 uint32
	_                        uint32
	Copyright                [64]byte
	_                        [16]byte
	KeyvaultSize             uint32
	PatchSlotsOffset         uint32
	PatchSlotCount           uint16
	KeyvaultVersion          uint16
	KeyvaultOffset           uint32
	PatchSlotSize            uint32
	SMCConfigOffset          uint32
	SMCSize                  uint32
	SMCOffset                uint32
}

type stageHeader struct {
	Magic             [2]byte
	Build, QFE, Flags uint16
	EntryPoint, Size  uint32
	Nonce             [16]byte
}

func align(size, boundary int) int {
	return (size + boundary - 1) &^ (boundary - 1)
}

// Encodes a header. This can't fail, all the headers have a fixed size.
func encode(header any) []byte {
	var buf bytes.Buffer
	if err := binary.Write(&buf, binary.BigEndian, header); err != nil {
		panic(err)
	}
	return buf.Bytes()
}

// Each block is its compressed size, its uncompressed size and its data
func compress(data []byte) []byte {
	var out []byte
	for _, chunk := range lzxc.Compress(lzxWindowSize, data) {
		out = binary.BigEndian.AppendUint16(out, uint16(len(chunk.Comp)))
		out = binary.BigEndian.AppendUint16(out, uint16(chunk.DecSize))
		out = append(out, chunk.Comp...)
	}
	return out
}

func decompress(data []byte) ([]byte, error) {
	var out []byte
	d := lzxd.NewDecompressor(lzxWindowSize)
	for len(data) > 0 {
		if len(data) < 4 {
			return nil, errors.New("LZX: truncated block header")
		}
		compressedSize := int(binary.BigEndian.Uint16(data))
		uncompressedSize := int(binary.BigEndian.Uint16(data[2:]))
		data = data[4:]
		if compressedSize > len(data) || uncompressedSize > lzxd.ChunkSize {
			return nil, errors.New("LZX: invalid block size")
		}
		block := make([]byte, uncompressedSize)
		if err := d.DecompressChunk(data[:compressedSize], block); err != nil {
			return nil, err
		}
		out = append(out, block...)
		data = data[compressedSize:]
	}
	return out, nil
}

func crypt(key, data []byte) []byte {
	cipher, err := rc4.NewCipher(key)
	if err != nil {
		panic(err) // only for invalid key sizes
	}
	out := make([]byte, len(data))
	cipher.XORKeyStream(out, data)
	return out
}

// Each stage uses the key of the previous one, starting with 1BL, but SC uses a blank key
func nextKey(stage, previousKey, nonce []byte) []byte {
	if string(stage[:2]) == "SC" {
		previousKey = make([]byte, 16)
	}
	mac := hmac.New(sha1.New, previousKey)
	mac.Write(nonce)
	return mac.Sum(nil)[:16]
}

func makeSE(hvKernel []byte) []byte {
	compressed := compress(hvKernel)
	size := stageHeaderSize + seInfoSize + len(compressed)

	info := make([]byte, seInfoSize)
	binary.BigEndian.PutUint32(info[8:], uint32(len(hvKernel)))

	stage := make([]byte, 0, align(size, 16))
	stage = append(stage, encode(stageHeader{
		Magic: [2]byte{'S', 'E'}, Build: buildNumber, QFE: qfe, Size: uint32(size),
	})...)
	stage = append(stage, info...)
	stage = append(stage, compressed...)
	return stage[:cap(stage)]
}

func makeImage(stages [][]byte, key []byte) []byte {
	var body []byte
	for _, stage := range stages {
		// Any nonce works. Using a hash gives the same image for the same inputs.
		hash := sha1.Sum(stage)
		nonce := hash[:16]
		key = nextKey(stage, key, nonce)
		body = append(body, stage[:nonceOffset]...)
		body = append(body, nonce...)
		body = append(body, crypt(key, stage[stageHeaderSize:])...)
	}

	image := make([]byte, align(flashHeaderSize+len(body), 0x1000))
	header := flashHeader{
		Magic:            0xFF4F,
		Build:            buildNumber,
		QFE:              qfe,
		SBOffset:         flashHeaderSize,
		PatchSlotsOffset: uint32(len(image)),
		PatchSlotCount:   2,
		KeyvaultVersion:  0x712,
		KeyvaultOffset:   0x4000,
		PatchSlotSize:    0x10000,
		SMCOffset:        0x1000,
	}
	copy(header.Copyright[:], "\xA9 2005-2023 Microsoft Corporation. All rights reserved")
	copy(image, encode(header))
	copy(image[flashHeaderSize:], body)
	return image
}

// Reads the image back like the bootloaders would, and compares it with the inputs
func verifyImage(image []byte, stages [][]byte, hvKernel, key []byte) error {
	pos := flashHeaderSize
	var stage []byte
	var size int
	for _, expected := range stages {
		var header stageHeader
		if err := binary.Read(bytes.NewReader(image[pos:]), binary.BigEndian, &header); err != nil {
			return err
		}
		size = int(header.Size)
		end := pos + align(size, 16)
		if end > len(image) {
			return fmt.Errorf("%s is too large in the final image", expected[:2])
		}
		key = nextKey(header.Magic[:], key, header.Nonce[:])
		stage = crypt(key, image[pos+stageHeaderSize:end])
		if !bytes.Equal(image[pos:pos+nonceOffset], expected[:nonceOffset]) ||
			!bytes.Equal(stage, expected[stageHeaderSize:]) {
			return fmt.Errorf("%s is wrong in the final image", expected[:2])
		}
		pos = end
	}

	// The last stage is SE
	uncompressedSize := int(binary.BigEndian.Uint32(stage[8:]))
	data, err := decompress(stage[seInfoSize : size-stageHeaderSize])
	if err != nil {
		return err
	}
	if uncompressedSize != len(hvKernel) || !bytes.Equal(data, hvKernel) {
		return errors.New("the HV and kernel are wrong in the final image")
	}
	return nil
}
