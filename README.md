# pcb-gerber

A [Claude Code](https://claude.ai/claude-code) skill that generates production-ready **Gerber and Excellon drill files** for 2-layer PCBs directly from a natural-language description — no EDA software required.

Describe your board ("ESP32-C6 + W5500 Ethernet, breakout headers, M3 mounting holes") and Claude will place components, route traces, write all seven required layers, validate them, and deliver a fab-ready ZIP.

Compatible with **JLCPCB**, **OSHPark**, **PCBWay**, and **Seeed Studio Fusion**.

---

## Install

Copy `SKILL.md` into your Claude Code skills directory:

```bash
cp SKILL.md ~/.claude/skills/pcb-gerber.skill
```

Or clone the repo and symlink it:

```bash
git clone https://github.com/hellofredlam/pcb-gerber
ln -s "$(pwd)/pcb-gerber/SKILL.md" ~/.claude/skills/pcb-gerber.skill
```

Claude Code will load the skill automatically on next launch.

---

## Usage

Just describe what you need:

> "Design a carrier board for an ESP32-C6 module and a W5500 SPI Ethernet chip. Add a USB-C connector, two 8-pin headers, and four M3 mounting holes."

Claude will:

1. Extract board dimensions, components, and connections from your description
2. Plan component placement with sensible defaults
3. Generate all Gerber layers using the built-in Python library
4. Validate the output with `gerber_validator.py`
5. Package everything into a ZIP ready for fab upload

---

## What's Generated

| File | Layer | Required |
|------|-------|----------|
| `name-F_Cu.gtl` | Front copper | ✓ |
| `name-B_Cu.gbl` | Back copper (GND plane) | ✓ |
| `name-F_SilkS.gto` | Front silkscreen | ✓ |
| `name-F_Mask.gts` | Front soldermask | ✓ |
| `name-B_Mask.gbs` | Back soldermask | ✓ |
| `name-Edge_Cuts.gko` | Board outline | ✓ |
| `name-drill.drl` | Excellon drill | ✓ |

---

## Library API (`scripts/gerber_writer.py`)

The skill includes a zero-dependency Python library for writing RS-274X Gerber and Excellon files. Claude uses it internally, but you can also use it directly.

### Core classes

```python
from scripts.gerber_writer import (
    Gerber, Drill, BoardSpec, package_gerbers,
    draw_board_outline, add_mounting_holes,
    gnd_plane_with_antipads,
    th_pad_row, soic_pads, pad_0402, pad_0603, pad_0805,
    MASK_EXPANSION
)

board = BoardSpec(width=80.0, height=60.0, name="myboard", out_dir="/tmp/gerbers")
drill = Drill(board.path("drill.drl"))

with Gerber(board.path("F_Cu.gtl"), "F.Cu") as g:
    g.flash('C', (1.8,), 10.0, 10.0)       # TH pad
    g.line(0.25, 10.0, 10.0, 40.0, 10.0)   # trace
    soic_pads(g, cx=50.0, cy=30.0, pin_count=8)
```

### Drawing primitives

| Method | Description |
|--------|-------------|
| `g.flash(shape, params, x, y)` | Place a pad (`'C'`=circle, `'R'`=rect, `'O'`=obround) |
| `g.line(width, x1, y1, x2, y2)` | Single trace segment |
| `g.polyline(width, points)` | Connected multi-segment trace |
| `g.rect_outline(width, x, y, w, h)` | Rectangle outline (silkscreen, courtyard) |
| `g.fill_rect(x, y, w, h)` | Solid filled rectangle (copper pour) |
| `g.fill_circle(cx, cy, r)` | Solid filled circle |
| `g.antipad(x, y, radius)` | Clear circle from copper plane |
| `g.route_elbow(w, x1,y1, x2,y2)` | L-shaped trace routing |
| `g.route_45(w, x1,y1, x2,y2)` | 45° diagonal trace routing |

### Footprint helpers

```python
th_pad_row(g, drill, x0=10, y0=10, count=8, pitch=2.54,
           pad_dia=1.8, drill_dia=0.8, direction='V')   # 2.54mm header

soic_pads(g, cx=50, cy=40, pin_count=14,
          pitch=1.27, row_spacing=6.0)                   # SOIC-14

pad_0402(g, cx=30, cy=15)   # 0402 bypass cap
pad_0603(g, cx=30, cy=15)   # 0603
pad_0805(g, cx=30, cy=15)   # 0805
```

### GND plane

```python
with Gerber(board.path("B_Cu.gbl"), "B.Cu") as g:
    gnd_plane_with_antipads(g, board,
        th_positions=[(10,10), (10,20)],   # non-GND TH pads get antipads
        th_antipad_r=1.5)
```

### Validate and package

```python
import subprocess, sys
subprocess.run([sys.executable, "scripts/gerber_validator.py", board.out_dir])

zip_path = package_gerbers(board, extra_info="sACN bridge board, rev A")
```

---

## Validator (`scripts/gerber_validator.py`)

Standalone Gerber/Excellon checker — no external tools needed.

```bash
# Validate a directory
python3 scripts/gerber_validator.py /tmp/gerbers/

# Validate individual files
python3 scripts/gerber_validator.py layer.gtl drill.drl
```

Checks: format headers, `M02*` end marker, aperture definition/usage consistency, `G36`/`G37` region balance, polarity (`LPC`/`LPD`) balance, empty layers, drill tool consistency.

---

## Example

`scripts/example_sacn_bridge.py` is a complete worked example: an ESP32-C6 + W5500 sACN-to-DMX bridge board with SPI traces, bypass caps, USB-C header, RS-485 screw terminal, and full GND plane.

```bash
python3 scripts/example_sacn_bridge.py
# Writes to /tmp/gerbers-sacn-bridge/
# Validates automatically
# Packages to /tmp/sacn-bridge-gerbers.zip
```

---

## Design Rules Summary

| Parameter | Minimum | Recommended |
|-----------|---------|-------------|
| Trace width | 0.1mm | 0.15mm |
| Trace spacing | 0.1mm | 0.15mm |
| Power trace (500mA) | 0.3mm | 0.5mm |
| Power trace (2A) | 0.7mm | 1.0mm |
| Via drill | 0.2mm | 0.3mm |
| Edge clearance | 0.3mm | 0.5mm |
| Soldermask expansion | 0.1mm/side | — |
| Silkscreen stroke | 0.12mm | 0.15mm |
| Silkscreen text height | 0.8mm | 1.0mm |

Full fab-specific rules in [`references/fab-requirements.md`](references/fab-requirements.md).
RS-274X format details in [`references/gerber-format.md`](references/gerber-format.md).

---

## Limitations

- **2-layer boards only** — no inner plane layers, blind/buried vias
- **No electrical DRC** — use KiCad for full netlist-aware checking before ordering
- **No curved copper traces** — use `route_45()` as approximation; `arc()` is silkscreen only
- **No auto-routing** — Claude places traces based on component positions and your description

---

## Verify Before Ordering

Always inspect generated files before uploading to a fab:

- **[Gerbv](http://gerbv.geda-project.org/)** — free, offline, excellent layer-by-layer view
- **[JLCPCB online viewer](https://jlcpcb.com)** — upload your ZIP directly to check
- **KiCad PCBnew** — import Gerbers for full visual verification

---

## License

MIT
