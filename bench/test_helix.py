#!/usr/bin/env python3
"""Gates for the Helix generator (stdlib-only, run: python3 bench/test_helix.py).

The oracle mirrors the repo grammar: emitted TOML must parse, stay palette-pure
(every hex comes from ramp.json for that variant), and keep underline reserved
for diagnostics — never decorative.
"""
import os
import subprocess
import tomllib
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..'))
GEN = os.path.join(ROOT, 'generators', 'helix.py')
OUT = os.path.join(ROOT, 'out', 'helix')
DIAGNOSTIC_SCOPES = ('diagnostic.error', 'diagnostic.warning', 'diagnostic.info',
                     'diagnostic.hint')


def run_generator():
    subprocess.run(['python3', GEN], check=True, capture_output=True)


def load_theme(name):
    with open(os.path.join(OUT, f'michael-{name}.toml'), 'rb') as fh:
        return tomllib.load(fh)


def load_ramp():
    with open(os.path.join(ROOT, 'ramp.json')) as fh:
        import json
        return json.load(fh)


def iter_hexes(theme):
    """Yield every hex string anywhere in the parsed theme dict."""
    stack = [theme]
    while stack:
        cur = stack.pop()
        if isinstance(cur, dict):
            stack.extend(cur.values())
        elif isinstance(cur, list):
            stack.extend(cur)
        elif isinstance(cur, str) and cur.startswith('#'):
            yield cur


def iter_scopes(theme):
    for key, value in theme.items():
        if isinstance(value, dict):
            yield key, value


class TestHelixTheme(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        run_generator()
        cls.ramp = load_ramp()

    def test_outputs_parse(self):
        for variant in ('light', 'dark'):
            theme = load_theme(variant)
            self.assertTrue(theme, f'{variant} theme parsed empty')

    def test_palette_purity(self):
        for variant in ('light', 'dark'):
            allowed = {v['hex'] for v in self.ramp['variants'][variant].values()}
            theme = load_theme(variant)
            stray = {h for h in iter_hexes(theme) if h not in allowed}
            self.assertEqual(stray, set(),
                             f'{variant}: colors outside ramp: {sorted(stray)}')

    def test_ui_anchors_match_ramp(self):
        for variant in ('light', 'dark'):
            v = self.ramp['variants'][variant]
            theme = load_theme(variant)
            self.assertEqual(theme['ui.background']['bg'], v['bg']['hex'])
            self.assertEqual(theme['ui.selection']['bg'], v['selectionFill']['hex'])
            self.assertEqual(theme['ui.selection.primary']['bg'],
                             v['selectionFill']['hex'])
            self.assertEqual(theme['ui.linenr']['fg'], v['faint']['hex'])
            self.assertEqual(theme['ui.linenr.selected']['fg'], v['muted']['hex'])
            self.assertEqual(theme['ui.cursor.match']['fg'], v['ink']['hex'])
            self.assertEqual(theme['ui.cursor.match']['bg'], v['selectionFill']['hex'])

    def test_cursor_uses_ink(self):
        for variant in ('light', 'dark'):
            v = self.ramp['variants'][variant]
            theme = load_theme(variant)
            self.assertEqual(theme['ui.cursor']['bg'], v['ink']['hex'])
            self.assertEqual(theme['ui.cursor.primary']['bg'], v['ink']['hex'])

    def test_diagnostics_underline_patterns(self):
        expected = {'diagnostic.error': ('line', 'ink'),
                    'diagnostic.warning': ('curl', 'strong'),
                    'diagnostic.info': ('dotted', 'muted'),
                    'diagnostic.hint': ('dotted', 'faint')}
        for variant in ('light', 'dark'):
            v = self.ramp['variants'][variant]
            theme = load_theme(variant)
            for scope, (style, level) in expected.items():
                underline = theme[scope]['underline']
                self.assertEqual(underline['style'], style, f'{variant}:{scope}')
                self.assertEqual(underline['color'], v[level]['hex'],
                                 f'{variant}:{scope}')

    def test_no_decorative_underline(self):
        for variant in ('light', 'dark'):
            theme = load_theme(variant)
            for scope, value in iter_scopes(theme):
                if scope in DIAGNOSTIC_SCOPES:
                    continue
                mods = value.get('modifiers', [])
                self.assertNotIn('underline', mods,
                                 f'{variant}: decorative underline on {scope}')
                self.assertNotIn('underline', value,
                                 f'{variant}: underline prop on {scope}')

    def test_syntax_grammar_levels(self):
        """token -> (level, weight) per tokens.json code grammar."""
        cases = {'keyword': ('ink', 'bold'), 'type': ('ink', None),
                 'function': ('strong', None), 'function.builtin': ('strong', 'bold'),
                 'variable': ('fg', None), 'variable.parameter': ('fg', None),
                 'string': ('muted', None), 'special': ('faint', None),
                 'comment': ('faint', None), 'operator': ('muted', None),
                 'punctuation': ('faint', None), 'constant': ('fg', 'bold'),
                 'attribute': ('strong', None)}
        for variant in ('light', 'dark'):
            v = self.ramp['variants'][variant]
            theme = load_theme(variant)
            for scope, (level, weight) in cases.items():
                self.assertEqual(theme[scope]['fg'], v[level]['hex'],
                                 f'{variant}:{scope} level')
                mods = theme[scope].get('modifiers', [])
                if weight == 'bold':
                    self.assertIn('bold', mods, f'{variant}:{scope} weight')
                else:
                    self.assertNotIn('bold', mods, f'{variant}:{scope} weight')

    def test_determinism(self):
        with open(os.path.join(OUT, 'michael-dark.toml'), 'rb') as fh:
            before = fh.read()
        run_generator()
        with open(os.path.join(OUT, 'michael-dark.toml'), 'rb') as fh:
            after = fh.read()
        self.assertEqual(before, after)


if __name__ == '__main__':
    unittest.main(verbosity=2)
