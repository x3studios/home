//go:build windows

package main

import (
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"syscall"
)

const createNoWindow = 0x08000000

func launchApp(runBat string, extraArgs []string) error {
	comspec := strings.TrimSpace(os.Getenv("ComSpec"))
	if comspec == "" {
		comspec = "cmd.exe"
	}
	args := []string{"/d", "/c", "call", runBat}
	args = append(args, extraArgs...)
	cmd := exec.Command(comspec, args...)
	cmd.Dir = filepath.Dir(runBat)
	cmd.SysProcAttr = &syscall.SysProcAttr{HideWindow: true, CreationFlags: createNoWindow}
	return cmd.Start()
}
