# Open questions and release blockers

## 11 / Open questions / Before handling restricted records

This register is informative. The roles below are proposed reviewers. No appointments or risk acceptance are implied. All entries are open. An unresolved blocker keeps the relevant operation disabled. Evidence should be linked to a new decision record with the date, reviewer, requirement, exact version and residual risk.

**Phase 25 review · 2 January 2027.** The [decision record](../features/gap-closure/decisions.md) maps all ten questions to alternatives, responsible reviewers and the evidence needed to resolve them. The [offline experiments](../features/gap-closure/experiment/README.md) add evidence for U01–U05 and U07. The [study protocol](../features/gap-closure/study.md) addresses U06 and U08–U10. All release decisions remain open.

### U01. Can a service reach the data another way?

**Blocks deployment · Platform security · C02–C04.** Inventory the actual runtime identity, data stores, legacy routes, search indexes, support tools and backups. Require a permissions review and tests demonstrating that only the narrow route succeeds. Revisit whenever a route or service account changes.

### U02. Who establishes a trusted interaction?

**Blocks deployment · Identity and accessibility · C02, C05–C07, B03.** Select the issuing authority, assurance levels and supported transport. Demonstrate rejection of wrong-service and wrong-session replies and a safe alternative when the normal device or representative is compromised. Revisit before the first connected prototype. A substituted transport fooled the lab client.

### U03. Can disaster recovery repeat a release?

**Blocks deployment · Reliability engineering · C09–C10, C14.** Demonstrate continuity across backup restoration, failover, concurrent regions, stalled commits and clock uncertainty. Define the maximum decision age and acceptable pause. Revisit before selecting the production store. The lab’s restored snapshot permitted a second release.

**Phase 19 update · Partly answered, still open.** [Recovery continuity](../features/recovery-continuity/README.md) preserves committed decisions across site restoration with a surviving, authoritative record of the latest state. If that record also rolls back, both spent and stopped grants can return. Test isolation, clock behaviour, network partitions and loss of the controlling service before relying on the design.

**Phase 20 update · Partly answered, still open.** [Three voting processes](../features/partition-safety/README.md) preserved one history in the tested crash and partition schedules. Restoring one overlapping voter’s old disk under its former identity enabled conflicting decisions. Independent failure domains, trustworthy restart admission, membership changes, clocks and the full protected data path still need evidence.

**Phase 21 update · Partly answered, still open.** [Voter replacement](../features/voter-replacement/README.md) preserves an agreed history during one membership change with two trusted survivors. Losing both retirement records on one survivor can revive the old group. Establish independence of retirement evidence, safe resolution of split approvals, secure admission of fresh keys and a tested response to dishonest voters before deployment.

**Phase 22 update · Partly answered, still open.** [One dishonest voter](../features/dishonest-voter/README.md) could withhold progress but could not establish contradictory histories in the four-member tests. A second member losing its vote under the same key allowed conflicting certificates. Demonstrate safe recovery after split votes, durable evidence retrieval, independent fault boundaries and enforcement at the record service.

**Phase 23 update · Partly answered, still open.** [Recovering progress](../features/view-recovery/README.md) preserved an undisclosed commit and recovered a split using two stages from the start. A complete result had to reach peers that had already advanced. Demonstrate authorised history retrieval, freshness after storage loss, reliable retransmission, independent operation and safe handling of a stalled legacy group.

**Phase 24 update · Partly answered, still open.** [State recovery](../features/state-recovery/README.md) recovered a history through an ordered challenge despite one withholding peer. A later stop can already exist on delivery. Test compact checkpoints, bounded transfer, key revocation, independent trust bootstrap, deletion and loss of the last complete evidence supplier.

**Phase 25 update · Partly answered, still open.** [Compact checkpoints and live consumption](../features/gap-closure/README.md) preserved the tested state after pruning and blocked repeated use after both local files rolled back while an external group retained consumption. Independently administered voting, end-to-end ordering, shared failure recovery and real deployment remain unverified.

**Phase 26 update · Partly answered, still open.** [Networked voters and record service](../features/distributed-lab/README.md) preserved one use during each single-voter outage. After the overlap between two groups lost both histories under unchanged keys, a repeat succeeded without a retained receipt check. The check detected the rollback on one host. Verify independent administration, fresh external receipt retention, cross-site failures, recovery without a sole relay and delivery reconciliation in the [field trial](../features/distributed-lab/field-trial.md).

**Phase 27 update · Partly answered, still open.** [Witness continuity](../features/witness-continuity/README.md) blocked a repeat after complete voter rollback. The protection failed with two lost overlapping witness histories in a four-member roster. A separate five-of-seven experiment withstood two such losses. Establish independent custody, verified state recovery, non-bypassable release and safe resolution of split witness votes.

### U04. What does one status reveal?

**Blocks this profile · Data owner and privacy · C01, C11, C15–C17.** Classify the status itself. Measure disclosure through repeated queries, combinations, cache differences, timing, logs and support tools. Set justified release, rate, retention and deletion limits. Revisit per dataset and before publication or linkage.

### U05. Who can change the rules?

**Blocks deployment · Service owner and independent assurance · C17–C20.** Decide who can approve policy, audit exceptions, certify builds, retire versions and respond to defects. Demonstrate that one application maintainer cannot disable checks, change evidence or promote an unreviewed image. Revisit before any release pipeline is trusted.

## 12 / Open questions / Before extending the scope

### U06. What happens to people who cannot self-serve?

**Blocks a public rollout · Service design and safeguarding · C05–C07, C12–C14.** Test the legitimate task and safe exit with assistive technology, shared devices, coercion, lost access and assisted service. Establish a review and redress process. Revisit before a supervised user study and before any recovery profile.

### U07. Can a second language preserve the service semantics?

**Blocks each additional authority or binding · SDK maintainers · C08–C10, C18–C20.** Reproduce the complete state and fault suite through a second independently built service. Compare accepted bytes, denials, state transitions, errors and concurrent outcomes. Revisit before publishing an SDK or compatibility claim.

**Phase 18 update · Partly answered, still open.** [Two services](../features/enforcement-portability/README.md) now agree on the tested behaviour after four discrepancies led to corrections in Python. Both rely on SQLite and both repeat a release after stale restoration. Next evidence proposed includes independent review of the clarified limits, another storage implementation and evidence for U01–U05.

### U08. When may staff or another agency act?

**Blocks delegation, analytics and exports · Institutional governance · C01–C06, C11, C15.** Establish purpose, authority, onward-use limits, oversight and recipient controls. Demonstrate that combining legitimate fragments cannot silently authorise a bulk export. Revisit whenever a new consumer or data purpose is proposed.

### U09. Can money or an external change be committed safely?

**Blocks payments and external writes · Banking and operations · C09–C14.** Test attempt-specific reconciliation with a real executor in an authorised sandbox. Distinguish a repeated obligation from an independent equal payment. Verify human escalation, freezes and notice delivery. Revisit before drafting a write profile. A new request ID cannot decide whether a debt is genuine.

### U10. How will we know risk actually fell?

**Blocks claims of effectiveness · Independent evaluation · A01–A03.** Compare ordinary integrations with the restricted operation using the same synthetic tasks. Measure unauthorised disclosures, overly broad permissions, legitimate refusals, accessibility, setup effort and time to repair a defect across runtimes. Revisit after the first independent implementation. Passing examples cannot estimate the rate of real incidents.
