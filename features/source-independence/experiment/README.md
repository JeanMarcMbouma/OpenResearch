# Reproduce the anonymous-view experiment

[Question](../README.md) · [Comparator](observation.py) · [Worker](reader.py) · [Runner](run.py) · [Recorded output](results.txt)

Use Python 3.10 or newer with the repository layout intact. Tested with Python 3.12.16. This experiment uses only the standard library and imports the existing [phase twelve decision code](../../corroboration/experiment/evidence.py). No camera, network or account is needed.

```sh
python3 -B run.py > observed.txt
diff -u results.txt observed.txt
```

Unexpected outcomes raise an exception. Three runs with fresh markers matched the saved output. The prior phase ten, eleven and twelve experiments were rerun separately against their saved outputs.

## What the simulator knows

A layout specifies the lens and display behind each of two ordered outputs. A lens points to the target or the neighbour. Both outputs may use the same lens, in which case they must see the same display. There are four shared-lens layouts (two lenses × two displays) and eight distinct-lens layouts (two orders × two targets for each lens). Unused lens positions are irrelevant.

The runner creates six rounds of fresh markers using [the specified controls](../specification.md). Within a pair of counterfactual runs it gives the same stimulus to each arrangement. A worker receives only the current covered state and marker for each assigned output. It returns the marker or “dark”. One Python process handles both views in one run. Two other processes handle one each in the paired run. All run locally under the same harness.

The comparator receives the attempt label, ordered step, expected markers and two returned readings. It keeps result categories, without receiving the actual wiring, process count or any human identifier. The fixture's direct-control assumption is a separate local input. The program evaluates each trace once assuming those conditions and once without them. It does not discover who controlled the test. No timing or process metadata is part of the observation.

## What the results mean

- **Twelve identical pairs.** The complete marker outputs in each pair matched exactly. For this class of messages, counting readers is impossible from the outputs alone. The workers do not represent independently recruited humans.
- **One, four, then twelve patterns.** The first step reveals no routing information. Different markers expose which display each output follows. Selectively covering A reveals which of the two lenses feeds each output in this restricted model. The remaining controls check the response and recovery. Layouts with switchable inputs, overlays or more lenses are outside the catalogue.
- **Four limited findings.** Two layouts have distinct lenses both aimed at the target. Each runs twice. All four pass the local comparison irrespective of worker count. None passes in the remote-only evaluation. This last result is a policy choice. It does not measure the reliability of real remote feeds.
- **Counterexample.** A simulated publisher follows the public cues without reading a lens. Its expected readings match a target-facing arrangement up to view ordering. Classifying it as a directly inspected fixture produces the same finding. Honest local classification is essential.
- **Robustness checks.** The runner replaces one output at a time in both eligible layouts. Each of the 92 changed traces is withheld. Seven additional checks cover partial, frozen, cross-attempt, reordered, extra, withdrawn and lost-control sequences. The trial object is cleared on completion. No memory-forensics or storage guarantee follows.
- **Prior decision.** With no lens result, dependency information remains unknown. With a limited result, the two lens paths still have a possible common editor. Each case is passed to phase twelve with its fault bound both on and off. All four attempts with matching offer and consent withhold the display-dependent opening.

## What a disclosed pattern reveals

The observer starts with the 12 layouts as possibilities. To compare patterns, replace each fresh marker with its role (target, neighbour or dark) and remove the attempt label. For the unlabelled comparison, also treat swaps of the two view positions and of the two lens names as equivalent. For each layout the test repeats the experiment with both pairs swapped and new markers. The unlabelled pattern stays the same in 12 of 12 repeat trials.

| What the observer receives | Groups of layouts still compatible with each output |
| --- | --- |
| No test result | One group of 12 |
| Limited finding or unknown under the local fixture assumptions | One group of 2 and one of 10 |
| Pattern without lens or view labels | Four groups of 2 and one of 4 |
| Full ordered comparison pattern | Twelve groups of 1 |

These are deterministic partitions of an artificial catalogue. No probability distribution over layouts or identities is assumed. A distinctive pattern could help someone recognise a setup across multiple encounters. We did not measure identification of people, test a live camera feed or establish anonymity against traffic observers.
