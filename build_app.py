#!/usr/bin/env python3
"""
Build script — packages the GUI app into a standalone macOS .app / Windows .exe.

Usage:
    python build_app.py          # builds for current platform
    python build_app.py --clean  # clean previous build first

Requirements:
    pip install pyinstaller
"""

import os
import platform
import shutil
import subprocess
import sys

APP_NAME = "GCal Schedule Importer"
ENTRY_POINT = "gui_app.py"
ICON_FILE = "app_icon.icns"  # macOS icon (optional)


def main():
    clean = "--clean" in sys.argv

    base_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(base_dir)

    if clean:
        for d in ("build", "dist"):
            path = os.path.join(base_dir, d)
            if os.path.exists(path):
                print(f"Removing {d}/...")
                shutil.rmtree(path)
        spec = os.path.join(base_dir, f"{APP_NAME}.spec")
        if os.path.exists(spec):
            os.remove(spec)

    # Check if pyinstaller is available
    try:
        import PyInstaller  # noqa: F401
    except ImportError:
        print("PyInstaller not found. Installing...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "pyinstaller"])

    # Build the PyInstaller command
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--name", APP_NAME,
        "--windowed",         # no console window
        "--onedir",           # directory bundle (required for macOS .app)
        "--noconfirm",        # overwrite without asking
    ]

    # Platform-specific options
    system = platform.system()
    if system == "Darwin":
        # macOS: create a .app bundle
        if os.path.exists(ICON_FILE):
            cmd += ["--icon", ICON_FILE]
        # Bundle identifier for macOS
        cmd += ["--osx-bundle-identifier", "com.gcal-schedule-importer.app"]
    elif system == "Windows":
        icon_win = "app_icon.ico"
        if os.path.exists(icon_win):
            cmd += ["--icon", icon_win]

    # Hidden imports that PyInstaller might miss
    cmd += [
        "--hidden-import", "google.auth.transport.requests",
        "--hidden-import", "google_auth_oauthlib.flow",
        "--hidden-import", "googleapiclient.discovery",
        "--hidden-import", "google.oauth2.credentials",
        "--hidden-import", "google.auth.transport._http_client",
        "--hidden-import", "openpyxl",
    ]

    # Entry point
    cmd.append(ENTRY_POINT)

    print(f"Building '{APP_NAME}' for {system}...")
    print(f"Command: {' '.join(cmd)}\n")

    result = subprocess.run(cmd)

    if result.returncode == 0:
        dist_path = os.path.join(base_dir, "dist")
        print("\n" + "=" * 60)
        print(f"✅ Build successful!")
        print(f"   Output: {dist_path}")
        print()

        if system == "Darwin":
            app_path = os.path.join(dist_path, APP_NAME + ".app")
            # Remove macOS quarantine flag so the app won't be blocked
            print("   Removing quarantine attributes...")
            subprocess.run(["xattr", "-cr", app_path], check=False)
            print(f"   macOS app: {app_path}")
            print()
            print("   To distribute:")
            print(f"   1. Copy '{APP_NAME}.app' from dist/ to the target Mac")
            print(f"   2. Place 'credentials.json' in the SAME folder as the .app")
            print(f"   3. Right-click → Open (first time only), then double-click")
            print()
            print("   ⚠ If macOS blocks the app:")
            print(f"     xattr -cr '{app_path}'")
            print("     Or: System Settings → Privacy & Security → Open Anyway")
        elif system == "Windows":
            exe_path = os.path.join(dist_path, f"{APP_NAME}.exe")
            print(f"   Windows exe: {exe_path}")
            print()
            print("   To distribute:")
            print(f"   1. Copy '{APP_NAME}.exe' from dist/")
            print(f"   2. Place 'credentials.json' in the SAME folder as the .exe")
            print(f"   3. Double-click the .exe to run")
        else:
            print(f"   Linux binary: {dist_path}")
            print()
            print("   To distribute:")
            print(f"   1. Copy the entire '{APP_NAME}' folder from dist/")
            print(f"   2. Place 'credentials.json' in the SAME folder")
            print(f"   3. Run the binary")

        print("=" * 60)
    else:
        print(f"\n❌ Build failed with exit code {result.returncode}")
        sys.exit(1)


if __name__ == "__main__":
    main()
