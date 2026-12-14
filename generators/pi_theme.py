#!/usr/bin/env python3
"""Generate pi/omp theme JSON for both variants.

Same palette, two flavors: pi's schema is strict (unknown color roles are
rejected) while omp requires extra statusLine* tokens, so out/pi/ holds the
pi-strict files and out/omp/ holds the omp superset. Mapping is grayscale-
only, per the grammar: meaning = lightness level (ink > strong > fg > muted
> faint); hue never carries information. Diagnostics: error pops brightest
(ink), warning strong, success fg — distinguishable by weight alone.
"""
import json
import os

SCHEMA = "https://pi.dev/schemas/theme.schema.json"

# pi/omp role -> michael ramp level. Ramp levels carry the hierarchy;
# fills (bgAlt/selectionFill) reuse ramp endpoints per overlay semantics.
ROLE_MAP = {
    "accent": "ink",
    "border": "faint",
    "borderAccent": "ink",
    "borderMuted": "faint",
    "success": "fg",
    "error": "ink",
    "warning": "strong",
    "muted": "muted",
    "dim": "faint",
    "text": "fg",
    "thinkingText": "muted",
    "selectedBg": "selectionFill",
    "scrollbarTrack": "bgAlt",
    "scrollbarThumb": "faint",
    "searchMatchBg": "selectionFill",
    "searchMatchText": "ink",
    "userMessageBg": "bgAlt",
    "userMessageText": "fg",
    "customMessageBg": "bgAlt",
    "customMessageText": "muted",
    "customMessageLabel": "strong",
    "toolPendingBg": "bgAlt",
    "toolSuccessBg": "bgAlt",
    "toolErrorBg": "selectionFill",
    "toolTitle": "fg",
    "toolOutput": "muted",
    "mdHeading": "ink",
    "mdLink": "strong",
    "mdLinkUrl": "muted",
    "mdCode": "strong",
    "mdCodeBlock": "fg",
    "mdCodeBlockBorder": "faint",
    "mdQuote": "muted",
    "mdQuoteBorder": "faint",
    "mdHr": "faint",
    "mdListBullet": "strong",
    "toolDiffAdded": "fg",
    "toolDiffRemoved": "muted",
    "toolDiffContext": "faint",
    # tokens.json code grammar -> syntax roles
    "syntaxComment": "faint",       # comment: faint + italic (kind via editor, level here)
    "syntaxKeyword": "ink",         # keyword: ink bold
    "syntaxFunction": "strong",     # functionDef/functionCall: strong
    "syntaxVariable": "fg",
    "syntaxString": "muted",
    "syntaxNumber": "fg",
    "syntaxType": "ink",
    "syntaxOperator": "muted",
    "syntaxPunctuation": "faint",
    # thinking ramp: 7 slots over 5 text levels (top slots saturate at ink)
    "thinkingOff": "faint",
    "thinkingMinimal": "muted",
    "thinkingLow": "fg",
    "thinkingMedium": "strong",
    "thinkingHigh": "ink",
    "thinkingXhigh": "ink",
    "thinkingMax": "ink",
    "bashMode": "strong",
}


# omp (oh-my-pi) extras: 15 required + 8 optional tokens pi doesn't know.
# pi's schema is strict and would REJECT these, so the omp flavor is a
# separate output; statusLine tokens sit on statusLineBg (= bgAlt).
OMP_EXTRA = {
    "statusLineBg": "bgAlt",
    "statusLineSep": "faint",
    "statusLineModel": "strong",
    "statusLinePath": "muted",
    "statusLineGitClean": "muted",
    "statusLineGitDirty": "strong",
    "statusLineContext": "fg",
    "statusLineSpend": "muted",
    "statusLineStaged": "fg",
    "statusLineDirty": "strong",
    "statusLineUntracked": "muted",
    "statusLineOutput": "fg",
    "statusLineCost": "muted",
    "statusLineSubagents": "strong",
    "pythonMode": "strong",
    "thinkingPersistent": "fg",
    "btwMode": "strong",
    "assistantMessageText": "fg",
    "mdExtensionLink": "strong",
    "subagent1": "ink",
    "subagent2": "strong",
    "subagent3": "fg",
    "subagent4": "muted",
    "subagent5": "faint",
    "subagent6": "faint",
}


def load():
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, '..', 'ramp.json')) as fh:
        return json.load(fh)


def emit(variant_name, v, omp=False):
    g = lambda role: v[role]['hex']
    theme = {
        "$schema": SCHEMA,
        "name": f"michael-{variant_name}",
        "appearance": variant_name,
        "colors": {role: g(level) for role, level in ROLE_MAP.items()},
        "export": {
            "pageBg": g('bg'),
            "cardBg": g('bgAlt'),
            "infoBg": g('bgAlt'),
        },
    }
    if omp:
        theme["colors"].update({role: g(level) for role, level in OMP_EXTRA.items()})
    return json.dumps(theme, indent=2) + "\n"


if __name__ == '__main__':
    ramp = load()
    here = os.path.dirname(os.path.abspath(__file__))
    for sub, omp in (('pi', False), ('omp', True)):
        out = os.path.join(here, '..', 'out', sub)
        os.makedirs(out, exist_ok=True)
        for name in ('light', 'dark'):
            path = os.path.join(out, f'michael-{name}.json')
            with open(path, 'w') as fh:
                fh.write(emit(name, ramp['variants'][name], omp=omp))
            print(f"wrote {path}")
