# Student 4 integration QA log

Checked 25 November 2026 in a separate integration copy based on main commit
`dfb5298`, with Student 4's Birthday Lab and QA work from `feature/student4`.
The Desktop checkout, branches, commits, and remote were not changed.

## Results

| Check | Result |
| --- | --- |
| Main before integration | 318 tests passed |
| Combined Birthday tests plus existing lab/tool tests | 74 passed |
| Cross-cipher suite, all six ciphers present | 135 passed, 1 failed; no skips |
| Full backend suite | 495 passed, 1 failed |
| TypeScript and production frontend build | Passed |
| React server-render check | Passed: existing /birthday route and experiment controls, plus birthday calculator |

All six ciphers pass the known-answer encryption, decryption, and API cases.
The one failure concerns Playfair's trace length, not the Birthday integration.
The browser component and screenshot review below supplements these results.
A live browser-to-Flask end-to-end check remains pending; the recorded-response
browser tests do not substitute for that connection check.

## Open issue

| ID | Finding | Owner | Status |
| --- | --- | --- | --- |
| PF-01 | Playfair limits the trace to 40 pairs (80 letters), while the shared rule is the first 40 letters. A 40-letter input produces 22 steps; a long input produces 42. | Student 3 | Open; implementation unchanged |
| HILL-UI-01 | The inverse caption wraps onto two lines, leaving the key and inverse matrices slightly offset vertically. Both matrices are readable and mathematically correct. | Student 4 | Minor cosmetic issue; not changed during this QA pass |

## Browser component QA and visual review (25 November)

The normal browser-control connection was unavailable. Headless Edge could
render local files but could not establish the test browser-to-Flask connection.
To test the UI without claiming an unverified live connection, a separate
browser harness bundled the real App, cipher KeyInput/Details components,
CipherWorkbench, StepViewer, and theme CSS. A MemoryRouter selected each page.
The browser replayed 77 responses captured from the real Flask test client,
including validation errors; cipher logic was not implemented in JavaScript.
Known ciphertexts in the browser assertions were independent fixed vectors.

All nine browser scenarios passed with zero page errors and zero missing
response fixtures. Final screenshots were inspected for every cipher, including
the narrow Monoalphabetic layout and light-theme Hill 3x3 page.

| Cipher/scenario | Browser interaction result | Detail/visual check |
| --- | --- | --- |
| Caesar | Passed | Shifted alphabet and structured step inspector |
| Monoalphabetic | Passed, including Random key and its round trip | Complete two-row alphabet table; narrow table scroll stays within its panel |
| Affine | Passed, including Crack finding a=5, b=8 | a inverse, formulas, and substitution table |
| Vigenere | Passed | Cleaned LEMON keyword and step display |
| Playfair | Passed for normal inputs | 25-cell matrix, highlighted key cells, conventions, and structured inspector; PF-01 still open |
| Hill 2x2 | Passed: HELP/HIAT round trip | Key and inverse tables, determinant and inverse values |
| Hill 3x3 | Passed: ACT/POH round trip | Nine-letter shortcut, size switch, and both nine-cell matrices |
| Monoalphabetic, narrow viewport | Passed | Actual CSS viewport 570 px; no page-level horizontal overflow |
| Hill 3x3, narrow light theme | Passed | Actual CSS viewport 570 px; matrices, controls, and inspector readable |

Every scenario checked valid default keys, golden encryption and decryption,
reuse of ciphertext as input, mixed case/punctuation/newline preservation,
documented padding/fillers, inline invalid-key feedback, and invalid-key
rejection when encryption was attempted. StepViewer checks covered Previous,
Next, jump selection, two pins, side-by-side comparison, Play/Pause, and stopping
at the next pinned step. Theme switches changed the page colours. Desktop
scenarios used an actual CSS viewport width of 1410 px.

Screenshot review found no additional functional failures. HILL-UI-01 is a
minor layout observation. The shared inspector renders structured grids rather
than the earlier raw matrix JSON dump.

The cross-cipher backend suite was rerun after this review: **135 passed,
1 failed (PF-01), no skips**. The frontend production build passed.

Coverage limits: these are automated component interactions and human review of
their screenshots, not a completed live-network manual end-to-end pass. Native
clipboard/file dialogs, keyboard-only accessibility, cross-page navigation,
and physical phone widths below the tested 570 px were not exercised. No
teammate implementation, shared UI file, or application source was changed.
Only this QA log was updated in the separate working copy.

Reproduce from backend:

```powershell
.\.venv\Scripts\python.exe -m pytest "tests/test_vectors.py::test_full_output_with_bounded_trace[playfair]" -q
```

The condition in `backend/ciphers/playfair.py` is `if i < TRACE_LIMIT`, where
`i` counts pairs. Student 3 should cap complete pairs within TRACE_LIMIT letters
(for example, `i < TRACE_LIMIT // 2`). The QA test remains failing so the issue
is visible; it was not skipped or marked as an expected failure.

## Birthday conflict resolution

- Preserved main's redesigned guide/cards, /birthday route, message prefix,
  maximum-attempt control, first 12 binary samples, and collision cards.
- Preserved POST /api/labs/birthday/attack with bits (4-24), maxAttempts
  (2-20000), prefix, and its default values. Existing found/collision/samples,
  space, approximate50, and probabilityApprox response fields are retained.
- Added the exact birthday calculator and chart, server-side prediction,
  exact fixed-run collision probability, hex fingerprint, full SHA-256 hashes,
  and a bounded walkthrough compatible with the upgraded shared StepViewer.
- A budget-exhausted experiment still returns HTTP 200, ok=true, found=false,
  as main already specifies. It is not a server error.
- Updated Student 4's tests to these explicit main API conventions: four-bit
  experiments and default requests remain supported. Real collision and
  non-byte-aligned truncation checks remain in place.
- Carried forward Student 4's cross-cipher suite and updated this QA log.
- Only Student 4's Birthday, test, and QA paths were edited. Shared files,
  teammate cipher implementations, and their existing tests were unchanged.

The earlier UI-01 observation about raw matrix JSON has been addressed in
main's upgraded StepViewer source: it now renders grids in its inspector.
Its final appearance still needs local visual review.

## Run checks

From backend:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_birthday.py tests/test_labs_tools.py -q
.\.venv\Scripts\python.exe -m pytest tests/test_vectors.py -q -rs
.\.venv\Scripts\python.exe -m pytest -q -rs
```

From frontend: `npm run build`, then start both application servers for a
manual check. Open Birthday attack from the sidebar. Verify 23 people gives
50.73%; select 16 bits for a prediction around 301 hashes; run a search and
inspect both matching binary fingerprints, the full hashes, and the walkthrough.
Try a small attempt limit at 24 bits to exercise the no-collision outcome
(a collision is still possible). Confirm the samples, prefix, controls, and
light/dark layouts remain usable. The backup demo recording is still pending.
