#!/usr/bin/env python3
"""Generate tmux status/pane styles for both variants.

Compact status bar (clock only on the right) — sized for phones over SSH.
Source with:  tmux source-file out/tmux/michael-dark.tmux
"""
import json
import os


def load():
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, '..', 'ramp.json')) as fh:
        return json.load(fh)


def emit(variant_name, v):
    g = lambda role: v[role]['hex']
    bg, bg_alt = g('bg'), g('bgAlt')
    ink, strong, fg, muted, faint = (g(k) for k in
                                     ('ink', 'strong', 'fg', 'muted', 'faint'))
    lines = [
        f"# michael ({variant_name}) — generated, do not edit",
        "# Usage: tmux source-file <this file>",
        f'set -g status-style "bg={bg_alt},fg={fg}"',
        f'set -g status-left "#[bg={ink},fg={bg},bold] #S #[bg={faint},fg={bg}] #{{session_windows}}W #[bg={bg_alt}] "',
        'set -g status-left-length 40',
        'set -g status-right-length 20',
        f'set -g status-right " #[fg={muted}]%H:%M "',
        f'set -g window-status-format "#[fg={muted}]#I:#W#[fg={bg_alt}] "',
        f'set -g window-status-current-format "#[fg={ink},bold]#I:#W#[fg={bg_alt}] "',
        'set -g window-status-separator ""',
        f'set -g mode-style "bg={strong},fg={bg}"',
        f'set -g pane-border-style "fg={faint}"',
        f'set -g pane-active-border-style "fg={ink}"',
        f'set -g message-style "bg={bg_alt},fg={ink}"',
        f'set -g message-command-style "bg={bg_alt},fg={ink}"',
        f'set -g copy-mode-match-style "bg={strong},fg={bg}"',
    ]
    return "\n".join(lines) + "\n"


if __name__ == '__main__':
    ramp = load()
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'out', 'tmux')
    os.makedirs(out, exist_ok=True)
    for name in ('light', 'dark'):
        path = os.path.join(out, f'michael-{name}.tmux')
        with open(path, 'w') as fh:
            fh.write(emit(name, ramp['variants'][name]))
        print(f"wrote {path}")
