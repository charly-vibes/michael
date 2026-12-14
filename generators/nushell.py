#!/usr/bin/env python3
"""Generate nushell color_config overlay for both variants.

Emitted files merge over nushell's defaults, so only keys carrying meaning
are overridden — everything else stays stock. Grammar (tokens.json): level =
importance, bold = binding, italic = kind; hue never carries information.
Source from config.nu:  source ~/.config/nushell/michael-dark.nu
"""
import json
import os

# key -> (ramp level, attr flags or None)
COLOR_MAP = {
    # code grammar (tokens.json -> shapes)
    "shape_keyword": ("ink", "b"),
    "shape_operator": ("muted", None),
    "shape_string": ("fg", None),
    "shape_raw_string": ("fg", None),
    "shape_int": ("fg", None),
    "shape_float": ("fg", None),
    "shape_bool": ("strong", None),
    "shape_vardecl": ("strong", None),
    "shape_variable": ("strong", None),
    "shape_signature": ("strong", None),
    "shape_internalcall": ("strong", None),
    "shape_external": ("fg", None),
    "shape_external_resolved": ("fg", None),
    "shape_externalarg": ("fg", None),
    "shape_flag": ("strong", None),
    "shape_filepath": ("muted", None),
    "shape_directory": ("muted", None),
    "shape_globpattern": ("muted", None),
    "shape_glob_interpolation": ("muted", None),
    # neutral structural shapes
    "shape_closure": ("fg", None),
    "shape_block": ("fg", None),
    "shape_list": ("fg", None),
    "shape_record": ("fg", None),
    "shape_table": ("fg", None),
    "shape_match_pattern": ("fg", None),
    "shape_nothing": ("muted", None),
    "shape_literal": ("fg", None),
    "shape_custom": ("strong", None),
    "shape_datetime": ("muted", None),
    "shape_binary": ("muted", None),
    "shape_range": ("muted", None),
    "shape_pipe": ("faint", None),
    "shape_redirection": ("muted", None),
    "shape_string_interpolation": ("strong", None),
    "shape_matching_brackets": ("ink", "b"),
    # primitives
    "string": ("fg", None),
    "int": ("fg", None),
    "float": ("fg", None),
    "bool": ("strong", None),
    "nothing": ("muted", None),
    "glob": ("muted", None),
    "cell-path": ("fg", None),
    "filesize": ("muted", None),
    "duration": ("muted", None),
    "datetime": ("muted", None),
    "binary": ("muted", None),
    "semver": ("strong", None),
    "semver-range": ("muted", None),
    # binary literal detail (stringEscape=faint analog)
    "binary_printable": ("faint", None),
    "binary_whitespace": ("faint", None),
    "binary_null_char": ("strong", None),
    "binary_ascii_other": ("faint", None),
    "binary_non_ascii": ("faint", None),
    # ui (lineNumber=muted, header=ink bold, separator=faint)
    "header": ("ink", "b"),
    "row_index": ("muted", None),
    "separator": ("faint", None),
    "empty": ("faint", None),
    "hints": ("faint", None),
    "leading_trailing_space_bg": ("bgAlt", None),
    "status_line_error": ("ink", "b"),
}

# two-color / bg-fill entries, key -> (fg level, bg level)
BG_MAP = {
    "shape_garbage": ("ink", "selectionFill"),
    "search_result": ("ink", "selectionFill"),
    "selection": (None, "selectionFill"),
    "selection_cursor": ("ink", "selectionFill"),
}


def load():
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, '..', 'ramp.json')) as fh:
        return json.load(fh)


def emit(variant_name, v):
    g = lambda role: v[role]['hex']
    lines = [
        f"# michael ({variant_name}) — generated, do not edit",
        "# Grayscale color_config overlay; merge keeps stock nushell defaults.",
        "$env.config.color_config = ($env.config.color_config | merge {",
    ]
    for key, (level, attr) in COLOR_MAP.items():
        if attr:
            lines.append(f"    '{key}': {{ fg: '{g(level)}' attr: '{attr}' }}")
        else:
            lines.append(f"    '{key}': '{g(level)}'")
    for key, (fg, bg) in BG_MAP.items():
        if fg is None:
            lines.append(f"    '{key}': {{ bg: '{g(bg)}' }}")
        else:
            lines.append(f"    '{key}': {{ fg: '{g(fg)}' bg: '{g(bg)}' }}")
    lines.append("})")
    # ls file coloring is driven by NU_LS_COLORS (LS_COLORS syntax), not
    # color_config — replace the built-in extension rainbow with levels:
    # dir = bold fg, exec = bold ink, symlink/pipe/orphan = muted, missing = faint
    c = lambda level: "38;2;" + str(int(g(level)[1:3], 16)) + ";" + str(int(g(level)[3:5], 16)) + ";" + str(int(g(level)[5:7], 16))
    lsc = (
        f"di=1;{c('fg')}:"
        f"ex=1;{c('ink')}:"
        f"ln={c('muted')}:"
        f"pi={c('muted')}:"
        f"so={c('fg')}:"
        f"bd=1;{c('strong')}:"
        f"cd=1;{c('strong')}:"
        f"or={c('muted')}:"
        f"mi={c('faint')}"
    )
    lines.append("")
    lines.append(f"$env.LS_COLORS = '{lsc}'")

    # machine-readable flavor: tmux-theme copies this to
    # ~/.cache/nushell-theme.json and a pre_prompt hook in config.nu applies
    # it live in running shells (desktop stub = empty record + empty string)
    theme = {
        "color_config": {},
        "ls_colors": lsc,
    }
    for key, (level, attr) in COLOR_MAP.items():
        theme["color_config"][key] = (
            {"fg": g(level), "attr": attr} if attr else g(level)
        )
    for key, (fg, bg) in BG_MAP.items():
        if fg is None:
            theme["color_config"][key] = {"bg": g(bg)}
        else:
            theme["color_config"][key] = {"fg": g(fg), "bg": g(bg)}
    return "\n".join(lines) + "\n", theme


if __name__ == '__main__':
    ramp = load()
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'out', 'nushell')
    os.makedirs(out, exist_ok=True)
    for name in ('light', 'dark'):
        nu_code, theme = emit(name, ramp['variants'][name])
        path = os.path.join(out, f'michael-{name}.nu')
        with open(path, 'w') as fh:
            fh.write(nu_code)
        print(f"wrote {path}")
        path_json = os.path.join(out, f'michael-{name}.json')
        with open(path_json, 'w') as fh:
            json.dump(theme, fh, indent=1)
            fh.write("\n")
        print(f"wrote {path_json}")
