# Evidence and precedents

[Phase 15](README.md) · Reviewed 1 January 2027

| Source | Relevance and scope |
| --- | --- |
| [Stanford CS259, Contract-Signing Protocols, slides 16–17](https://web.stanford.edu/class/cs259/WWW08/slides/05-Contract-Signing%20Protocols.pdf) | Summarises the strong fair-exchange result attributed to Pagnia and Gärtner. This phase uses only the narrower first-transfer argument for separately controlled irreversible handoffs. |
| [Lohr et al., Formalizing Cost Fairness for Two-Party Exchange Protocols Using Game Theory and Applications to Blockchain](https://mkonersmann.de/perm/publications/Lohr2022extended.pdf) | Distinguishes loss of the exchanged asset from the cost of initiating an exchange. Repeated approaches can impose costs even without a completed trade. Our experiment uses no blockchain or payment service. |
| [SQLite transaction documentation](https://www.sqlite.org/lang_transaction.html) | A write transaction starts before checking the local count and reserving a tile. This orders competing writers to one file. It cannot coordinate two old or independent copies. |
| [W3C Privacy Principles §2.2](https://www.w3.org/TR/privacy-principles/#data-minimization) | Restrict information crossing the boundary and minimise what is retained about each exchange. |

The [phase fourteen experiment](../limited-quote/experiment/README.md) established the earlier one-price and stale-state examples. The two limits, tile fixtures, [model](experiment/model.py) and [measurements](experiment/results.txt) are specific to this phase. No source establishes a monetary value for a tile or validates a person's willingness to accept loss.
