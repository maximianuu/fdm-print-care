# What the user says, what to change

| Symptom | Change | Tell the user |
|---|---|---|
| Corner lifted, edge curling | corner tabs, bed +5 °C, first layer at most 20 mm/s, fan off for 3 layers | wash the plate with dish soap |
| Did not stick, dragged around | same as above | same |
| Layers split, "stringy" part | nozzle +5 °C, less fan (TPU 30-40 %, others 50-60 %) | dry the filament |
| Stringing, hairs | nozzle -5 °C, unless layers also split | dry the filament |
| Supports hard to remove | support gap +0.05 mm | |
| Fit too tight / too loose | XY compensation -0.1 / +0.1 mm | print a small test of the joint first |
| Clogged, under-extruded | lower the max volumetric speed | do a cold pull |

Stay under the limits in `materials.md`. Baking a finished TPU part does not repair split layers; drying the filament before printing prevents them.

## Case: the lifted corner

One flat TPU tablet-case half, printed without a brim on a 40 °C bed, lifted 2-4 mm at one corner. The other half was printed with 0.2 mm corner tabs, a 55 °C bed and the fan off for three layers. The slicer's own brim did not help: next to supported rounded edges it shrank to a sliver, and it filled the joint sockets.
