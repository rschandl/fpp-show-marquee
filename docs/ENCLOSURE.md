# Enclosure reference build

The enclosure is based on [LEDBox](https://github.com/eehackspace/LEDBox), also listed on [Printables](https://www.printables.com/model/1871895). Download the editable Fusion design from the original author; the bundled STL files may be sized for a different panel arrangement. This repository does not redistribute the CAD files.

The reference build uses two P2.5 HUB75 64×32 panels mounted side by side, with an external 5 V power supply and a Raspberry Pi 2 Model B with a HUB75 matrix adapter.

## Starting parameters (not guaranteed to match every panel)

| Parameter | Reference / starting value |
| --- | --- |
| preset | 6 (nominal P2.5 160×80 mm) |
| panel_count | 2 |
| bed_z | 256 mm (Bambu P1S) |
| frame_depth | 60 mm proposed for the Pi and adapter; measure your actual stack |
| panel_thk | Measure the module including rear protrusions; original placeholder 15 mm |
| pin_d | 3.4 mm for reference panel pins measuring 2.7 mm |
| pin_x, pin_y | Measure from panel edge to center of existing locator pin |
| insert_x, insert_x2, insert_y | Measure actual mounting hole locations from panel edges |
| acr_thk | Match the actual front cover thickness; the linked smoke-grey polycarbonate is nominally 1/16 in (1.6 mm). Verify the groove and test fit. |
| rod_d | 5 mm |
| rod_len | Derived: 286 mm nominal for two 160 mm sections; verify before cutting |

In Fusion change the preset and panel count first. The two sections should regenerate to roughly 159.8 mm each (0.2 mm module gap), and the rod length should follow the formula. With an external power supply, the depth can be adjusted directly rather than using the original PSU-derived expression. Verify actual space for standoffs, stacked Pi/adapter and connected cables; confirm end caps and threaded rod channels regenerate.

## Printing and assembly

1. Print the test slice first, and test fit a panel, locator pins, M3 screws, rod channel and the acrylic groove. Do not assume another panel vendor uses identical hole coordinates.
2. Export each needed component from Fusion using Save As Mesh → 3MF, millimeters.
3. Use one normal body section and one mirrored end section, if present in the design, plus the two end caps. Adjust the power end cap for the actual external DC connector if needed. Check ventilation and Pi mounting. Verify which face goes on the bed using the original instructions.
4. On a P1S, use the correct PETG profile, 0.4 mm nozzle, 0.2 mm layers, and print main channels standing on their end faces as prescribed by the designer. Use an outer brim if needed; the original design is intended to print without supports.
5. Join sections with two M5 threaded rods, four nuts and four washers. Nominal 300 mm stock can be cut to the confirmed size. Use correctly sized M3 screws and heat-set inserts as required. Measure the acrylic groove and actual assembled width before ordering or cutting the front cover.

The case depth, mounting-hole measurements, actual fastener lengths, and connector cutout need to be checked on each build. This document is a starting point, not a verified final set of CAD parameters or electrical wiring instructions.
