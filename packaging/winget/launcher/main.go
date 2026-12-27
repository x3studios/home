package main

import (
	"archive/zip"
	"bytes"
	"crypto/sha256"
	_ "embed"
	"fmt"
	"io"
	"os"
	"path"
	"path/filepath"
	"strings"
	"time"
)

// payload.zip is the published TurboSparx release ZIP. The build script copies
// it into a temporary build folder next to this file before running go build.
//
//go:embed payload.zip
var payload []byte

// launcherVersion is set with -ldflags "-X main.launcherVersion=<version>".
var launcherVersion = "dev"

const appFolderName = "TurboSparx"

var requiredPayloadFiles = []string{
	"run.bat",
	"app/turbosparx_bot.py",
	"launcher/run_hidden.vbs",
	"image.png",
	"README.md",
}

func main() {
	os.Exit(run(os.Args[1:]))
}

func run(args []string) int {
	selfTest := false
	passThrough := make([]string, 0, len(args))
	for _, arg := range args {
		switch strings.ToLower(strings.TrimSpace(arg)) {
		case "--self-test":
			selfTest = true
		case "--version", "-v":
			fmt.Println("TurboSparx " + launcherVersion)
			return 0
		case "--help", "-h", "/?":
			fmt.Println("TurboSparx " + launcherVersion)
			return 0
		default:
			passThrough = append(passThrough, arg)
		}
	}

	if selfTest {
		dir, err := os.MkdirTemp("", "turbosparx-launcher-selftest-")
		if err != nil {
			fmt.Fprintln(os.Stderr, "TurboSparx launcher error:", err)
			return 1
		}
		defer os.RemoveAll(dir)
		if err := extractPayload(dir); err != nil {
			fmt.Fprintln(os.Stderr, "TurboSparx launcher error:", err)
			return 1
		}
		if err := verifyPayload(dir); err != nil {
			fmt.Fprintln(os.Stderr, "TurboSparx launcher error:", err)
			return 1
		}
		fmt.Println("TurboSparx launcher self-test passed.")
		return 0
	}

	appDir, err := appDataDir()
	if err != nil {
		writeErrorLog(err)
		fmt.Fprintln(os.Stderr, "TurboSparx launcher error:", err)
		return 1
	}
	if err := ensureExtracted(appDir); err != nil {
		writeErrorLog(err)
		fmt.Fprintln(os.Stderr, "TurboSparx launcher error:", err)
		return 1
	}
	runBat := filepath.Join(appDir, "run.bat")
	if err := launchApp(runBat, passThrough); err != nil {
		writeErrorLog(err)
		fmt.Fprintln(os.Stderr, "TurboSparx launch error:", err)
		return 1
	}
	return 0
}

func appDataDir() (string, error) {
	if base := strings.TrimSpace(os.Getenv("LOCALAPPDATA")); base != "" {
		return filepath.Join(base, appFolderName), nil
	}
	if base, err := os.UserCacheDir(); err == nil && base != "" {
		return filepath.Join(base, appFolderName), nil
	}
	exe, err := os.Executable()
	if err != nil {
		return "", fmt.Errorf("find application data folder: %w", err)
	}
	return filepath.Join(filepath.Dir(exe), appFolderName+"Data"), nil
}

func ensureExtracted(appDir string) error {
	if payloadReady(appDir) {
		return nil
	}
	if err := extractPayload(appDir); err != nil {
		return err
	}
	if err := verifyPayload(appDir); err != nil {
		return err
	}
	marker := filepath.Join(appDir, payloadMarkerName)
	if err := os.WriteFile(marker, []byte(payloadMarker()), 0o644); err != nil {
		return fmt.Errorf("write launcher marker: %w", err)
	}
	return nil
}

const payloadMarkerName = ".winget_launcher_version"

func payloadDigest() string {
	sum := sha256.Sum256(payload)
	return fmt.Sprintf("%x", sum)
}

func payloadMarker() string {
	return launcherVersion + "\n" + payloadDigest() + "\n"
}

func payloadReady(appDir string) bool {
	marker, err := os.ReadFile(filepath.Join(appDir, payloadMarkerName))
	if err != nil || string(marker) != payloadMarker() {
		return false
	}
	return verifyPayload(appDir) == nil
}

func verifyPayload(root string) error {
	for _, relative := range requiredPayloadFiles {
		info, err := os.Stat(filepath.Join(root, filepath.FromSlash(relative)))
		if err != nil || info.IsDir() {
			return fmt.Errorf("extracted payload is missing %s", relative)
		}
	}
	return nil
}

func extractPayload(dest string) error {
	if len(payload) == 0 {
		return fmt.Errorf("embedded payload is empty")
	}
	reader, err := zip.NewReader(bytes.NewReader(payload), int64(len(payload)))
	if err != nil {
		return fmt.Errorf("embedded payload is not a valid ZIP: %w", err)
	}
	destAbs, err := filepath.Abs(dest)
	if err != nil {
		return fmt.Errorf("resolve extract folder: %w", err)
	}
	if err := os.MkdirAll(destAbs, 0o755); err != nil {
		return fmt.Errorf("create extract folder: %w", err)
	}
	extracted := 0
	for _, entry := range reader.File {
		name := strings.ReplaceAll(entry.Name, "\\", "/")
		clean := path.Clean(name)
		if clean == "." || clean == ".." || strings.HasPrefix(clean, "../") || strings.HasPrefix(clean, "/") {
			return fmt.Errorf("unsafe path in embedded payload: %q", entry.Name)
		}
		target := filepath.Join(destAbs, filepath.FromSlash(clean))
		relative, err := filepath.Rel(destAbs, target)
		if err != nil || relative == ".." || strings.HasPrefix(relative, ".."+string(filepath.Separator)) {
			return fmt.Errorf("unsafe path in embedded payload: %q", entry.Name)
		}
		if entry.FileInfo().IsDir() {
			if err := os.MkdirAll(target, 0o755); err != nil {
				return fmt.Errorf("create folder %s: %w", clean, err)
			}
			continue
		}
		if err := os.MkdirAll(filepath.Dir(target), 0o755); err != nil {
			return fmt.Errorf("create folder for %s: %w", clean, err)
		}
		if err := writeZipEntry(entry, target); err != nil {
			return err
		}
		extracted++
	}
	if extracted == 0 {
		return fmt.Errorf("embedded payload has no files")
	}
	return nil
}

func writeZipEntry(entry *zip.File, target string) error {
	rc, err := entry.Open()
	if err != nil {
		return fmt.Errorf("open embedded file %s: %w", entry.Name, err)
	}
	defer rc.Close()
	if err := os.MkdirAll(filepath.Dir(target), 0o755); err != nil {
		return fmt.Errorf("create folder for %s: %w", entry.Name, err)
	}
	temp := target + ".tmp"
	mode := entry.Mode().Perm()
	if mode == 0 {
		mode = 0o644
	}
	out, err := os.OpenFile(temp, os.O_CREATE|os.O_WRONLY|os.O_TRUNC, mode)
	if err != nil {
		return fmt.Errorf("create extracted file %s: %w", entry.Name, err)
	}
	_, copyErr := io.Copy(out, rc)
	closeErr := out.Close()
	if copyErr != nil {
		_ = os.Remove(temp)
		return fmt.Errorf("extract %s: %w", entry.Name, copyErr)
	}
	if closeErr != nil {
		_ = os.Remove(temp)
		return fmt.Errorf("close extracted file %s: %w", entry.Name, closeErr)
	}
	if err := os.Rename(temp, target); err != nil {
		_ = os.Remove(temp)
		return fmt.Errorf("write extracted file %s: %w", entry.Name, err)
	}
	_ = os.Chmod(target, mode)
	return nil
}

func writeErrorLog(err error) {
	file, openErr := os.OpenFile(filepath.Join(os.TempDir(), "turbosparx_launcher_error.log"), os.O_CREATE|os.O_WRONLY|os.O_APPEND, 0o644)
	if openErr != nil {
		return
	}
	defer file.Close()
	_, _ = fmt.Fprintf(file, "[%s] %v\n", time.Now().Format(time.RFC3339), err)
}
