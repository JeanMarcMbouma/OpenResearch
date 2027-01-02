# Can one dishonest service create two permission histories?

**Phase 22 · 2 January 2027 · Choose, Check and Stop · Synthetic research**

[Printable report](Trust-Exchange-Phase-22.pdf) · [Proposed rules](history-rules.md) · [Reproduce](experiment/README.md) · [Signed tests](experiment/results.txt) · [Finite model](experiment/sets.txt) · [Phase 21](../voter-replacement/README.md)

**One dishonest voter could conceal a decision or stall the service. It could not produce two conflicting certified histories in the four-voter design under the conditions below.** The result covers the integrity of decisions. It gives no guarantee that an earlier decision will be retrievable, that a new request will finish, or that a service holding records will keep them private.

## A stop nobody has seen

Suppose A, B and D sign a resident’s stop. D collects the signatures, withholds the result and signs a use at the same position. C also signs the use. A and B remember the stop and refuse the use, even after restarting. The use has two votes. It needs three.

Now D tries to move the service to a new group without including the stop. **Replacement competes for the same position as the stop.** Neither A nor B can vote for it there. If someone recovers the stop certificate, the next position can authorise replacement. The successor replays the stop, denies further use and accepts a different eligible resident’s request. If nobody can produce the evidence, the affected log can remain blocked.

The resident must see “Stop not confirmed” while confirmation is missing. That statement describes the available evidence. It does not claim that the permission is still active.

## Why the result follows

A certificate is a set of signatures from at least three distinct current members over one exact decision. With four members, any two such sets share at least two. One may lie. The other must have kept a durable promise to sign only one decision at that position.

Consider the first position where two verified histories differ. They have the same verified parent and therefore the same membership. Both would need a signature from the same honest member on different decisions. The permanent vote rule forbids this. If the entry changes membership, it uniquely determines the next roster. Readiness verifies that same change and cannot choose a different roster. The argument repeats for subsequent positions. Different signer subsets for one decision represent the same history.

The argument requires an agreed starting roster, authenticated distinct members, correct deterministic validation, one fixed faulty identity at most across the lifetime of usable keys, and durable records for every other signer. No coordinator can supply a deciding signature. The fixture provisions every key centrally on one host. Independent operators and secure enrolment remain assumptions.

## What changed since Phase 21

| Test | Observed outcome |
| --- | --- |
| Count two signatures among three while A signs both commands | AB supported stop and AC supported use. A threshold of three rejected both pairs. |
| Withhold a completed stop, send a conflicting vote and restart all four processes | The use and both competing replacements lacked enough votes at that position. Revealing the stop allowed the next change. |
| Keep the dishonest seat through replacement | It signed for E and F, then for stop and use. Only one candidate and one action obtained certificates. |
| Omit each incumbent in turn | The other three made progress when aligned. A prior use still exhausted the shared allowance after transfer. |
| Erase the whole voting file of A, B or C individually | Even though that seat could vote again, no competing decision or replacement obtained three signatures. |
| Erase A’s voting file while D also lies | ABD certified stop and ACD certified use. Both histories verified separately. This exceeds the one-fault limit. |
| Split A and B for stop, C for use, D silent | Restarting left every request at that position blocked, including replacement and an unrelated read. |

The [independent enumeration](experiment/sets.py) checked 2,000 assignments at a single position for one fixed faulty seat, including silence and all subsets of four commands. **Zero** admitted competing certificates and **1,552** admitted no certificate. This count includes requests with too few votes and does not estimate downtime or permanent deadlock. With two faulty seats 192 of 6,400 assignments admitted competing certificates.

Three signatures alone do not bridge an arbitrary membership change. Old ABD and new ACE can overlap only at a dishonest A. A valid successor must inherit a terminal certificate from the old group. This experiment starts with four members. It supplies no automatic migration from a potentially disputed three-member history.

## Decisions from the five specialist reviews

| Review | Design consequence |
| --- | --- |
| Identity | Pin unique keys and roles. Bind the institution, roster, prior decision, position, action, outcome and resulting state. |
| Security and recovery | Order replacement with ordinary actions. Keep durable votes after restarts. Require a verified chain before extending it. |
| Privacy | Separate voting from disclosure. Store scoped aliases in the lab. Keep plaintext, credentials for accessing records and raw case requests outside the voters. |
| Human behaviour | Preserve a verified stop across stale replies. Distinguish approval from delivery. Never confirm a stop from a single member’s acknowledgement. |
| Adoption | A developer should have one submit operation and a way to check its result. Operators must not clear an unresolved vote on timeout. Measure the cost to unrelated residents. |

## Release decision

Keep [U03](../../specification/unknowns.md) open. The experiment uses local processes, generated keys and a reduced policy. No status is delivered. A malicious component with direct access to records could disclose them regardless of the vote. Trusted record access, recipient authentication, duplicate delivery prevention and independent failure domains still need separate evidence.

**Phase 23 proposal.** Can the honest voters resume progress after a split or a dishonest coordinator disappears, without discarding a decision that may already be certified? Compare a protocol with safe changes of leader against the split and hidden-stop schedules above. Require progress after communication stabilises and keep every safety control.
