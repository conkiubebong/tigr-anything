// Generate source inputs and MatchFile outcomes for the Tigr acceptance suite.
package main

import (
	"bufio"
	"fmt"
	"go/build"
	"log"
	"os"
	"path/filepath"
	"sort"
	"strings"
	"unicode"
)

type config struct {
	os, arch string
	tags     []string
}

func table(path string) error {
	file, err := os.Create(path)
	if err != nil {
		return err
	}
	defer file.Close()
	out := bufio.NewWriter(file)
	fmt.Fprintf(out, "# Generated from Go Unicode %s letters and decimal digits.\n", unicode.Version)
	fmt.Fprintln(out, "GO_TAG_RANGES: list[int] = [")
	pairs := 0
	for code := rune(128); code <= unicode.MaxRune; {
		if !unicode.IsLetter(code) && !unicode.IsDigit(code) {
			code++
			continue
		}
		start := code
		for code <= unicode.MaxRune && (unicode.IsLetter(code) || unicode.IsDigit(code)) {
			code++
		}
		if pairs%5 == 0 {
			fmt.Fprint(out, "    ")
		} else {
			fmt.Fprint(out, " ")
		}
		fmt.Fprintf(out, "%d, %d,", start, code-1)
		pairs++
		if pairs%5 == 0 {
			fmt.Fprintln(out)
		}
	}
	if pairs%5 != 0 {
		fmt.Fprintln(out)
	}
	fmt.Fprintln(out, "]")
	return out.Flush()
}

func main() {
	if len(os.Args) == 3 && os.Args[1] == "--unicode-table" {
		if err := table(os.Args[2]); err != nil {
			log.Fatal(err)
		}
		return
	}
	if len(os.Args) != 2 {
		log.Fatal("usage: go run go_build_oracle.go FIXTURE_DIR")
	}
	root := os.Args[1]
	if err := os.MkdirAll(root, 0755); err != nil {
		log.Fatal(err)
	}
	files := map[string]string{
		"plain.go":                     "package fixture\n",
		"_hidden.go":                   "package fixture\n",
		".hidden.go":                   "package fixture\n",
		"named_linux.go":               "package fixture\n",
		"linux.go":                     "package fixture\n",
		"prefix_windows_amd64_test.go": "package fixture\n",
		"other_linux_arm64.go":         "package fixture\n",
		"other_arm64_test.go":          "package fixture\n",
		"offset_darwin.go":             "package fixture\n",
		"offset_solaris.go":            "package fixture\n",
		"offset_riscv.go":              "package fixture\n",
		"offset_linux.extra.go":        "package fixture\n",
		"modern.go":                    "//go:build (linux && arm64) || (windows && amd64 && special)\n\npackage fixture\n",
		"precedence.go":                "//go:build linux || windows && special\npackage fixture\n",
		"legacy.go":                    "// +build linux,arm64 windows,amd64,special\n//+build !cgo,unix windows\n\npackage fixture\n",
		"legacy_doc.go":                "// +build plan9\npackage fixture\n",
		"legacy_empty.go":              "// +build\n\npackage fixture\n",
		"legacy_no_space.go":           "//+build darwin,arm64\n\npackage fixture\n",
		"legacy_multiple.go":           "// +build unix\n// +build !special\n\npackage fixture\n",
		"legacy_malformed.go":          "// +build !!unix !\n\npackage fixture\n",
		"both.go":                      "//go:build unix && !cgo\n// +build plan9\n\npackage fixture\n",
		"bad_emoji.go":                 "//go:build 🐯\n\npackage fixture\n",
		"bad_superscript.go":           "//go:build x²\n\npackage fixture\n",
		"unicode_decimal.go":           "//go:build δοκιμή１２\n\npackage fixture\n",
		"unicode.go":                   "//go:build café\n\npackage fixture\n",
		"compat.go":                    "//go:build boringcrypto || go1.20\n\npackage fixture\n",
		"block.go":                     "/*\n//go:build plan9\n*/\n//go:build unix\n\npackage fixture\n",
		"legacy_after_block.go":        "/* project */\n// +build unix\n\npackage fixture\n",
		"inside_body.go":               "package fixture\n//go:build plan9\n",
		"bom.go":                       "\ufeff//go:build linux\r\n\r\npackage fixture\r\n",
		"suffix_and_tag_linux.go":      "//go:build android && special\n\npackage fixture\n",
		"unary.go":                     "//go:build !(linux || windows) && unix\n\npackage fixture\n",
		"bad_operator.go":              "//go:build linux & windows\n\npackage fixture\n",
		"bad_parenthesis.go":           "//go:build (linux || windows\n\npackage fixture\n",
		"bad_double_negation.go":       "//go:build !!linux\n\npackage fixture\n",
		"bad_two_lines.go":             "//go:build linux\n//go:build unix\n\npackage fixture\n",
		"bad_empty.go":                 "//go:build\n\npackage fixture\n",
		"bad_skipped_windows.go":       "//go:build !!linux\n\npackage fixture\n",
	}
	configs := []config{
		{"linux", "amd64", nil}, {"linux", "arm64", []string{"cgo", "go1.20"}},
		{"windows", "amd64", nil}, {"windows", "amd64", []string{"special"}},
		{"android", "arm64", []string{"special"}}, {"ios", "arm64", nil},
		{"illumos", "amd64", []string{"goexperiment.boringcrypto", "café", "δοκιμή１２"}},
		{"plan9", "amd64", nil}, {"wasip1", "wasm", []string{"ignore"}},
	}
	names := make([]string, 0, len(files))
	for name, source := range files {
		if err := os.WriteFile(filepath.Join(root, name), []byte(source), 0644); err != nil {
			log.Fatal(err)
		}
		names = append(names, name)
	}
	sort.Strings(names)
	manifest, err := os.Create(filepath.Join(root, "matches.tsv"))
	if err != nil {
		log.Fatal(err)
	}
	output := bufio.NewWriter(manifest)
	for _, variant := range configs {
		ctx := build.Default
		ctx.GOOS, ctx.GOARCH = variant.os, variant.arch
		ctx.Compiler, ctx.CgoEnabled = "", false
		ctx.ToolTags, ctx.ReleaseTags = nil, nil
		ctx.BuildTags = variant.tags
		for _, name := range names {
			match, err := ctx.MatchFile(root, name)
			answer := "0"
			if err != nil {
				answer = "!"
			} else if match {
				answer = "1"
			}
			fmt.Fprintf(output, "%s\t%s\t%s\t%s\t%s\n",
				variant.os, variant.arch, strings.Join(variant.tags, ","), name, answer)
		}
	}
	if err := output.Flush(); err != nil {
		log.Fatal(err)
	}
	if err := manifest.Close(); err != nil {
		log.Fatal(err)
	}
	fmt.Printf("go/build MatchFile generated %d outcomes for %d targets\n", len(files)*len(configs), len(configs))
}
