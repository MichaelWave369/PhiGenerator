# Safety boundary: first release

**Simulation only.** Nothing here authorizes or implements control of physical generators, battery packs, inverters, relays, fuel systems, or mains equipment.

## Safety architecture

A statistical or rule-based optimizer may only **propose** an operating point. An independent deterministic supervisor checks complete, fresh, finite telemetry, speed limits, power limits and thermal limits. Any invalid or stale telemetry or envelope violation latches a simulated shutdown; this is **not** a substitute for real hardware interlocks.

Physical deployment, if ever proposed, needs separate electrical/mechanical hazards analysis, suitable grounding/bonding, guarding, overspeed and overcurrent protection, isolation, temperature and vibration trip systems, emergency-stop mechanisms, independent certification planning and human authorization. Do not connect a home, RV, generator, or grid to experimental power electronics.

## Model limitations

The R0 twin is synthetic, not a validated motor/generator design. It deliberately omits flywheel inertia, excitation dynamics, reactive power, waveform distortion, winding resistance, magnetic saturation, fuel maps, emissions, mechanical friction at idle, battery chemistry and fault transients. Zero-load input is modeled as zero and is **physically unrealistic**; do not interpret efficiency comparisons as real-world fuel savings. The thermal state is illustrative only. All quantities are SI, with explicit conversion between watts and joules.

## Evidence classes

- PROPOSED: design idea, not executed.
- SIMULATED: reproducible model output, not physical evidence.
- BENCH_MEASURED: traceable calibrated instrument reading, with setup and uncertainties.
- VERIFIED: independently reproduced measurement and safety review.
