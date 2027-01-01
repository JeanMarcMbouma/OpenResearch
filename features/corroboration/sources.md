# Evidence and precedents

[Phase 12](README.md) · Reviewed 1 January 2027

| Source | Relevance and limits |
| --- | --- |
| [John Douceur, The Sybil Attack (2002)](https://www.microsoft.com/en-us/research/publication/the-sybil-attack/) | One entity can present multiple apparent participants. The two indistinguishable cases in this phase concern the narrower problem of who controls the observations. |
| [Dong, Berti-Équille and Srivastava, Data Fusion: Resolving Conflicts from Multiple Sources](https://research.google/pubs/data-fusion-resolving-conflicts-from-multiple-sources/) | Copying complicates attempts to infer truth from many reports. We do not learn reliability from historical profiles. |
| [RFC 4202 §2.3](https://www.rfc-editor.org/rfc/rfc4202.html#section-2.3) | The networking example of two fibres in one conduit illustrates why different paths can share a risk. Applying that idea to stall observations is an analogy. |
| [RFC 6973 §5.2.1](https://www.rfc-editor.org/rfc/rfc6973.html#section-5.2.1) | Correlation across observations and identifiers can expose activity. |
| [W3C Privacy Principles §2.2](https://www.w3.org/TR/privacy-principles/#data-minimization) | Collect and retain only what the chosen decision requires. |
| [W3C Understanding WCAG 2.2, SC 4.1.3](https://www.w3.org/WAI/WCAG22/Understanding/status-messages.html) | Provide meaningful status changes for assistive technologies. No usability or conformance result is implied. |

The [phase eleven experiment](../remote-evidence/experiment/README.md) supplies the previous design and the relay example. The [decision rule](specification.md), [enumeration](experiment/run.py), [results](experiment/results.txt) and [proposed study](study.md) belong to this phase. None of the external sources validates the failure assumptions or the reported counts.
