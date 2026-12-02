# SPD images

SPD images (1024 B, DDR5) sorted by the retail module they belong to. The folder name gives the brand,
capacity, speed, form factor, rank organization and part number.

> ⚠️ Write an image only to a matching module, and keep a backup of the original SPD first.
> Every image here has a valid CRC (bytes 0-509), but it is still used **at your own risk**.

| Folder | Module | Source | Status |
|---|---|---|---|
| [`Samsung_32GB_DDR5-4800_UDIMM_2Rx8_M323R4GA3BB0-CQK`](Samsung_32GB_DDR5-4800_UDIMM_2Rx8_M323R4GA3BB0-CQK) | Samsung 32 GB DDR5-4800 (PC5-4800B) UDIMM, 2Rx8, 16 Gbit x8 Samsung DRAM, CL40-39-39-77, produced 2023 week 26 | Read from a physical module | Original, unmodified |
| [`Samsung_16GB_DDR5-4800_UDIMM_1Rx8_M323R2GA3BB0-CQK`](Samsung_16GB_DDR5-4800_UDIMM_1Rx8_M323R2GA3BB0-CQK) | Samsung 16 GB DDR5-4800 (PC5-4800B) UDIMM, 1Rx8, 16 Gbit x8 Samsung DRAM, CL40-39-39-77 | Derived from the 32 GB image | Modified, **not tested on hardware** yet |

## How the 16 GB 1Rx8 image was made
Starting from the 32 GB 2Rx8 dump, only these bytes were changed:

| Byte | Before | After | Meaning |
|---|---|---|---|
| 234 | `0x08` | `0x00` | Module organization: 2 ranks → 1 rank |
| 526 | `4` | `2` | Part number M323R**4**GA3BB0 → M323R**2**GA3BB0 (Samsung's 16 GB 1Rx8 part) |
| 510–511 | `F5 7D` | `BD 52` | CRC-16 recalculated |

Bytes 232 (reference raw card) and 233 (DIMM attributes) were left as in the 2R module. A dump of a genuine
M323R2GA3BB0 would confirm their values – contributions are welcome.

## Adding an image
1. Read the module in the web UI and click **Save .bin**.
2. Create a folder `Brand_Capacity_Speed_FormFactor_Ranks_PartNumber` and put the file there.
3. Add a row to the table above (source: physical module or modified, and what was changed).
4. Note: the image contains the module serial number (bytes 517–520).
