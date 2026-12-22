#!/usr/bin/env python3
"""Generate tmux theme files for both variants, split by concern.

- michael-structure.tmux: layout only (formats, lengths, separator), shared by
  both variants. Colors are referenced as #{E:@m_*} placeholders.
- michael-{dark,light}.tmux: palette only — @m_* hex values plus plain style
  options. @m_* values store '##'-escaped hex because tmux expands the result
  of #{E:...} as a format again, where a bare '#F' would be read as a
  single-char variable; '##' survives that pass and yields '#XXXXXX'.

Source with:  tmux source-file out/tmux/michael-structure.tmux
              tmux source-file out/tmux/michael-dark.tmux
"""
import json
import os


def load():
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, '..', 'ramp.json')) as fh:
        return json.load(fh)


def esc(hex_color):
    """Escape '#' so the value survives a second format-expansion pass."""
    return hex_color.replace('#', '##')


def emit_structure():
    lines = [
        "# michael status structure — generated, do not edit",
        "# Layout only: formats, lengths, separator. Colors come from the @m_*",
        "# palette (michael-dark/light); values are '##'-escaped so tmux format",
        "# expansion (#{E:@m_*}) yields '#XXXXXX'.",
        'set -g status-left "#[bg=#{E:@m_ink},fg=#{E:@m_bg},bold] #S #[bg=#{E:@m_faint},fg=#{E:@m_bg}] #{session_windows}W #[bg=#{E:@m_alt}] "',
        'set -g status-left-length 40',
        'set -g status-right-length 40',
        # prefix indicator: inverted badge with the active key table (prefix, resize, ...)
        # NB: conditional branches carry PLAIN TEXT only — branch content is
        # re-expanded as a format, so inline styles there render broken (or
        # leak literal fragments). The badge style sits outside the branch on
        # an unconditional region that is zero-width when idle.
        'set -g status-right "#[bg=#{E:@m_ink},fg=#{E:@m_bg},bold]#{?#{!=:#{client_key_table},root}, #{client_key_table} ,}#[bg=#{E:@m_alt}] #[fg=#{E:@m_muted}]%H:%M "',
        'set -g window-status-format "#[fg=#{E:@m_muted}]#I:#W#[bg=#{E:@m_alt},fg=#{E:@m_alt}] "',
        # zoomed pane: inverted Z badge after the window name (style outside
        # the branch, same rule as the key-table badge)
        'set -g window-status-current-format "#[fg=#{E:@m_ink},bold]#I:#W#[bg=#{E:@m_ink},fg=#{E:@m_bg}]#{?window_zoomed_flag, Z,}#[bg=#{E:@m_alt},fg=#{E:@m_alt}] "',
        'set -g window-status-separator ""',
    ]
    return "\n".join(lines) + "\n"


def emit_palette(variant_name, v):
    g = lambda role: v[role]['hex']
    bg, bg_alt = g('bg'), g('bgAlt')
    ink, strong, fg, muted, faint = (g(k) for k in
                                     ('ink', 'strong', 'fg', 'muted', 'faint'))
    lines = [
        f"# michael ({variant_name}) palette — generated, do not edit",
        "# Colors only: @m_* feed michael-structure.tmux via #{E:@m_*}; the rest",
        "# are plain style options (never format-expanded, so raw hex is fine).",
        f'set -g @m_ink "{esc(ink)}"',
        f'set -g @m_bg "{esc(bg)}"',
        f'set -g @m_alt "{esc(bg_alt)}"',
        f'set -g @m_faint "{esc(faint)}"',
        f'set -g @m_muted "{esc(muted)}"',
        f'set -g status-style "bg={bg_alt},fg={fg}"',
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
    paths = [os.path.join(out, 'michael-structure.tmux')]
    with open(paths[0], 'w') as fh:
        fh.write(emit_structure())
    print(f"wrote {paths[0]}")
    for name in ('light', 'dark'):
        path = os.path.join(out, f'michael-{name}.tmux')
        with open(path, 'w') as fh:
            fh.write(emit_palette(name, ramp['variants'][name]))
        print(f"wrote {path}")
