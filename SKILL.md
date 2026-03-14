---
name: pcb-gerber
description: >
  Generate production-ready Gerber and Excellon drill files for PCB designs
  directly from Python using a built-in RS-274X writer library. Use this skill
  whenever the user asks to create a PCB, design a circuit board, generate
  Gerber files, produce fab files, export board layers, or design any printed
  circuit board for manufacturing. Also use when the user describes a hardware
  project with components that need a carrier board (e.g. "ESP32 + Ethernet
  module", "microcontroller breakout board"). Generates all layers required by
  JLCPCB, OSHPark, PCBWay, and Seeed: F.Cu, B.Cu, F.Mask, B.Mask, F.SilkS,
  Edge_Cuts, and Excellon drill. Always validate output before packaging.
---

# PCB Gerber Generation Skill

Generate production-ready, 2-layer PCB Gerber files from a component description
and wiring requirements, using the built-in Python library in `scripts/`.

---

## Quick Start

1. **Read** this file and identify all components and connections
2. **Plan** placement (see §Placement Strategy)
3. **Generate** using the library (see §Code Patterns)
4. **Validate** with `gerber_validator.py`
5. **Package** with `package_gerbers()` → deliver ZIP to user

---

## Available Scripts

| Script | Purpose |
|--------|---------|
| `scripts/gerber_writer.py` | Core library — always import this |
| `scripts/gerber_validator.py` | Post-generation validation |
| `scripts/example_sacn_bridge.py` | Complete board example (ESP32-C6 + W5500) |

**Reference files** (read when needed):
- `references/gerber-format.md` — RS-274X format, aperture sizes, trace widths
- `references/fab-requirements.md` — JLCPCB/OSHPark/PCBWay design rules, layer naming

---

## Workflow

### 1. Extract Board Requirements

From the user's request, determine:
- **Board dimensions** (mm) — suggest sensible defaults if not given
- **Components** — list with package type, pin count, pitch
- **Connections** — which pins connect to which
- **Fab target** — default JLCPCB unless specified

If the user provides a schematic, wiring diagram, or PRD — extract from that.

### 2. Plan Component Placement

**Origin:** bottom-left corner = (0, 0). Y increases upward.  
**Margins:** leave 3mm clearance from board edge for all copper.  
**Mounting holes:** M3 (3.2mm drill), typically at the four corners (3.5mm inset).

**Default placement strategy for carrier boards:**
```
┌─────────────────────────────────────────────┐
│  [MOUNT]                          [MOUNT]   │
│                                             │
│  [Primary MCU / large module]               │
│         │ SPI/I2C traces                    │
│         ▼                                   │
│  [Secondary modules / ICs]   [Connectors →] │
│                                             │
│  [MOUNT]                          [MOUNT]   │
└─────────────────────────────────────────────┘
```

Keep SPI/UART traces as short as possible. Group bypass caps next to their IC VCC pins.

### 3. Generate Code

Always structure the generator script as:

```python
from gerber_writer import (
    Gerber, Drill, BoardSpec, package_gerbers,
    draw_board_outline, add_mounting_holes,
    gnd_plane_with_antipads,
    th_pad_row, soic_pads, pad_0402,
    MASK_EXPANSION
)
import subprocess, sys

OUT = "/tmp/gerbers-<boardname>"
board = BoardSpec(width=W, height=H, name="<boardname>", out_dir=OUT)
drill = Drill(board.path("drill.drl"))

# 1. Drill all holes first (PTH + NPTH)
# 2. Edge cuts
# 3. F_Cu (pads + traces)
# 4. B_Cu (GND plane + antipads)
# 5. F_SilkS (outlines + labels)
# 6. F_Mask + B_Mask (soldermask openings)
# 7. Validate
# 8. Package

# Validate
subprocess.run([sys.executable, "scripts/gerber_validator.py", OUT])
# Package
zip_path = package_gerbers(board, out_zip="/tmp/<boardname>-gerbers.zip")
```

See `scripts/example_sacn_bridge.py` for a complete worked example.

### 4. Validate

Run `gerber_validator.py` against the output directory. Fix all **ERROR** items;
**WARN** items should be reviewed. Common issues:

| Error | Fix |
|-------|-----|
| Missing M02 | Ensure `__exit__` is called (use `with` statement) |
| Unmatched G36/G37 | Use `fill_rect()` / `fill_circle()` helpers, not raw `G36*` |
| Undefined aperture | Use `flash()` / `line()` — don't reference D-codes manually |
| Empty layer | Check that pads/traces are being placed |

### 5. Package and Deliver

```python
zip_path = package_gerbers(board, extra_info="Brief board description")
```

Present the ZIP to the user with `present_files`. Remind them to open in
**Gerbv** or the **JLCPCB online viewer** for visual verification before ordering.

---

## Code Patterns Reference

### Through-Hole Header (2.54mm pitch)

```python
# Single column, 8 pins, vertical
for i in range(8):
    x, y = 10.0, 10.0 + i * 2.54
    g.flash('C', (1.8,), x, y)   # copper pad
    drill.drill(x, y, 0.8)        # drill hole

# OR use helper:
th_pad_row(g, drill, x0=10.0, y0=10.0, count=8, pitch=2.54,
           pad_dia=1.8, drill_dia=0.8, direction='V')
```

### SMD IC (SOIC-14 example)

```python
soic_pads(g, cx=50.0, cy=40.0, pin_count=14,
          pitch=1.27, row_spacing=6.0, pad_w=1.6, pad_h=0.6)
```

### 0402 Bypass Cap

```python
pad_0402(g, cx=30.0, cy=15.0)   # places two pads, 1.0mm apart
```

### Trace Routing

```python
# Straight
g.line(0.25, x1, y1, x2, y2)

# L-shaped elbow
g.route_elbow(0.25, x1, y1, x2, y2, via_x=35.0)

# 45° diagonal (preferred for high-speed)
g.route_45(0.25, x1, y1, x2, y2)
```

### GND Plane (back copper)

```python
# Solid plane with antipads around non-GND TH pads
gnd_plane_with_antipads(g, board,
    th_positions=non_gnd_th_list,
    th_antipad_r=1.5)
# Add extra clearance for mounting holes:
for x, y in mounting_holes:
    g.antipad(x, y, 2.5)
```

### Soldermask

Always expand pads by `MASK_EXPANSION` (0.1mm) on mask layer:

```python
e = MASK_EXPANSION
g.flash('C', (pad_dia + e,), x, y)        # TH
g.flash('R', (pad_w + e, pad_h + e), x, y)  # SMD
```

---

## Standard Layer File Extensions

| Layer | Extension | Required |
|-------|-----------|---------|
| Front copper | `F_Cu.gtl` | ✓ |
| Back copper | `B_Cu.gbl` | ✓ |
| Front silkscreen | `F_SilkS.gto` | ✓ |
| Front soldermask | `F_Mask.gts` | ✓ |
| Back soldermask | `B_Mask.gbs` | ✓ |
| Board outline | `Edge_Cuts.gko` | ✓ |
| Drill | `drill.drl` | ✓ |
| Back silkscreen | `B_SilkS.gbo` | optional |
| Front paste | `F_Paste.gtp` | PCBA only |

---

## Design Rules Quick Reference

**Min trace width:** 0.1mm (0.15mm recommended)  
**Min trace spacing:** 0.1mm  
**Power traces:** ≥0.5mm for 500mA, ≥1.0mm for 2A  
**SPI/I2C traces:** 0.2–0.25mm  
**Via drill (min):** 0.2mm, annular ring 0.1mm each side  
**Edge clearance:** 0.3mm min, 0.5mm recommended  
**Soldermask expansion:** 0.1mm per side  
**Silkscreen stroke:** ≥0.12mm, text height ≥0.8mm  

For full fab-specific rules → `references/fab-requirements.md`  
For Gerber format details → `references/gerber-format.md`

---

## Limitations

- **4-layer boards:** not supported (requires inner plane layers and blind/buried vias)
- **Curved traces:** `arc()` helper draws silkscreen arcs only; copper arcs require `route_45()` as approximation
- **Differential pairs:** route manually with matching `route_45()` calls, same `via_x`
- **Complex polygons:** use `fill_rect()` / `fill_circle()` or raw `G36*` region blocks
- **Net-aware DRC:** no electrical rule checking — use KiCad for full DRC before production
