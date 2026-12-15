# PhiGenerator

**PHI369 Labs | Operation First Current**

An open, local-first research platform for digital twins, instrumentation, and bounded intelligent optimization of electrical generators.

> Research software only. No physical device, mains, fuel, high-voltage system, or power electronics are controlled by this repository. Simulation outputs are not safety certification.

## First mission

Build a reproducible, deterministic *digital twin* of a small engine-driven generator and battery-assisted load, then compare a transparent baseline governor with a strictly bounded supervisory optimizer. The current simulator measures modeled energy, speed, heat and rejected requests. Fuel use and bus voltage remain future instrumentation.

## Architecture

- `phigenerator/twin.py`: unit-explicit simplified electromechanical model (not a calibrated generator).
- `phigenerator/control.py`: baseline governor and candidate supervisory policy.
- `phigenerator/safety.py`: independent supervisory clamps and simulated shutdown rules.
- `phigenerator/sim.py`: deterministic simulation, measurements and reports.
- `tests/`: model invariants, reproducibility, bounds and fail-closed tests.
- `docs/`: assumptions, hardware isolation, validation plan and development ladder.

## Quick start

Requires Python 3.11+; zero external runtime dependencies.

```bash
python -m unittest discover -s tests -v
python -m phigenerator.sim --steps 120 --policy baseline
python -m phigenerator.sim --steps 120 --policy supervisor
```

For inspection, `--json` emits a machine-readable report. Results are synthetic and must never be characterized as hardware-measured energy or efficiency.

## R1: matched load and battery experiments

```bash
python -m phigenerator.scenarios --profile surge --steps 120
python -m phigenerator.scenarios --profile overload --steps 120
```

Each run compares the same load for both deterministic governors, with the synthetic battery both off and on. The report tracks all demand, unserved load, charge, discharge, conversion losses and final state of charge. See [the accounting and example results](docs/R1-SCENARIOS.md). The original R0 CLI remains unchanged.

## R2: synthetic sensitivity sweep

```bash
python -m phigenerator.sensitivity --summary
python -m phigenerator.sensitivity > sensitivity.json
```

See [the finite sensitivity grid and decision rules](docs/R2-SENSITIVITY.md).
No parameters in this sweep are hardware measurements.

## R3: synthetic speed-cost crossover

```bash
python -m phigenerator.overhead --summary
```

The [cost-only sensitivity study](docs/R3-OVERHEAD.md) shows when the modeled input ranking reverses at matched service and storage. There is no hardware calibration or learned optimizer.

## R4: current-load speed reserve

```bash
python -m phigenerator.reserve --summary
```

The [reserve study](docs/R4-RESERVE.md) compares a third deterministic rule with
both inherited policies on new synthetic traces. It does not authorize bench work.

## Engineering rules

1. **Energy accounting:** no creation of energy. Track mechanical input, electrical output, losses and stored energy with consistent units.
2. **Safety separation:** AI can propose targets but cannot write actuators directly. The controller clamps candidates, refuses stale/invalid inputs, and enters a safe simulated shutdown on faults.
3. **No physical I/O:** simulation code must not silently grow device, serial, GPIO, network, inverter, or relay access.
4. **Provenance:** separate *proposed*, *simulated*, *bench measured*, and *independently verified* evidence.
5. **Human authority:** physical test plans, energized experiments, and any change to a safety envelope require explicit review.

## Roadmap

- R0: deterministic digital twin, tests, CLI and evidence reports.
- R1: load profiles, battery state of charge, unit checks, property-based invariants and comparisons.
- R2: matched synthetic sensitivity grid. Measured calibration and statistical uncertainty remain open.
- R3: synthetic speed-cost crossover. Offline optimization and a hardware-in-the-loop mock remain future work.
- R4: simulation-only comparison of a fixed speed reserve under changing load. Any isolated bench research remains separately gated.
- R5: geometry exploration (coil, flux, axial-flux and magnetic circuit) with finite-element cross-checks.

## License

MIT (see `LICENSE`). Contributions welcome with test evidence and explicit limitations.
