#!/usr/bin/env python3
"""Gates for the VS Code generator (stdlib-only, run: python3 bench/test_vscode.py).

The oracle mirrors the repo grammar: emitted JSON must parse, stay palette-pure
(every hex comes from ramp.json for that variant), carry prose markup on the
weight/style channels — headings BOLD — and keep underline reserved for
diagnostics, never decorative.
"""
import json
import os
import subprocess
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..'))
GEN = os.path.join(ROOT, 'generators', 'vscode.py')
OUT = os.path.join(ROOT, 'out', 'vscode')


def run_generator():
    subprocess.run(['python3', GEN], check=True, capture_output=True)


def load_theme(name):
    with open(os.path.join(OUT, f'michael-{name}-color-theme.json')) as fh:
        return json.load(fh)


def load_ramp():
    with open(os.path.join(ROOT, 'ramp.json')) as fh:
        return json.load(fh)


def iter_hexes(node):
    """Yield every hex string anywhere in the parsed theme dict."""
    stack = [node]
    while stack:
        cur = stack.pop()
        if isinstance(cur, dict):
            stack.extend(cur.values())
        elif isinstance(cur, list):
            stack.extend(cur)
        elif isinstance(cur, str) and cur.startswith('#'):
            yield cur


def find_entry(theme, scope):
    """Return the tokenColors entry whose scope list contains `scope`."""
    for entry in theme['tokenColors']:
        scopes = entry['scope']
        scopes = scopes if isinstance(scopes, list) else [scopes]
        if scope in scopes:
            return entry
    return None


class VscodeThemeTests(unittest.TestCase):
    def setUp(self):
        run_generator()
        self.ramp = load_ramp()
        self.themes = {n: load_theme(n) for n in ('light', 'dark')}

    def test_valid_and_named(self):
        for name, theme in self.themes.items():
            self.assertEqual(theme['name'], f'michael {name}')
            self.assertEqual(theme['type'], name)

    def test_palette_pure(self):
        for name, theme in self.themes.items():
            allowed = {v['hex'] for v in self.ramp['variants'][name].values()}
            stray = {h for h in iter_hexes(theme) if h not in allowed}
            self.assertEqual(stray, set(), f'{name}: hexes not from ramp: {stray}')

    def test_headings_bold(self):
        for name, theme in self.themes.items():
            for scope in ('entity.name.section', 'markup.heading'):
                entry = find_entry(theme, scope)
                self.assertIsNotNone(
                    entry, f'{name}: scope {scope} not styled (headings invisible to weight channel)')
                self.assertIn('bold', entry['settings'].get('fontStyle', ''),
                              f'{name}: {scope} not bold')

    def test_markup_bold_is_bold(self):
        for name, theme in self.themes.items():
            entry = find_entry(theme, 'markup.bold')
            self.assertIsNotNone(entry, f'{name}: markup.bold not styled')
            self.assertIn('bold', entry['settings'].get('fontStyle', ''))

    def test_markup_italic_is_italic(self):
        for name, theme in self.themes.items():
            entry = find_entry(theme, 'markup.italic')
            self.assertIsNotNone(entry, f'{name}: markup.italic not styled')
            self.assertIn('italic', entry['settings'].get('fontStyle', ''))

    def test_underline_diagnostic_only(self):
        # repo rule: underline is for error/warning/info only, never decorative
        for name, theme in self.themes.items():
            for entry in theme['tokenColors']:
                styles = entry['settings'].get('fontStyle', '')
                self.assertNotIn('underline', styles,
                                 f'{name}: decorative underline in {entry["scope"]}')


if __name__ == '__main__':
    unittest.main()
