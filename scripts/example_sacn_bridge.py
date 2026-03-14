#!/usr/bin/env python3
"""
example_sacn_bridge.py — Complete board example using the pcb-gerber skill library.
Generates the sACN-Matter Bridge board (ESP32-C6 + W5500 + 74AHCT125).

Run:
    python3 example_sacn_bridge.py [output_dir]
"""

import sys
import os

# Allow running from any directory
script_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, script_dir)

from gerber_writer import (
    Gerber, Drill, BoardSpec,
    package_gerbers, draw_board_outline, add_mounting_holes,
    draw_mounting_keepouts, th_pad_row, soic_pads, pad_0402,
    gnd_plane_with_antipads, mask_flash, MASK_EXPANSION
)

# ── Board ──────────────────────────────────────────────────────────────────────

out_dir = sys.argv[1] if len(sys.argv) > 1 else "/tmp/sacn-bridge-gerbers"
board = BoardSpec(
    width=100.0, height=80.0,
    name="sacn-bridge",
    copper_layers=2,
    out_dir=out_dir,
)

# ── Component placement ────────────────────────────────────────────────────────

# ESP32-C6 DevKitC-1: 2 rows × 19 pins, 2.54mm pitch, 25.4mm row spacing
E_LX, E_RX = 10.0, 35.4   # left / right column X
E_Y0, E_PIT, E_N = 12.0, 2.54, 19

def elp(n): return (E_LX, E_Y0 + (n-1)*E_PIT)
def erp(n): return (E_RX, E_Y0 + (n-1)*E_PIT)

# W5500 SPI module: 10-pin single-row header
W_X0, W_Y0, W_PIT, W_N = 55.0, 10.0, 2.54, 10
def wp(n): return (W_X0 + (n-1)*W_PIT, W_Y0)

# 74AHCT125 SOIC-14
U1X, U1Y = 68.0, 55.0

# 0402 decoupling caps
C1 = (55.0, 5.5)    # near W5500 VCC
C2 = (73.0, 49.5)   # near U1 VCC

# INT pull-up 0402 resistor
PUR = (79.0, 14.0)

# JST-SM 4-pin (LED strip output)
JX, JY0 = 88.0, 22.0
def jp(n): return (JX, JY0 + (n-1)*2.54)

# 2-pin 5.08mm screw terminal (5V power input)
TX, TY0 = 88.0, 55.0
def tp(n): return (TX, TY0 + (n-1)*5.08)

# M3 mounting holes
MHOLES = [(3.5,3.5),(96.5,3.5),(3.5,76.5),(96.5,76.5)]

# ── Non-GND TH positions (need antipads on GND plane) ─────────────────────────

NON_GND_TH = (
    [elp(n) for n in range(3, 19)]   # ESP left non-GND
  + [erp(n) for n in range(3, 19)]   # ESP right non-GND
  + [wp(n) for n in [1,3,4,5,6,7,8]] # W55 non-GND
  + [jp(1), jp(3)]                    # JST 5V, DIN
  + [tp(1)]                           # Terminal 5V
)

# ── Generate files ─────────────────────────────────────────────────────────────

drill = Drill(board.path("drill.drl"))

# ESP32-C6 headers
for n in range(1, E_N+1):
    drill.drill(*elp(n), 0.8)
    drill.drill(*erp(n), 0.8)

# W5500 header
for n in range(1, W_N+1):
    drill.drill(*wp(n), 0.8)

# JST + screw terminal
for n in range(1, 5):   drill.drill(*jp(n), 0.8)
for n in range(1, 3):   drill.drill(*tp(n), 1.2)

# Mounting holes (NPTH — no copper pad)
add_mounting_holes(drill, MHOLES, dia=3.2)

drill.write()

# ── Edge Cuts ──────────────────────────────────────────────────────────────────
with Gerber(board.path("Edge_Cuts.gko"), "Edge.Cuts", board.name) as g:
    draw_board_outline(g, board, corner_radius=2.0)

# ── Front Copper ───────────────────────────────────────────────────────────────
with Gerber(board.path("F_Cu.gtl"), "F.Cu", board.name) as g:

    # TH pads
    for n in range(1, E_N+1):
        g.flash('C', (1.8,), *elp(n))
        g.flash('C', (1.8,), *erp(n))
    for n in range(1, W_N+1): g.flash('C', (1.8,), *wp(n))
    for n in range(1, 5):     g.flash('C', (1.8,), *jp(n))
    for n in range(1, 3):     g.flash('C', (2.2,), *tp(n))

    # SOIC-14 (U1 74AHCT125)
    soic_pads(g, U1X, U1Y, pin_count=14, pitch=1.27, row_spacing=6.0)

    # 0402 caps + pull-up resistor
    pad_0402(g, *C1); pad_0402(g, *C2); pad_0402(g, *PUR)

    # ── Power traces ──────────────────────────────────────────────────────────
    # 3.3V: ESP pin2 → C1 → W55 VCC
    g.route_elbow(0.5, *elp(2), *C1, via_x=elp(2)[0]+5)
    g.line(0.5, C1[0], C1[1], *wp(1))
    # GND: ESP pin1 → W55 GND
    g.route_elbow(0.5, *elp(1), *wp(2), via_x=elp(1)[0]+3)
    # 5V: terminal → JST
    g.line(0.6, *tp(1), *jp(1))
    # GND: terminal → JST
    g.line(0.6, *tp(2), *jp(2))

    # ── SPI bus (0.25mm, staggered elbows) ───────────────────────────────────
    g.route_elbow(0.25, *erp(9), *wp(3), via_x=42.0)   # GPIO18 → SCS
    g.route_elbow(0.25, *erp(8), *wp(4), via_x=44.0)   # GPIO19 → SCLK
    g.route_elbow(0.25, *erp(7), *wp(5), via_x=46.0)   # GPIO20 → MOSI
    g.route_elbow(0.25, *erp(6), *wp(6), via_x=48.0)   # GPIO21 → MISO

    # INT: GPIO7 → pull-up → W55 INT
    g.route_elbow(0.25, *elp(8), *PUR, via_x=elp(8)[0]+5)
    g.line(0.25, PUR[0]+1.0, PUR[1], *wp(7))

    # RST: GPIO6 → W55 RST
    g.route_elbow(0.25, *elp(7), *wp(8), via_x=elp(7)[0]+7)

    # LED data: GPIO8 → U1 input (pin2) → JST DIN (pin3)
    u1_in  = (U1X - 3.0, U1Y - 1.27*2.5 + 1*1.27)  # SOIC left col pin2
    u1_out = (U1X - 3.0, U1Y - 1.27*2.5 + 2*1.27)  # SOIC left col pin3
    g.route_elbow(0.25, *elp(9), *u1_in, via_x=elp(9)[0]+20)
    g.line(0.25, *u1_out, JX, u1_out[1])
    g.line(0.25, JX, u1_out[1], *jp(3))

# ── Back Copper (GND plane) ───────────────────────────────────────────────────
with Gerber(board.path("B_Cu.gbl"), "B.Cu", board.name) as g:
    gnd_plane_with_antipads(g, board, NON_GND_TH, th_antipad_r=1.5)
    for x, y in MHOLES:
        g.antipad(x, y, 2.5)

# ── Front Silkscreen ───────────────────────────────────────────────────────────
with Gerber(board.path("F_SilkS.gto"), "F.SilkS", board.name) as g:
    # Component outlines
    g.rect_outline(0.12, E_LX-3.5, E_Y0-3.0, 31, E_N*E_PIT+4)
    g.circle_outline(0.12, *elp(1), 0.6)   # pin 1 marker
    g.circle_outline(0.12, *erp(1), 0.6)

    g.rect_outline(0.12, W_X0-2, W_Y0-18, W_N*W_PIT+2, 22)
    g.circle_outline(0.12, *wp(1), 0.6)

    soic_pads(g, U1X, U1Y, 14)  # use pads as courtyard outline approximation
    g.rect_outline(0.12, U1X-5, U1Y-4.5, 10, 9)
    g.circle_outline(0.12, U1X-3, U1Y-4.5+0.5, 0.4)  # pin 1 dot

    g.rect_outline(0.12, JX-2, JY0-2, 5, 4*2.54+2)
    g.circle_outline(0.12, *jp(1), 0.5)

    g.rect_outline(0.12, TX-2, TY0-2, 7, 5.08+3)

    draw_mounting_keepouts(g, MHOLES)

# ── Front Soldermask ───────────────────────────────────────────────────────────
with Gerber(board.path("F_Mask.gts"), "F.Mask", board.name) as g:
    e = MASK_EXPANSION
    for n in range(1, E_N+1):
        g.flash('C', (1.8+e,), *elp(n))
        g.flash('C', (1.8+e,), *erp(n))
    for n in range(1, W_N+1): g.flash('C', (1.8+e,), *wp(n))
    for n in range(1, 5):     g.flash('C', (1.8+e,), *jp(n))
    for n in range(1, 3):     g.flash('C', (2.2+e,), *tp(n))
    soic_pads(g, U1X, U1Y, 14, pad_w=1.6+e, pad_h=0.6+e)
    pad_0402(g, *C1); pad_0402(g, *C2); pad_0402(g, *PUR)

# ── Back Soldermask ────────────────────────────────────────────────────────────
with Gerber(board.path("B_Mask.gbs"), "B.Mask", board.name) as g:
    e = MASK_EXPANSION
    for n in range(1, E_N+1):
        g.flash('C', (1.8+e,), *elp(n))
        g.flash('C', (1.8+e,), *erp(n))
    for n in range(1, W_N+1): g.flash('C', (1.8+e,), *wp(n))
    for n in range(1, 5):     g.flash('C', (1.8+e,), *jp(n))
    for n in range(1, 3):     g.flash('C', (2.2+e,), *tp(n))

# ── Validate ───────────────────────────────────────────────────────────────────
import subprocess, sys as _sys
result = subprocess.run(
    [_sys.executable,
     os.path.join(script_dir, "gerber_validator.py"),
     out_dir],
    capture_output=False
)

# ── Package ────────────────────────────────────────────────────────────────────
zip_path = package_gerbers(
    board,
    extra_info="ESP32-C6 + W5500 sACN→Matter Bridge",
    out_zip=os.path.join(os.path.dirname(out_dir), "sacn-bridge-gerbers.zip"),
)
print(f"Upload to JLCPCB: {zip_path}")
