# Evidence and design precedents

[First contact](README.md) · Reviewed 1 January 2027

These sources inform individual decisions. None evaluates this experiment.

| Source | Relevance |
| --- | --- |
| [Signal X3DH §§4.1 and 4.8](https://signal.org/docs/specifications/x3dh/#authentication) | An authenticated comparison can give meaning to keys. A genuine key may still be attributed to the wrong person. |
| [RFC 7435 §1.1](https://www.rfc-editor.org/rfc/rfc7435.html#section-1.1) | Remembering a key can help later while leaving first contact exposed. |
| [RFC 7250 §6](https://www.rfc-editor.org/rfc/rfc7250.html#section-6) | Raw public keys need an external basis for their association with a peer. |
| [Matrix client-server specification, QR verification](https://spec.matrix.org/v1.13/client-server-api/#qr-codes) | Separates the scan and reciprocal confirmation. Matrix uses account keys and QR secret material. This study borrows only the distinction between steps. |
| [RFC 9525 §6.1.1](https://www.rfc-editor.org/rfc/rfc9525.html#section-6.1.1) | A correct service certificate check can still lead to the wrong business if the starting link is misleading. |
| [Monzo call status](https://monzo.com/help/monzo-fraud-category/monzo-call-status-web) | An existing bank app provides separate evidence for an incoming call. Its prior relationship puts it outside the stranger-only case. |
| [FTC guidance on voice cloning](https://consumer.ftc.gov/consumer-alerts/2023/03/scammers-use-ai-enhance-their-family-emergency-schemes) | A familiar voice is insufficient. A known callback route adds prior knowledge. |
| [W3C accessible authentication guidance](https://www.w3.org/WAI/WCAG22/Understanding/accessible-authentication-minimum.html) | Avoid relying on memory or manual transcription. The proposed handoff still needs accessibility testing. |
| [W3C Privacy Principles §2.2](https://www.w3.org/TR/privacy-principles/#data-minimization) and [RFC 6973 §6.1](https://www.rfc-editor.org/rfc/rfc6973.html#section-6.1) | Minimise data and limit correlation across encounters. |
| [RFC 9110 §9.2.2](https://www.rfc-editor.org/rfc/rfc9110.html#section-9.2.2) | Distinguish an operation that may be safe to repeat from an unknown outcome. |
| [RFC 8032 §5.1](https://www.rfc-editor.org/rfc/rfc8032.html#section-5.1) | Ed25519 is supplied by existing libraries. The research contribution is the decision being tested. |
