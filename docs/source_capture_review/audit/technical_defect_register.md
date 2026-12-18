# Revision 15 technical defect register

**Controlling disposition: 11 findings OPEN.** The four B4 findings and seven
cross-workstream XR findings below are transcribed in substance from
`revision_15_parallel_evidence_sprint_2026-12-17/FINAL_DEFECT_REGISTER.csv`.
Evidence summaries do not close findings. Do not infer missing evidence or
merge separately tracked findings.

## B4 evidence defects

| ID | Status | Evidence retained | Open condition |
|---|---|---|---|
| R15-B4-01 | OPEN | Local 2.0x share-unit relationship; audit and event-register hashes reconciled. | An authoritative primary notice must establish legal event type, announcement and record dates, effective date, ratio, and entitlement. Numerical evidence does not distinguish a bonus issue from a split. |
| R15-B4-05 | OPEN | A 638-pair inventory was recovered from retained Batch 5 text. Sixty-two distinct local CSV payloads were searched with zero matching missing-pair EQ/numeric-volume records; 38 other local observations were deduplicated from 46 locations. | Raw source observations for the 638 pairs and the original 20-session mapping behind the 723 reported occurrences remain absent. The 723 occurrences are **NOT INDEPENDENTLY REPRODUCED**. |
| R15-B4-07 | OPEN | The retained 2022 CSV/ZIP are internally byte-consistent. An inspected Edge record documents a 2026 Google Drive download of a 2025-named CSV; a separate record concerns a 2026 NSE download. | Per-file acquisition provenance and independent publisher authentication for target 2022/2025 sources remain unsatisfied. Browser metadata, local hashes, and file consistency are not publisher authentication. |
| R15-B4-08 | OPEN | Current hashes for the V2 input, generator, and assignment were recomputed; retrospective manifests, editor history, and timestamps establish identity/co-versioning only. | No contemporaneous record links command/time and all three hashes. A new generator run cannot prove the historical run. |

## Cross-workstream defects

| ID | Status | Controlling issue | Open condition |
|---|---|---|---|
| R15-XR-01 | OPEN | V1.1 declared-size preflight limits, V1.1.5.5 actual streaming-byte limits, and V1.1.5.7 item 9 attribution are conflated. | Correct and reconcile source-to-claim attribution; do not claim runtime enforcement. |
| R15-XR-02 | OPEN | V1.1.5.6 permits only extra-field IDs `0x5455` and `0x7875` and rejects unknown/unsupported IDs; a test matrix expects unknown IDs to be skipped. | Correct the matrix and reconcile dependent reports; parser behavior remains unverified. |
| R15-XR-03 | OPEN | Earlier tables grant eligibility before the required post-sync reopen and complete verification. | Reconcile the state tables: remain NOT ELIGIBLE until valid registry publication, reopen, and complete verification. |
| R15-XR-04 | OPEN | Historical reports contain PASS/RESOLVED labels alongside later open findings and direct source contradictions. | Establish an append-only status lineage with report scope, maturity, and explicit supersession. Preserve all historical labels. |
| R15-XR-05 | OPEN | Original C-009 says 25 observations match OHLC and volume; retained rows show 25 OHLC matches, 20 volume matches, and five overrides under C-010. | Mark the old all-volume-match statement superseded and reconcile current claims. Keep publisher authenticity separate. |
| R15-XR-06 | OPEN | Local NSE-shaped content, browser events, hashes, and byte matches establish identity/local consistency only. | Obtain independently authenticated publisher evidence bound to relevant source bytes. |
| R15-XR-07 | OPEN | Current hashes, timestamps, editor history, and retrospective manifests do not establish execution. | A surviving contemporaneous record must bind run time/command, V2 input hash, generator hash, and assignment output hash. Do not rerun to recreate history. |

## Separate historical defect namespace

The first-approval gate and Batch 88 also retain **DEF-REC-01 through
DEF-REC-07**, **DEF-NEW-CSV-01**, and **DEF-NEW-TRACE-01** as open findings.
Some earlier closure reports call DEF-REC findings RESOLVED or closed at
design level. Those scoped historical labels conflict with later open
readiness findings and are not silently superseded here. XR-04 remains open
until an authorized status lineage reconciles them. The B4/XR identifiers
above are a separate register and are not replacements for those findings.

## Controlling references

- `revision_15_parallel_evidence_sprint_2026-12-17/FINAL_DEFECT_REGISTER.csv`
- `revision_15_parallel_evidence_sprint_2026-12-17/REVISION_15_PARALLEL_SPRINT_FINAL_REPORT.md`
- `revision_15_targeted_closure_feasibility_2026-12-17/R15_CLOSURE_FEASIBILITY_MATRIX.csv`
- `revision_15_targeted_closure_feasibility_2026-12-17/R15_HISTORICAL_EVIDENCE_LIMITATIONS.md`
- `revision_15_first_approval_gate_2026-12-15/BATCH_88_VALIDATION_REPORT.md`

This register is a documentary index only. It does not change controlling
registers, close a defect, or authorize source recovery or implementation.