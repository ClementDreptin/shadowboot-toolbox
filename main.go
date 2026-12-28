// SPDX-License-Identifier: GPL-2.0-only
// Copyright (c) 2026 Clément Dreptin

// Builds the 17559 shadowboot image from the bootloaders, HV, kernel and patches.
//
// Output: output/xboxromw2d.bin, and output/SE_17559.bin which has the HV and
// kernel before the patches
package main

import (
	"crypto/sha256"
	"encoding/binary"
	"errors"
	"fmt"
	"io/fs"
	"os"
	"os/exec"
	"path/filepath"
	"slices"
)

const (
	patchesDir = "xbox360_xebuild_patches"
	outputDir  = "output"
	imagePath  = outputDir + "/xboxromw2d.bin"
	sePath     = outputDir + "/SE_17559.bin"
)

// These aren't in the repository, see notes.md for where to get them
var inputs = map[string]string{
	"keys/1BL_key.bin":         "D59238767D1BDE5B98C35C6BB48A4F5A48FC7E0D2D187A0715B897AA86AF8BC1",
	"bootloaders/SB_10375.bin": "EDBA20DEFE5EDD2252B836F91D5E72018C56848DA40381373C7D0FBFB0329304",
	"bootloaders/sc_17489.bin": "370840C7ED1A75919BD4EEA45D1A919FE66D70ABA7F7D8F865C27A7BAF6AB391",
	"bootloaders/SD_12611.bin": "3D5E2281F21F22C24D82803EF0E3371AC95DA3565C11DA3088DFD0043CE134CB",
	"kernel/ce_1888.bin":       "D3AFD03378F4CE503690A8F228C1F02614A080EAADAAE33DDF515FFDDA8620DB",
	"kernel/xboxupd.bin":       "2F85E912775B12F0740DD86AB518D303C7BA6FE837A05CAD7D951C433376D537",
}

func readInput(name string) ([]byte, error) {
	data, err := os.ReadFile(name)
	if err != nil {
		return nil, err
	}
	if hash := fmt.Sprintf("%X", sha256.Sum256(data)); hash != inputs[name] {
		return nil, fmt.Errorf("%s isn't the expected file, its SHA256 is %s", name, hash)
	}
	return data, nil
}

// Assembles a patch file
func buildPatches(source string) ([]byte, error) {
	dir, err := os.MkdirTemp("", "shadowboot")
	if err != nil {
		return nil, err
	}
	defer os.RemoveAll(dir)
	object := filepath.Join(dir, "patches.o")
	output := filepath.Join(dir, "patches.bin")

	if err := run("xenon-as.exe", source, "-I", filepath.Join(patchesDir, "include"),
		"-I", filepath.Join(filepath.Dir(source), "inc"), "-o", object); err != nil {
		return nil, err
	}
	if err := run("xenon-objcopy.exe", "-O", "binary", object, output); err != nil {
		return nil, err
	}
	return os.ReadFile(output)
}

func run(tool string, args ...string) error {
	cmd := exec.Command(filepath.Join(patchesDir, "bin", tool), args...)
	cmd.Stdout = os.Stdout
	cmd.Stderr = os.Stderr
	if err := cmd.Run(); err != nil {
		return fmt.Errorf("%s: %w", tool, err)
	}
	return nil
}

// Each patch is an address, a length in dwords and the data. 0xFFFFFFFF ends the list.
func applyPatches(name string, data, patches []byte) ([]byte, error) {
	data = slices.Clone(data)
	errTruncated := fmt.Errorf("%s: the patches are truncated", name)

	for count := 0; ; count++ {
		if len(patches) < 4 {
			return nil, errTruncated
		}
		address := uint64(binary.BigEndian.Uint32(patches))
		patches = patches[4:]
		if address == 0xFFFFFFFF {
			if len(patches) != 0 {
				return nil, fmt.Errorf("%s: the patches have extra data at the end", name)
			}
			fmt.Printf("%s: applied %d patches\n", name, count)
			return data, nil
		}

		if len(patches) < 4 {
			return nil, errTruncated
		}
		size := uint64(binary.BigEndian.Uint32(patches)) * 4
		patches = patches[4:]
		if size > uint64(len(patches)) {
			return nil, errTruncated
		}
		if address+size > uint64(len(data)) {
			return nil, fmt.Errorf("%s: the patch for 0x%X is outside of the file", name, address)
		}
		copy(data[address:], patches[:size])
		patches = patches[size:]
	}
}

func build() error {
	// Don't leave an old image behind if the build fails
	if err := os.Remove(imagePath); err != nil && !errors.Is(err, fs.ErrNotExist) {
		return err
	}

	files := map[string][]byte{}
	for name := range inputs {
		data, err := readInput(name)
		if err != nil {
			return err
		}
		files[name] = data
	}

	key := files["keys/1BL_key.bin"]
	sb := files["bootloaders/SB_10375.bin"]
	sc := files["bootloaders/sc_17489.bin"]
	sd := files["bootloaders/SD_12611.bin"]
	hvKernel, err := makeHVKernel(files["kernel/ce_1888.bin"], files["kernel/xboxupd.bin"], key)
	if err != nil {
		return err
	}
	if err := os.MkdirAll(outputDir, 0o755); err != nil {
		return err
	}
	if err := os.WriteFile(sePath, hvKernel, 0o644); err != nil {
		return err
	}

	for _, target := range []struct {
		name   string
		data   *[]byte
		source string
	}{
		{"SB", &sb, patchesDir + "/src/2BL/10375/sb_shadowboot.S"},
		{"SD", &sd, patchesDir + "/src/4BL/12611/sd_shadowboot.S"},
		{"HV and kernel", &hvKernel, patchesDir + "/src/KHV/17559/khv_17559_shadowboot.S"},
	} {
		patches, err := buildPatches(target.source)
		if err != nil {
			return err
		}
		if *target.data, err = applyPatches(target.name, *target.data, patches); err != nil {
			return err
		}
	}

	stages := [][]byte{sb, sc, sd, makeSE(hvKernel)}
	image := makeImage(stages, key)
	if err := verifyImage(image, stages, hvKernel, key); err != nil {
		return err
	}
	if err := os.WriteFile(imagePath, image, 0o644); err != nil {
		return err
	}

	fmt.Printf("Built %s\n", imagePath)
	fmt.Printf("Size:   %d bytes\n", len(image))
	fmt.Printf("SHA256: %X\n", sha256.Sum256(image))
	return nil
}

func main() {
	if err := build(); err != nil {
		fmt.Fprintln(os.Stderr, "ERROR:", err)
		os.Exit(1)
	}
}
