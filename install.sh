#!/bin/sh
# michael installer — no uv, no just, stdlib-only generators.
# Usage: ./install.sh [targets...]     targets: gnome doom vscode ghostty tmux pi omp nushell helix windows
#        ./install.sh                  (auto: everything except windows)
set -eu
cd "$(dirname "$0")"

Targets="${*:-gnome doom vscode ghostty tmux pi omp nushell}"

# generate all outputs once (plain python3, no dependencies)
python3 generators/gnome_terminal.py    > /dev/null
python3 generators/doom_emacs.py        > /dev/null
python3 generators/vscode.py            > /dev/null
python3 generators/ghostty.py           > /dev/null
python3 generators/windows_terminal.py  > /dev/null
python3 generators/pi_theme.py          > /dev/null
python3 generators/tmux.py              > /dev/null
python3 generators/nushell.py           > /dev/null
python3 generators/helix.py             > /dev/null

for t in $Targets; do
  case "$t" in
    gnome)
      if ! command -v dconf >/dev/null 2>&1; then
        echo "gnome: dconf not found — skipping (outputs are in out/gnome-terminal/)"
        continue
      fi
      dconf load /org/gnome/terminal/legacy/profiles:/ < out/gnome-terminal/michael-light.dconf
      dconf load /org/gnome/terminal/legacy/profiles:/ < out/gnome-terminal/michael-dark.dconf
      sh out/gnome-terminal/register.sh
      echo "gnome: installed — pick 'michael light/dark' in Terminal preferences"
      ;;
    doom)
      mkdir -p ~/.doom.d/themes
      cp -f out/doom-emacs/doom-michael-*.el ~/.doom.d/themes/
      echo "doom: installed — add to ~/.doom.d/config.el:"
      echo "      (custom-set-variables '(doom-theme 'doom-michael-dark))"
      ;;
    vscode)
      ext_dir=~/.vscode/extensions/charly.michael-theme
      rm -rf "$ext_dir"
      mkdir -p "$ext_dir/themes"
      cp -f out/vscode/michael-*-color-theme.json "$ext_dir/themes/"
      python3 generators/vscode_extension.py "$ext_dir"
      echo "vscode: installed as local extension — reload VS Code, then pick"
      echo "  'michael dark' / 'michael light' in Preferences: Color Theme"
      ;;
    ghostty)
      mkdir -p ~/.config/ghostty/themes
      cp -f out/ghostty/michael-* ~/.config/ghostty/themes/
      echo "ghostty: installed — add to ~/.config/ghostty/config:"
      echo "  theme = light:michael-light,dark:michael-dark"
      echo "  cursor-style = bar"
      echo "  cursor-style-blink = false"
      ;;
    windows)
      echo "windows: schemes written to out/windows-terminal/michael-schemes.json"
      echo "  1. open Windows Terminal settings.json"
      echo "  2. merge the two objects into \"schemes\": [ ... ]"
      echo "  3. set \"colorScheme\": \"michael dark\" in your profile (or defaults)"
      echo "  4. recommended per-profile: \"cursorShape\": \"bar\", \"cursorBlinkingEnabled\": false"
      ;;
    tmux)
      mkdir -p ~/.config/tmux
      cp -f out/tmux/michael-*.tmux ~/.config/tmux/
      echo "tmux: installed — source from ~/.tmux.conf or a script:"
      echo "      tmux source-file ~/.config/tmux/michael-structure.tmux"
      echo "      tmux source-file ~/.config/tmux/michael-dark.tmux   # or michael-light"
      ;;
    pi)
      mkdir -p ~/.pi/agent/themes
      cp -f out/pi/michael-*.json ~/.pi/agent/themes/
      echo "pi: installed — /settings → Theme → michael-dark (or 'light')"
      ;;
    omp)
      mkdir -p ~/.omp/agent/themes
      cp -f out/omp/michael-*.json ~/.omp/agent/themes/
      echo "omp: installed — set in ~/.omp/agent/config.yml:"
      echo "      theme: { dark: michael-dark, light: michael-light }"
      ;;
    nushell)
      cp -f out/nushell/michael-dark.nu out/nushell/michael-light.nu out/nushell/michael-dark.json out/nushell/michael-light.json ~/.config/nushell/
      echo "nushell: installed — color-theme applied via ~/.cache/nushell-theme.json (tmux-theme)"
      ;;
    helix)
      mkdir -p ~/.config/helix/themes
      cp -f out/helix/michael-*.toml ~/.config/helix/themes/
      echo "helix: installed — :theme michael-dark (or set in ~/.config/helix/config.toml:)"
      echo '  theme = "michael-dark"'
      ;;
    *)
      echo "unknown target: $t (use: gnome doom vscode ghostty tmux pi omp nushell helix windows)" >&2
      exit 1
      ;;
  esac
done
