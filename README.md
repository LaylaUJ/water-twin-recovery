# Water digital twin recovery over hybrid post-quantum TLS

Research data and code for *How Much Feedback Does a Water Digital Twin Need During Recovery Over Hybrid Post-Quantum TLS?* Version v1.0.0.

The study asks whether a single revision of a sensor queue can limit time outside estimation tolerances while reducing computation. We replayed 192 held-out demand schedules on C-Town and Kentucky 4. A subset of 24 schedules also ran over MQTT with TLS on one computer. Hydraulics are simulated. No utility telemetry or separate-device trials are included.

| Question | Files |
| --- | --- |
| What was specified before testing? | [Protocol](phase13/protocol.md) and [local checksum lock](phase13/lock.json) |
| How did the policies compare? | [Results](phase13/results.csv) and [tests](phase13/tests.csv) |
| What did TLS change? | [Paired transport contrasts](phase13/paired_transport.csv) and [live observations](phase13/live.csv) |
| How sensitive were estimates to service timing? | [Crossed resampling](phase14/crossed.csv) |

## Reproduce the analysis

From a fresh checkout, run the following before regenerating any outputs. This step requires only Python 3.12 and checks file integrity. The local lock has no external timestamp.

    python verify_release.py

Use a separate working copy for analysis because scripts overwrite derived files. In a Python 3.12 virtual environment run

    python -m pip install -r requirements.txt
    cd phase13
    python integrity.py
    python verify_design.py
    python audit.py
    python stats.py
    python transport_effect.py
    python bootstrap.py
    python plot.py
    cd ../phase14
    python history.py
    python recheck.py
    python figures.py

See the [experiment guide](phase13/README.md) for the data structure, software versions, initialization corrections and optional regeneration. The archived analysis needs no broker or EPANET installation. Keep line endings unchanged and Python assertions enabled. Earlier phases include selected inputs for the historical comparison.

## Audit files in phase14

- history.csv lists development means, with early timing at 128 concurrent sessions. The row count is a denominator for the mean, not the inferential sample size. Selected prior CSVs are included solely for history.py. Earlier experimental archives remain separate.
- equivalence.csv contains the eight reconstructed Fieller intervals and paired two one-sided tests. Net3 has 47 simulation units after the original exclusion.
- recheck.py reuses archived generator functions for noisy samples and forecasts. It independently reconstructs the service-to-channel mapping, recomputes corrections, and verifies all primary exposure and timing rows. It reads recorded orders, without rerunning the physical trials. The underlying Stage 13 audit independently checks the policy orders.
- recomputed.csv contains 20 checks on schedule-level estimates and upper confidence limits. The informative flag is zero for contrasts with no empirical variation. A zero exposure denominator cannot support relative claims.
- crossed.csv estimates the average over every available service block within each profile. It gives two-sided 95% percentile limits from 10,000 paired draws of schedules and blocks. The schedule weights are uniform within each stratum. Block weights are shared across policies, across demand strata and across key exchanges within profile. Sampling is conditional on one host and the observed library.
- figures.py generates workflow, baseline and service graphics. The forest plot uses phase13/plot.py.

## Sources and reuse

C-Town uses the [BATADAL network](https://www.batadal.net/data/CTOWN.INP) with averaged district patterns and synthetic disturbances. Kentucky 4 uses Steven Hoagland, [04 KY 4](https://uknowledge.uky.edu/wdst/6/) (2016), University of Kentucky, under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Changes include synthetic spatial demand bands, sampling intervals, study windows and sensor selection. Original network files are excluded. Respect the source terms for derived materials. No blanket license is granted.

Please cite the study title, the [versioned repository](https://github.com/LaylaUJ/water-twin-recovery/tree/v1.0.0) and the commit used in your analysis.
