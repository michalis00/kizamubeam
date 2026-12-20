# RD files for KizamuBeam issue #631 (Ruida fill encoding)

Machine: CO2 laser 1300 × 900 mm, Ruida RDC644XG, USB serial (FTDI), origin top-right.

| File | What it is |
| --- | --- |
| `lightburn-fill-7-speeds.rd` | LightBurn "Save RD File": 7 fill layers, 50 mm squares, 100/200/300/400/500/250/350 mm/s, bi-directional, LightBurn's Scanning Offset Adjustment on |
| `kizamubeam-fill-7-speeds.rd` | The same drawing written by KizamuBeam with the scan layer encoding and a scanning offset table of 0.4 mm + 0.002 mm per mm/s |
| `comparison.txt` | Command-by-command comparison of the two files; only rows that differ are listed |
| `lightburn-dump.txt`, `kizamubeam-dump.txt` | Readable dumps of both files |
| `rddump.py` | The script that made the dumps (`python3 rddump.py file.rd`); command names follow MeerK40t's `rdjob.py` |

Result: layers 1 to 6 are byte-identical in every move (one `88`, 500 × `A8`, 499 × `89` each) and in the layer start. Layer 0 uses an interval of 0.11 mm, which does not divide 50 mm: LightBurn centres 454 lines, KizamuBeam draws 455 starting half an interval from the edge; x values, offset and steps are the same.
