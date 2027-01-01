# Evidence and precedents

[Phase 14](README.md) · Reviewed 1 January 2027

| Source | Relevance and limits |
| --- | --- |
| [Saltzer and Schroeder, The Protection of Information in Computer Systems](https://www.cs.virginia.edu/~evans/cs551/saltzer/) | Least privilege, fail-safe defaults and checking each access inform the choice to accept only a narrow action. |
| [NIST, Least Privilege](https://csrc.nist.gov/glossary/term/least_privilege) | Grant only the authority needed for the intended task. This is a design principle, not a product assessment. |
| [SQLite transactions](https://www.sqlite.org/lang_transaction.html) and [transaction guarantees](https://www.sqlite.org/transactional.html) | Starting the write transaction before the ordered decision serialises competing writers. Transaction guarantees for a database do not make a restored copy current. |
| [RFC 9110 §9.2.2](https://www.rfc-editor.org/rfc/rfc9110.html#section-9.2.2) | Repeated requests and uncertain outcomes require explicit semantics. The local inbox has no HTTP endpoint. |
| [W3C Privacy Principles §2.2](https://www.w3.org/TR/privacy-principles/#data-minimization) | Limit disclosure to the information needed to perform the chosen action. |
| [W3C Understanding WCAG 2.2, SC 3.3.4](https://www.w3.org/WAI/WCAG22/Understanding/error-prevention-legal-financial-data.html) | Review and correction can reduce serious mistakes. The study borrows this principle and makes no accessibility conformance claim. |

[Phase thirteen](../source-independence/README.md) motivates the common-controller assumption. The [state model](experiment/model.py), [SQLite decision code](experiment/inbox.py) and [results](experiment/results.txt) are local research. No external source validates the experiment as a deployed system.
