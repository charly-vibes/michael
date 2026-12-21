default: check

# Generate all theme outputs into out/
build:
    uv run generators/gnome_terminal.py
    uv run generators/doom_emacs.py
    uv run generators/vscode.py
    uv run generators/ghostty.py
    uv run generators/windows_terminal.py
    uv run generators/highlightjs.py
    uv run generators/pi_theme.py
    uv run generators/tmux.py
    uv run generators/nushell.py
    uv run generators/helix.py

# Run benchmark gates + render corpus PNGs (full and 4-bit e-ink simulation)
check: build
    python3 bench/test_helix.py
    python3 bench/test_vscode.py
    uv run bench/check.py
    uv run bench/render.py

# Vision eval: pi grades rendered themes (needs OPENROUTER credit)
eval: build
    uv run bench/render.py
    uv run bench/eval.py --jobs 2

# Light eval: python corpus only, 4-bit, michael vs winning baseline (~6 images)
eval-quick: build
    uv run bench/eval.py --jobs 3 --quant 4bit --langs python \
        --themes "michael,solarized-light"

# Lint Python sources
lint:
    uv run ruff check bench generators

# Install: GNOME Terminal profiles via dconf
install-gnome: build
    dconf load /org/gnome/terminal/legacy/profiles:/ < out/gnome-terminal/michael-light.dconf
    dconf load /org/gnome/terminal/legacy/profiles:/ < out/gnome-terminal/michael-dark.dconf
    @echo "Set default profile in GNOME Terminal preferences."

# Install: Doom Emacs theme
install-doom: build
    mkdir -p ~/.doom.d/themes
    cp -f out/doom-emacs/doom-michael-*.el ~/.doom.d/themes/
    @echo "Add to ~/.doom.d/config.el: (custom-set-variables '(doom-theme 'doom-michael-dark))"

# Install: VS Code theme (as local extension — VS Code only discovers
# themes contributed by extensions, not loose files in Code/User)
install-vscode: build
    #!/bin/sh
    set -eu
    ext_dir=~/.vscode/extensions/charly.michael-theme
    rm -rf "$ext_dir"
    mkdir -p "$ext_dir/themes"
    cp -f out/vscode/michael-*-color-theme.json "$ext_dir/themes/"
    python3 generators/vscode_extension.py "$ext_dir"
    echo "Reload VS Code, then 'michael dark'/'michael light' via Preferences: Color Theme."

# Install: Helix editor theme
install-helix: build
    mkdir -p ~/.config/helix/themes
    cp -f out/helix/michael-*.toml ~/.config/helix/themes/
    @echo "Pick :theme michael-dark / michael-light in Helix."

# Render corpus + publish gallery assets (images + manifest) to site/
gallery: build
    uv run bench/render.py
    mkdir -p site/assets/gallery
    cp -f corpus/render/*.png site/assets/gallery/
    for f in corpus/render-color/*.png; do cp -f "$f" "site/assets/gallery/color-$(basename $f)"; done
    cp -f corpus/render/manifest.json site/assets/gallery/

clean:
    rm -rf out corpus/render
