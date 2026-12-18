# NSE Stock Research — Revision 15 Final Documentary Handover

**Prepared for human review. No staging, commit, or push was performed.**

## 1. Project and audit status

This handover consolidates existing Revision 15 audit findings and registers.
It adds no new evidence and makes no defect closure or approval determination.
All Revision 15 contracts remain **PROPOSED — NOT APPROVED**.

The general documentary audit is **100% complete** and permanently stopped.
That completion denotes only completion of the general file-auditing activity;
it does not denote project completion, contract approval, test completion,
evidence sufficiency, or defect closure.

### Required status report

- **Overall NSE project progress:** 55% provisional.
- **Revision 15 reconciliation:** 46% provisional.
- **Audit Completion:** 100% — general file auditing stopped.
- **Approval readiness:** 0/10.
- **Contracts:** PROPOSED — NOT APPROVED.

## 2. Audit completion definition and permanent stopping rule

Audit Completion is the completion status of the general documentary file
audit, not a measure of project acceptance. Its 100% status is final for that
activity. Do not restart the general audit, repeat broad inventories, or
expand into another audit. This handover is a bounded documentary synthesis
from the existing completed work, not a renewed audit.

Any remaining evidence work is limited to specific, identified records in
the open registers. It must not be used to reopen general auditing or to
silently convert a missing-evidence status into a negative or positive claim.

## 3. Controlling defects and open test gaps

The corrected evidence sprint's
`revision_15_parallel_evidence_sprint_2026-12-17/FINAL_DEFECT_REGISTER.csv`
controls the 11 B4/XR findings summarized in
[the documentary technical defect register](audit/technical_defect_register.md).
All remain OPEN:

- **R15-B4-01:** no primary issuer/NSE notice establishing HDFCBANK's legal
  corporate-action type and terms.
- **R15-B4-05:** the 638-pair inventory was recovered from retained text, but
  no matching raw-source numeric-volume records were found in the scoped
  payload index; the original window mapping behind 723 occurrences is
  unavailable. The 723 occurrences remain **NOT INDEPENDENTLY REPRODUCED**.
- **R15-B4-07:** acquisition and publisher-authentication chains for target
  2022/2025 sources remain incomplete. The 2025-named file's recorded 2026
  Google Drive download is not evidence of a 2025 acquisition; a separate
  2026 NSE download is not evidence for those target files.
- **R15-B4-08:** there is no contemporaneous historical split execution
  record binding command/time and the input, generator, and assignment
  hashes.
- **R15-XR-01:** declared-size versus actual streaming-byte limit attribution
  is inconsistent across V1.1, V1.1.5.5, and V1.1.5.7.
- **R15-XR-02:** the BIN-16 matrix expects unknown extra-field IDs to be
  skipped, contrary to V1.1.5.6's allowlist and rejection rule.
- **R15-XR-03:** an older recovery table grants eligibility before required
  post-sync reopen and complete verification.
- **R15-XR-04:** historical PASS/FAIL/RESOLVED labels have no accepted,
  append-only status lineage and conflict with later open findings.
- **R15-XR-05:** original C-009 claims all 25 observations match OHLC/volume;
  retained rows show 25 OHLC matches, 20 volume matches, and five C-010
  volume overrides.
- **R15-XR-06:** local content, hashes, and browser events do not
  independently authenticate publisher origin.
- **R15-XR-07:** current artifact hashes, timestamps, and retrospective
  manifests do not establish historical execution.

The first-approval gate separately retains DEF-REC-01..07,
DEF-NEW-CSV-01, and DEF-NEW-TRACE-01 as open. Earlier reports label some
DEF-REC items RESOLVED or closed at design level. Preserve those reports as
historical scoped statements; do not interpret those labels as project
closure. The discrepancy itself remains part of XR-04.

Test traceability remains open. The 19-obligation/16-binary-rule matrices
and later candidate rows are design artifacts, not executed coverage. Batch
85's 646 candidate rows and 183 test-candidate classifications do not
establish a complete obligation count. Batch 86/88 records 42 candidate
edges, five asymmetric, and zero independently verified. The original 13
test gaps remain unrecovered and 0/13 dispositioned; the historical 394/404
queues are also unrecovered. These quantities arise from distinct registers
and are not additive or interchangeable. BIN-16 must be reconciled before
its expected behavior can be treated as approved.

## 4. Evidence recovery requirements

Only the following specific gaps are identified by the retained registers:

1. An authoritative issuer/NSE notice, or independently authenticated
   official copy, establishing the HDFCBANK legal event type, dates, ratio,
   and entitlement.
2. For B4-05, the original 20-session window-to-ticker/date mapping, if it
   survives in a specific retained Batch 5/6 source, and exact authoritative
   EQ/numeric-volume records for the 638 pairs. Do not reconstruct the mapping
   from quotas, endpoints, clean-v4 dates, or assumptions.
3. For B4-07/XR-06, per-file acquisition records tied to the relevant 2022
   and 2025 source bytes, or equivalent independent publisher authentication.
   Keep browser visits, download metadata, byte identity, and publisher
   authentication as distinct evidence classes.
4. For B4-08/XR-07, only a surviving contemporaneous record binding historical
   run time/command, V2 input hash, generator hash, and assignment output
   hash. A new run cannot establish the historical run.
5. For test gaps, the original gap/obligation records or an authorized
   explicit unrecoverability disposition; candidate rows cannot substitute.

“Not found” in a bounded search means not found in that identified scope; it
does not prove universal absence. Do not invent missing evidence or treat a
hash, timestamp, duplicate file, internal assertion, or browser record as
proof beyond its documented evidence class.

## 5. Authority decisions still required

The proposed DEC-01..DEC-08 decisions remain awaiting authorization:

- **DEC-01:** connection/read timeout and aggregate deadline values.
- **DEC-02:** HTTP/1.1 and ALPN policy.
- **DEC-03:** ZIP extra-field parsing policy.
- **DEC-04:** recovery after interrupted parent-directory `fsync`.
- **DEC-05:** registry and consumer eligibility boundary.
- **DEC-06:** retry policy.
- **DEC-07:** failed-attempt cleanup and quarantine policy.
- **DEC-08:** crash-test environment and fault-injection approach.

The baseline's authoritative source and complete amendment-precedence
selection also remain unapproved. No approver or authority is inferred by
this handover. The detailed register is
[the approval register](audit/approval_register.md).

## 6. Documentary corrections still required

The targeted feasibility report identifies documentary reconciliations
supported by existing sources, but the controlling findings remain OPEN
until an authorized status reconciliation records and reviews the corrections:

- **XR-01:** distinguish V1.1 Section 6.1 declared-size preflight from
  V1.1.5.5 Section 2 actual streaming counters and enforcement; correct the
  V1.1.5.7 attribution.
- **XR-02:** change BIN-16's expected result to rejection for every
  unsupported ID, even when its record length is structurally valid.
- **XR-03:** explicitly supersede early-eligibility rows; do not make a
  capture eligible until the durable registry is reopened and completely
  verified.
- **XR-04:** create an append-only, scoped status lineage preserving every
  historical verdict and identifying explicit supersession.
- **XR-05:** mark the all-volume-match C-009 statement as superseded and
  retain the corrected 25 OHLC / 20 volume / five override split, without
  closing source-authenticity findings.

No source contract is amended by this handover. No contradictory historical
report is overwritten or deleted.

## 7. Implementation authorization boundary

This work is documentary only. No implementation, tests, live NSE data
retrieval, network access, model training, dataset modification, backtest,
or Git history operation was performed. The open defects and gaps remain
explicit. **No implementation is authorized** by this handover. Any future
implementation or execution requires formal contract approval and separate
authorization; test and acceptance evidence must then be recorded against
the approved requirements.

## 8. Approval requirements and next-stage sequence

1. Human authority selects and approves the source baseline, amendment
   precedence, and DEC-01..DEC-08. Until then, proposal status remains
   unchanged.
2. Recover only the specific evidence listed above, or document an explicit
   evidence-based unrecoverability disposition. Do not restart broad auditing.
3. Reconcile XR-01..XR-05 and the historical status lineage in a controlled,
   append-only record, preserving all originals and their original labels.
4. Obtain independent review of the source baseline, obligation/gap
   dispositions, traceability, regression record, and proposed corrections.
5. Reassess all ten conjunctive first-approval criteria. Readiness remains
   0/10 until evidence supports passing each criterion; partial results do
   not constitute approval.
6. Only after formal approval and separate implementation authorization may
   implementation and offline test/fault-injection work begin. Record
   execution evidence and obtain review before any acceptance decision.

This sequence is a handover of existing gates, not an authorization to begin
the next stage.

## 9. Known contradictions and missing historical evidence

- Historical audit verdicts conflict: reports include PASS, PASS WITH
  CORRECTIONS, FAIL, and RESOLVED labels while later registers retain open
  findings. Their scope and maturity vary; no accepted status lineage exists.
- Baseline hash checks passed, but the authoritative baseline and complete
  precedence selection remain unapproved.
- The 17-to-20 numeric inventory reconciliation records three separately
  explained row additions; proposed thresholds remain unapproved.
- The BIN-16 expected-result matrix conflicts with the controlling V1.1.5.6
  allowlist.
- Earlier eligibility tables conflict with the V1.1.5.1 post-sync
  verification boundary.
- C-009's all-volume-match wording conflicts with its retained 25/20/5 rows.
- The original 13-gap list, historical 394/404 queues, complete
  atomic/unique obligation total, and original 20-session mappings remain
  unrecovered.
- Historical HDFCBANK legal-event documentation, complete 2022/2025
  acquisition/authentication chains, and a contemporaneous split-run record
  remain missing from the inspected evidence.

These are not closed by this documentary handover.

## 10. Documentary checkpoint scope and exclusions

The documentary checkpoint consists of the five populated files listed below
and this handover. It does not duplicate the hundreds of source artifacts;
the existing audit and evidence folders remain in place. Any future
human-prepared Git checkpoint should preserve those existing originals and
include only the selected documentary material, not silently rewrite
historical evidence.

Exclude implementation code, tests, Windows `Zone.Identifier` metadata, and
empty duplicate files from the documentary checkpoint. Do not include
generated or copied source-artifact bundles solely to assemble the handover.
No files were staged, committed, or pushed for this task.

## 11. Documentary files populated

- `docs/source_capture_review/revision_15/README.md`
- `docs/source_capture_review/audit/baseline_reconciliation.md`
- `docs/source_capture_review/audit/test_traceability_audit.md`
- `docs/source_capture_review/audit/technical_defect_register.md`
- `docs/source_capture_review/audit/approval_register.md`
- `docs/source_capture_review/REVISION_15_FINAL_HANDOVER.md`

Each requested empty documentary file was populated only from existing
completed audit work and registers. No file was left empty for lack of
supporting content.
