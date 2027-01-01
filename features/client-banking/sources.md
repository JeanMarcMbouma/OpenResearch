# Evidence and design choices

[Phase 17](README.md) · UK retail banking reference scenario · 1 January 2027

| Source | Use in this study |
| --- | --- |
| [FCA, Banking and online account scams](https://www.fca.org.uk/consumers/banking-online-account-scams) | Caller ID and unsolicited links are unreliable. End contact and use independently obtained bank details. |
| [FCA, Fraudulent payments](https://www.fca.org.uk/consumers/fraudulent-payments) | Immediate bank contact and preserving correspondence after a suspected scam. The exercise makes no refund prediction. |
| [Pay.UK, Confirmation of Payee FAQs](https://www.wearepay.uk/what-we-do/overlay-services/confirmation-of-payee/faqs/) | An account-name check helps address misdirection. It cannot certify that a caller is genuine or that an invoice is owed. No live name check occurs here. |
| [FCA, Account information and payment initiation services](https://www.fca.org.uk/consumers/account-information-payment-initiation-services) | Distinguish payment initiation from account information consent and consider provider permissions and onward sharing. No third-party provider is integrated. |
| [FCA technical standards, Article 5 on dynamic linking](https://www.handbook.fca.org.uk/techstandards/PS/2021/2021_01/chapter-ii/008.pdf) | Supports binding the amount and payee to approval in applicable settings. The 11-field review is an experimental comparison. It does not implement strong customer authentication. |
| [ICO, Data protection by design and by default](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/accountability-and-governance/guide-to-accountability-and-governance/data-protection-by-design-and-by-default/) and [Encryption and data protection](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/security/encryption/encryption-and-data-protection/) | Minimise information for the task and assess controls over its lifecycle. The synthetic fixture is unsuitable for personal information. |
| [NIST SP 800-63B-4, Account recovery](https://pages.nist.gov/800-63-4/sp800-63b.html) | Engineering reference for recovery notification. This model queues an event only. This is not a UK banking rule. |
| [RFC 9110 §9.2.2](https://www.rfc-editor.org/rfc/rfc9110.html#section-9.2.2) | Supports caution about retrying operations with side effects after a lost response. The experiment uses local transactions and no HTTP. |

The £42 example, synthetic decisions, time limits, duplicate hold, incident versions, experiments and evaluation thresholds are project proposals. No source certifies the design or establishes compliance.
