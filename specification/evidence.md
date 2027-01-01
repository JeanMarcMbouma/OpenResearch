# Evidence for draft 0.1

[Requirements](specification.md) · [Open decisions](unknowns.md) · [Test runner](lab/verify.py) · [Results](lab/results.txt)

**Disposition · Research only.** Two client adapters passed the specified examples. One Python and SQLite model exercised release and stop. No deployment or release approval has been assessed. The experiments do not measure a reduction in actual breaches.

## Where the rules came from

| Research | Consequence for the layer |
| --- | --- |
| [First contact](../features/first-contact/README.md) and [remote evidence](../features/remote-evidence/README.md) | Evidence of an encounter or a correct detail cannot establish permission to read someone’s records. |
| [Corroboration](../features/corroboration/README.md) and [source independence](../features/source-independence/README.md) | Repeated agreement may share one controller. No number of endorsements can issue a grant. |
| [Limited quote](../features/limited-quote/README.md) | Define the permitted consequence even if every external source is dishonest. |
| [Bounded barter](../features/bounded-barter/README.md) and [progressive exchange](../features/progressive-exchange/README.md) | Count cumulative exposure across attempts. Stopping cannot recover what was already released. |
| [Client banking](../features/client-banking/README.md) | Separate unsolicited contact from a private, independently initiated action. A matching record grants no power to the caller. A status check never authorises payment. |

A trusted institution and an existing resident relationship are explicit assumptions for restricted records. The earlier anonymous interaction remains possible for other purposes. This profile offers no way to authorise private access from anonymous evidence alone. It requires no universal identity or shared reputation service.

## What the lab exercised

The run used Python 3.12.16, SQLite 3.55.0 and Node.js 24.24.0. The [input set](lab/vectors.json) and runner are versioned together. The adapters receive simulated exchanges including outputs from the same [authority](lab/authority.py). They do not independently implement policy. All records are fictional.

| Requirement | Observation or assumption | Evidence still required |
| --- | --- | --- |
| C01 | The example treats every status as restricted. No open publication route exists. | Classification, purpose, ownership and publication review for real datasets. U04, U08 |
| C02–C04 | The harness supplies session and channel. The service rejects an absent context and malformed direct requests in `bypass()`. No application identity or network isolation is installed. | Test every route and credential in the deployment. Establish authentic peers, service identity and freshness. U01, U02 |
| C05–C07 | `adapters()` exercises different owners, agencies and an owned case without permission. `policies()` changes grant scope. Issuance, independent intent and the unsolicited contact boundary are assumed. | Assured issuance, accessible review and refusal, supported recovery and protection from unsolicited triggers. U02, U06 |
| C08–C10 | `bypass()` checks 24 invalid direct frames and missing context. `policies()` tests 37 state mutations or missing tables plus time and storage failures. `interruption()` checks both sides of commit. | Bound input before allocation. Verify production ordering, decision age, durability, failover and clock behaviour. U02, U03 |
| C11 | `races()` includes two sessions competing for one remaining unit. The fixture has no replenishment or alias service. | Justify aggregate scope and thresholds. Test aliases, failed-query throttling and collection across channels. U04 |
| C12–C13 | `races()` runs ten trials each of repeat use, competing grants and concurrent stop. `interruption()` checks early and late stop, stale sessions and simulated loss. The clients do not retry. | Test uncertain outcomes and closure notices with users. Verify retries are disabled throughout the transport. U02, U03, U06 |
| C14 | Frozen or mismatched generations are refused. **Known failure** in `limits()` when restored state permits reuse. No recovery issuer exists. | Independent continuity evidence, incident ordering, safe restoration and notice. U03, U06 |
| C15–C17 | The query selects a status and internal decision fields. `accounting()` checks the minimal use event. A missing audit table prevents release. **Known failure** in `limits()` when the Python client accepts a false status from a substituted exchange. | Endpoint and response binding, leakage measurements, storage protection, monitoring, retention and deletion checks. U02, U04, U05 |
| C18–C20 | `adapters()` compares 40 cases per language. The comparator rejects incomplete, constant-refusal, repeated-call and fabricated sets. Version mismatches fail in the lab. | Independent release controls, review of dependencies, build provenance, downgrade prevention and isolation of fixtures. U05, U07 |
| P01–P03 | `release()` binds a grant to one case, agency and session. `stop()` is a separate local control. Successful use consumes the grant and budget before returning a status. | Validate eligibility, grant issuance, lawful purpose, budget, safe stop and redress in context. U01–U06 |
| B01–B03 | Exact payload and reply checks in `adapters()` and `bypass()`. Only in-memory bytes are covered. | Specify and independently test a production binding. U02, U07 |
| A01–A03 | This record describes a synthetic run and its counterexamples. The lab is intentionally insufficient for release. | Reviewed evidence for each exact build, residual risk decision and an independent comparison of outcomes. U05, U10 |

The 30 race trials cover specific interleavings on one machine. They cannot demonstrate all possible schedules. A missing or unexpected response can hide a committed use. Test success never implies that a previous permission remains available.

## How to decide whether this reduces risk

1. Give two teams the same fictional records and tasks. Compare a conventional integration with the restricted operation. Swap teams and repeat with fresh fixtures. Include a working legitimate read so a system that denies everything cannot score well.
2. Deliberately omit application checks in each test environment. Measure unauthorised records and fields released, privileges available to the application, data copied into diagnostics, legitimate failures and setup time. Include interrupted operations and simultaneous requests.
3. Require zero unauthorised releases in the defined cases, successful expected reads and no bypass route for the application identity. Record each failure individually. Predefine usability and recovery targets with the institution before the study. Compare the effort to correct a policy defect across languages.
4. File evidence for each requirement against an immutable implementation revision. Record the environment, test, expected and observed result, reviewer, limitations, validity period and reason for retesting. A failed or missing mandatory result keeps that operation disabled. U10 remains open even if the example suite passes.

## External design references

These references inform the proposal. No external certification or endorsement is implied. The one-use rule, example limits, framing and release gates are project choices.

- [NIST SP 800-207, Zero Trust Architecture](https://csrc.nist.gov/pubs/sp/800/207/final) informs resource-level enforcement and the treatment of network location.
- [OWASP Authorization Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html) informs least privilege, denial by default and checking each operation.
- [OWASP API3, Broken Object Property Level Authorization](https://owasp.org/API-Security/editions/2023/en/0xa3-broken-object-property-level-authorization/) informs field-level restrictions.
- [OWASP Logging Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html) informs sensitive-data exclusions and protection of evidence.
- [NIST SP 800-218, Secure Software Development Framework](https://csrc.nist.gov/pubs/sp/800/218/final) informs release controls and defect response.
- [RFC 8174](https://www.rfc-editor.org/rfc/rfc8174.html) clarifies the use of capitalised requirement words.
