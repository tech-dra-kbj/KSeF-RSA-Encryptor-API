#!/usr/bin/env python3
"""Render the maintained English translation into upstream's en.ts.

Upstream 1.1.54 deleted `src/lib-public/i18n/lang/{en,pl}.json` and replaced them with
TypeScript modules. Copying our `en.json` over the old path now leaves an orphan file that
nothing imports, the build still succeeds, and every English label silently falls back to
upstream's `ExampleText` placeholders. This script writes the file the build actually
reads, and refuses to write anything if the key sets do not match exactly.

Usage:
    python3 pdf-generator/i18n/build-en-ts.py <path-to-ksef-pdf-generator-checkout>

The upstream key set is read from `pl.ts` by executing it with Node, so the check is
against what the build will really import rather than against a copy kept here.
"""

import json
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
EN_JSON = HERE / "en.json"


def flatten(node, prefix=""):
    for key, value in node.items():
        path = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict):
            yield from flatten(value, path)
        else:
            yield path, value


def dump_pl(checkout: pathlib.Path) -> dict:
    """Return upstream pl.ts as a dict by importing it with Node's type stripping."""
    rel = "./src/lib-public/i18n/lang/pl.ts"
    script = f"import({rel!r}).then(m => console.log(JSON.stringify(m.pl)))"
    result = subprocess.run(
        ["node", "--experimental-strip-types", "-e", script],
        cwd=checkout,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        sys.exit(f"could not read {rel} from {checkout}:\n{result.stderr.strip()}")
    return json.loads(result.stdout)


def render(node, indent=1):
    """Emit a TypeScript object literal, in en.json's key order (pl.ts fixes the key SET, not the order)."""
    pad = "  " * indent
    lines = []
    for key, value in node.items():
        name = key if key.isidentifier() else f"'{key}'"
        if isinstance(value, dict):
            lines.append(f"{pad}{name}: {{")
            lines.extend(render(value, indent + 1))
            lines.append(f"{pad}}},")
        else:
            escaped = (
                value.replace("\\", "\\\\")
                .replace("'", "\\'")
                .replace("\n", "\\n")
                .replace("\r", "\\r")
                .replace("\t", "\\t")
            )
            lines.append(f"{pad}{name}: '{escaped}',")
    return lines


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__.strip().splitlines()[-4].strip())

    checkout = pathlib.Path(sys.argv[1]).resolve()
    target = checkout / "src/lib-public/i18n/lang/en.ts"
    if not target.exists():
        sys.exit(f"{target} does not exist; is {checkout} an upstream checkout?")

    pl = dump_pl(checkout)
    en = json.loads(EN_JSON.read_text(encoding="utf-8"))

    pl_keys = dict(flatten(pl))
    en_keys = dict(flatten(en))

    missing = sorted(set(pl_keys) - set(en_keys))
    extra = sorted(set(en_keys) - set(pl_keys))
    if missing or extra:
        report = ["en.json does not match this upstream version; nothing was written.", ""]
        if missing:
            report.append(f"{len(missing)} key(s) upstream added, still untranslated:")
            report += [f"    {k} | {pl_keys[k]!r}" for k in missing]
        if extra:
            report.append(f"{len(extra)} key(s) upstream removed, still in en.json:")
            report += [f"    {k}" for k in extra]
        report += ["", "Reconcile pdf-generator/i18n/en.json first, then run this again."]
        sys.exit("\n".join(report))

    placeholders = sorted(k for k, v in en_keys.items() if v == "ExampleText")
    if placeholders:
        sys.exit(
            f"{len(placeholders)} key(s) in en.json still read 'ExampleText':\n"
            + "\n".join(f"    {k}" for k in placeholders)
        )

    # Polish labels are concatenated with their values without a separator, so a label
    # that loses PL's trailing space prints "Invoice number:FA/123" in English.
    spacing = [
        k
        for k in pl_keys
        if (pl_keys[k][:1] == " ") != (en_keys[k][:1] == " ")
        or (pl_keys[k][-1:] == " ") != (en_keys[k][-1:] == " ")
    ]
    if spacing:
        sys.exit(
            f"{len(spacing)} key(s) do not mirror PL leading/trailing whitespace:\n"
            + "\n".join(f"    {k} | PL {pl_keys[k]!r} | EN {en_keys[k]!r}" for k in spacing)
        )

    body = "\n".join(render(json.loads(EN_JSON.read_text(encoding="utf-8"))))
    target.write_text(
        "import { TranslationKey } from '../../types/common.types';\n"
        "import { pl } from './pl';\n"
        "\n"
        "export const en: TranslationKey<typeof pl> = {\n"
        f"{body}\n"
        "};\n",
        encoding="utf-8",
    )
    print(f"wrote {target}: {len(en_keys)} keys, key sets identical to pl.ts")


if __name__ == "__main__":
    main()
