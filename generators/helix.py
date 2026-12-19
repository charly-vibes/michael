#!/usr/bin/env python3
"""Generate Helix (hx) editor themes for both variants.

Level -> scope translation per tokens.json grammar: lightness carries
importance, bold = binding, italic = kind, underline = diagnostics ONLY
(never decorative — Helix has no outline overlay, so brace match / search
fall back to gate-clean fills instead of the outline token).
Scope set verified against helix 25.07.1 runtime queries/themes.
"""
import json
import os


def load():
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, '..', 'ramp.json')) as fh:
        ramp = json.load(fh)
    with open(os.path.join(here, '..', 'tokens.json')) as fh:
        tokens = json.load(fh)
    return ramp, tokens


# Helix syntax scope -> tokens.json code key. Helix merges function
# definition/call under one "function" scope, so it takes the functionCall
# triple (strong, regular); "function.builtin" gets the functionDef bold.
SCOPE_TO_TOKEN = {
    'keyword': 'keyword',
    'type': 'type',
    'type.builtin': 'type',
    'constructor': 'functionCall',
    'function': 'functionCall',
    'function.builtin': 'functionDef',
    'function.macro': 'decorator',
    'variable': 'variable',
    'variable.parameter': 'parameter',
    'variable.builtin': 'constant',
    'constant': 'constant',
    'constant.builtin': 'constant',
    'string': 'string',
    'string.special': 'string',
    'special': 'stringEscape',
    'comment': 'comment',
    'doc-comment': 'docComment',
    'comment.documentation': 'docComment',
    'operator': 'operator',
    # tokens.json cycles bracket depth faint->fg->strong; Helix has no
    # rainbow-bracket support — nesting flattens to faint, deliberate
    'punctuation': 'punctuation',
    'attribute': 'decorator',
    # namespaces: strong like constructors, not ink — labels, not types
    'module': 'functionCall',
    'namespace': 'functionCall',
    'tag': 'type',
    'label': 'variable',
    # markup (underline stays diagnostic-only: links are NOT underlined)
    'markup.heading': 'keyword',
    'markup.list': 'functionCall',
    'markup.bold': 'functionDef',
    'markup.italic': 'docComment',
    'markup.quote': 'docComment',
    'markup.link': 'functionCall',
    'markup.link.url': 'string',
    'markup.raw': 'variable',
}

# Scopes with no tokens.json key -> direct ramp level.
DIRECT_SCOPES = {
    'diff.plus': 'fg',
    'diff.minus': 'faint',
    'diff.delta': 'muted',
    'diff.delta.moved': 'strong',
    'error': 'ink',
    'warning': 'strong',
    'info': 'muted',
    'hint': 'faint',
}


def q(s):
    return f'"{s}"'


def mods_of(tok):
    m = []
    if tok.get('weight') == 'bold':
        m.append('bold')
    if tok.get('style') == 'italic':
        m.append('italic')
    return m


def inline_table(fg=None, bg=None, mods=None, underline=None):
    parts = []
    if fg is not None:
        parts.append(f'fg = {q(fg)}')
    if bg is not None:
        parts.append(f'bg = {q(bg)}')
    if mods:
        parts.append('modifiers = [' + ', '.join(q(m) for m in mods) + ']')
    if underline is not None:
        style, color = underline
        parts.append(f'underline = {{ color = {q(color)}, style = {q(style)} }}')
    return '{ ' + ', '.join(parts) + ' }'


def emit(variant, v, tokens):
    g = lambda role: v[role]['hex']

    def tok_tbl(key):
        tok = tokens['code'][key]
        return inline_table(fg=g(tok['level']), mods=mods_of(tok))

    def diag(style, level):
        return inline_table(underline=(style, g(level)))

    ui = {
        'ui.background': inline_table(bg=g('bg'), fg=g('fg')),
        'ui.background.separator': inline_table(fg=g('faint')),
        'ui.cursor': inline_table(bg=g('ink'), fg=g('bg')),
        'ui.cursor.primary': inline_table(bg=g('ink'), fg=g('bg')),
        # tokens say outline; Helix lacks outline — gate-clean fill instead;
        # bold = third distinguisher vs selection/search (weight channel)
        'ui.cursor.match': inline_table(fg=g('ink'), bg=g('selectionFill'), mods=['bold']),
        'ui.selection': inline_table(bg=g('selectionFill')),
        'ui.selection.primary': inline_table(bg=g('selectionFill')),
        # search fill: outline unavailable in Helix, same fallback as match
        'ui.highlight': inline_table(fg=g('ink'), bg=g('selectionFill')),
        'ui.linenr': inline_table(fg=g('faint')),
        'ui.linenr.selected': inline_table(fg=g('muted')),
        'ui.cursorline.primary': inline_table(bg=g('bgAlt')),
        'ui.cursorcolumn.primary': inline_table(bg=g('bgAlt')),
        'ui.statusline': inline_table(fg=g('fg'), bg=g('bgAlt')),
        'ui.statusline.inactive': inline_table(fg=g('faint'), bg=g('bg')),
        'ui.statusline.normal': inline_table(fg=g('ink'), bg=g('bgAlt'), mods=['bold']),
        'ui.statusline.insert': inline_table(fg=g('strong'), bg=g('bgAlt'), mods=['bold']),
        'ui.statusline.select': inline_table(fg=g('muted'), bg=g('bgAlt'), mods=['bold']),
        'ui.statusline.diagnostic': inline_table(fg=g('strong')),
        'ui.popup': inline_table(fg=g('fg'), bg=g('bgAlt')),
        'ui.popup.info': inline_table(fg=g('fg'), bg=g('bgAlt')),
        'ui.menu': inline_table(fg=g('fg'), bg=g('bgAlt')),
        'ui.menu.selected': inline_table(fg=g('ink'), bg=g('selectionFill')),
        'ui.menu.scroll': inline_table(fg=g('faint'), bg=g('bg')),
        'ui.help': inline_table(fg=g('fg'), bg=g('bgAlt')),
        'ui.text': inline_table(fg=g('fg')),
        'ui.text.focus': inline_table(fg=g('ink'), bg=g('bgAlt')),
        'ui.text.info': inline_table(fg=g('muted')),
        'ui.text.hint': inline_table(fg=g('faint')),
        'ui.text.directory': inline_table(fg=g('strong')),
        'ui.window': inline_table(fg=g('bgAlt')),
        'ui.virtual.whitespace': inline_table(fg=g('faint')),
        'ui.virtual.ruler': inline_table(fg=g('bgAlt')),
        'ui.virtual.indent-guide': inline_table(fg=g('faint')),
        'ui.virtual.wrap': inline_table(fg=g('faint')),
        'ui.virtual.jump-label': inline_table(fg=g('ink'), bg=g('selectionFill')),
        'ui.bufferline': inline_table(fg=g('faint'), bg=g('bg')),
        'ui.bufferline.active': inline_table(fg=g('strong'), bg=g('bgAlt')),
        'ui.bufferline.separator': inline_table(fg=g('bgAlt')),
    }
    diagnostics = {
        'diagnostic.error': diag('line', 'ink'),
        'diagnostic.warning': diag('curl', 'strong'),
        'diagnostic.info': diag('dotted', 'muted'),
        'diagnostic.hint': diag('dotted', 'faint'),
    }
    syntax = {scope: tok_tbl(key) for scope, key in SCOPE_TO_TOKEN.items()}
    direct = {scope: inline_table(fg=g(level)) for scope, level in DIRECT_SCOPES.items()}

    lines = [
        f'## michael {variant} — generated by generators/helix.py. Grayscale-only, e-ink safe.',
        '## Install: cp to ~/.config/helix/themes/ then :theme michael-' + variant,
        '',
        '# UI',
    ]
    for key in sorted(ui):
        lines.append(f'{q(key)} = {ui[key]}')
    lines += ['', '# Syntax (tokens.json code grammar)']
    for key in sorted(syntax):
        lines.append(f'{q(key)} = {syntax[key]}')
    lines += ['', '# Diff + diagnostic text (direction lives in the gutter, fills stay quiet)']
    for key in sorted(direct):
        lines.append(f'{q(key)} = {direct[key]}')
    lines += ['', '# Diagnostics: underline pattern carries the kind, never color']
    for key in sorted(diagnostics):
        lines.append(f'{q(key)} = {diagnostics[key]}')
    return '\n'.join(lines) + '\n'


if __name__ == '__main__':
    ramp, tokens = load()
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'out', 'helix')
    os.makedirs(out, exist_ok=True)
    for name in ('light', 'dark'):
        path = os.path.join(out, f'michael-{name}.toml')
        with open(path, 'w') as fh:
            fh.write(emit(name, ramp['variants'][name], tokens))
        print(f"wrote {path}")
