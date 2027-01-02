# Open Research

## Choose, Check and Stop

How can people agree to one useful interaction, check exactly what it allows and walk away without becoming permanent contacts?

A buyer asks for one price. The seller needs a way to reply. Neither needs to join a shared directory, exchange phone numbers or open a permanent inbox.

### C# SDK · 0.1.0-preview.1

[Build the .NET 10 preview](sdk/dotnet/README.md) · [Application example](sdk/dotnet/samples/ResidentView.cs) · [Verification record](sdk/dotnet/evidence.md)

The client exposes one operation for the synthetic resident profile. The record service retains control of access, use limits and revocation.

### Security layer · Draft 0.1

[Read the specification and run the lab](specification/README.md) · [Printable draft](specification/Choose-Check-Stop-0.1.pdf) · [Open questions](specification/unknowns.md)

What happens if an application skips every client check? The first profile lets a resident see one status for their own case. The service holding the records enforces the limits. Phase 18 tested two independently written services. [Phase 19](features/recovery-continuity/README.md) adds a recovery check that preserves prior decisions while an independent record remains current. [Phase 20](features/partition-safety/README.md) tests whether three voters can maintain that record together. [Phase 21](features/voter-replacement/README.md) tests a change of membership while the old voter can return. [Phase 22](features/dishonest-voter/README.md) tests a voter that signs conflicting decisions or hides evidence. [Phase 23](features/view-recovery/README.md) tests recovery after a split vote or missing coordinator. [Phase 24](features/state-recovery/README.md) tests how a service recovers after losing its local history.

[Phase 25](features/gap-closure/README.md) compares approaches for all ten open questions and tests compact recovery, live consumption and independent certificate verification.

[Phase 26](features/distributed-lab/README.md) tests two-stage voting over authenticated connections and records when a restored group can repeat a release. The [five-host field trial](features/distributed-lab/field-trial.md) remains open.

[Phase 27](features/witness-continuity/README.md) tests whether separate witnesses can preserve restrictions through voter rollback. The [proposed rules](features/witness-continuity/rules.md) distinguish compact evidence from the state needed to resume.

### Research by feature

| Feature | Current finding | Next evidence needed |
| --- | --- | --- |
| [First contact](features/first-contact/README.md) · Phase 10 | A direct, mutual check can connect a particular encounter to one exchange under explicit assumptions. A remote stranger's own claims cannot establish an independent identity. | An accessible test with neighbouring pairs on separate devices |
| [Remote evidence](features/remote-evidence/README.md) · Phase 11 | The key in a chosen offer can authorise one quote. A fresh change on a separately observed display establishes an event. Both can happen while someone else is typing. | Test whether people distinguish the offer, the observed event and the operator |
| [Corroboration](features/corroboration/README.md) · Phase 12 | Multiple views can rule out a shared mistake within one encounter. Hidden common control can still fool the check. | Test whether people can identify a shared source before they rely on agreement |
| [Source independence](features/source-independence/README.md) · Phase 13 | Controlling a shutter can test a specific dependency. The same observations can come from one controller or several. A detailed test record can reveal the setup. | Compare a physical fixture and a remote simulation with the same visible result |
| [One unverified quote](features/limited-quote/README.md) · Phase 14 | Even when every source lies, the buyer can compare one stated amount privately. The inbox can limit its effects. It cannot guarantee the offer or the buyer's judgement. | Test whether people mistake a budget calculation for an endorsement |
| [Bounded barter](features/bounded-barter/README.md) · Phase 15 | Two people can swap useful pieces if each can tolerate the worst interruption. A limit on total releases protects against mistaken judgements of value. | Test whether people understand total exposure after a plausible but worthless return |
| [Progressive exchange](features/progressive-exchange/README.md) · Phase 16 | Each accepted design can be exported immediately. Protecting both final pieces stops a three-for-three swap after two each. | Test whether both people prefer the result to working alone on separate devices |
| [Client banking](features/client-banking/README.md) · Phase 17 | A customer can check a bill privately through their existing bank. A match gives the caller no right to data or payment. | Compare private status checks with static advice using fictional records and accessible support |
| [Enforcement portability](features/enforcement-portability/README.md) · Phase 18 | A separate Node.js service preserved the tested release and stop rules. Four differences led to tighter Python checks. Both services lost prior use after snapshot restoration. | Verify continuity after restore and test a second storage design |
| [Recovery continuity](features/recovery-continuity/README.md) · Phase 19 | A surviving record of the latest commitment prevents a restored service from reactivating used or stopped grants. Restoring that record to an earlier state too defeats the protection. | Verify exclusive authority through partitions, leadership changes and loss of a whole recovery domain |
| [Partition safety](features/partition-safety/README.md) · Phase 20 | Two of three voters preserved one ordered history through tested partitions and concurrent takeovers. Losing a voter’s durable history can defeat this guarantee. | Demonstrate safe voter replacement and independent failure domains without an unauthorised restart |
| [Voter replacement](features/voter-replacement/README.md) · Phase 21 | Two trusted continuing voters can retire the old group and jointly admit one fresh replacement. Disputed history blocks the change. Restoring both retirement records on one survivor can revive the old group. | Verify durable retirement across independent failure domains and evaluate a fault model with a dishonest voter |
| [One dishonest voter](features/dishonest-voter/README.md) · Phase 22 | Three of four signers preserved one history through one replacement under a single fault. Split votes can halt service. A second faulty seat can certify a conflict. | Resume after split votes while preserving a decision hidden by a previous coordinator |
| [Recovering progress](features/view-recovery/README.md) · Phase 23 | A new two-stage vote recovered a split and a hidden stop. All three honest workers learned the same result across 32 simulated schedules with eventual delivery. | Recover complete, current evidence when peers withhold records or local storage is lost |
| [State recovery](features/state-recovery/README.md) · Phase 24 | An ordered, one-time marker let a wiped observer verify its history through a specific position. Three fresh head reports could still miss a stop. | Validate compact checkpoints and minimise how much historical evidence crosses the recovery boundary |
| [Security gap review](features/gap-closure/README.md) · Phase 25 | A compact checkpoint preserved tested restrictions. A live check blocked repeat disclosure after joint local rollback. | Verify separate administration, real route isolation, safe migration and audit retention |
| [Distributed lab](features/distributed-lab/README.md) · Phase 26 | One surviving decision prevented a repeat in the tested handover. Losing both overlapping histories allowed it. | Verify independent operators, receipt custody and real site failures |
| [Witness continuity](features/witness-continuity/README.md) · Phase 27 | A separate witness quorum blocked a repeat after all voters rolled back. Losing both overlapping witness histories defeated it. | Resolve split witness votes and verify independent custody, state availability and relay failover |

### Working rules

1. **Choose** how to be recognised, who may act and what to share.
2. **Check** the participant, action, destination and remaining permission when the action takes effect.
3. **Stop** future use of a permission you issued. Explain when closure is pending and what has already happened.

### How to record progress

Keep each question, proposed rule, experiment, evidence and open decisions together under `features/<feature>/`. Link related features instead of copying their specifications. Use phase numbers and dates within each feature to distinguish revisions. Document failures alongside successes and separate what a program measured from what a person would have to judge.

Research drafts only. No live service, identity certification or production security assurance.
