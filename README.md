# laser-pc-fab

Making single-sided SMD PCBs at home with an **xTool F2 fiber laser**: direct copper ablation, no etching chemicals, no drilling.

This repo holds:

- **A test board.** It's a 555 LED blinker plus a calibration coupon, with laser-ready SVGs.
- **A step-by-step experiment guide.** It works up from material tests to a working board.
- **My experiment reports.** Each one has settings, results, measurements and photos.

![test board preview](hardware/out/preview.png)

## Layout

```
hardware/            test board: generator script, laser SVGs, BOM
  make_pcb.py        regenerate everything (pip install shapely matplotlib)
  out/               laser_isolation.svg, laser_full_clear.svg, outline.svg, ...
docs/
  experiment-guide.md   the step-by-step plan, from material test to working board
  starting-settings.md  FR4 start values and test grids for F2 / F2 Ultra
  kicad-to-laser.md     how to turn your own KiCad boards into laser files
experiments/
  README.md          log of all runs with the key result of each
  _template/         copy this for a new run (or use the script below)
  001-.../           one folder per run: report.md + images/
tools/
  new-experiment.ps1 creates the next numbered experiment folder from the template
  kicad2laser.py     KiCad board / Gerber -> laser SVGs (isolation, full clear, outline, preview)
```

## Your own boards

```powershell
pip install -r requirements.txt
python tools\kicad2laser.py path\to\board.kicad_pcb
```

See [docs/kicad-to-laser.md](docs/kicad-to-laser.md) for options and KiCad design rules.

## Machine

**xTool F2 Ultra, dual-laser**: 60 W MOPA fiber (1064 nm) for copper ablation, plus a 40 W blue diode.

## Quick start

1. Read [docs/experiment-guide.md](docs/experiment-guide.md).
2. Start a run:

   ```powershell
   .\tools\new-experiment.ps1 -Name "material-test-grid"
   ```

3. Fill in `experiments/NNN-.../report.md` and drop photos into its `images/` folder.
4. Add a line to [experiments/README.md](experiments/README.md), then commit and push.

## Status

| Stage | State |
|---|---|
| Test board designed (geometry checks pass) | ✅ |
| Laser settings found | ⏳ |
| First working board | ⏳ |

See [experiments/README.md](experiments/README.md) for the latest results.

## License

[MIT](LICENSE)
