# Fab House Requirements Reference

Design rules and layer naming conventions for common PCB manufacturers.
Part of the pcb-gerber Claude skill.

---

## JLCPCB (most common for prototypes)

**Website:** jlcpcb.com  
**Min order:** 5 pcs  
**Turnaround:** 24–48h standard, same-day available  
**Price (2-layer, 100×100mm):** ~$2/5pcs + shipping

### Design Rules (2-layer standard)

| Parameter | Minimum | Recommended |
|---|---|---|
| Trace width | 0.075mm | 0.1mm+ |
| Trace spacing | 0.075mm | 0.1mm+ |
| Via drill | 0.2mm | 0.3mm |
| Via annular ring | 0.1mm | 0.15mm |
| Min hole size (PTH) | 0.2mm | 0.3mm |
| Min hole size (NPTH) | 0.5mm | 1.0mm |
| Board thickness | 0.6–2.4mm | 1.6mm |
| Copper weight | 1oz (35µm) std | 2oz available |
| Board size min | 10×10mm | — |
| Board size max | 500×500mm | — |
| Edge clearance | 0.3mm | 0.5mm |

### Layer File Naming (JLCPCB accepts KiCad format)

```
ProjectName-F_Cu.gtl      ← Front copper
ProjectName-B_Cu.gbl      ← Back copper
ProjectName-F_Paste.gtp   ← Front paste (for stencil, optional)
ProjectName-B_Paste.gbp   ← Back paste
ProjectName-F_SilkS.gto   ← Front silkscreen
ProjectName-B_SilkS.gbo   ← Back silkscreen
ProjectName-F_Mask.gts    ← Front soldermask
ProjectName-B_Mask.gbs    ← Back soldermask
ProjectName-Edge_Cuts.gko ← Board outline
ProjectName.drl            ← Drill file
```

JLCPCB also accepts single `.zip` containing all files.

### JLCPCB SMT Assembly Notes

For JLCPCB PCBA (assembly service):
- Include BOM CSV: `Reference, Value, Footprint, LCSC Part#`
- Include Pick-and-Place CSV: `Designator, Val, Package, Mid X, Mid Y, Rotation, Layer`
- Paste layer required for stencil
- LCSC part numbers required for in-stock components

---

## OSHPark

**Website:** oshpark.com  
**Min order:** 3 pcs (always purple soldermask)  
**Turnaround:** ~12 days standard, 5-day expedite  
**Price:** $5/sq inch for 2-layer

### Design Rules (2-layer)

| Parameter | Minimum |
|---|---|
| Trace width | 0.127mm (5mil) |
| Trace spacing | 0.127mm (5mil) |
| Via drill | 0.254mm (10mil) |
| Min drill (PTH) | 0.254mm |
| Board thickness | 1.6mm (fixed) |
| Copper weight | 1oz |

### Layer File Naming (OSHPark / Eagle format also accepted)

OSHPark auto-detects KiCad format `.zip` files. Use same naming as JLCPCB.

---

## PCBWay

**Website:** pcbway.com  
**Min order:** 5 pcs  
**Turnaround:** 2–3 days standard

### Design Rules (2-layer standard)

| Parameter | Minimum | Recommended |
|---|---|---|
| Trace width | 0.1mm | 0.15mm+ |
| Trace spacing | 0.1mm | 0.15mm+ |
| Via drill | 0.2mm | 0.3mm |
| Min drill | 0.2mm | 0.3mm |
| Annular ring | 0.15mm | 0.2mm |

---

## Seeed Studio Fusion

**Website:** seeedstudio.com/fusion  
**Min order:** 5 pcs  
**Turnaround:** 4–7 days

### Design Rules

Similar to JLCPCB. Minimum trace: 0.1mm. Minimum drill: 0.2mm.

---

## Standard Stackup Reference (1.6mm FR4, 2-layer)

```
Layer           Material        Thickness
─────────────────────────────────────────
F.Cu            Copper          35µm (1oz)
Core            FR4             1.51mm
B.Cu            Copper          35µm (1oz)
─────────────────────────────────────────
Total                           1.58mm nominal
```

**Dielectric constant (Dk):** 4.2–4.5 at 1GHz  
**Loss tangent (Df):** 0.020 typical  
**Impedance (50Ω single-ended, outer layer):** ~2.8mm trace width

---

## Drill File Format Notes

### Excellon Format (universal)

All fabs accept Excellon format `.drl` files.

```
M48           — header
METRIC,TZ     — metric, trailing zeros
FMAT,2        — format version 2
T01C0.800     — Tool 1: 0.8mm drill
T02C3.200     — Tool 2: 3.2mm drill (NPTH mounting holes)
%             — end of header
G90           — absolute coordinates
G05           — drill mode
T01           — select tool 1
X1000000Y1200000    — drill at X=10mm Y=12mm (×100000 for TZ)
...
T00           — unload tool
M30           — end of file
```

**Coordinate scale for TZ (trailing zeros suppressed):**
- 4 decimal places: multiply mm × 10000
- Example: 12.5mm → X125000

### PTH vs NPTH

- Plated Through Holes (PTH): signal pads, power pads — use standard `.drl`
- Non-Plated Through Holes (NPTH): mounting holes — either same file with NPTH flag, or separate `-NPTH.drl` file

JLCPCB accepts mixed PTH/NPTH in one drill file. PCBWay prefers separate files.

For mounting holes (NPTH), add to drill file normally — fabs infer NPTH when no copper annular ring surrounds the hole (no pad on copper layers).

---

## Gerber File Checklist Before Submission

- [ ] Edge cuts outline is a closed polygon (no gaps)
- [ ] All drill holes have corresponding pads on copper layers (for PTH)
- [ ] Soldermask openings cover all copper pads (check with Gerbv)
- [ ] No copper within 0.3mm of board edge
- [ ] Board outline uses 0.05mm line width (industry convention)
- [ ] All files zipped into single archive
- [ ] Drill file included
- [ ] No overlapping copper on same layer (causes short circuits)
- [ ] Silkscreen does not overlap soldermask openings (causes smeared ink)
- [ ] Text on silkscreen ≥ 0.8mm height, ≥ 0.15mm stroke width

---

## Common Gerber Errors and Fixes

| Error | Cause | Fix |
|---|---|---|
| "Missing outline" | Edge_Cuts layer empty or open | Ensure rect_outline() closes polygon |
| "Drill too small" | Drill < 0.2mm | Increase to 0.2mm min |
| "Trace too narrow" | Width < 0.075mm | Increase to 0.1mm |
| "Annular ring violation" | Pad OD - drill dia < 0.2mm | Increase pad OD |
| "Soldermask slivers" | Adjacent pads too close | Increase pad spacing or reduce mask expansion |
| "Missing M02" | File not terminated | Add M02* as last line |
| "Unmatched G36/G37" | Region not closed | Check fill_rect / fill_circle pairing |
