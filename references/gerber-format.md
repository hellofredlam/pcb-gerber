# Gerber RS-274X Format Reference

Quick reference for the pcb-gerber Claude skill. All coordinate values in mm unless noted.

---

## File Headers (always required)

```gerber
G04 <comment>*                  — free comment line
%FSLAX35Y35*%                   — Format: Absolute, 5 int + 3 dec (1mm = 100000 units)
%MOMM*%                         — Units: metric (use this, not inches)
G01*                            — Linear interpolation mode (required before drawing)
```

## Format Spec Decoded

`%FSLAX35Y35*%`
- `FS` = Format Statement
- `LA` = Leading zeros omitted, Absolute coordinates
- `X35` = X: 3 integer digits + 5 decimal digits → scale = 10^5
- `Y35` = same for Y

Coordinate value = mm × 100000 (integer, no decimal point in file)
Example: 12.345mm → X1234500

## Aperture Definitions

```gerber
%ADD10C,1.600*%        — D10: circle, 1.6mm diameter
%ADD11R,1.600X0.800*% — D11: rectangle, 1.6mm × 0.8mm
%ADD12O,2.000X1.200*% — D12: obround (stadium), 2.0mm × 1.2mm
%ADD13P,1.500X6*%     — D13: regular polygon, 1.5mm circumscribed circle, 6 sides
```

Aperture D-codes start at D10 (D01–D09 are reserved operations).

## Draw Operations

```gerber
D10*                  — Select aperture D10
X1000000Y500000D02*   — Move to (10mm, 5mm) — no drawing
X2000000Y500000D01*   — Draw line to (20mm, 5mm) using current aperture
X1500000Y500000D03*   — Flash (place) aperture at (15mm, 5mm)
```

Shorthand: aperture selection and draw can be on same line:
```gerber
D10*
G01X1000000Y500000D02*
X2000000Y500000D01*
```

## Regions (Copper Pour / Fills)

```gerber
G36*                  — Start region (filled polygon)
G01X0Y0D02*           — Move to start
X10000000Y0D01*       — Draw edge
X10000000Y10000000D01*
X0Y10000000D01*
X0Y0D01*              — Close polygon
G37*                  — End region
```

No aperture needed for regions. G36/G37 must always be paired.

## Polarity (Clear Cutouts in Copper)

```gerber
%LPD*%    — Dark polarity (default — draws copper)
%LPC*%    — Clear polarity (removes copper — antipad)
```

Antipad pattern (clear a circle from a plane):
```gerber
%LPC*%
[draw or flash circle]
%LPD*%
```

## Interpolation Modes

```gerber
G01*    — Linear (straight lines) — use this for all traces
G02*    — Clockwise arc
G03*    — Counter-clockwise arc
```

Arc example (G02/G03):
```gerber
G02X5000000Y0I2500000J0D01*   — CW arc to (50mm,0) with center offset (25mm,0)
```

## End of File

```gerber
M02*    — End of file (required, must be last line)
```

---

## Common Aperture Sizes

### Through-Hole Pads

| Application | Pad OD | Drill |
|---|---|---|
| 0.8mm drill (signal header) | 1.8mm | 0.8mm |
| 1.0mm drill (power header) | 2.0mm | 1.0mm |
| 1.2mm drill (screw terminal) | 2.4mm | 1.2mm |
| 3.2mm drill (M3 mount) | — (NPTH) | 3.2mm |

### SMD Pads (IPC-7351 nominal)

| Package | Pad W | Pad H | Pitch |
|---|---|---|---|
| 0402 | 1.0mm | 0.5mm | 1.0mm gap |
| 0603 | 1.6mm | 0.8mm | 1.6mm gap |
| 0805 | 2.0mm | 1.2mm | 2.0mm gap |
| SOT-23 | 1.0mm | 1.3mm | 0.95mm |
| SOIC-8 | 1.55mm | 0.6mm | 1.27mm, 5.4mm row |
| SOIC-14 | 1.6mm | 0.6mm | 1.27mm, 6.0mm row |
| SOIC-16 | 1.6mm | 0.6mm | 1.27mm, 6.0mm row |
| QFP-32 | 1.5mm | 0.5mm | 0.8mm |
| QFN-24 | 0.8mm | 0.3mm | 0.5mm |

### Soldermask Expansion

Standard: 0.1mm per side (add to pad dimensions on mask layer).

---

## Trace Widths (Signal Integrity Rules)

| Signal Type | Min Width | Recommended |
|---|---|---|
| Low-speed signal | 0.1mm | 0.15mm |
| SPI / I2C (≤10 MHz) | 0.1mm | 0.2mm |
| USB / 100 MHz | 0.1mm | matched pair |
| Power (0.5A) | 0.2mm | 0.3mm |
| Power (1A) | 0.4mm | 0.6mm |
| Power (2A) | 0.7mm | 1.0mm |
| Power (3A) | 1.0mm | 1.5mm |

**Impedance reference (2-layer, 1.6mm FR4, Dk=4.2):**
- 50Ω single-ended: ~2.8mm trace on outer layer, 0.2mm above GND plane
- 100Ω differential: 2× 1.0mm traces with 0.2mm gap

---

## Layer Stack (2-Layer Standard)

```
Top → F.Cu   (.gtl)   — front copper
      F.Mask (.gts)   — front soldermask (clearance openings)
      F.SilkS(.gto)   — front silkscreen (component outlines, labels)
      [FR4 substrate, 1.6mm]
      B.Mask (.gbs)   — back soldermask
      B.Cu   (.gbl)   — back copper
Bottom
```

Edge cuts (.gko) define board perimeter — routed on both sides simultaneously.

---

## Gerber Viewer Tools (for verification)

| Tool | Platform | Notes |
|---|---|---|
| **Gerbv** | Linux/Mac/Win (free) | Best offline option, KiCad bundled |
| **KiCad PCBnew** | All (free) | Full DRC, preferred for KiCad projects |
| **gerber-rs274x-parser** | npm | Programmatic, CI use |
| JLCPCB online viewer | Web | Final check before ordering |
| PCBWay Gerber viewer | Web | — |

---

## Coordinate System Convention (this skill)

Origin (0, 0) = **bottom-left corner** of board.
Y increases **upward** (standard math convention, matches most EDA tools).

All coordinates passed to `Gerber` and `Drill` classes are in **mm as Python floats**.
Conversion to Gerber integer units is handled internally by `mm()`.
