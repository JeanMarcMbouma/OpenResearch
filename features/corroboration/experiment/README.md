# Reproduce the corroboration experiment

[Phase 12](../README.md) · [Decision logic](evidence.py) · [Finite model](run.py) · [Signed quote integration](exchange.py) · [Recorded output](results.txt)

Run from this folder in the intact repository. The finite model needs only Python 3.10 or newer. To run both parts, use the phase ten dependencies and put Node.js on PATH. Tested with Python 3.12.16, cryptography 50.0.0 and Node.js 24.24.0.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r ../../first-contact/experiment/requirements.txt
.venv/bin/python -B run.py > observed.txt
.venv/bin/python -B exchange.py >> observed.txt
diff -u results.txt observed.txt
```

On Windows substitute the virtual environment's Python executable and compare files locally. No network is needed after installation. An unexpected condition raises an exception. Output contains aggregate counts, fixed test labels and outcomes only.

## Finite model

Three labelled paths each depend on any nonempty subset of three possible causes A, B and C. This gives seven choices per path. The event is present or absent. Either nothing fails or one cause fails. A path affected by the failure can say seen, absent or missing. An unaffected path can report truth or be missing. Absent means a qualified negative covering the window. Missing provides no information. Paths can overlap in arbitrary combinations.

For each true state there are 7³ × 2³ = 2,744 cases without a failure. For one particular failed cause, three possible path sets exclude it and four contain it. There are (3 × 2 + 4 × 3)³ = 5,832 combinations of path sets and reports. Three possible failures yield 2,744 + 3 × 5,832 = 20,240 cases per state. Cases include distinct hidden failures that happen to produce identical reports. They have no assigned likelihoods.

Both rules use the same three selected paths and withhold if any explicitly reports absence. The comparison rule requires two or more positive paths. The proposed rule requires at least one known positive and no single cause shared by every known positive. Since each set is nonempty, this takes at least two views. The generator knows the underlying truth and failure. The decision sees only the local dependencies and reports.

| Actual event | Cases | Two matches accepted | Shared causes checked and accepted | Extra cases withheld |
| --- | ---: | ---: | ---: | ---: |
| Absent | 20,240 | 1,200 | 0 | 1,200 |
| Present | 20,240 | 5,488 | 1,704 | 3,784 |

The zero is conditional on the model. The generator and decision rely on the same assumed cause map. The encounter wrapper defaults to withholding stronger support unless a local test input justifies the failure bound. No peer can set this flag through the quote format. No camera, provenance discovery or estimate of common failure was tested. Do not divide these counts to predict field performance.

## Other checks

- **24 checks** cover overlap, 100 known mirrors, unselected aliases, duplicates, ordering, conflicting and unknown views, corrections to source assumptions, scope, deadlines, consent, clearing and restart. Clearing means the encounter object drops local references. It cannot demonstrate physical erasure or deletion from another system.
- **Two counterexamples** give the decision exactly the same positive inputs as a genuine event. In one case an unlisted controller can alter both views. In the other, two causes fail. The blank display passes in both cases. These are expected failures outside the model.
- **Privacy illustration.** Eight synthetic candidates cover the binary combinations of three attributes, such as early or late, left or right stall, and blue or green mug. Someone who already knows this table can narrow eight candidates to four, then two, then one. This is an example of linkage, not an estimate of reidentification risk.
- **Seven signed quote scenarios** feed the local decision into the [previous buyer and seller](../../first-contact/experiment/README.md) using [phase eleven's request and offer checks](../../remote-evidence/experiment/README.md). Each trial starts with fresh keys. Separate views and consent permit one £12.50 quote. A discovered common source, contradiction, refusal or missing readiness prevents opening. The two remaining trials check delivery before and after closure. A repeated accepted packet adds no price. The view reports are synthetic. No observation labels are added to the signed agreement.

The display comparison expires at simulated second 30 and is cleared when decided. The offer and request use the previous 90-second local test lifetime. The inbox uses a separate 60-second window. No real transport, service, camera, network anonymity, storage audit or participant study was evaluated.

Both programs reproduced the recorded output in three runs. The phase ten and eleven runners were also rerun separately against their original expected outputs.
