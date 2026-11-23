# Student 4 QA log

Checked 23 November 2026 against branch `feature/student4`, commit `6cad9bb`
(Hill Cipher and Birthday Attack Lab).

## Automated checks

- Cross-cipher suite: **48 passed, 12 skipped**.
- Full backend regression suite: **136 passed, 12 skipped**.
- No functional failures found in the available Caesar, Hill, and Birthday tests.
- A temporary in-memory diagnostic confirmed that a wrong Caesar ciphertext
  fails its known-answer check. No implementation files were changed.

Run from `backend`:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_vectors.py -q -rs
.\.venv\Scripts\python.exe -m pytest -q -rs
```

## Open observations

| ID | Observation | Owner | Status |
| --- | --- | --- | --- |
| UI-01 | The starter StepViewer prints matrix state as raw JSON. A matrix grid or collapsible debug panel would make it easier to read. Cipher calculations are unaffected. | Student 1 | Pending viewer upgrade; shared file left unchanged |

## Integration still pending

| Cipher | Owner | Current coverage |
| --- | --- | --- |
| Affine | Student 2 | Not present; three known-answer checks skipped |
| Monoalphabetic | Student 2 | Not present; three known-answer checks skipped |
| Vigenere | Student 3 | Not present; three known-answer checks skipped |
| Playfair | Student 3 | Not present; three known-answer checks skipped |

These skips are not bugs and do not certify the missing implementations.
Rerun after merging contributions: generic checks automatically include every
discovered cipher, and planned known-answer checks stop skipping when the
matching cipher ID exists. Import errors and failures in present ciphers fail
the suite rather than being skipped.

Playfair expectations retain its I/J merge and inserted Xs; Hill expectations
retain padding Xs. Neither is treated as an exact recovery of unprepared text.
Only Student 4's test and QA files were added in this pass. Full integrated UI
testing and the backup demo recording remain to be done.
