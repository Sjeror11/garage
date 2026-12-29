# 1995 GMC Sonoma Extended Cab (2WD, 4.3L VIN Z TBI, 4L60-E)

## Build the 3D files

Python 3 with `numpy` and `pillow`, no Blender required:

    python3 car-src/gmc-sonoma-1995-ext/build.py

Then make `base` and `body` smaller, as `car-src/README.md` shows, and put them back with `scripts/put-model.mjs`. The app's files went from 20 MB to 6 that way.

This generates `base.glb` (chassis, ladder frame, 4.3L V6 TBI engine, 4L60-E transmission, 2WD front suspension, rear axle, wheels, brakes, battery, electrical modules, interior) and `body.glb` (outer sheet metal, glass, grille, lights, doors, 6 ft Fleetside bed, optional LEER canopy), then runs `scripts/put-model.mjs` to write `cars/gmc-sonoma-1995-ext/model/base.glb.txt` and `body.glb.txt`.

## Dimensions and shape status

- **Published 1995 GMC Sonoma 2WD Extended Cab Short Bed dimensions:** length 517 cm (203.7 in), width 173 cm (67.9 in, without mirrors), height 158 cm (62.2 in), wheelbase 312 cm (122.9 in), track 140 cm (55.0 in), standard tire P205/75R15.
- **Outer body, canopy, wheels and visible engine bay** (`bodywork.py`): sizes read from two phone scans of the truck, scaled to the published wheelbase. The scans stay local. The passenger side mirrors the driver side. Heights in the bay are good to 2–3 cm.
- **Estimated:** number of wheel holes, battery hold-down, distributor, horns, grounds, wire routes, and everything under the truck, inside the cab or hidden in the bay (`sonoma_model.py`). The scans don't show these.
- **Engine parts** (`engine.py`): places and outer sizes from the bay scan; details the scan doesn't show, from photos of the same parts on sale, looked at only.
- **Under the truck** (`chassis.py`): published wheelbase, tire, rotor and leaf widths and the 39.6 in tank crossmember. Shapes follow frame drawings and photos of parts on sale, looked at only. Rail heights, exhaust, lines and tank position are estimates, not measured on a truck.
- **Left out:** a red cap behind the air cleaner, until someone names it. The belt tensioner was named from the scan, not on the truck.

## Sources for values and procedures

- **Parking brake and hood latch:** Haynes 24071, pages 9-13 to 9-15 and 11-5. Cable paths between the named points are estimates.
- **A/C clutch wire colors:** web answers for later S-10s, and they disagree on polarity. Check with a meter.
- **Speaker sizes and places:** Crutchfield's 1995 Sonoma page (dash corners 4x6) and owners' posts on 1996–97 extended cabs (rear pillars 4x10). The owner confirms empty openings in the dash corners and speakers in the rear pillars; sizes are not measured on the truck. The upright mounting follows from the pillar's width.
- **1995 GMC Sonoma Owner's Manual (Section 6):** wheel lug torque (95 ft-lb / 129 N·m), oil capacity (4.5 qt with filter), coolant capacity (12.1 qt), fuel tank (20 gal), bulb codes (9006, 9005, 3157NA, 3057).
- **Haynes Repair Manual 24071 (Chevrolet S-10 & GMC Sonoma 1994–2004):** routine maintenance specs (Chapter 1: oil drain plug 15–20 ft-lb, 4L60-E pan bolts 8–10 ft-lb, spark plug torque 11 ft-lb, firing order 1-6-5-4-3-2, radiator cap 15 psi, DOT 3 brake fluid, Dexron III ATF, jacking/stand safety).
- **Chilton S-Series 1994–2004:** 2WD front suspension and steering torques (ball joints, control arms, shocks, stabilizer bar, steering box, calipers), oil pan and valve cover torques.
- **Mitchell 1995 GMC Sonoma / Chevy S-10 wiring diagrams & component locators (VIN Z):** fuse block assignments, horn circuit (Fig. 38), turn signals (Fig. 30), wipers (Fig. 64), courtesy/dome lamps (Fig. 41), ground points (G108/G109, G114, G117), and 16-pin ALDL DLC pinout (GM data stream A217).

## Not yet verified on a truck

- Socket sizes marked with `?` and specs marked `'check'` (e.g. exact 1995 vertical vs horizontal distributor cap style, VECI spark plug gap, dual-piston donor caliper swap).
- Engine-bay step cameras fit the scanned layout, but no step has been walked through on the truck.
