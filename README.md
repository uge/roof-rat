# Roof Rat — roof cleaner head, draft 2 (Bambu H2S, 320 × 320 bed)

A wheeled head for the end of a 15–20 ft PVC pole that lies roughly parallel to the roof. Air from a leaf blower or a shop-vac exhaust travels up the pole, through a swept elbow, and into a plenum. From there, 14 jets blow downhill toward the gutter. Three slide-on TPU rake segments on the uphill edge drag debris down when you pull.

![assembly](docs/renders/iso_uphill.png)

## Build / regenerate

```bash
/home/uge/.local/bin/freecadcmd /home/uge/Development/roof-cleaner-claude/build.py   # model + checks + exports
python3 render_views.py      # PNGs via the FreeCAD GUI MCP addon (desktop must be running)
```

All sizes come from the `Params` spreadsheet in `exports/RoofCleanerHead.FCStd`. If you change `NozzleCount`, `RakeSegments` or `TinesPerSegment`, re-run `build.py`. Frame: the roof is Z=0, +Y points up the slope, and the pole arrives from −Y.

## Print plates (`exports/print/*.3mf`)

These open directly in Bambu Studio. Each part is a separate object, already oriented and laid out on the 320 × 320 bed. The optional nozzle inserts are not on any plate; print them from their STLs when needed.

| Plate | Material | Contents |
| --- | --- | --- |
| `Plate1_Tray_ASA.3mf` | ASA (or PETG) | Tray |
| `Plate2_Lid_ASA.3mf` | ASA (or PETG) | Lid (switch filament for the top 0.8 mm to colour the name and logo) |
| `Plate3_Wheels_RakeSegments_TPU.3mf` | TPU 95A | 4 wheels, 3 rake segments |
| `Plate4_Axles_Retainers_RakePins_PETG.3mf` | PETG | 4 axles, 4 wheel retainers, 3 rake lock pins |
| `Plate5_AxlePins_WheelCovers_PETG.3mf` | PETG | 4 axle lock pins (0.6 mm clearance), 4 wheel covers. Also serves as the refit plate for a head that's already printed |

There is also one extra plate for a different printer. It isn't part of the full set above and isn't counted in the build quantities:

| Plate | Material | Contents |
| --- | --- | --- |
| `Plate_A1_AxleLockPins_PETG.3mf` | PETG | 4 axle lock pins, centred on the Bambu A1's 256 × 256 bed. Use it to reprint just the looser pins on an A1 |

The build checks that every copy sits on the bed with at least 3 mm between parts, and that the plates hold exactly the quantities in the table below (`plates.json`). These are plain 3MF files, so Bambu Studio may ask to load them as geometry only. Pick your printer and filament profiles after loading. Turn on tree supports for the lid (around the socket sides) and use 100 % infill or 6 walls for the axles.

## Printed parts (`exports/print/`, already oriented for the bed)

| Part | Qty | Material | Orientation | Bed footprint (mm) |
| --- | --- | --- | --- | --- |
| Tray | 1 | ASA (or PETG) | floor down, **no supports** | 312 × 147 × 42 |
| Lid | 1 | ASA (or PETG) | plate down; the gusset holds up the socket, plus tree supports along the socket's sides | 280 × 185 × 68 |
| Wheel | 4 | TPU 95A (or PETG) | axis vertical | 80 × 80 × 18 |
| Axle | 4 | PETG/ASA, 100 % infill or 6 walls | lying on its built-in flat, so layers run along the axle | 41 × 20 × 16 |
| WheelRetainer | 4 | PETG | flat | 20 × 29 × 3 |
| WheelCover | 4 | PETG | face plate down, skirt up | 64 × 64 × 6 |
| AxleLockPin | 4 | PETG | on its flat | 9 × 33 × 7 |
| RakeSegment | 3 | TPU 95A | upside down: backbone on the bed, tines up | 86 × 16 × 65 |
| RakeLockPin | 3 | PETG | on its flat | 9 × 16 × 7 |
| Nozzle inserts (4 types) | optional, 0–14 | PETG/ASA | shank end down | ≈14 × 14 × 18–27 |

The tray uses 312 of the 320 mm bed width, which leaves 4 mm per side. If Bambu Studio's exclusion zone gets in the way, rotate the tray 90°; it is only 147 mm deep.

**Hardware:** 8 × M4×20 self-tapping screws for the lid (6 mm plate + 14 mm pilot). One 3/16" or M5 bolt through the socket to pin the pole. Seal the lid joint with RTV or a bead of silicone.

## Lid

The lid plate is 6 mm thick. The plenum interior is unchanged, because the body is 3 mm taller. Where the elbow rises out of the plate there is a 4 mm fillet for strength (`LidElbowFillet`, a FreeCAD Fillet feature). It's limited to 4 mm because OpenCascade's fillet fails above about 4 mm on this curved seam, where the elbow meets the plate at an angle. Part::Fillet stores edge numbers, so re-run `build.py` after changing any lid or elbow size instead of only recomputing in the GUI.

![lid fillet](docs/renders/lid_fillet.png)

## Rounded edges

External corners are rounded so the head won't scratch shingles or snag:
- **3 mm (`CornerRadius`):** the tray's vertical corners and bottom perimeter, the lid plate's vertical corners and top perimeter, the exposed lug edges, and the rear corners of the rib under the socket.
- **1.2 mm (`EdgeRadius`):** all rake backbone edges, and every tine edge including the tips.

The tray-to-lid seam stays sharp so the joint keeps its full sealing face. The dovetail rails and the small parts are also not rounded. The rounding is applied to the primitive boxes before the booleans, and each box's edge numbering is fixed, so the fillets survive dimension changes. The radii themselves are fixed numbers in the Fillet features, so re-run `build.py` after changing `CornerRadius` or `EdgeRadius`.

![rounded](docs/renders/rounded_corner.png)

## Branding

The lid top carries the device name, **Roof Rat**, to the left of the elbow and an original rat-on-a-roof logo to the right. Both are raised 0.8 mm (`EmbossHeight`), which is 4 layers at 0.2 mm. The lid prints plate-down, so they print cleanly as its top layers. Both read the right way up from the pole end.
- **Name:** DejaVu Sans Bold, auto-scaled to fit `NameMaxWidth`.
- **Logo:** sized by `LogoWidth`.
- **Position:** both sit `BrandOffsetX` from the centre.

The build checks that the logo is a single connected piece and that both are more than 2 mm from the elbow and the screw holes. To change the name, edit `DEVICE_NAME` in `generate_roof_head.py` and re-run `build.py`.

![branding](docs/renders/lid_branding_top.png)

## How the wheels mount

```
side wall ─ lug ─┬─ hex pocket ◄── Axle hex shank (can't turn)
                 └─ lock pin ↓ through lug + shank (stops the axle pulling out)
Axle: [hex shank | collar | Ø12 journal ── Wheel ── | groove ◄ WheelRetainer clip | chamfered lip]
```

1. Push an axle into a lug, with its printed flat facing **down** (hex flats are then top and bottom).
2. Drop an `AxleLockPin` down through the lug and the axle. It stays in under gravity and comes out with fingers.
3. Press a `WheelCover` into the wheel's inboard recess (the side printed on the bed). Slide the wheel onto the journal with the cover facing the body, then snap the `WheelRetainer` into the groove, opening facing down and tab up. Pull the tab to remove it.

## Wheel covers

Each wheel prints with its inboard face on the bed. That means the 6 mm web between hub and rim is bridged on that side, and the bridge can print frayed. A `WheelCover` presses into that inboard recess and hides it:
- **Shape:** a 1.2 mm face plate (OD 63.7 mm, Ø24.8 hole over the hub boss) with a 1.2 mm skirt round its rim.
- **Seating:** the skirt bottoms on the web, so the face sits 0.2 mm inside the wheel face and can't be pushed in too far.
- **Grip:** six crush ribs bite 0.15 mm into the TPU rim.
- **Fit:** it fits either side of the wheel. It doesn't touch the axle collar or the lug.
- **Removal:** pry it out with a thin blade at the rim.
- **Tuning:** `WheelCoverRibInterference` adjusts the grip, and `WheelCoverSetback` sets the depth.

## Lock pin clearance

The holes in the lugs and axles stay at 5.2 mm, so parts already printed still work. The axle lock pin shaft is now **4.6 mm**, which gives 0.6 mm diametral clearance (`AxlePinClearance`; it was 0.2 mm). It also has a 0.6 mm lead-in chamfer on the tip. The rake lock pins keep their 0.2 mm fit so they don't fall out, though they get the tip chamfer too. If the axle pins are still tight, raise `AxlePinClearance` and re-run `build.py`.

## How the rake mounts

Each segment slides down a vertical dovetail rail on the tray front, and a `RakeLockPin` pushes in through the segment into the rail. Each rail has **three holes, 7 mm apart**, which set the tine tips at about **+10.5 / +3.5 / −3.5 mm** relative to the roof. The negative setting preloads the TPU tines against the shingles. Segments can be replaced individually, for example if you want stiffer tines on one section. A 45° wedge under each rail lets the tray print without supports.

## Optional nozzle inserts

![nozzles](docs/renders/nozzle_inserts.png)

Each of the 14 jet exits has a Ø14 × 10 mm counterbore along the jet axis. Its flat bottom is the seat for an insert. With no insert fitted, the jet works as a plain Ø10 bore. Inserts are held by three crush ribs, which give 0.1 mm of radial interference. The blower pushes on an insert with well under 1 N, so friction is enough. There's no key, so you can **twist an insert to aim it**. Pull inserts out with pliers.

| Insert | What it does | Outlet | Area vs pipe if all 14 fitted |
| --- | --- | --- | --- |
| `NozzleRestrictor` | Faster, narrower jet; tapered inlet | Ø6 (`RestrictorBore`) | 0.30 |
| `NozzleFan` | Flat sheet of air for lifting moss and needles | 2.2 × 11 slot (twist to set the sheet's angle) | 0.26 |
| `NozzleDeflector` | Turns the jet 25° | Ø8 bore with a swept bend; twist to aim sideways, steeper or flatter | 0.53 |
| `NozzleBlank` | Plugs a jet so more air goes to the others | none (knob to pull) | — |

With no inserts the ratio is 0.84. Mix inserts as needed; for example, put deflectors on the outer jets to spread the air wider. Print the inserts in PETG or ASA, standing on the shank end, 2–3 g each. The assembly shows one of each on the four right-hand jets as an example (`DemoNozzle*`). If the press fit is too tight or too loose, adjust `CrushRibInterference`.

## Checks passing (`exports/geometry-validation.json`)

- Each part is a single valid solid. Every STL is closed and manifold.
- Every part fits 320 × 320 × 320 in its print orientation and has a flat face on the bed.
- No interference across the whole assembly: tray, lid, 4 wheels, 4 wheel covers, 4 axles, 4 retainers, 4 axle pins, 3 rake segments, 3 rake pins, the pipe stub and the demo nozzle inserts. The only overlaps are the intended crush-rib press fits: 2.9 mm³ per nozzle insert and 4.7 mm³ per wheel cover.
- Hex flats are horizontal, so each lock pin passes flat-to-flat through its axle.
- The air path (socket → elbow → plenum → 14 jets) is one connected volume. No screw, axle or pin hole breaks into the plenum.
- Front and rear wheels have a measured 25.4 mm (1") gap (`WheelSpacingGap`, which sets the axle spacing; the plenum is 140 mm deep to fit the lugs).
- Wheels sit on Z=0. The tray underside is 30 mm above the roof, and the pole axis is 111 mm above it.
- `PipeAngle` from −5° to +10° rebuilds and passes. At −10°, the socket drops below the lid plate.
- Printed mass at 100 % solid is about 1.3 kg. At normal infill, expect roughly 0.7–0.8 kg.

These are CAD checks only. They don't test snap-fit force, wear, strength or airflow.

## Open questions / next iterations

1. **Weight at the pole tip:** about 0.75 kg on a 20 ft lever is a lot. The solid jet bar and the 6 mm lid plate are the easiest places to cut weight; ribs instead of solid plate are one option.
2. **Pipe size vs. air source:** a leaf blower probably wants 2" pipe (`PipeOD` 60.33, `PipeID` 52.5); a shop-vac exhaust suits 1-1/2". You still need a blower-to-pipe adapter at the ground end.
3. **Even jet flow:** a diffuser baffle under the elbow inlet, or graded jet sizes.
4. **Retainer clip snap:** print one clip and one axle first to test the snap. The fit is set by `ClipThroat`; open it up to 7.8–8.0 if the clip is too stiff.
5. **Wheel tread:** the TPU tread has a quarter-round overhang at the bed. Reduce `WheelEdgeRadius` if the first layers droop.
