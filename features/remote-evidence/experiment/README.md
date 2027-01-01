# Reproduce phase eleven

[Question](../README.md) · [Runner](run.py) · [Expected output](results.txt)

Run from this directory with the repository layout intact. This reuses the [phase ten buyer and seller](../../first-contact/experiment/README.md) without changing their wire format. Tested with Python 3.12.16, cryptography 50.0.0 and Node.js 24.24.0 on PATH.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r ../../first-contact/experiment/requirements.txt
.venv/bin/python -B run.py > observed.txt
diff -u results.txt observed.txt
```

Use the Windows virtual environment executable where applicable. After dependency installation, the test requires no network. An unexpected outcome raises an error. The runner outputs no private keys, routes, markers or comparable identifiers.

## What is exercised

The runner supplies local observations to the Python buyer and Node.js seller. Each attempt uses fresh keys. The seller signs readiness and the price. The buyer signs the opening. All three signatures cover the [ordered agreement](../../first-contact/experiment/README.md#laboratory-format). Both roles check their expected terms. The offer is represented by the selected key for the fixed blue-mug transaction. The request reference is SHA-256 over the compact ASCII JSON array `["request-11",buyerKey,enquiry,inbox]` using phase ten values. Those random fields stay outside the public reference. No new signature scheme or real discovery mechanism is proposed.

1. **49 combinations.** Each side gets a selected match, chat-only match, two copies from one chat source, different value, no value, expired match or conflicting match. The first three can contain identical values. The local source classification is an input. The test counts where the exchange stopped. Six unsuitable request types across seven offer types prevent readiness. With a selected request, six unsuitable offers prevent opening.
2. **12 additional cases.** Change the inbox or enquiry, invalidate evidence after readiness, test time boundaries, lose a receipt or acknowledgement, and vary closure, delivery and expiry. Evidence lasts 90 simulated seconds from selection. At second 89 opening is allowed but the request expires before sending at 90. Opening at 88 and sending at 89 succeeds. The inbox separately expires 60 seconds after opening. Lost messages are simulated by withholding information. There is no status service.
3. **6 display cases.** A fresh 16-byte random value in hexadecimal is associated locally with one agreement. A writer subprocess receives the marker over standard input. The observer reads a preselected file in a fresh temporary directory. Cases vary the contents, file, agreement or simulated observation time. The marker window excludes second 30. It is separate from the reference and inbox clocks.
4. **4 limits.** After recording the intended keys and inbox, substitute internally consistent references for the wrong seller, buyer or both. Check the actual seller key and intended inbox after receipt. In a separate case, pass the public marker through an extra process without the signing key before publication. The quote still records. The extra hop illustrates why the reader cannot infer who operated the display.

The 90- and 30-second bounds are illustrative local policy choices. Only the 60-second inbox duration is part of the signed agreement. The runner processes steps sequentially. It supplies both records, the local source judgments, user choices, time and the simulated display path. It does not measure honest source acquisition, human behaviour, transport integrity, a real independent camera, atomic storage, or control of a physical stall. For the end-to-end question of independence the experiment assumes exactly the condition a field study must examine.

The 71 outcomes matched in three runs with fresh material. The 56 phase ten cases were rerun separately against their saved output. These counts describe test cases, not probabilities.
