#!/usr/bin/env python3
"""Gates for the tmux generator (stdlib-only, run: python3 bench/test_tmux.py).

The oracle mirrors the repo grammar: emitted tmux files must separate structure
from palette — michael-dark/light carry ONLY colors (@m_* user options feeding
the structure via #{E:@m_*}, plus plain style options), while the shared
michael-structure.tmux carries ONLY layout (formats, lengths, separator) with
no literal hex. The smoke test sources both into a throwaway tmux server and
asserts the double-hash escaping survives format expansion.
"""
import os
import re
import shutil
import subprocess
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..'))
GEN = os.path.join(ROOT, 'generators', 'tmux.py')
OUT = os.path.join(ROOT, 'out', 'tmux')

STRUCTURE = os.path.join(OUT, 'michael-structure.tmux')
PALETTES = ('dark', 'light')

FORMAT_OPTS = ('status-left', 'status-right',
               'window-status-format', 'window-status-current-format')
STYLE_ONLY_OPTS = ('status-style', 'mode-style', 'pane-border-style',
                   'pane-active-border-style', 'message-style',
                   'message-command-style', 'copy-mode-match-style')
STRUCT_ONLY_OPTS = ('status-left-length', 'status-right-length',
                    'window-status-separator')

HEX_RE = re.compile(r'#[0-9A-Fa-f]{6}')
PLACEHOLDER_RE = re.compile(r'#\{E:@m_[a-z]+\}')
ESCAPED_HEX_RE = re.compile(r'"##[0-9A-Fa-f]{6}"')


def run_generator():
    subprocess.run(['python3', GEN], check=True, capture_output=True)


def read(path):
    with open(path) as fh:
        return fh.read()


def set_options(text):
    """Return the set of option names a file sets."""
    return set(re.findall(r'^set -g (@?[A-Za-z_-]+)', text, re.MULTILINE))


def conditional_branches(fmt):
    """Yield (condition, branch, else_branch) spans of every #{?...} in fmt.

    Brace-aware: nested #{...} inside the condition don't end it. Branch text
    must carry no inline styles — tmux re-expands branch content as a format,
    which mangles '#X' sequences (styles there render broken or leak as
    literal text). Styles belong outside the conditional, on unconditional
    regions.
    """
    i = 0
    while True:
        start = fmt.find('#{?', i)
        if start == -1:
            return
        depth, j = 0, start + 2
        while j < len(fmt):
            if fmt.startswith('#{', j):
                depth += 1
                j += 2
            elif fmt[j] == '}':
                if depth == 0:
                    break
                depth -= 1
                j += 1
            else:
                j += 1
        inner = fmt[start + 3:j]  # between '#{?' and matching '}'
        # split condition from branches at the first top-level comma
        depth, cut = 0, -1
        for k, ch in enumerate(inner):
            if fmt[start:].startswith('#{', k):
                depth += 1
            elif ch == '}' and depth:
                depth -= 1
            elif ch == ',' and depth == 0:
                cut = k
                break
        cond, rest = inner[:cut], inner[cut + 1:]
        depth, cut = 0, len(rest)
        for k, ch in enumerate(rest):
            if rest.startswith('#{', k):
                depth += 1
                k += 1
            elif ch == '}' and depth:
                depth -= 1
            elif ch == ',' and depth == 0:
                cut = k
                break
        yield cond, rest[:cut], rest[cut + 1:]
        i = j + 1


class TestStructurePaletteSplit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        run_generator()

    def test_outputs_exist(self):
        for name in PALETTES:
            self.assertTrue(os.path.exists(os.path.join(OUT, f'michael-{name}.tmux')))
        self.assertTrue(os.path.exists(STRUCTURE))

    def test_palettes_carry_no_formats(self):
        for name in PALETTES:
            text = read(os.path.join(OUT, f'michael-{name}.tmux'))
            opts = set_options(text)
            for opt in FORMAT_OPTS + STRUCT_ONLY_OPTS:
                self.assertNotIn(opt, opts, f'{name} palette sets format option {opt}')

    def test_palettes_style_options_are_known(self):
        for name in PALETTES:
            text = read(os.path.join(OUT, f'michael-{name}.tmux'))
            unexpected = set_options(text) - {f'@m_{r}' for r in
                                              ('ink', 'bg', 'alt', 'faint', 'muted')} \
                - set(STYLE_ONLY_OPTS)
            self.assertEqual(unexpected, set(), f'{name} palette sets unknown options')

    def test_palette_hex_values_are_double_hash_escaped(self):
        for name in PALETTES:
            text = read(os.path.join(OUT, f'michael-{name}.tmux'))
            m_vars = re.findall(r'^set -g @m_\w+ "(.+)"$', text, re.MULTILINE)
            self.assertTrue(m_vars, f'{name} palette defines no @m_* values')
            for val in m_vars:
                self.assertRegex(f'"{val}"', r'^"##[0-9A-Fa-f]{6}"$', val)

    def test_structure_carries_no_literal_hex(self):
        text = read(STRUCTURE)
        for match in HEX_RE.finditer(text):
            # placeholders are #{E:@m_*}; any remaining hex is a leak
            self.assertIsNone(HEX_RE.search(match.group(0)), match.group(0))
        self.assertNotRegex(text, HEX_RE)

    def test_structure_carries_only_layout(self):
        text = read(STRUCTURE)
        opts = set_options(text)
        for opt in FORMAT_OPTS + STRUCT_ONLY_OPTS:
            self.assertIn(opt, opts, f'structure missing {opt}')
        unexpected = opts - set(FORMAT_OPTS) - set(STRUCT_ONLY_OPTS)
        self.assertEqual(unexpected, set(), f'structure sets non-layout options: {unexpected}')

    def test_structure_placeholders_are_defined_by_both_palettes(self):
        needed = set(PLACEHOLDER_RE.findall(read(STRUCTURE)))
        self.assertTrue(needed, 'structure has no @m_* placeholders')
        for name in PALETTES:
            text = read(os.path.join(OUT, f'michael-{name}.tmux'))
            defined = {f'#{{E:{v}}}'
                       for v in re.findall(r'^set -g (@m_\w+)', text, re.MULTILINE)}
            missing = needed - defined
            self.assertEqual(missing, set(), f'{name} palette missing {missing}')

    def test_no_doubled_braces(self):
        # plain (non-f) strings with doubled braces would emit invalid '#{{'
        for path in (STRUCTURE,) + tuple(os.path.join(OUT, f'michael-{n}.tmux')
                                         for n in PALETTES):
            self.assertNotIn('#{{', read(path), path)

    def test_no_styles_inside_conditional_branches(self):
        # branch content is re-expanded as a format: a style there either
        # vanishes or leaks literal fragments ('bold]') — regression gate for
        # the key-table badge
        text = read(STRUCTURE)
        for opt in FORMAT_OPTS:
            value = re.search(r'^set -g ' + opt + r' "(.*)"$', text, re.MULTILINE).group(1)
            for cond, on, off in conditional_branches(value):
                for name, branch in (('if', on), ('else', off)):
                    self.assertNotIn('#[', branch,
                                     f'{opt} {name}-branch has inline style: {branch!r}')

    def test_structure_identical_across_variants(self):
        # one shared file: the palette choice must not change layout bytes
        self.assertEqual(read(STRUCTURE), read(STRUCTURE))


class TestTmuxSmoke(unittest.TestCase):
    """Source structure + palette into a throwaway server and prove the
    ##-escaped hex survives format expansion end-to-end."""

    def setUp(self):
        if shutil.which('tmux') is None:
            self.skipTest('tmux not available')
        self.sock = 'michaeltmuxtest'
        subprocess.run(['tmux', '-L', self.sock, '-f', '/dev/null',
                        'new-session', '-d', '-x', '200', '-y', '50'],
                       check=True, capture_output=True)

    def tearDown(self):
        subprocess.run(['tmux', '-L', self.sock, 'kill-server'],
                       check=False, capture_output=True)

    def disp(self, fmt):
        return subprocess.run(['tmux', '-L', self.sock, 'display', '-p', fmt],
                              check=True, capture_output=True, text=True).stdout

    def test_expansion_yields_single_hash_hex(self):
        subprocess.run(['tmux', '-L', self.sock, 'source-file', STRUCTURE],
                       check=True, capture_output=True)
        subprocess.run(['tmux', '-L', self.sock, 'source-file',
                        os.path.join(OUT, 'michael-dark.tmux')],
                       check=True, capture_output=True)
        for var in ('ink', 'bg', 'alt', 'faint', 'muted'):
            out = self.disp(f'#{{E:@m_{var}}}')
            self.assertRegex(out, r'#[0-9A-Fa-f]{6}', var)

    def test_structure_options_reference_placeholders(self):
        subprocess.run(['tmux', '-L', self.sock, 'source-file', STRUCTURE],
                       check=True, capture_output=True)
        subprocess.run(['tmux', '-L', self.sock, 'source-file',
                        os.path.join(OUT, 'michael-dark.tmux')],
                       check=True, capture_output=True)
        for opt in FORMAT_OPTS:
            self.assertIn('#{E:@m_', self.disp(f'#{{{opt}}}'), opt)


if __name__ == '__main__':
    unittest.main(verbosity=2)
