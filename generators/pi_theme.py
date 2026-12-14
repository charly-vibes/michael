#!/usr/bin/env python3
"""Generate pi/omp theme JSON for both variants.

Both pi and omp consume the same JSON theme file (omp via customThemePath,
pi via ~/.pi/agent/themes/). Mapping is grayscale-only, per the grammar:
meaning = lightness level (ink > strong > fg > muted > faint); hue never
carries information. Diagnostics: error pops brightest (ink), warning
strong, success fg — distinguishable by weight/brightness alone.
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


def load():
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, '..', 'ramp.json')) as fh:
        return json.load(fh)


def emit(variant_name, v):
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
    return json.dumps(theme, indent=2) + "\n"


if __name__ == '__main__':
    ramp = load()
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'out', 'pi')
    os.makedirs(out, exist_ok=True)
    for name in ('light', 'dark'):
        path = os.path.join(out, f'michael-{name}.json')
        with open(path, 'w') as fh:
            fh.write(emit(name, ramp['variants'][name]))
        print(f"wrote {path}")
