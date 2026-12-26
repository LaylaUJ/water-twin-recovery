# Stage 13 | Prospective validation of one update

This archive accompanies the final experiment. Earlier stages have separate packages. The study reuses the Stage 12 policy implementation, prior libraries and nominal sensor tiers without retraining. It tests two new stochastic demand processes, new service measurements and new random schedules. This is internal validation on one Windows computer with simulated EPANET hydraulics and real MQTT over TLS. The proxy creates controlled stream delays and first-connection failures. It does not emulate physical packet loss, TCP congestion control or an actual utility.

## Reproduce the recorded analysis

Extract to a working copy retaining the folder structure and line endings. Run from its root with assertions enabled. The recorded environment used Python 3.12.14, NumPy 2.3.5, SciPy 1.16.3 and Matplotlib 3.11.2. These commands need neither a broker nor hydraulic inputs.

    python integrity.py
    python verify_design.py
    python audit.py
    python stats.py
    python transport_effect.py
    python bootstrap.py
    python plot.py
    python summary.py

The local prospective plan is protocol.md. lock.json lists the checksums of the pre-test policies, service runner, simulation scripts, protocol, calibrations and 96 prior trajectories. hydro.log, pool.log and live.log record its digest. It has no external timestamp. freeze.py creates a lock in a fresh study directory and refuses to replace one. The root SHA256SUMS covers the distributed package except the manifest. The analysis scripts and initialization wrapper are outside the prospective lock.

## Study units and data lineage

Folders ct, early and late represent C-Town and KY4 hours 0–6 and 14–20. The latter starts from the same initial tank configuration without a 14-hour warm-up. The inherited core.py keeps old disturbance names for compatibility. Use the family column of the Stage 13 data, derived from the new ID parity, to interpret the simulations. Schedules 0–31 are priors. Fresh IDs start at 13000 (96), 23000 (48) and 33000 (48). Even IDs use fronts and odd IDs use pulses. Demand hashing against the archived arrays in Stages 5–12 is verified using excluded_hashes.txt. No claim of independent external validation is intended.

The two new families share earlier baseline shapes. Trapezoids travel between zones. Exponential pulses use a Poisson arrival process truncated to the model horizon. The stored events in each NPZ describe [zone,period,phase,lag,amplitude] or [zone,onset,decay,amplitude,unused]. Times are seconds. The demand array records the actual 10 s multipliers. The endpoint masks, noisy observation model and direct corrections are inherited from Stage 12.

## Transport

Sixteen paired blocks in each profile were collected under both TLS groups. Each block used the same permutation of 14 channel ranks and the same impairment settings across groups. Ranks correspond to nominal one-way delays of 0, 2, 8 and 16 ms with counts 7, 4, 2 and 1. Measured service includes Python to Node control time, session establishment, any forced reconnect, subscriber observation and PUBACK. It excludes connection teardown. All publisher sessions use fresh TLS 1.3 with mutual certificate authentication, MQTT 3.1.1 and QoS 1. Signatures and the persistent subscriber are classical. The variant is publisher key exchange only.

Proxy configurations are [one-way nominal plus additional delay in ms, serialization rate in kbit/s, fail once, backoff ms, first client-chunk stall ms]. A forced failure closes an initial attempt after the first incoming bytes and a 10 ms plus path delay. The second attempt uses the normal settings. Each direction maintains an ordered byte stream. This is a timer-based stress test without a shared physical bottleneck. Offsets, server scheduling and timer resolution influence the results. Rates and the 2 s completion threshold are sensitivity choices.

The first pre-lock smoke test detected byte reordering in the timer shim. FIFO forwarding then passed 48 retry smoke checks. During initialization the frozen trial driver omitted the offline Stage 12 table preparation for Q and T. The first replay stopped before writing any records. The first live launch omitted preparation in the child processes and recorded no complete blocks. run.py initializes the original tables outside measurement in every process. The same policies, data, service pool and seeds were retained. The public package omits diagnostic traces from initialization and includes the live measurements in live0.jsonl through live3.jsonl.

## File guide

The four pool logs store [index, design block, measured arms]. The live logs use the same envelope. Each live arm has planning time and a list of [elapsed to receipt and update, service, verified subscriber row]. The replay log stores [design block, ordered policy traces] with a measured planning increment for every sensor. A trace is evaluated under both groups. The two evaluations are paired, never independent demand samples. The first 12 C-Town and six schedules in each KY4 period also enter live testing. Each live schedule has one endpoint and profile. This small rotating design couples endpoint and profile, so use the full replay for profile comparisons.

F is RiskFrozen, D is Dynamic TwinRisk, N is the fixed Stage 11 calibrated switch, T is the fixed probability-per-cost order and Q updates that order only after the first measurement. All policies see original hybrid nominal costs in both key exchange arms. The measured vector and retry flags are withheld from the decision rule. Reusing one trace for both groups isolates timing under a fixed order and does not estimate performance after a new cost calibration.

The raw analysis files replay.csv and live.csv contain exposure in ms per sensor, planning and finish in ms per burst, late for finish greater than 2000 ms, remaining terminal violations and equal for exposure after removing planning time in replay. results.csv contains condition means and empirical window p95. positive_units counts schedules with positive exposure. units.csv contains schedule averages. The all subset is primary under X25519MLKEM768. impaired pools queue and retry only. Subsets overlap. The timing comparisons in paired_transport.csv use 16 paired block means per profile. Intervals in tests.csv are conditional on this service pool. The contrast is Q minus factor times comparator or hybrid Q minus classical Q. ratio divides unscaled means. upper95 is the one-sided upper limit. Apply the hierarchy in protocol.md. Unadjusted secondary intervals are descriptive. Zero denominators give no ratio.

The exploratory bootstrap.csv uses 20,000 paired schedule resamples within each family and regime, conditional on the timing library. Its two-sided percentile intervals are a sensitivity check outside the prospective hierarchy.

## Optional new runs

Use an isolated working copy with no former JSONL records. Keep Node 24.24.0/OpenSSL 3.5.10 on PATH and use Python OpenSSL 3.5.8 with aMQTT 0.12.2 and cryptography 50.0.2. Bind only to loopback. Create fresh temporary certificates and keep all keys local.
    python certs.py
    python trial.py smoke
    python trial.py pool
    python run.py replay
    python run.py live

Check four zero exits in each broker phase and then repeat the analysis commands. The recorded durations will change. Do not restart a fresh run into a directory with prior JSONL files. Complete measurement blocks are resumed by index.



Hydraulic regeneration is optional. On Windows x64 use python -m pip install --target ../lib --no-deps wntr==1.5.0 and obtain https://www.batadal.net/data/CTOWN.INP as ct/CTOWN.INP. Both generators verify source hashes. Use a new copy with prior arrays only, keeping the original lock. Run python generate_all.py and save stdout to hydro.log. Existing trajectories are skipped. Synthetic demands, monitoring points, step sizes and horizons are specified in each generate.py. Original network files are excluded.

KY4 uses Steven Hoagland, “04 KY 4” (2016), University of Kentucky, https://uknowledge.uky.edu/wdst/6/ under CC BY-NC 4.0 https://creativecommons.org/licenses/by-nc/4.0/ . The WNTR input SHA-256 is 0f776ada1c8fb17dad50d04b8035b4b96421de5c85ee7756697d6df28d4f2579. Modifications include synthetic spatial demand bands, time steps, periods and sensor selection. Respect the original terms when reusing materials.

