#!/usr/bin/env python3
"""
gerber_validator.py — Lightweight Gerber/Excellon file validator
Part of the pcb-gerber Claude skill

Checks file structure without requiring external tools.
Run after generation to catch common format errors.

Usage:
    python3 gerber_validator.py /path/to/gerbers/
    python3 gerber_validator.py file.gtl file.gbr file.drl
"""

import sys
import os
import re
from pathlib import Path


LAYER_EXTENSIONS = {
    '.gtl': 'Front Copper',
    '.gbl': 'Back Copper',
    '.gto': 'Front Silkscreen',
    '.gbo': 'Back Silkscreen',
    '.gts': 'Front Soldermask',
    '.gbs': 'Back Soldermask',
    '.gko': 'Board Outline',
    '.gbr': 'Generic Gerber',
    '.drl': 'Drill (Excellon)',
}


def validate_gerber(path: str) -> list:
    """Returns list of (severity, message) tuples. Empty = pass."""
    issues = []
    try:
        content = Path(path).read_text()
    except Exception as e:
        return [('ERROR', f"Cannot read file: {e}")]

    lines = content.splitlines()

    # Must end with M02*
    if not any(l.strip() == 'M02*' for l in lines):
        issues.append(('ERROR', 'Missing M02* end-of-file marker'))

    # Must have format spec
    if not any('%FSLAX' in l for l in lines):
        issues.append(('ERROR', 'Missing %FSLAX format spec'))

    # Must have unit mode
    if not any('%MO' in l for l in lines):
        issues.append(('ERROR', 'Missing %MOMM or %MOIN unit spec'))

    # Check for unterminated aperture defs
    for i, l in enumerate(lines, 1):
        if l.startswith('%ADD') and not l.endswith('*%'):
            issues.append(('ERROR', f'Line {i}: Malformed aperture def: {l[:50]}'))

    # Check for D-codes that reference undefined apertures
    defined = set(int(m) for m in re.findall(r'%ADD(\d+)', content))
    used = set(int(m) for m in re.findall(r'\bD(\d+)\*', content)
               if int(m) >= 10)  # D01/D02/D03 are operations, not apertures
    undefined = used - defined
    if undefined:
        issues.append(('ERROR', f'Undefined aperture D-codes used: {sorted(undefined)}'))

    # Check polarity balance
    lpc = content.count('%LPC*%')
    lpd = content.count('%LPD*%')
    if lpc != lpd:
        issues.append(('WARN', f'Polarity mismatch: {lpc}× LPC but {lpd}× LPD'))

    # Check region balance (G36/G37)
    g36 = content.count('G36*')
    g37 = content.count('G37*')
    if g36 != g37:
        issues.append(('ERROR', f'Region mismatch: {g36}× G36 but {g37}× G37'))

    # Check for empty file (only headers)
    draw_ops = sum(1 for l in lines if l.endswith('D01*') or l.endswith('D03*'))
    if draw_ops == 0:
        issues.append(('WARN', 'No draw or flash operations found (empty layer?)'))

    return issues


def validate_drill(path: str) -> list:
    """Validate Excellon drill file."""
    issues = []
    try:
        content = Path(path).read_text()
    except Exception as e:
        return [('ERROR', f"Cannot read file: {e}")]

    lines = content.splitlines()

    if not any(l == 'M48' for l in lines):
        issues.append(('ERROR', 'Missing M48 header'))
    if not any(l == 'M30' for l in lines):
        issues.append(('ERROR', 'Missing M30 end-of-file'))

    # Tool definitions
    defined_tools = set(m for m in re.findall(r'T(\d+)C', content))
    used_tools = set(m for m in re.findall(r'^T(\d+)$', content, re.MULTILINE)
                     if m != '00')
    undefined = used_tools - defined_tools
    if undefined:
        issues.append(('ERROR', f'Undefined tools used: T{sorted(undefined)}'))

    # Check for 0-diameter tools
    for m in re.finditer(r'T\d+C(\d+\.\d+)', content):
        if float(m.group(1)) == 0:
            issues.append(('ERROR', 'Tool with 0.000 diameter defined'))

    # Check coordinate count
    coords = re.findall(r'^X[-\d]+Y[-\d]+$', content, re.MULTILINE)
    if len(coords) == 0:
        issues.append(('WARN', 'No drill coordinates found'))

    return issues


def validate_dir(directory: str) -> dict:
    """Validate all Gerber/drill files in a directory. Returns {filename: issues}."""
    results = {}
    d = Path(directory)

    gerber_exts = {'.gtl','.gbl','.gto','.gbo','.gts','.gbs','.gko','.gbr'}
    drill_exts = {'.drl','.exc','.xln'}

    files = sorted(d.iterdir())
    if not files:
        print(f"No files found in {directory}")
        return {}

    for f in files:
        ext = f.suffix.lower()
        if ext in gerber_exts:
            results[f.name] = validate_gerber(str(f))
        elif ext in drill_exts:
            results[f.name] = validate_drill(str(f))

    return results


def print_report(results: dict) -> int:
    """Print validation report. Returns exit code (0=pass, 1=errors)."""
    total_errors = 0
    total_warnings = 0

    print(f"\n{'─'*60}")
    print(f"  Gerber Validation Report")
    print(f"{'─'*60}")

    for fname, issues in sorted(results.items()):
        ext = Path(fname).suffix.lower()
        layer = LAYER_EXTENSIONS.get(ext, ext)
        errors = [i for i in issues if i[0] == 'ERROR']
        warns  = [i for i in issues if i[0] == 'WARN']
        status = '✓ PASS' if not errors else '✗ FAIL'
        print(f"\n  {status}  {fname}  ({layer})")
        for sev, msg in issues:
            sym = '  ✗' if sev == 'ERROR' else '  ⚠'
            print(f"        {sym} {msg}")
        total_errors += len(errors)
        total_warnings += len(warns)

    print(f"\n{'─'*60}")
    print(f"  Errors: {total_errors}   Warnings: {total_warnings}")
    if total_errors == 0:
        print("  ✓ All files valid — ready for fab upload")
    else:
        print("  ✗ Fix errors before sending to fab")
    print(f"{'─'*60}\n")

    return 1 if total_errors > 0 else 0


def main():
    if len(sys.argv) < 2:
        print("Usage: gerber_validator.py <dir_or_files...>")
        sys.exit(1)

    target = sys.argv[1]
    if os.path.isdir(target):
        results = validate_dir(target)
    else:
        results = {}
        for path in sys.argv[1:]:
            ext = Path(path).suffix.lower()
            if ext == '.drl':
                results[os.path.basename(path)] = validate_drill(path)
            else:
                results[os.path.basename(path)] = validate_gerber(path)

    sys.exit(print_report(results))


if __name__ == '__main__':
    main()
