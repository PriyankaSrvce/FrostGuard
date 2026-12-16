# FrostGuard final demo: script and talk track

All trips, positions, faults and attacks in the demo are **simulated** (`synthetic/live.py`, checked against the batch generator in experiment E14). Batches, products, vehicles and facilities come from the project dataset (Original V3, itself synthetic). Nothing in the simulation is written to the database.

## Before the demo (about 5 minutes)
1. Start Docker Desktop.
2. Run `sh scripts/demo.sh`. It starts MySQL and MongoDB, checks every prerequisite (and builds anything missing), then starts the backend (5050) and the dashboard (3000). Wait for "Ready."
3. Open http://127.0.0.1:3000, sign in, and click **Live simulation** in the sidebar.
4. Keep the offline backup ready in a second tab: http://127.0.0.1:3000/demo.html (or open `frontend/demo.html` directly from disk; it needs no server).
5. Run the backend as one process (the script does this). Simulations live in server memory and are lost if it restarts.

If anything fails on the day, use the offline backup: the same eight runs, recorded, with play, pause, speed and replay.

## Suggested order (12-15 minutes)

### 1. Loading the vehicle (2 min)
- Choose origin **Bharat Biotech Genome Valley**, a destination such as **Ballari District Cold Store**, and a vehicle.
- Tick two or three batches. Point out the high-value tag (Covaxin, Covishield, Corbevax and insulin glargine are on the high-value list, which is a placeholder for the team to confirm) and the dose count per batch.
- Click **Check load**. Show one refusal: pick a motorcycle (2,000-dose capacity) and the check refuses the load. Pick a van again and it passes, with the compartment set to 2-8 °C and the strict early-warning profile switched on for high-value loads.
- Click **Load vehicle and start**. The crates are scanned one by one (barcode check, G2) and the load bar fills.

Say: the system checks capacity, temperature compatibility and stock before dispatch, and every batch is scanned on and off the vehicle.

### 2. Normal trip, then a cooling failure (3 min)
Open the saved scenario **Cooling failure, warned before the breach** (passive, medium-insulation van; cooling fails at 12:00).
- 13:10: **Breach forecast (model)**. The line turns amber while the temperature is still inside 2-8 °C. This is the gradient-boosting forecast adopted in E3.
- 14:30: the temperature leaves the range. The line turns **red** and stays red.
- The nearest suitable facility (backup power, right temperature zone, free space) appears on the map with a green line.
- Batches panel: integrity score, remaining shelf life, quarantine recommendation per batch. The incident report is generated automatically.

Say: the forecast gave 80 minutes of warning in this run. Across 150 simulated cooling failures the figures are in E3 and E14 (this run was chosen to show the behaviour clearly). The old system only reacted at 14:30.

A shock alert appears later in this run (about 19:00); it is an ordinary road bump above the product's shock limit, not part of the cooling failure.

### 3. Attacks on a high-value load (4 min)
**Hijack attempt.** The van leaves its route at 13:00 and the signal is jammed at 14:00.
- 13:10 route deviation, 14:40 signal silence (limit 5 samples, 50 minutes, on the strict profile).
- The temperature never leaves its range, so the original system would have raised nothing. The line is amber, not red, because no vaccine has been exposed yet.

**Frozen sensor hiding a cooling failure.** An attacker switches cooling off and freezes the temperature reading at 12:00.
- 12:30 frozen sensor. The grey dashes (the true temperature, simulation only) climb while the reported line stays flat.
- 13:40 breach forecast. At 20:00 the freeze ends, the real temperature appears and the line turns red.
- The likely-cause estimate (Random Forest, E5, advisory only) names it as a frozen sensor.

**Unknown device feeding fake readings** (B13b). At 12:00 cooling is switched off and a planted device starts sending normal-looking values.
- 12:00 **unknown device**: the device is not in the registry, so its readings are drawn as purple dots and not used. Threat level goes straight to alert.
- Shortly after, signal silence: the server has no trusted reading. The grey dashes (true temperature) climb out of range.
- 20:00 the attack ends, the real logger reports again and the line turns red.
- Say: the frozen-sensor and replay rules cannot see this, because the fake values are neither constant nor repeated (E15: other rules warned before the breach in 0-2 % of trips). The registry warns about 3-4 hours before the breach. A device that copies the vehicle's own id is not caught; that needs signed readings.

**GPS spoofing** (optional): at 13:50 the reported position jumps far away; the impossible-speed and route-deviation rules fire at once; the dashed circle shows where the van really is.

### 4. Live triggers and the power cut (3 min)
Go back to any running trip and press buttons under **Make something go wrong**:
- **Power cut**: cooling and the data link stop; the vehicle buffers its readings (offline buffer, G4). Signal silence is raised during the cut. When power returns, the buffered readings arrive at once, are checked in order and are marked as late.
- **Door held open**: light in the sealed container and a long stop are raised; the temperature usually leaves the range within the same 10-minute sample (E6b), so this one cannot be warned about in advance at this sampling rate. Say so openly.

### 5. Replay and evidence (1-2 min)
- **Replay** re-runs the same trip; **Save scenario** downloads a file that always gives the same run (same seed, same triggers).
- Point to the evidence: `docs/enhancement/04_experiment_log.md` (E1-E14, including failed runs and fixes) and `docs/enhancement/05_decision_log.md`.

## Answers to likely questions
- **Is this real data?** No. Trips, positions, faults and attacks are simulated with stated parameters (`docs/enhancement/06_generator_parameters.md`). Results on simulated data do not show real-world performance.
- **Why does the line never go back to green?** It shows whether the load has been exposed, and that cannot be undone.
- **How were the limits chosen?** By experiment (E6 rules, E3 forecast), on simulated trips with a stated false-alarm budget, not by hand.
- **Does the model decide?** No. Safety decisions stay rule-based; the forecast warns earlier and the threat type is advisory.
- **What if someone plants their own sensor?** Every reading names its device; a device that is not registered to this vehicle is flagged at its first reading and its data is not used (B13b, E15). A device that copies the real logger's id is not caught without signed readings.
- **What does it miss?** A door held open (not warned ahead at 10-minute sampling), slow cooling failures in well-insulated vehicles (they may not breach at all, or can look like a frozen sensor), and about 17 % of normal trips raise some alert (E13).

## The eight saved scenarios
Each lives in `demo/scenarios/` (live replay) and `frontend/demo/recordings/` (offline). Rebuilt and checked by `python scripts/make_demo.py`, which fails if a scenario no longer shows its story.

| Scenario | Vehicle | Trigger (simulated time) | What happens |
|---|---|---|---|
| Normal trip | active van, high insulation | none | stays green |
| Cooling failure | passive van, medium insulation | cooling fails 12:00 | forecast 13:10, breach 14:30, facility proposed |
| Hijack attempt | active van | route 13:00, jamming 14:00 | route deviation 13:10, silence 14:40, stays amber |
| Power cut | passive van | power off 13:20 for 4 h | silence 14:00, breach at 16:00 found late when power returns at 17:20 |
| Door opened | active van | door open 14:40 for 1 h | breach 14:50, light 15:00, long stop 15:10 |
| Frozen sensor | passive van | freeze 12:00 for 8 h | frozen 12:30, forecast 13:40, breach shown 20:00 |
| GPS spoofing | active van | spoof 13:50 | speed jump and route deviation 13:50 |
| Unknown device | passive van | planted device 12:00 for 8 h | unknown device 12:00, silence follows, breach shown 20:00 |
