# Choose, Check and Stop
## 01 / Security layer / Authority belongs with the resource

**Draft 0.1 · 1 January 2027 · Open Research · Synthetic evaluation only**

The layer reduces the damage a faulty application can cause by limiting what the service holding a resource will release or change. An application asks for a specific outcome. The resource service checks authority and performs the limited operation itself. No reusable permission to fetch a full record crosses back to the application.

### Scope and interpretation

This document and its first profile define proposed requirements. MUST, MUST NOT, SHOULD, SHOULD NOT and MAY have the BCP 14 meanings only in capitals. A profile specifies one supported operation and its limits. Implementers MAY omit a whole profile. Every MUST in the core and the selected profile applies together. An absent requirement, unknown revision or unresolved dependency disables the affected operation.

The only specified operation is a resident checking one case status. The wire format is a laboratory binding. There is no approved deployment binding in this draft. Payments, bulk exports, writes, delegation, staff searches and emergency overrides have no enabled profile. A new use requires its own review and versioned specification.

### What this protects

The protected assets include the existence and contents of a record, the authority to act, the history of access and the integrity of release limits. Assume a caller can choose every request byte, omit the SDK, use an old client, know true facts, control apparent corroboration and retry concurrently. Assume ordinary integration errors, stale caches, outages and accidental logging.

The design relies on a trustworthy resource service, policy authority, verified session and destination, ordered durable state and trustworthy time. Compromised administrators, fabricated authoritative records, deceived users and copying after legitimate receipt remain possible. The layer cannot make a compromised recipient safe.

### The first decision

A public institution may hold both open information and restricted personal records. **C01.** Each dataset, field, derived view and export MUST have an accountable owner and explicit classification. Unknown or mixed content MUST be treated as restricted. An approved publication MUST use a separately reviewed public projection. A failed private request MUST NOT fall back to it. Ordinary access to public information need not create a personal profile.

## 02 / Architecture / Make bypass a deployment failure

### C02. Separate authority from application code

The platform MUST authenticate the user or authorised workload and the service independently of caller assertions. It MUST bind the principal, acting service, tenant, session, assurance, destination and validity to the request through a trusted channel. The application MUST NOT supply authoritative versions of those facts. If any required binding is absent, ambiguous, expired or inconsistent, the operation MUST be refused.

The policy owner defines the permitted operation and limits. The resource service enforces them. The application may request less. It MUST NOT widen the grant, mint authority, extend validity or select a substitute enforcement point. Policy administration and grant issuance MUST be separate from ordinary application rights.

### C03. Mediate every route

The same effective rules MUST protect web and mobile APIs, background jobs, search indexes, caches, internal calls, reporting tools and exports. A route outside the supported profile MUST be closed to its callers. The application identity MUST lack direct access to protected tables, replicas, backups, raw objects, administrative interfaces and broad service credentials. A gateway alone is insufficient if the origin can be reached with weaker authority.

Deployments MUST inventory those routes and demonstrate both successful narrow access and failed direct access using the actual deployed application identity. Missing inventory, bypass access or untested alternative routes block deployment. CI checks alone cannot establish runtime isolation.

### C04. Put the checks where the effect occurs

The authority that controls the resource MUST verify every request and restrict the output at the resource boundary. An external policy service MAY advise it. A cached decision, client-side check or detached allow response MUST NOT be sufficient to read or change data. The resource service MUST apply the decision to the exact operation under the current policy at the time of use.

Separate institutions MAY operate their own enforcement services. This design does not require a central database of people or a universal reputation score. A relationship established by one institution MUST NOT silently confer rights at another.

## 03 / Choose / Bind a grant to one consequence

### C05. Issue a narrow grant

A grant is the resource authority’s record of permission. Before activating it, the authority MUST establish all of the following from approved sources. A profile fixes any constants. An omitted value MUST NOT imply a wildcard.

- Who acts, on whose behalf, under which institution, tenant, verified session, assurance and account generation.
- Which service, profile version, operation, resource identifier and resource revision are in scope.
- Which purpose, permitted fields, recipient and delivery channel apply, with explicit limits on forwarding and delegation.
- Which policy revision, start time, exclusive expiry, use count and aggregate budget apply.
- Which independent authority or approval permits this effect, how to withdraw it and how to identify this grant without reusing an identity across contexts.

The institution MUST confirm the relationship to the object and the authority for the purpose. A record identifier is a selector. Possession, knowledge of a real detail, a matching name, a role alone or a collection of endorsements MUST NOT confer authority. A user’s approval cannot override institutional restrictions.

### C06. Distinguish actions and approvals

Reading, sharing, publishing, changing data, sending funds, delegating and recovering access MUST be distinct permissions. A weaker one MUST NOT imply a stronger one. Where independent approval is required, the trusted interface MUST present the actor, exact effect, recipient, limits and consequences in accessible language, and offer refusal without approval.

Any material change MUST invalidate the review. A changed destination, amount, currency, frequency, scope or recipient requires a new decision. A person who approves a request MUST NOT be able to enlarge its permitted scope by approving it. Evidence from a single channel MUST NOT be counted as independent solely because it appears in several messages.

### C07. Restrict unsolicited input

An unsolicited request MUST NOT itself trigger a protected lookup, payment, callback, account confirmation or grant. A separate trusted route MUST obtain fresh intent without accepting a caller-selected destination, link or authority. If a single disclosure could cause unacceptable harm and required safeguards are unavailable, withhold the entire operation.

## 04 / Check / Decide once at the point of release

### C08. Validate a closed contract

Before use, the service MUST enforce an exact supported version, operation, framing, type, size and allowed value set. Reject extra or duplicate fields, missing required fields, ambiguous encodings, unknown controls, unsupported profiles and trailing data. Never silently downgrade, coerce, ignore a security field or accept client-supplied policy. Reject before resource lookup where the problem is visible in the request alone.

### C09. Recheck authoritative state

Within one ordered decision, the service MUST verify current authentication, session and destination binding, tenant and object relationship, grant and policy versions, resource revision, purpose, exact requested effect, recipient, time, freeze and revocation state, unused authority and remaining budgets. Every applicable predicate must hold. No match, multiple matches, unknown policy or failure to establish freshness MUST release nothing.

Time is sampled from the authority under the decision lock. The valid interval includes the start and excludes the end. Uncertain time or state after restore MUST suspend use. A compliant implementation MUST define its ordering point, maximum decision age and failure behaviour if it cannot commit within that bound.

### C10. Couple accounting and effect

The authority MUST order use, stop, freeze and policy changes consistently. For a protected read, select only the approved projection and internal decision fields. Commit the use, shared budget consumption and required audit event together before returning any protected byte. No pending result may be streamed or cached outside this boundary. If a required operation fails before commitment, roll back and release nothing.

A later profile for a write MUST couple the authorised change and its durable outcome to the same decision, or specify independently tested reconciliation at the external executor. A local database cannot guarantee external settlement. Unsupported executors MUST remain disabled.

### C11. Limit cumulative exposure

The service MUST apply both an operation limit and an aggregate limit over the relevant principal, tenant and resource scope. New sessions, retries, aliases, new grants and client restarts MUST NOT replenish that aggregate. Rate and volume controls MUST cover unsuccessful lookups and automated collection. A limit on item count cannot establish the sensitivity of items in combination.

## 05 / Stop / Make interruption and recovery explicit

### C12. Define the state transitions

A proposed grant has no effect. Only an authorised issuer may activate it. For a one-use grant, the allowed transitions are proposed to active, active to used, active to stopped, or active to expired. Expiry may be derived from time. Used, stopped and expired grants MUST NOT become active again. A replacement requires fresh issuance under current limits.

A stop or freeze that wins the ordering point MUST block subsequent use. If use commits first, stop MUST NOT claim reversal. A committed response may arrive after stop. The interface MUST distinguish a request to stop, confirmed closure, a previous effect and an unknown result. Closing a screen is insufficient. Stop itself MUST check authority and target the exact grant or account scope.

### C13. Treat missing results as unknown

When a response is lost, the client MUST NOT infer success, failure, cancellation or unused capacity. It MUST NOT automatically retry, mint another grant or switch to another route. Where supported, an independently authorised status operation MUST refer to the original attempt and return only its permitted outcome. Otherwise pause and use the institution’s established support route.

A new request identifier cannot prove a different real-world obligation. Deduplication by identifier MUST NOT be described as protection against all duplicate actions. A policy hold requires independent resolution and MUST NOT imply a failed or reversed payment.

### C14. Freeze safely and recover separately

A freeze MUST invalidate affected pending authority and sessions. The incident authority MUST bind both freeze and recovery decisions to the expected current generation and atomically advance it. Recovery MUST require independent assurance, invalidate old credentials and grants, notify through an established route and preserve committed outcomes. An old recovery decision MUST NOT lift a later restriction.

Before restoring service after rollback, failover or loss of state, the operator MUST establish continuity of grants, consumption, revocations, policy and audit history against an independent trusted record. If this cannot be established, keep affected operations closed. A local backup alone is insufficient evidence of freshness.

## 06 / Data safety / Protect the whole path

### C15. Minimise the release

The service MUST use a field allowlist at the data source, return a closed response type and reject unexpected values. It MUST NOT fetch or serialise a full object for the application to filter. Internal keys used by the decision MUST stay inside the authority. Listing, aggregation, redisclosure and export require separately reviewed profiles and limits.

Use one generic unavailable result for unknown, missing, forbidden, stale, exhausted and unavailable records unless a separately authorised profile specifies a narrower disclosure. The deployment MUST assess differences in timing, length, response codes, caches and other observable behaviour. Identical message text alone does not establish privacy.

### C16. Protect delivery and storage

The platform MUST use maintained, independently reviewed security libraries and authenticated, confidential channels with endpoint and reply binding. It MUST protect stored data, keys, backups and queues, isolate privileged roles and rotate or revoke compromised credentials. It MUST reject untrusted peers and disable plaintext fallbacks. The case profile prohibits persistent client caching, analytics capture, third-party forwarding and unprotected local copies.

The data owner MUST define a retention and deletion schedule for each store and derivative, including exceptions and restore behaviour. No dataset may enter service with an undefined retention owner. These requirements do not imply that previously disclosed material can be recalled.

### C17. Preserve evidence without collecting the record

A minimum successful-use event MUST identify the operation, policy revision, outcome and an internal event reference. Security monitoring MUST cover refused requests, repeated access, policy and privilege changes, unusual volume and recovery. Define who may inspect evidence, protect it against modification and test detection and response.

Do not place raw requests, record contents, access credentials, complete identifiers or grant material in application logs, traces, crash reports or analytics. Additional accountability fields require explicit justification, restricted access and retention. Required evidence failure before commitment MUST prevent release. Failure of monitoring MUST NOT turn refusal into permission.

## 07 / Implementation / Keep policy out of language bindings

### C18. Make the narrow call the easiest call

A supported integration MUST expose a typed operation with only application-selectable inputs. The platform MUST supply trusted transport and context separately. The client MUST accept only the declared response and report all other outcomes as unavailable. A client error MUST NOT trigger a broader endpoint, a local cached result or a permissive default.

Published examples MUST use restricted operations, demonstrate refusal and contain no administrator keys, raw database access, authority flags, production test identity or option to disable verification. Test fixtures MUST be isolated from released packages. Generated code is subject to the same checks as handwritten code.

### C19. Support complete profiles only

Pin the core revision, operation profile, binding revision, policy compatibility and test suite in the release record. Unknown combinations MUST be disabled before protected use. Capabilities advertised by a client MUST NOT enable a service feature. A missing control disables the whole affected profile. There is no partial security mode or automatic version fallback.

New fields or semantics require a new explicit revision and compatibility review. A replacement implementation in another language MUST satisfy the identical observable behaviour, adverse cases and deployment obligations. Reusing one reviewed enforcement service across client languages is preferred. Sharing a library alone cannot prevent direct access around it.

### C20. Control release and changes

The release owner MUST require reproducible test evidence for each supported build and profile, independent review of privileged changes, controlled dependencies and artefact provenance, and verification of the deployed configuration. Every binding, dependency, policy, storage or route change MUST trigger the relevant checks again before activation.

A failed, skipped, stale or unavailable mandatory check MUST block promotion of the affected profile. Operations MUST be able to disable a profile without reverting to a weaker route. Rollback MUST preserve current security state. Publish support boundaries and a process to report, assess, fix and communicate defects. No declaration by application code can satisfy these obligations on its own.

## 08 / Profile / One resident, one case, one status

### P01. Operation and trusted context

CASE-STATUS/1 permits one resident to read the current processing status of one own case within one agency through the established resident service. The resident selects a reference. The institution supplies verified identity, assurance, session, service, agency, return channel, current policy, clock and case relationship independently. The purpose is self-service. There is no acting on behalf of someone else.

The issuer MUST first establish eligibility, verify the requester’s intent and bind one active grant to the exact session, account generation, agency, resident, case reference, resource revision, destination, purpose, status field, policy revision and time window. There MUST be at most one matching active grant. Ownership alone is insufficient. New case data or reassignment MUST advance the revision and invalidate the previous review.

### P02. Permitted effect

Each success consumes one grant and one unit from the institution’s shared resident allowance. The example uses two units per agency and resident over the whole exercise, shared by concurrent sessions. These fixture counts do not establish a safe operational threshold. No replenishment operation is defined. Only RECEIVED, IN_REVIEW and DECIDED may leave as values. DECIDED does not disclose the decision.

The service MUST withhold all other fields, including name, address, document, notes, outcome, other cases and internal references. The response MUST return only on the bound channel to the authorised recipient. No public search, batch request, write, recovery, user-selected callback, receipt lookup or export is defined here.

### P03. End of use

The separate trusted stop control MUST bind the caller to this grant, close only an active grant and leave usage accounting intact. If the status of closure cannot be confirmed, display uncertainty and direct the user to established support. A used or expired grant cannot be reopened. Stop cannot retract a delivered status.

The case status is itself restricted. If the institution cannot safely disclose even this one fact, it MUST leave this profile disabled. No version of this operation permits an anonymous requester to check whether someone else has a case.

## 09 / Binding / Exact laboratory messages

### B01. Application request

The laboratory receives one complete byte string per call. There is exactly one ASCII space between tokens. LF means a single byte 0A. The exact 29-byte request is the literal prefix CCS/0.1 CASE-STATUS/1 followed by one space, the case reference and LF. A reference is uppercase C, a hyphen and exactly four ASCII decimal digits. Leading zeros are significant. The first example reference is C-0001.

The binding MUST reject every other byte string, including a missing terminator, carriage return, Unicode digits, extra spaces, another frame, optional fields or another version. Bound input before processing. The lab rejects buffers above 64 bytes before full matching. Its inputs are already materialised. A deployed receiver would also need bounded reads and deadlines.

### B02. Result

The only success frames are the ASCII text STATUS RECEIVED, STATUS IN_REVIEW or STATUS DECIDED, each followed by exactly one LF. The only generic negative frame is UNAVAILABLE followed by LF. It carries no reason or resource identifier. The application binding maps valid status frames to those three enum values and everything else to unavailable, including a missing response.

A client MUST reject non-string references without coercion, send no invalid reference, issue at most one exchange per invocation and perform no automatic retry. It MUST compare response bytes exactly. Invalid data MUST NOT be interpreted as a status or a cause of failure.

### B03. Limits of this binding

These are application payloads, not a network protocol. Test code supplies the session and channel out of band and keeps each fixture invocation separate. The messages alone authenticate nothing. They MUST NOT be exposed as a production endpoint. The fixture does not implement identity proofing, channel establishment, endpoint verification, production grant issuance or recovery.

Another transport requires a separately reviewed binding covering bounded parsing, authenticated destination, confidentiality, replay handling, request and response association, cancellation and timeouts. No translation into JSON, headers or query parameters can silently claim compatibility with these bytes.

## 10 / Assurance / What counts as evidence

### A01. Four separate claims

**Client tested.** Identify language, runtime, package build and exact vectors. Demonstrate the expected bytes, call count and typed result for every client case. Passing this claim says nothing about the resource service.

**Resource model tested.** Demonstrate correct results for both allowed and refused operations through the resource interface without client validation. Verify the exact returned bytes, unchanged state on precommit refusal, accounting on success, concurrency, stop and interruption. Reject implementations that refuse all valid requests as well as those that allow all requests.

**Deployment verified.** Independently verify authenticated paths and users, absence of bypass, policy governance, recovery integrity, production failure modes, disclosure limits, accessibility, monitoring and operational controls. Record evidence for every core and profile requirement against the exact configuration. Synthetic tests cannot meet this claim.

**Release approved.** The accountable service and security owners MUST record the applicable legal and privacy review, residual risk, incident procedures, evidence expiry and decision. No production approval is available in draft 0.1. A future release needs a reviewed production binding and resolution of all applicable blocking questions.

### A02. Reproducible record

For each requirement record its ID, profile, implementation revision, build identity, environment, evidence, expected and observed result, reviewer, outstanding risks and next review trigger. Preserve the evidence under controlled access. A claim MUST name the tested part. Whole-system claims based on a client library or selected tests are invalid.

### A03. Current disposition

The laboratory demonstrates two client adapters and one synthetic resource authority. The exercise intentionally shows that substituting a trusted transport can change the answer and restoring an old database can repeat a release. These results block stronger claims. No real records, banking details or service credentials are needed to reproduce the exercise.

The accompanying evidence map and open question register explain what remains unverified. The Markdown specification controls if renderings, examples or tests disagree. Any such conflict suspends the affected claim until a reviewed correction and rerun.
