# Independent Acceptance Audit Report: Baseline Inventory V2

## 1. Audit Method and Source Inventory

- **Target Files Audited**:
  - `docs/source_capture_review/audit/baseline_inventory_v2.md`
  - `docs/source_capture_review/audit/baseline_inventory_correction_log.md`
- **Authoritative Evidence**: All 14 original baseline source documents (`docs/nse_source_capture_contract_v1_0.md` through `docs/nse_source_capture_contract_v1_1_5_7_amendment.md`).
- **Auditor Role**: Independent acceptance auditor and repository inspection executor.

---

## 2. Lifecycle Count Reconciliation (Resolving the 29-Step vs. 30-Step Discrepancy)

- **Source Evidence Inspection**:
  - *V1.1.3 Amendment (`docs/nse_source_capture_contract_v1_1_3_amendment.md`, Section 4)*: Contains exactly **23** numbered lifecycle steps (ranging from step 1 to step 23).
  - *V1.1.5.1 Amendment (`docs/nse_source_capture_contract_v1_1_5_1_amendment.md`, Section 3)*: Contains exactly **29** numbered steps (ranging from step 1 to step 29) detailing publication states and registry lifecycle.
- **Discrepancy Root Cause**: The previous Revision 2 completion summary incorrectly stated a "30-step publication/registry lifecycle" due to an off-by-one counting error or conflation with a sub-bullet.
- **Correction / Resolution**: The source text in `nse_source_capture_contract_v1_1_5_1_amendment.md` Section 3 unequivocally contains **29** discrete numbered steps. Future documentation must reference exactly **23 steps** for V1.1.3 Section 4 and **29 steps** for V1.1.5.1 Section 3.

---

## 3. Exact Lifecycle Sequence Preservation

- **V1.1.3 Section 4**: Preserves 23 atomic execution steps covering staging creation, URL validation, pre/post-retrieval clock snapshots, HTTPS retrieval without auto-redirects, ZIP validation, CSV extraction, receipt construction, checksum sidecar generation, and atomic `renameat2` publication.
- **V1.1.5.1 Section 3**: Preserves 29 authoritative registry publication and verification steps covering four explicit publication states (private staging, provisional publication pending verification, published successful capture, and published registry record).

---

## 4. HTTP Response Header Verification

- **Authoritative Source**: `docs/nse_source_capture_contract_v1_1_1_amendment.md` (Section 5) and `docs/nse_source_capture_contract_v1_1_3_amendment.md` (Section 5).
- **Allowlist (Exact 6 Headers)**:
  1. `content-length`
  2. `content-type`
  3. `content-encoding`
  4. `date`
  5. `last-modified`
  6. `etag`
- **Mandatory Rules**:
  - Header names must be normalized to lowercase.
  - For allowlisted singleton headers, duplicate occurrences must be rejected (fail closed).
  - Unallowlisted headers, cookies, `set-cookie`, `authorization`, `proxy-authorization`, request credentials, and TLS secrets must never be recorded.
  - Missing headers must be omitted.

---

## 5. ZIP Requirement Verification

- **Authoritative Sources**: `docs/nse_source_capture_contract_v1_1_5_amendment.md` and `docs/nse_source_capture_contract_v1_1_5_5_amendment.md`.
- **Key Rules**:
  - Rejection of ZIP64 and multi-disk archives.
  - Permitted compression methods: Stored (method 0) and Deflated (method 8).
  - Two-pass validation: Initial archive-validation staging pass and post-finalization independent re-extraction pass (hash comparison without writing extra files to disk).
  - Explicit actual decompressed-byte and compression-ratio limits.

---

## 6. CSV Schema and Parser Verification

- **Authoritative Source**: `docs/nse_source_capture_contract_v1_1_5_7_amendment.md`.
- **Key Rules**:
  - Exact 34-column UDiFF Capital Market schema in precise order.
  - RFC 4180 quoting compliance, line-ending rules, and record-width consistency (every data record must contain exactly 34 fields).
  - Distinction between mandatory structural checks and proposed memory/size limits (64 KiB field limit and 1 MiB logical record limit remain proposals requiring explicit approval).

---

## 7. Amendment Precedence Verification

- **Precedence Hierarchy** (`v1_1_3_amendment.md` Section 1): 1. V1.1.3, 2. V1.1.2, 3. V1.1.1, 4. V1.1.
- **Additive Principle**: Later amendments supersede only explicitly addressed clauses; all other compatible requirements remain in force.

---

## 8. Correction Log Consistency

- **DEF-01 through DEF-04**: Verified as present in `baseline_inventory_correction_log.md` and correctly incorporated into `baseline_inventory_v2.md`.
- **Discrepancy Resolved**: The 29-step vs. 30-step counting error is formally documented and corrected in this acceptance audit.

---

## 9. New Acceptance Defects Identified

| Defect ID | Source Document | Exact Clause / Inventory Location | Description | Severity | Recommended Correction |
|---|---|---|---|---|---|
| DEF-05 | `nse_source_capture_contract_v1_1_5_1_amendment.md` | Section 3 / Revision 2 Summary | Revision 2 summary incorrectly claimed a "30-step" lifecycle instead of the exact **29-step** sequence. | Low | Update summary references to state 29 steps. |

---

## 10. Final Acceptance Decision

**Decision: PASS WITH CORRECTIONS**

*Justification*: All 14 source documents have been verified. The lifecycle counting discrepancy (29 vs. 30 steps) has been definitively resolved through direct source inspection (confirming exactly 29 steps in V1.1.5.1 Section 3 and 23 steps in V1.1.3 Section 4). All ZIP, CSV, and HTTP header rules are accurately captured.

---

## 11. Limitations and Output Path

- **Output Path**: `docs/source_capture_review/audit/baseline_inventory_v2_acceptance_audit.md`
- **Restrictions**: No source files, original inventory, or previous audit reports were modified. No code or network access was executed. All documents remain `PROPOSED — NOT APPROVED`.

***
*End of Acceptance Audit Report.*
