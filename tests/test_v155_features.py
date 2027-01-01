"""Offline feature tests for the v1.5.5 multi-platform release changes."""

from __future__ import annotations

import json
import os
import plistlib
import re
import shutil
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path

import pytest

import turbosparx_bot as bot

ROOT = Path(__file__).resolve().parents[1]
DOWNLOAD_ORDER = ["windows-zip", "macos", "chromeos", "linux", "android", "ios"]


def _read(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def test_v155_release_metadata_docs_and_changelog():
    text = _read("TurboSparx/app/turbosparx_bot.py")
    assert bot.APP_VERSION == "1.7.1"
    assert text.count('APP_VERSION = "1.7.1"') == 1
    start = text.index('"1.5.5": [')
    end = text.index('"1.5.4": [', start)
    notes = text[start:end].lower()
    for phrase in (
        "windows (.exe and .zip)",
        "macos",
        "chromeos",
        "linux",
        "android (.apk)",
        "ios (.ipa)",
        "windows exe, windows zip, macos, chromeos, linux, android and ios",
        "v1.5.5",
    ):
        assert phrase in notes, phrase
    assert 'version = "1.7.1"' in _read("pyproject.toml")

    readme = _read("README.md")
    for phrase in (
        "built for Windows, macOS, ChromeOS, Linux, Android and iOS",
        "TurboSparx-v<version>-01-windows.exe",
        "TurboSparx-v<version>-02-windows.zip",
        "TurboSparx-v<version>-03-macos.zip",
        "TurboSparx-v<version>-04-chromeos.zip",
        "TurboSparx-v<version>-05-linux.tar.gz",
        "TurboSparx-v<version>-06-android.apk",
        "TurboSparx-v<version>-07-ios.ipa",
        "numbered `01`–`07` filename prefixes",
        "full standalone TurboSparx mobile apps",
        "optional companion pairing",
        "6-character pairing code over home Wi-Fi",
    ):
        assert phrase in readme, phrase

    manifest = _read("TurboSparx/launcher/INSTALLER_FILES.txt")
    for phrase in (
        "v1.7.1 RELEASE DETAILS",
        "v1.5.5 RELEASE DETAILS",
        "macOS (.zip app bundle)",
        "ChromeOS (.zip)",
        "Linux (.tar.gz)",
        "Android (.apk)",
        "iOS (.ipa)",
        "launcher/unix/bootstrap.py",
        "launcher/unix/start.sh",
        "launcher/unix/install.sh",
        "launcher/unix/start-turbosparx.sh",
    ):
        assert phrase in manifest, phrase


def test_v155_website_lists_platforms_and_downloads_in_order():
    html = _read("index.html")
    section = html[html.index('<section class="downloads-box"'):]
    section = section[:section.index("</section>")]
    assert re.findall(r'data-asset="([^"]+)"', section) == DOWNLOAD_ORDER
    assert 'id="downloads-note"' in html
    assert "Latest stable release on GitHub" in html
    assert "updateDownloadsNote(release)" in html
    assert 'DOWNLOADS_NOTE_FALLBACK + " · " + tag' in html
    assert "getLatestStableRelease();" in html
    assert '<span id="dl-label">Download for Windows (.zip)</span>' in html
    for name in ("Windows", "macOS", "ChromeOS", "Linux", "Android", "iOS"):
        assert f"<span>{name}</span>" in html, name
    for slug in ("windows", "macos", "chromeos", "linux", "android", "ios"):
        assert f'<span class="chip {slug}">' in html, slug
        assert f'<span class="chip upcoming {slug}">' not in html, slug
    assert ".chip.chromeos svg" in html
    assert "PRIMARY_DOWNLOAD_LABEL" in html


def test_v155_website_asset_patterns_select_exact_assets(tmp_path):
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js is required for the asset pattern simulation")
    runner = r"""
const fs = require('fs');
const vm = require('vm');
const html = fs.readFileSync(process.argv[2], 'utf8');
const start = html.indexOf('const RELEASE_ASSET_PATTERNS = {');
if (start < 0) { console.error('patterns missing'); process.exit(2); }
const end = html.indexOf('};', start);
const source = html.slice(start, end + 2);
const sandbox = {};
vm.createContext(sandbox);
vm.runInContext(source + '\nglobalThis.__patterns = RELEASE_ASSET_PATTERNS;', sandbox);
const patterns = sandbox.__patterns;
const names = JSON.parse(process.argv[3]);
const found = {};
for (const name of names) {
  found[name] = Object.keys(patterns).filter(key => patterns[key].test(name));
}
console.log(JSON.stringify(found));
"""
    names = [
        "TurboSparx-v1.7.1-01-windows.exe",
        "TurboSparx-v1.7.1-02-windows.zip",
        "TurboSparx-v1.7.1-03-macos.zip",
        "TurboSparx-v1.7.1-04-chromeos.zip",
        "TurboSparx-v1.7.1-05-linux.tar.gz",
        "TurboSparx-v1.7.1-06-android.apk",
        "TurboSparx-v1.7.1-07-ios.ipa",
        "TurboSparx-v1.7.1-manifests.zip",
        "TurboSparx-v1.7.1.sha256",
    ]
    runner_path = tmp_path / "asset_patterns.js"
    runner_path.write_text(runner, encoding="utf-8")
    completed = subprocess.run(
        [node, str(runner_path), str(ROOT / "index.html"), json.dumps(names)],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr
    found = json.loads(completed.stdout)
    expected = {
        "TurboSparx-v1.7.1-01-windows.exe": ["windows-exe"],
        "TurboSparx-v1.7.1-02-windows.zip": ["windows-zip"],
        "TurboSparx-v1.7.1-03-macos.zip": ["macos"],
        "TurboSparx-v1.7.1-04-chromeos.zip": ["chromeos"],
        "TurboSparx-v1.7.1-05-linux.tar.gz": ["linux"],
        "TurboSparx-v1.7.1-06-android.apk": ["android"],
        "TurboSparx-v1.7.1-07-ios.ipa": ["ios"],
        "TurboSparx-v1.7.1-manifests.zip": [],
        "TurboSparx-v1.7.1.sha256": [],
    }
    assert found == expected
    full_release = [
        "TurboSparx-v1.7.1-01-windows.exe",
        "TurboSparx-v1.7.1-02-windows.zip",
        "TurboSparx-v1.7.1-03-macos.zip",
        "TurboSparx-v1.7.1-04-chromeos.zip",
        "TurboSparx-v1.7.1-05-linux.tar.gz",
        "TurboSparx-v1.7.1-06-android.apk",
        "TurboSparx-v1.7.1-07-ios.ipa",
        "TurboSparx-v1.7.1-manifests.zip",
        "TurboSparx-v1.7.1.sha256",
        "turbosparx.json",
        "x3studios.TurboSparx.installer.yaml",
        "x3studios.TurboSparx.locale.en-GB.yaml",
        "x3studios.TurboSparx.yaml",
    ]
    assert sorted(full_release, key=str.lower) == full_release


def test_v155_release_workflow_builds_all_platforms_and_publishes_in_order():
    workflow = _read(".github/workflows/release.yml")
    expected_assets = [
        "TurboSparx-$TAG-02-windows.zip",
        "TurboSparx-$TAG-03-macos.zip",
        "TurboSparx-$TAG-04-chromeos.zip",
        "TurboSparx-$TAG-05-linux.tar.gz",
        "TurboSparx-$TAG-06-android.apk",
        "TurboSparx-$TAG-07-ios.ipa",
        "TurboSparx-$TAG-manifests.zip",
        "TurboSparx-$TAG.sha256",
    ]
    assets_match = re.search(r"\n          assets=\(\n(.*?)\n          \)", workflow, re.S)
    expected_match = re.search(r"\n          expected_names=\(\n(.*?)\n          \)", workflow, re.S)
    assert assets_match and expected_match
    assert "clamscan --recursive" in workflow
    assert "01-windows.exe" not in assets_match.group(1)
    assert re.findall(r'"([^"]+)"', assets_match.group(1)) == expected_assets
    assert re.findall(r'"([^"]+)"', expected_match.group(1)) == expected_assets

    for needle in (
        "uses: actions/download-artifact@v4",
        "name: windows-exe-zip",
        "name: unix-files",
        "name: android-files",
        "name: ios-files",
        "name: windows-manifests",
        "scripts/build_platform_packages.py",
        "scripts/build_android_apk.sh",
        "scripts/build_ios_ipa.sh",
        "needs: [prepare, windows, unix, android, apple]",
        "for asset in \"${assets[@]}\"; do",
        "gh release upload \"$TAG\" \"$asset\" --repo \"$repo\"",
        "gh release delete-asset \"$TAG\" \"$name\" --repo \"$repo\" --yes",
        "Published asset order:",
        "missing app executable",
    ):
        if needle == "missing app executable":
            assert needle in _read("scripts/build_ios_ipa.sh"), needle
        else:
            assert needle in workflow, needle
    assert "download-artifact@v4\n        with:\n          path: release\n          pattern:" not in workflow
    assert "--clobber" not in workflow
    publish_step = workflow[workflow.index("name: Publish assets in the required order"):]
    assert publish_step.index("for asset in \"${assets[@]}\"; do") < publish_step.index("mapfile -t published")
    assert publish_step.index("gh release create \"$TAG\"") < publish_step.index("for asset in \"${assets[@]}\"; do")


@pytest.mark.skipif(os.name == "nt", reason="POSIX package building and install.sh run on POSIX")
def test_v155_posix_packages_build_with_valid_layout_and_launchers(tmp_path):
    completed = subprocess.run(
        [sys.executable, "scripts/build_platform_packages.py", "--output-dir", str(tmp_path)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr
    macos = tmp_path / "TurboSparx-v1.7.1-03-macos.zip"
    chromeos = tmp_path / "TurboSparx-v1.7.1-04-chromeos.zip"
    linux = tmp_path / "TurboSparx-v1.7.1-05-linux.tar.gz"
    assert macos.is_file() and chromeos.is_file() and linux.is_file()

    with zipfile.ZipFile(macos) as archive:
        names = set(archive.namelist())
        for required in (
            "TurboSparx.app/Contents/Info.plist",
            "TurboSparx.app/Contents/MacOS/TurboSparx",
            "TurboSparx.app/Contents/PkgInfo",
            "TurboSparx.app/Contents/Resources/payload/app/turbosparx_bot.py",
            "TurboSparx.app/Contents/Resources/payload/icons/provider-openai.svg",
            "TurboSparx.app/Contents/Resources/payload/launcher/unix/bootstrap.py",
            "TurboSparx.app/Contents/Resources/payload/launcher/unix/start.sh",
            "README-macOS.txt",
        ):
            assert required in names, required
        launcher_info = archive.getinfo("TurboSparx.app/Contents/MacOS/TurboSparx")
        assert (launcher_info.external_attr >> 16) & 0o111
        info = plistlib.loads(archive.read("TurboSparx.app/Contents/Info.plist"))
        assert info["CFBundleShortVersionString"] == bot.APP_VERSION
        assert info["CFBundleIdentifier"] == "com.x3studios.turbosparx"
        launcher = archive.read("TurboSparx.app/Contents/MacOS/TurboSparx").decode("utf-8")
        assert "Application Support/TurboSparx/TurboSparx" in launcher
        assert "runtime" not in launcher.split("for item in")[1].split("; do")[0]

    for archive_path, root_folder, readme_name in (
        (chromeos, "TurboSparx", "Install-on-ChromeOS.txt"),
        (None, "TurboSparx", "README-Linux.txt"),
    ):
        if archive_path is not None:
            with zipfile.ZipFile(archive_path) as archive:
                names = set(archive.namelist())
                prefix = f"{root_folder}/"
                for suffix in (
                    "start-turbosparx.sh",
                    "install.sh",
                    "launcher/unix/start.sh",
                    "launcher/unix/bootstrap.py",
                    "app/turbosparx_bot.py",
                    "icons/provider-gemini.svg",
                    readme_name,
                ):
                    assert prefix + suffix in names, prefix + suffix
                mode = archive.getinfo(prefix + "install.sh").external_attr >> 16
                assert mode & 0o111
        else:
            with tarfile.open(linux, "r:gz") as archive:
                members = {member.name: member for member in archive.getmembers()}
                prefix = f"{root_folder}/"
                for suffix in (
                    "start-turbosparx.sh",
                    "install.sh",
                    "launcher/unix/start.sh",
                    "launcher/unix/bootstrap.py",
                    "app/turbosparx_bot.py",
                    "icons/provider-gemini.svg",
                    readme_name,
                ):
                    assert prefix + suffix in members, prefix + suffix
                assert members[prefix + "start-turbosparx.sh"].mode & 0o111
                assert members[prefix + "launcher/unix/bootstrap.py"].mode & 0o111

    assert "export PATH=\"$PATH:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin\"" in _read("TurboSparx/launcher/unix/start.sh")
    bootstrap = _read("TurboSparx/launcher/unix/bootstrap.py")
    for needle in (
        "google-genai==3.12.0",
        "playwright==1.66.1",
        '"playwright", "install", "chromium"',
        "setup_ready.txt",
        "startup.log",
        "SPARX_ROOT",
        "PLAYWRIGHT_BROWSERS_PATH",
        "os.execve",
        "keyboard",
        "install_optional_keyboard" if "install_optional_keyboard" in bootstrap else "keyboard_cmd",
    ):
        assert needle in bootstrap, needle
    install_script = _read("TurboSparx/launcher/unix/install.sh")
    assert 'SOURCE="${TURBOSPARX_PACKAGE_ROOT:-' in install_script
    assert 'rm -rf "$TARGET/app" "$TARGET/launcher" "$TARGET/icons"' in install_script

    # Run the top-level install.sh from the real extracted Linux package. The
    # installed copy must be launchable and must keep saved user data.
    extracted = tmp_path / "extracted"
    with tarfile.open(linux, "r:gz") as archive:
        archive.extractall(extracted, filter="data")
    package_root = extracted / "TurboSparx"
    assert (package_root / "app" / "turbosparx_bot.py").is_file()
    assert (package_root / "launcher" / "unix" / "start.sh").is_file()
    assert "start-turbosparx.sh" in (package_root / "README.md").read_text(encoding="utf-8")
    assert "run.bat" not in (package_root / "README.md").read_text(encoding="utf-8")
    assert "TURBOSPARX_PACKAGE_ROOT" in (package_root / "install.sh").read_text(encoding="utf-8")
    home = tmp_path / "home"
    data_home = tmp_path / "data"
    target = data_home / "turbosparx"
    saved_files = {
        "profiles.json": '{"profiles": ["keep"]}',
        "ai_config.json": '{"provider": "gemini"}',
        "apikey.enc": "encrypted-key",
        "bookwork_codes.txt": "CODE=42",
        "runtime/saved_runtime.txt": "runtime-keep",
    }
    for relative, content in saved_files.items():
        path = target / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    env = os.environ.copy()
    env["HOME"] = str(home)
    env["XDG_DATA_HOME"] = str(data_home)
    install = subprocess.run(
        ["bash", str(package_root / "install.sh")],
        capture_output=True,
        text=True,
        env=env,
        timeout=30,
        check=False,
    )
    assert install.returncode == 0, install.stdout + install.stderr
    assert (target / "app" / "turbosparx_bot.py").is_file()
    assert (target / "icons" / "provider-openai.svg").is_file()
    assert (target / "launcher" / "unix" / "start.sh").is_file()
    assert (target / "start-turbosparx.sh").is_file()
    for relative, content in saved_files.items():
        assert (target / relative).read_text(encoding="utf-8") == content, relative
    desktop_file = data_home / "applications" / "turbosparx.desktop"
    assert desktop_file.is_file()
    desktop_text = desktop_file.read_text(encoding="utf-8")
    assert f'Exec=/bin/bash "{target}/launcher/unix/start.sh"' in desktop_text
    assert f"Path={target}" in desktop_text

    # A second install from another extracted copy (an update) keeps user data too.
    extracted2 = tmp_path / "extracted-update"
    with tarfile.open(linux, "r:gz") as archive:
        archive.extractall(extracted2, filter="data")
    install2 = subprocess.run(
        ["bash", str(extracted2 / "TurboSparx" / "install.sh")],
        capture_output=True,
        text=True,
        env=env,
        timeout=30,
        check=False,
    )
    assert install2.returncode == 0, install2.stdout + install2.stderr
    for relative, content in saved_files.items():
        assert (target / relative).read_text(encoding="utf-8") == content, relative


@pytest.mark.skipif(os.name == "nt", reason="macOS LaunchServices detection test runs on POSIX")
def test_v155_macos_default_browser_detection(monkeypatch):
    import plistlib

    class Result:
        returncode = 0
        stdout = b""

    def fake_run(args, **kwargs):
        assert args[0] == "/usr/bin/defaults"
        return Result()

    monkeypatch.setattr(bot.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(bot.shutil, "which", lambda name: "/usr/bin/defaults" if name == "defaults" else None)
    monkeypatch.setattr(bot.subprocess, "run", fake_run)
    for bundle, expected in (
        ("com.google.chrome", "chrome"),
        ("org.mozilla.firefox", "firefox"),
        ("com.brave.Browser", "brave"),
        ("com.microsoft.edgemac", "edge"),
        ("com.apple.Safari", "safari"),
    ):
        Result.stdout = plistlib.dumps({
            "LSHandlers": [
                {"LSHandlerURLScheme": "mailto", "LSHandlerRoleAll": "com.apple.mail"},
                {"LSHandlerURLScheme": "https", "LSHandlerRoleAll": bundle},
            ]
        })
        assert bot.detect_windows_default_browser() == expected, bundle


def test_v155_launcher_ui_uses_platform_wording_on_posix():
    ui = _read("TurboSparx/app/launcher_ui.py")
    for needle in (
        "TS_UI_IS_WINDOWS",
        "TS_PLATFORM_REPLACEMENTS",
        "tsLocalisePlatformText",
        "your user crontab",
        "Automatic - system default (recommended)",
        "in your user account.",
        "Create app shortcut",
    ):
        assert needle in ui, needle
    # Windows wording stays in the HTML for Windows users and existing tests.
    assert "Uses Windows Task Scheduler for every enabled run.</div>" in ui
    assert "Automatic - Windows default (recommended)" in ui


def test_v155_android_and_ios_packaging_sources_and_scripts():
    android_script = _read("scripts/build_android_apk.sh")
    for needle in (
        "aapt2",
        "d8",
        "zipalign",
        "apksigner",
        "com/x3studios/turbosparx/MainActivity.java",
        "packaging/android/AndroidManifest.xml",
        "packaging/android/src/com/x3studios/turbosparx/MainActivity.java",
        "__VERSION_CODE__",
        "__VERSION__",
        "scripts/build_mobile_bundle.py",
        "$WORK/assets/www",
        "-A \"$WORK/assets\"",
        "assets/www/index.html",
        "assets/www/turbosparx-mobile-bridge.js",
        "assets/www/image.png",
        "assets/www/icons/",
    ):
        assert needle in android_script, needle
    manifest = _read("packaging/android/AndroidManifest.xml")
    for needle in (
        'package="com.x3studios.turbosparx"',
        'android:versionCode="__VERSION_CODE__"',
        'android:versionName="__VERSION__"',
        "android.permission.INTERNET",
        'android:name=".MainActivity"',
        'android:exported="true"',
        'android:usesCleartextTraffic="true"',
        'android:hardwareAccelerated="true"',
        'android:minSdkVersion="24"',
    ):
        assert needle in manifest, needle
    activity = _read("packaging/android/src/com/x3studios/turbosparx/MainActivity.java")
    for needle in (
        "package com.x3studios.turbosparx;",
        "file:///android_asset/www/index.html",
        'ASSET_BASE_URL = "file:///android_asset/www/"',
        'JS_INTERFACE_NAME = "TurboSparxMobile"',
        "@JavascriptInterface",
        "addJavascriptInterface(mobileBridge, JS_INTERFACE_NAME)",
        "webView.loadUrl(APP_URL)",
        "WebView",
        "setJavaScriptEnabled(true)",
        "setDomStorageEnabled(true)",
        "setAllowFileAccessFromFileURLs(true)",
        "setAllowUniversalAccessFromFileURLs(true)",
        "shouldOverrideUrlLoading",
        "openInSystemBrowser",
        "showLoadError",
        "onBackPressed",
        "getPlatform()",
    ):
        assert needle in activity, needle
    for removed in (
        "https://x3studios.github.io/home/",
        "DownloadManager",
        "setDownloadListener",
        "setDestinationInExternalPublicDir",
        "Build.VERSION_CODES.Q",
    ):
        assert removed not in activity, removed

    ios_script = _read("scripts/build_ios_ipa.sh")
    for needle in (
        "xcrun --sdk iphoneos clang",
        "arm64-apple-ios15.0",
        "codesign --force --sign -",
        "packaging/ios/Info.plist",
        "packaging/ios/Sources/main.m",
        "scripts/build_mobile_bundle.py",
        "Payload/TurboSparx.app/TurboSparx",
        "Payload/TurboSparx.app/Info.plist",
        "Payload/TurboSparx.app/www/index.html",
        "Payload/TurboSparx.app/www/turbosparx-mobile-bridge.js",
        "Payload/TurboSparx.app/www/image.png",
        "Payload/TurboSparx.app/www/icons/",
        "unzip -l",
    ):
        assert needle in ios_script, needle
    plist = _read("packaging/ios/Info.plist")
    for needle in (
        "com.x3studios.turbosparx",
        "<string>__VERSION__</string>",
        "<string>__BUILD__</string>",
        "<key>MinimumOSVersion</key>",
        "<string>15.0</string>",
        "<string>iPhoneOS</string>",
        "<key>NSAppTransportSecurity</key>",
        "<key>NSAllowsArbitraryLoads</key>",
        "<key>NSAllowsLocalNetworking</key>",
        "<key>NSLocalNetworkUsageDescription</key>",
        "<key>UIDeviceFamily</key>",
        "<integer>2</integer>",
    ):
        assert needle in plist, needle
    swift = _read("packaging/ios/Sources/main.swift")
    for needle in (
        "import UIKit",
        "import WebKit",
        "WKWebView",
        "WKUIDelegate",
        "WKScriptMessageHandler",
        'bridgeName = "turbosparxMobile"',
        "window.webkit.messageHandlers.turbosparxMobile.postMessage",
        "WKUserScript",
        "loadFileURL",
        'forResource: "index"',
        'subdirectory: "www"',
        "showLoadErrorPage",
        "openExternalURL",
        "decisionHandler(.cancel)",
        "UIApplicationMain",
    ):
        assert needle in swift, needle
    for removed in (
        "https://x3studios.github.io/home/",
        "showOfflinePage",
        "homeURL = URL(string:",
        "WebViewController.homeURL",
        "releases/download/",
    ):
        assert removed not in swift, removed
    for readme in (
        "packaging/android/README-Android.txt",
        "packaging/ios/README-iOS.txt",
        "packaging/macos/README-macOS.txt",
        "packaging/linux/README-Linux.txt",
        "packaging/chromeos/Install-on-ChromeOS.txt",
    ):
        text = _read(readme)
        assert "TurboSparx" in text, readme
    for readme in (
        "packaging/android/README-Android.txt",
        "packaging/ios/README-iOS.txt",
        "packaging/chromeos/Install-on-ChromeOS.txt",
    ):
        text = _read(readme)
        for phrase in ("standalone", "6-character pairing code", "home Wi-Fi"):
            assert phrase.lower() in text.lower(), (readme, phrase)
    for readme in (
        "packaging/android/README-Android.txt",
        "packaging/ios/README-iOS.txt",
    ):
        text = _read(readme)
        for phrase in ("Settings > Phone & Tablet", "v1.7.1", "desktop"):
            assert phrase.lower() in text.lower(), (readme, phrase)


def test_v155_windows_updater_selects_numbered_windows_zip():
    assets = []
    for name in (
        "TurboSparx-v1.7.1-03-macos.zip",
        "TurboSparx-v1.7.1-04-chromeos.zip",
        "TurboSparx-v1.7.1-manifests.zip",
        "TurboSparx-v1.7.1-02-windows.zip",
        "TurboSparx-v1.7.1-05-linux.tar.gz",
        "TurboSparx-v1.7.1.sha256",
    ):
        assets.append({
            "name": name,
            "browser_download_url": f"https://github.com/x3studios/home/releases/download/v1.7.1/{name}",
            "size": 100,
        })
    payload = {
        "tag_name": "v1.7.1",
        "name": "TurboSparx v1.7.1",
        "draft": False,
        "prerelease": False,
        "html_url": "https://github.com/x3studios/home/releases/tag/v1.7.1",
        "published_at": "2027-01-09T15:00:00Z",
        "assets": assets,
    }
    info = bot._stable_release_info(payload)
    assert info["version"] == "1.7.1"
    assert info["asset_name"] == "TurboSparx-v1.7.1-02-windows.zip"
    assert info["asset_url"].endswith("/TurboSparx-v1.7.1-02-windows.zip")


def test_v155_bot_platform_helpers_and_posix_update_guard(tmp_path, monkeypatch):
    chromium_names = bot._playwright_engine_executable_names("chromium")
    assert "chrome" in chromium_names and "Chromium" in chromium_names
    assert "Google Chrome for Testing" in chromium_names
    assert "firefox" in bot._playwright_engine_executable_names("firefox")
    assert bot._playwright_engine_executable_names("unknown") == ()

    monkeypatch.setattr(bot, "IN_APP_UPDATES_SUPPORTED", False)
    assert ("Windows package" in bot.POSIX_UPDATE_MESSAGE)
    assert "GitHub Releases" in bot.POSIX_UPDATE_MESSAGE
    assert bot.apply_update({"version": "1.7.1"}) == (False, bot.POSIX_UPDATE_MESSAGE)
    assert bot.restart_to_install_update() == (False, bot.POSIX_UPDATE_MESSAGE)

    assert bot._posix_shortcut_supported(ROOT / "TurboSparx")
    script = tmp_path / "launcher" / "unix" / "start.sh"
    script.parent.mkdir(parents=True)
    script.write_text("#!/bin/bash\n", encoding="utf-8")
    assert bot._posix_shortcut_supported(tmp_path)


@pytest.mark.skipif(os.name == "nt", reason="macOS and Linux browser paths use POSIX Path.home()")
def test_v155_browser_discovery_supports_macos_and_linux(tmp_path, monkeypatch):
    chrome = tmp_path / "Applications" / "Google Chrome.app" / "Contents" / "MacOS" / "Google Chrome"
    chrome.parent.mkdir(parents=True)
    chrome.write_text("", encoding="utf-8")
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr(bot.platform, "system", lambda: "Darwin")
    found = bot.find_browser_paths()
    assert found["chrome"] == str(chrome)
    assert found["firefox"] is None

    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    brave = bin_dir / "brave-browser"
    linux_chrome = bin_dir / "google-chrome-stable"
    firefox = bin_dir / "firefox"
    for path in (brave, linux_chrome, firefox):
        path.write_text("", encoding="utf-8")
    monkeypatch.setenv("BRAVE_PATH", str(brave))
    mapping = {
        "google-chrome-stable": str(linux_chrome),
        "firefox-esr": str(firefox),
    }
    monkeypatch.setattr(bot.shutil, "which", lambda name: mapping.get(name))
    monkeypatch.setattr(bot.platform, "system", lambda: "Linux")
    found = bot.find_browser_paths()
    assert found == {
        "brave": str(brave),
        "edge": None,
        "chrome": str(linux_chrome),
        "firefox": str(firefox),
    }


def test_v155_posix_schedules_use_user_crontab(tmp_path, monkeypatch):
    script = tmp_path / "launcher" / "unix" / "start.sh"
    script.parent.mkdir(parents=True)
    script.write_text("#!/bin/bash\n", encoding="utf-8")
    state = {"crontab": "MAILTO=student@example.com"}
    calls = []

    def fake_run(args, input=None, **kwargs):
        calls.append((args, input))
        if args[1:] == ["-l"]:
            return subprocess.CompletedProcess(args, 0, state["crontab"], "")
        state["crontab"] = input or ""
        return subprocess.CompletedProcess(args, 0, "", "")

    monkeypatch.setattr(bot.shutil, "which", lambda name: "/usr/bin/crontab" if name == "crontab" else None)
    monkeypatch.setattr(bot.subprocess, "run", fake_run)
    schedules = [{"id": "study1", "time": "07:30", "days": [0, 2, 4], "enabled": True, "queue": True}]
    result = bot._sync_posix_scheduled_tasks(schedules, tmp_path)
    assert result["ok"] is True
    assert "MAILTO=student@example.com" in state["crontab"]
    assert bot.POSIX_CRON_START in state["crontab"]
    assert "30 7 * * 0,2,4 /bin/bash " in state["crontab"]
    assert "--scheduled # TurboSparx-Schedule-study1" in state["crontab"]
    assert str(script) in state["crontab"]

    disabled = [{"id": "study1", "time": "07:30", "days": [0, 2, 4], "enabled": False, "queue": True}]
    result = bot._sync_posix_scheduled_tasks(disabled, tmp_path)
    assert result["ok"] is True
    assert bot.POSIX_CRON_START not in state["crontab"]
    assert "MAILTO=student@example.com" in state["crontab"]

    monkeypatch.setattr(bot.shutil, "which", lambda name: None)
    missing = bot._sync_posix_scheduled_tasks(schedules, tmp_path)
    assert missing["ok"] is False
    assert "cron" in missing["message"].lower()


@pytest.mark.skipif(os.name == "nt", reason="POSIX desktop shortcuts use POSIX paths")
def test_v155_posix_shortcuts_and_notification(tmp_path, monkeypatch):
    root = tmp_path / "TurboSparx"
    script = root / "launcher" / "unix" / "start.sh"
    script.parent.mkdir(parents=True)
    script.write_text("#!/bin/bash\n", encoding="utf-8")
    (root / "image.png").write_bytes(b"")
    monkeypatch.setenv("HOME", str(tmp_path / "home"))

    monkeypatch.setattr(bot.platform, "system", lambda: "Linux")
    ok, message = bot._create_posix_shortcut("startmenu", "TurboSparx", root)
    assert ok and "Start Menu" in message
    desktop_entry = tmp_path / "home" / ".local" / "share" / "applications" / "turbosparx.desktop"
    content = desktop_entry.read_text(encoding="utf-8")
    assert "[Desktop Entry]" in content
    assert f'Exec=/bin/bash "{script}"' in content
    assert "Terminal=false" in content
    ok, _ = bot._create_posix_shortcut("desktop", "TurboSparx", root)
    assert ok and (tmp_path / "home" / "Desktop" / "TurboSparx.desktop").is_file()

    monkeypatch.setattr(bot.platform, "system", lambda: "Darwin")
    ok, _ = bot._create_posix_shortcut("startmenu", "TurboSparx", root)
    assert ok
    app_launcher = tmp_path / "home" / "Applications" / "TurboSparx.app" / "Contents" / "MacOS" / "TurboSparx"
    assert app_launcher.is_file() and os.access(app_launcher, os.X_OK)
    assert "com.x3studios.turbosparx" in (
        tmp_path / "home" / "Applications" / "TurboSparx.app" / "Contents" / "Info.plist"
    ).read_text(encoding="utf-8")
    ok, _ = bot._create_posix_shortcut("desktop", "TurboSparx", root)
    assert ok and (tmp_path / "home" / "Desktop" / "TurboSparx.command").is_file()

    monkeypatch.delenv("TURBOSPARX_DISABLE_NOTIFY", raising=False)
    monkeypatch.setattr(bot, "APP_ROOT_DIR", tmp_path / "empty-root")
    monkeypatch.setattr(bot, "IS_MACOS", True)
    monkeypatch.setattr(bot.shutil, "which", lambda name: "/usr/bin/osascript" if name == "osascript" else None)
    popen_calls = []

    def fake_popen(args, **kwargs):
        popen_calls.append(args)
        return None

    monkeypatch.setattr(bot.subprocess, "Popen", fake_popen)
    bot.notify_scheduled_done("Queue finished")
    assert popen_calls and popen_calls[0][0] == "osascript"
    assert "Queue finished" in popen_calls[0][2]

@pytest.mark.skipif(os.name == "nt", reason="POSIX maintenance helper and headless scheduled browser")
def test_v155_posix_maintenance_and_headless_scheduled_browser(tmp_path, monkeypatch):
    monkeypatch.setenv("TURBOSPARX_SCHEDULED", "1")
    monkeypatch.delenv("DISPLAY", raising=False)
    monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
    assert bot.scheduled_browser_headless() is True
    monkeypatch.setenv("DISPLAY", ":99")
    assert bot.scheduled_browser_headless() is False
    monkeypatch.setenv("WAYLAND_DISPLAY", "wayland-0")
    monkeypatch.delenv("DISPLAY", raising=False)
    assert bot.scheduled_browser_headless() is False
    monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
    monkeypatch.delenv("TURBOSPARX_SCHEDULED", raising=False)
    assert bot.scheduled_browser_headless() is False

    from maintenance_script import _POSIX_POST_EXIT_MAINTENANCE_SCRIPT

    helper = tmp_path / "maint.sh"
    helper.write_text(_POSIX_POST_EXIT_MAINTENANCE_SCRIPT, encoding="utf-8")
    helper.chmod(0o700)

    # clear-cache removes runtime and the response cache, keeps profiles, and relaunches.
    clear_root = tmp_path / "clear-root"
    (clear_root / "app").mkdir(parents=True)
    (clear_root / "app" / "turbosparx_bot.py").write_text("", encoding="utf-8")
    start_script = clear_root / "launcher" / "unix" / "start.sh"
    start_script.parent.mkdir(parents=True)
    marker = tmp_path / "relaunch-marker.txt"
    start_script.write_text(f"#!/bin/bash\necho relaunched > '{marker}'\n", encoding="utf-8")
    start_script.chmod(0o755)
    (clear_root / "runtime").mkdir()
    (clear_root / "runtime" / "cache.bin").write_text("cache", encoding="utf-8")
    (clear_root / "response_cache.json").write_text("{}", encoding="utf-8")
    (clear_root / "profiles.json").write_text("keep", encoding="utf-8")
    completed = subprocess.run(
        ["/bin/sh", str(helper), "clear-cache", "99999999", str(clear_root)],
        capture_output=True, text=True, timeout=20, check=False,
    )
    assert completed.returncode == 0, completed.stderr
    assert not (clear_root / "runtime").exists()
    assert not (clear_root / "response_cache.json").exists()
    assert (clear_root / "profiles.json").read_text(encoding="utf-8") == "keep"
    deadline = __import__("time").monotonic() + 3
    while not marker.is_file() and __import__("time").monotonic() < deadline:
        __import__("time").sleep(0.1)
    assert marker.is_file() and "relaunched" in marker.read_text(encoding="utf-8")

    # The helper deletes itself after one run; write a fresh copy for uninstall.
    helper.write_text(_POSIX_POST_EXIT_MAINTENANCE_SCRIPT, encoding="utf-8")
    helper.chmod(0o700)

    # uninstall removes the app folder and its desktop entries.
    uninstall_root = tmp_path / "uninstall-root"
    (uninstall_root / "app").mkdir(parents=True)
    (uninstall_root / "app" / "turbosparx_bot.py").write_text("", encoding="utf-8")
    uninstall_script = uninstall_root / "launcher" / "unix" / "start.sh"
    uninstall_script.parent.mkdir(parents=True)
    uninstall_script.write_text("#!/bin/bash\n", encoding="utf-8")
    home = tmp_path / "maint-home"
    desktop_entry = home / ".local" / "share" / "applications" / "turbosparx.desktop"
    desktop_entry.parent.mkdir(parents=True)
    desktop_entry.write_text("entry", encoding="utf-8")
    env = os.environ.copy()
    env["HOME"] = str(home)
    env.pop("XDG_DATA_HOME", None)
    completed = subprocess.run(
        ["/bin/sh", str(helper), "uninstall", "99999999", str(uninstall_root)],
        capture_output=True, text=True, timeout=20, check=False, env=env,
    )
    assert completed.returncode == 0, completed.stderr
    assert not uninstall_root.exists()
    assert not desktop_entry.exists()

    # schedule_post_exit_action validates a POSIX package folder and starts the sh helper.
    fake_pkg = tmp_path / "fake-package-root"
    (fake_pkg / "app").mkdir(parents=True)
    (fake_pkg / "app" / "turbosparx_bot.py").write_text("", encoding="utf-8")
    fake_launcher = fake_pkg / "launcher" / "unix" / "start.sh"
    fake_launcher.parent.mkdir(parents=True)
    fake_launcher.write_text("#!/bin/bash\n", encoding="utf-8")
    monkeypatch.setattr(bot, "APP_ROOT_DIR", fake_pkg)
    monkeypatch.delenv("TEMP", raising=False)
    monkeypatch.setattr(bot.tempfile, "gettempdir", lambda: str(tmp_path))
    calls = []

    def fake_popen(args, **kwargs):
        calls.append((args, kwargs))
        return None

    monkeypatch.setattr(bot.subprocess, "Popen", fake_popen)
    ok, error = bot.schedule_post_exit_action("clear-cache")
    assert (ok, error) == (True, "")
    assert calls and calls[0][0][0] == "/bin/sh"
    assert calls[0][1].get("start_new_session") is True
