# Revision 15 baseline reconciliation

**Disposition: OPEN — baseline authority and precedence are not approved.**
This is a documentary summary of completed reconciliation work. It does not
amend the source contracts or approve the reconstructed Revision 15 proposal.

## Source baseline

The prior audit records identify 14 baseline source documents, from V1.0
through V1.1.5.7:

1. `docs/nse_source_capture_contract_v1_0.md`
2. `docs/nse_source_capture_contract_v1_1.md`
3. `docs/nse_source_capture_contract_v1_1_1_amendment.md`
4. `docs/nse_source_capture_contract_v1_1_2_amendment.md`
5. `docs/nse_source_capture_contract_v1_1_3_amendment.md`
6. `docs/nse_source_capture_contract_v1_1_4_amendment.md`
7. `docs/nse_source_capture_contract_v1_1_5_amendment.md`
8. `docs/nse_source_capture_contract_v1_1_5_1_amendment.md`
9. `docs/nse_source_capture_contract_v1_1_5_2_amendment.md`
10. `docs/nse_source_capture_contract_v1_1_5_3_amendment.md`
11. `docs/nse_source_capture_contract_v1_1_5_4_amendment.md`
12. `docs/nse_source_capture_contract_v1_1_5_5_amendment.md`
13. `docs/nse_source_capture_contract_v1_1_5_6_amendment.md`
14. `docs/nse_source_capture_contract_v1_1_5_7_amendment.md`

Batch 88 reports that exact hashes for all 14 baseline sources were
rechecked. This establishes local artifact identity for that validation; it
does **not** establish an approved authority source or a complete, approved
precedence selection. The first-approval readiness record classifies that
criterion as **PARTIAL**.

The final design-level reconciliation maps 19 normative obligations
(REQ-01 through REQ-18 and TC-FS-03) across this baseline. Separately, Batch 88
records a 646-row candidate population for V1.1.5.1 through V1.1.5.7 and
explicitly warns that candidate counts do not establish atomicity, semantic
completeness, or a historical obligation total. These counts describe
different registers and must not be combined or treated as approved coverage.

## Numeric inventory reconciliation

The recorded correction from the historical 17-row numeric inventory to the
20-row inventory is:

- split the combined ZIP uncompressed-size entry into member and aggregate
  entries (+1);
- split the chunk-extension entry into per-chunk and aggregate entries (+1);
- make the already discussed Phase 1 aggregate deadline its own row (+1).

Thus 17 + 1 + 1 + 1 = 20. This is a reconciliation of inventory presentation,
not approval of any proposed parameter. The recorded values remain subject to
the decision and approval requirements in the source documents.

## Source attribution and unresolved reconciliation

**R15-XR-01 remains OPEN.** V1.1 Section 6.1 supplies declared-size preflight
limits. V1.1.5.5 Section 2 separately supplies actual decompressed-byte limits,
streaming counters, and enforcement requirements. V1.1.5.7 Section 3 item 9
attributes both declared and actual selected-CSV bounds to V1.1 Section 6.1.
The source-to-claim attribution requires a controlled documentary correction.
No implementation or runtime enforcement is established by this comparison.

Other source/design contradictions remain open in
[the technical defect register](technical_defect_register.md), including the
BIN-16 unknown extra-field interpretation (XR-02), capture eligibility before
post-sync verification (XR-03), historical status lineage (XR-04), and the
C-009/C-010 volume statement (XR-05).

## Controlling references

- `docs/source_capture_review/audit/revision_15_final_numeric_and_traceability_reconciliation.md`
- `docs/source_capture_review/audit/revision_15_final_evidence_closure_audit.md`
- `revision_15_first_approval_gate_2026-12-15/BATCH_54_BASELINE_SOURCE_AUTHORITY_INVENTORY.csv`
- `revision_15_first_approval_gate_2026-12-15/BATCH_88_APPROVAL_READINESS.csv`
- `revision_15_first_approval_gate_2026-12-15/BATCH_88_VALIDATION_REPORT.md`

Historical reports and their verdicts are preserved as written. A report-level
PASS or a scoped RESOLVED label is not baseline approval, implementation
evidence, or Revision 15 acceptance.