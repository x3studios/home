//go:build !windows

package main

import (
	"os/exec"
	"path/filepath"
)

func launchApp(runBat string, extraArgs []string) error {
	cmd := exec.Command(runBat, extraArgs...)
	cmd.Dir = filepath.Dir(runBat)
	return cmd.Start()
}
