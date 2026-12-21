#!/usr/bin/env python3
"""Write package.json for the michael local VS Code extension.

VS Code only discovers color themes via extension contribution points —
theme JSONs dropped into ~/.config/Code/User never appear in the picker.
Usage: python3 generators/vscode_extension.py <extension-dir>
Caller prepares <extension-dir>/themes/ (install.sh and justfile share this).
"""
import json
import os
import sys

VERSION = "1.0.0"

PKG = {
    "name": "michael-theme",
    "displayName": "michael",
    "description": "michael — grayscale-only theme for grayscale-forced displays (light + dark).",
    "version": VERSION,
    "publisher": "charly",
    "license": "SEE LICENSE IN LICENSE",
    "engines": {"vscode": "^1.50.0"},
    "categories": ["Themes"],
    "contributes": {
        "themes": [
            {"label": "michael dark", "uiTheme": "vs-dark", "path": "./themes/michael-dark-color-theme.json"},
            {"label": "michael light", "uiTheme": "vs", "path": "./themes/michael-light-color-theme.json"},
        ]
    },
}


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: vscode_extension.py <extension-dir>")
    ext_dir = os.path.abspath(sys.argv[1])
    os.makedirs(ext_dir, exist_ok=True)
    with open(os.path.join(ext_dir, "package.json"), "w") as fh:
        json.dump(PKG, fh, indent=2)
        fh.write("\n")
    print(ext_dir)


if __name__ == "__main__":
    main()
