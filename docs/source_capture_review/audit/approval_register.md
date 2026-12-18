# Revision 15 approval register

**Approval readiness: 0/10.**
**Contract status: PROPOSED — NOT APPROVED.**
No authority decision, formal sign-off, implementation authorization, or
acceptance is inferred by this register.

## First-approval readiness criteria

The following statuses are those recorded in
`revision_15_first_approval_gate_2026-12-15/BATCH_88_APPROVAL_READINESS.csv`.
All ten criteria are conjunctive; the register records none as passed.

| # | Criterion | Recorded status | Unresolved requirement |
|---|---|---|---|
| 1 | Authoritative source baseline identifiable and reproducible | PARTIAL | Exact-hash copies exist; approved authority and complete precedence selection do not. |
| 2 | In-scope normative requirements accounted for/dispositioned | OPEN | Candidate inventories exist; semantic completeness and independent review remain open. |
| 3 | All source test obligations accounted for | BLOCKED | Historical source queues are missing; atomic/unique obligation total is not established. |
| 4 | Requirement-to-test traceability independently checked | OPEN | Candidate links remain unverified; five asymmetric edges and no independently verified edges are recorded. |
| 5 | Contradictions resolved or explicit owner decisions prepared | OPEN | The owner decision sheet is not approved; source and trace contradictions remain. |
| 6 | Seven historical defects have evidence-based dispositions | OPEN | DEF-REC-01..07 remain open in the first-approval register. |
| 7 | Original thirteen test gaps dispositioned | BLOCKED | The original gap list/IDs are unrecovered; 0/13 are dispositioned. |
| 8 | No material prior finding silently dropped | PARTIAL | Prior rows are carried forward, but independent review remains outstanding. |
| 9 | Remaining limitations visible in approval brief | PARTIAL | The checkpoint summarizes limitations; owner decision and independent review remain. |
| 10 | Independent regression audit passes | NOT STARTED | The internal regression ledger is not an independent audit. |

## Authority decisions still required

The reconstructed proposal's decision register identifies DEC-01 through
DEC-08 as unresolved and requiring authorized decisions:

| ID | Decision area | Recorded proposal / safe default while unresolved |
|---|---|---|
| DEC-01 | Connection/read timeouts and aggregate deadline | Proposed thresholds are at most 10s / 30s / 45s; profiling and approval remain outstanding. |
| DEC-02 | HTTP/1.1 and ALPN policy | Strict HTTP/1.1; fail closed on unsupported negotiation. |
| DEC-03 | ZIP extra-field parsing | Strict parsing; only the specified `0x5455` and `0x7875` fields are allowed by V1.1.5.6. |
| DEC-04 | Interrupted parent-directory `fsync` | Classify durability as UNKNOWN and quarantine; no success claim before verification. |
| DEC-05 | Consumer eligibility boundary | A valid durable registry record and required verification are mandatory; directory presence alone is insufficient. |
| DEC-06 | Retry policy | Fail closed; automated retries are not authorized by the recorded baseline. |
| DEC-07 | Failed-attempt cleanup | Conservative quarantine, preserving failure evidence. |
| DEC-08 | Crash-test environment | Deterministic syscall fault injection is the proposed approach; approval and execution evidence remain outstanding. |

The authoritative baseline and amendment precedence also require explicit
approval. No authority or approver is named here because the retained records
do not establish one.

## Approval requirements and sequence

1. Preserve the current proposed status while an authorized owner decides the
   baseline, precedence, DEC-01..08, and unresolved contradictions.
2. Recover only specifically identified missing evidence or record an explicit
   unrecoverability disposition. Keep all four B4 findings and seven XR
   findings open until their evidence-based conditions are satisfied.
3. Reconcile the historical PASS/FAIL/RESOLVED lineage without deleting or
   rewriting prior reports; obtain independent review of the corrected
   traceability and regression evidence.
4. Reassess all ten first-approval criteria. Do not proceed on a partial score.
5. Only after formal approval and separate implementation authorization may
   implementation and the required offline test/fault-injection work begin.
   Execution results must be recorded and reviewed before any acceptance
   decision.

No step in this document is itself approval or authorization. Existing
`PROPOSED — NOT APPROVED` notices and open statuses remain controlling.