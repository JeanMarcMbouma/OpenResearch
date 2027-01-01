# Evidence and precedents

[Phase 11](README.md) · Reviewed 1 January 2027

These sources inform the design. Our experiment applies the ideas to one fictional quote. It does not implement the cited network protocols or inherit their assurances.

| Source | What it supports here |
| --- | --- |
| [RFC 9525 §6.1.1](https://www.rfc-editor.org/rfc/rfc9525.html#section-6.1.1) | Select the expected reference independently of what a peer presents. A bad initial link can still lead to the wrong service. |
| [RFC 7250 §6](https://www.rfc-editor.org/rfc/rfc7250.html#section-6) | A public key needs a separate basis for associating it with an entity. |
| [RFC 9421 §§7.2.1–7.2.3](https://www.rfc-editor.org/rfc/rfc9421.html#section-7.2.2) | Cover the relevant message fields and distinguish a fresh request from an old response. The marker and the signed quote perform different functions here. |
| [RFC 8555 §8.4](https://www.rfc-editor.org/rfc/rfc8555.html#section-8.4) | An observable challenge response can bear on control of a resource. ACME uses infrastructure and a certificate authority. It is an analogy only. |
| [Douceur, The Sybil Attack (2002)](https://www.microsoft.com/en-us/research/publication/the-sybil-attack/) | One party can present several apparent identities. A witness count alone is insufficient evidence of independent origins. |
| [W3C Privacy Principles §2.2](https://www.w3.org/TR/privacy-principles/#data-minimization) | Limit public material and consider how innocuous observations can identify or link activity. |
| [W3C Understanding WCAG 2.2, SC 3.3.8](https://www.w3.org/WAI/WCAG22/Understanding/accessible-authentication-minimum.html) | Avoid memory and transcription burdens. The study borrows an accessibility design principle and makes no conformance claim. |

Our own [phase ten results](../first-contact/experiment/results.txt) establish the local baseline. The [phase eleven output](experiment/results.txt) records the new cases. The two-operator argument is a logical example, independent of how often real people delegate.
