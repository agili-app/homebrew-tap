// Compiled inside the pinned MyGO CLI. Only the installer and updater are used.
// Configuration comes from tap, never from the application checkout.
package main

import (
	"crypto/sha256"
	"encoding/json"
	"errors"
	"os"
	"path/filepath"
	"strings"

	"github.com/egoist/mygo/internal/update"
)

func finish() error {
	root, err := os.Getwd()
	if err != nil {
		return err
	}
	raw, err := os.ReadFile("packaging.json")
	if err != nil {
		return err
	}
	var c Config
	if err := json.Unmarshal(raw, &c); err != nil {
		return err
	}
	c.root = root
	target := os.Args[2]
	stage := filepath.Join(root, "input", target)
	items, err := os.ReadDir(stage)
	if err != nil {
		return err
	}
	var names []string
	for _, item := range items {
		names = append(names, item.Name())
	}
	if os.Args[1] == "installer" {
		// Keep NSIS translations without importing private language catalogs.
		c.langsRead = true
		c.langs = []appLanguage{{Tag: "en"}, {Tag: "ja"}, {Tag: "ko"}, {Tag: "zh-Hans"}, {Tag: "zh-Hant"}}
		setup, err := writeInstaller(&c, stage, root, c.executableName()+".exe",
			strings.TrimPrefix(target, "windows-"), names)
		if err != nil {
			return err
		}
		if setup == "" {
			return errors.New("no Windows installer")
		}
		if err := signWindows(&c, setup); err != nil {
			return err
		}
		return os.Rename(setup, filepath.Join(root, "packages", filepath.Base(setup)))
	}
	if releaseSigningKey == "" {
		return errors.New("no update key")
	}
	if _, err := writeArchive(&c, stage, target, names, ""); err != nil {
		return err
	}
	raw, err = os.ReadFile(filepath.Join(stage, update.ManifestName(target)))
	if err != nil {
		return err
	}
	var m update.Manifest
	if err := json.Unmarshal(raw, &m); err != nil {
		return err
	}
	public, err := update.ParsePublicKey(c.Updates.PublicKey)
	if err != nil {
		return err
	}
	check := func(kind, from, url, sig, sig2 string) error {
		data, err := os.ReadFile(filepath.Join(stage, filepath.Base(url)))
		if err != nil {
			return err
		}
		digest := sha256.Sum256(data)
		if err := update.Verify(public, digest[:], sig); err != nil {
			return err
		}
		file := update.File{App: c.Identifier, Kind: kind, Target: target, Version: c.Version, From: from}
		return update.VerifyFile(public, file, digest[:], sig2)
	}
	if err := check("archive", "", m.URL, m.Signature, m.Signature2); err != nil {
		return err
	}
	for _, delta := range m.Deltas {
		if err := check("delta", delta.From, delta.URL, delta.Signature, delta.Signature2); err != nil {
			return err
		}
	}
	return nil
}
