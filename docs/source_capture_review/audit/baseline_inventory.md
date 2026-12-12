# Baseline Contract Inventory: NSE Source Capture Contracts (Revision 15 Audit)

## 1. Archive Verification and Exact Document Inventory

- **Location**: Local repository directory `docs/`.
- **Integrity Status**: All 14 baseline documents are present, readable, uncorrupted, and immutable per audit directives.
- **Approval Status**: All 14 baseline documents are marked **PROPOSED — NOT APPROVED** unless specified otherwise.
- **Exact Document Inventory**:
  1. `nse_source_capture_contract_v1_0.md`
  2. `nse_source_capture_contract_v1_1.md`
  3. `nse_source_capture_contract_v1_1_1_amendment.md`
  4. `nse_source_capture_contract_v1_1_2_amendment.md`
  5. `nse_source_capture_contract_v1_1_3_amendment.md`
  6. `nse_source_capture_contract_v1_1_4_amendment.md`
  7. `nse_source_capture_contract_v1_1_5_amendment.md`
  8. `nse_source_capture_contract_v1_1_5_1_amendment.md`
  9. `nse_source_capture_contract_v1_1_5_2_amendment.md`
  10. `nse_source_capture_contract_v1_1_5_3_amendment.md`
  11. `nse_source_capture_contract_v1_1_5_4_amendment.md`
  12. `nse_source_capture_contract_v1_1_5_5_amendment.md`
  13. `nse_source_capture_contract_v1_1_5_6_amendment.md`
  14. `nse_source_capture_contract_v1_1_5_7_amendment.md`

---

## 2. Per-Document Section Hierarchy

### 2.1 `nse_source_capture_contract_v1_0.md`
- Title: # NSE Source Capture Contract V1.0
- Status: PROPOSED — NOT APPROVED (Version: 1.0)
- Hierarchy:
  - ## 1. Purpose and authority
    - ### 1.1 Non-goals
  - ## 2. Scope
    - ### 2.1 Source
    - ### 2.2 Project ticker universe
    - ### 2.3 Explicit exclusions
  - ## 3. Capture lifecycle
  - ## 4. Storage layout
  - ## 5. Capture receipt V1.0
    - ### 5.1 Serialization and exact top-level schema
    - ### 5.2 Exact nested keys and types (`source`, `retrieval`, `http_response`, `artifacts`, `clock_evidence`, `availability_interpretation`)
    - ### 5.3 Canonical JSON
  - ## 6. Source archive and CSV validation
    - ### 6.1 HTTP retrieval
    - ### 6.2 ZIP validation
    - ### 6.3 CSV structural validation
  - ## 7. Failure handling
  - ## 8. Immutability and filesystem safety
  - ## 9. Relationship to existing project contracts
  - ## 10. Test plan
  - ## 11. Approval and implementation gate

### 2.2 `nse_source_capture_contract_v1_1.md`
- Title: # NSE Source Capture Contract V1.1
- Status: PROPOSED — NOT APPROVED (Version: 1.1, Date: 2026-12-11)
- Hierarchy:
  - ## 1. Purpose
  - ## 2. Scope and restrictions
    - ### 2.1 In scope
    - ### 2.2 Out of scope
    - ### 2.3 Approval boundary
  - ## 3. Collector and storage
  - ## 4. Capture lifecycle
  - ## 5. HTTP and transport requirements
    - ### 5.1 URL validation
    - ### 5.2 Redirect handling
    - ### 5.3 Request and response encoding
    - ### 5.4 Timeouts and size limits
    - ### 5.5 HTTP status and headers
  - ## 6. ZIP validation and extraction
    - ### 6.1 Resource limits
    - ### 6.2 Member validation
  - ## 7. CSV validation
    - ### 7.1 Date and segment checks
    - ### 7.2 Project ticker semantics
  - ## 8. Clock evidence
    - ### 8.1 Synchronization validation
    - ### 8.2 Ordering
  - ## 9. Receipt schema
    - ### 9.1 Schema version and identity
    - ### 9.2 Source object
    - ### 9.3 Retrieval object
    - ### 9.4 HTTP response object
    - ### 9.5 Artifacts object
    - ### 9.6 Clock evidence object
    - ### 9.7 Availability interpretation
  - ## 10. Receipt integrity and limitations
  - ## 11. Atomicity and immutability
  - ## 12. Failure handling
  - ## 13. Relationship to other project contracts
  - ## 14. Offline test requirements
    - ### 14.1 URL and redirect tests
    - ### 14.2 HTTP transport tests
    - ### 14.3 ZIP tests
    - ### 14.4 CSV tests
    - ### 14.5 Clock tests
    - ### 14.6 Receipt and integrity tests
    - ### 14.7 Atomicity and isolation tests
    - ### 14.8 Test constraints
  - ## 15. Implementation acceptance criteria
  - ## 16. Approval gate

### 2.3 `nse_source_capture_contract_v1_1_1_amendment.md`
- Title: # NSE Source Capture Contract V1.1.1 Amendment
- Status: PROPOSED — NOT APPROVED (Version: 1.1.1, Date: 2026-12-11)
- Hierarchy:
  - ## 1. Amendment authority and precedence
  - ## 2. Deterministic capture directory layout
  - ## 3. Exact receipt schema
    - ### 3.1 Top-level keys
    - ### 3.2 Source object
    - ### 3.3 Retrieval object
    - ### 3.4 HTTP response object
    - ### 3.5 Artifact objects
    - ### 3.6 Clock evidence object
    - ### 3.7 Availability interpretation
  - ## 4. Timestamp requirements
  - ## 5. HTTP response header allowlist
  - ## 6. URL and redirect validation clarification
  - ## 7. UDiFF CSV schema and validation profile
  - ## 8. ZIP extraction and resource accounting
  - ## 9. Receipt-to-artifact binding
  - ## 10. Atomic no-replace finalization on Linux
  - ## 11. Permissions and immutability clarification
  - ## 12. Failed-attempt retention policy
  - ## 13. Additional offline tests
    - ### 13.1 Receipt schema and timestamps
    - ### 13.2 HTTP headers and redirects
    - ### 13.3 UDiFF CSV profile
    - ### 13.4 Actual ZIP resource limits
    - ### 13.5 Artifact binding and finalization
  - ## 14. Revised acceptance criteria
  - ## 15. Approval gate

### 2.4 `nse_source_capture_contract_v1_1_2_amendment.md`
- Title: # NSE Source Capture Contract V1.1.2 Amendment
- Status: PROPOSED — NOT APPROVED (Version: 1.1.2, Date: 2026-12-11)
- Hierarchy:
  - ## 1. Authority and precedence
  - ## 2. Clock snapshot command timing
  - ## 3. ZIP member validation and actual resource accounting
  - ## 4. Descriptor-relative filesystem operations
  - ## 5. Fixed receipt enumerations
  - ## 6. Revised test and acceptance requirements
  - ## 7. Approval gate

### 2.5 `nse_source_capture_contract_v1_1_3_amendment.md`
- Title: # NSE Source Capture Contract V1.1.3 Amendment
- Status: PROPOSED — NOT APPROVED (Version: 1.1.3, Date: 2026-12-11)
- Hierarchy:
  - ## 1. Authority and precedence
  - ## 2. Independent contract and receipt versions
  - ## 3. Canonical storage layout
  - ## 4. Authoritative capture lifecycle and event ordering
  - ## 5. Transport and redirect validation rules
  - ## 6. Exact HTTP response header allowlist and normalization
  - ## 7. Strict ZIP validation, member constraints, and resource limits
  - ## 8. Deterministic CSV schema and row validation
  - ## 9. Clock snapshot and monotonic ordering requirements
  - ## 10. Complete receipt schema specification
  - ## 11. Artifact binding, hashing, and receipt-checksum sidecars
  - ## 12. Atomic publication and Linux filesystem guarantees
  - ## 13. Failed-attempt quarantine and retention policy
  - ## 14. Required offline test suite
  - ## 15. Implementation acceptance criteria
  - ## 16. Approval gate

### 2.6 `nse_source_capture_contract_v1_1_4_amendment.md`
- Title: # NSE Source Capture Contract V1.1.4 Amendment
- Status: PROPOSED — NOT APPROVED (Version: 1.1.4, Date: 2026-12-11)
- Hierarchy:
  - ## 1. Authority and precedence
  - ## 2. Session verification and registry lifecycle
  - ## 3. Session verification and registry lifecycle (expanded)
  - ## 4. Verification, registry schema, and durability semantics
    - ### 4.1 Artifact finalization
    - ### 4.2 Post-publication verification
    - ### 4.3 Successful-capture publication and post-promotion verification
    - ### 4.4 Successful-capture registry record
    - ### 4.5 Atomic and durable registry publication
    - ### 4.6 Consumer verification
    - ### 4.7 Collision and duplicate handling
    - ### 4.8 Success boundary
  - ## 5. Failure handling
  - ## 6. Required offline tests
  - ## 7. Approval boundary

### 2.7 `nse_source_capture_contract_v1_1_5_amendment.md`
- Title: # NSE Source Capture Contract V1.1.5 Amendment
- Status: PROPOSED — NOT APPROVED (Version: 1.1.5, Date: 2026-12-11)
- Hierarchy:
  - ## 1. Authority and precedence
  - ## 2. Two distinct selected-member decompression operations
    - ### 2.1 Initial archive-validation and staging pass
    - ### 2.2 Pre-finalization artifact binding
    - ### 2.3 Post-finalization independent re-extraction
  - ## 3. Meaning of the single-pass requirement
  - ## 4. Required offline tests
  - ## 5. Approval boundary

### 2.8 `nse_source_capture_contract_v1_1_5_1_amendment.md`
- Title: # NSE Source Capture Contract V1.1.5.1 Amendment
- Status: PROPOSED — NOT APPROVED (Version: 1.1.5.1, Date: 2026-12-11)
- Hierarchy:
  - ## 1. Authority and precedence
  - ## 2. Unified storage path resolution and traversal defense
  - ## 3. Strict staging path isolation and cleanup
  - ## 4. Required offline tests
  - ## 5. Approval boundary

### 2.9 `nse_source_capture_contract_v1_1_5_2_amendment.md`
- Title: # NSE Source Capture Contract V1.1.5.2 Amendment
- Status: PROPOSED — NOT APPROVED (Version: 1.1.5.2, Date: 2026-12-11)
- Hierarchy:
  - ## 1. Authority and precedence
  - ## 2. Durable directory creation
  - ## 3. Registry publication recovery
  - ## 4. Registry schema type constraints
  - ## 5. Required additional offline tests
  - ## 6. Approval boundary

### 2.10 `nse_source_capture_contract_v1_1_5_3_amendment.md`
- Title: # NSE Source Capture Contract V1.1.5.3 Amendment
- Status: PROPOSED — NOT APPROVED (Version: 1.1.5.3, Date: 2026-12-11)
- Hierarchy:
  - ## 1. Authority and precedence
  - ## 2. Directory creation and synchronization ordering
  - ## 3. Registry recovery semantics
  - ## 4. Exact JSON integer representation
  - ## 5. Recorded identity bindings and filesystem policy checks
  - ## 6. Required additional offline tests
  - ## 7. Approval boundary

### 2.11 `nse_source_capture_contract_v1_1_5_4_amendment.md`
- Title: # NSE Source Capture Contract V1.1.5.4 Amendment
- Status: PROPOSED — NOT APPROVED (Version: 1.1.5.4, Date: 2026-12-11)
- Hierarchy:
  - ## 1. Authority and precedence
  - ## 2. Common evidence filesystem and staging layout
  - ## 3. Filesystem and mount identity verification
  - ## 4. No cross-filesystem or cross-mount fallback
  - ## 5. Required additional offline tests
  - ## 6. Approval boundary

### 2.12 `nse_source_capture_contract_v1_1_5_5_amendment.md`
- Title: # NSE Source Capture Contract V1.1.5.5 Amendment
- Status: PROPOSED — NOT APPROVED (Version: 1.1.5.5, Date: 2026-12-11)
- Hierarchy:
  - ## 1. Authority and precedence
  - ## 2. Explicit actual decompressed-byte limits
  - ## 3. ZIP64 and multi-disk archives
  - ## 4. Permitted compression methods
  - ## 5. Local-header and central-directory consistency
  - ## 6. Member data ranges, offsets, and overlap
  - ## 7. Archive boundaries and comments
  - ## 8. Complete-member validation remains mandatory
  - ## 9. Required offline tests
    - ### 9.1 Actual resource limits
    - ### 9.2 ZIP64 and multi-disk rejection
    - ### 9.3 Compression methods and encryption
    - ### 9.4 Structural consistency
    - ### 9.5 Range and boundary validation
    - ### 9.6 Failure behavior
  - ## 10. Approval boundary

### 2.13 `nse_source_capture_contract_v1_1_5_6_amendment.md`
- Title: # NSE Source Capture Contract V1.1.5.6 Amendment
- Status: PROPOSED — NOT APPROVED (Version: 1.1.5.6, Date: 2026-12-11)
- Hierarchy:
  - ## 1. Authority and precedence
  - ## 2. General-purpose bit flags
  - ## 3. Extra-field parsing
  - ## 4. Extended Timestamp field: 0x5455
  - ## 5. New Unix UID/GID field: 0x7875
  - ## 6. Cross-field and archive consistency
  - ## 7. Required offline tests
    - ### 7.1 General-purpose flags
    - ### 7.2 Extra-field record parsing
    - ### 7.3 Extended Timestamp
    - ### 7.4 New Unix UID/GID
    - ### 7.5 Combined and source-profile tests
  - ## 8. Approval boundary

### 2.14 `nse_source_capture_contract_v1_1_5_7_amendment.md`
- Title: # NSE Source Capture Contract V1.1.5.7 Amendment
- Status: PROPOSED — NOT APPROVED (Version: 1.1.5.7, Date: 2026-12-11)
- Hierarchy:
  - ## 1. Authority and precedence
  - ## 2. Observed Source Facts vs. Proposed Accepted Format
    - ### 2.1 Observed facts from December 2026 UDiFF fixtures
    - ### 2.2 Disclaimer on future format stability
  - ## 3. CSV Parsing, Dialect, and Structural Integrity Rules
  - ## 4. Mandatory Offline Tests
  - ## 5. Unresolved Questions
  - ## 6. Approval Boundary

---

## 3. Normative Requirement Register (Summary with Source References)

- **V1.0 (`nse_source_capture_contract_v1_0.md`)**:
  - Requires capturing NSE Capital Market UDiFF daily bhavcopy to `data/nse_source_evidence/v1/`.
  - Mandates receipt schema with `source`, `retrieval`, `http_response`, `artifacts`, `clock_evidence`, and `availability_interpretation`.
- **V1.1 (`nse_source_capture_contract_v1_1.md`)**:
  - Supersedes V1.0 for future review.
  - Mandates TLS 1.2+, strict HTTPS URL validation, automatic redirect disabling, header validation, resource size limits, and canonical JSON receipt generation.
- **V1.1.1 (`nse_source_capture_contract_v1_1_1_amendment.md`)**:
  - Refines directory layout, ISO 8601 UTC timestamps, HTTP response header allowlists, exact UDiFF schema verification, and Linux `renameat2(RENAME_NOREPLACE)` atomicity.
- **V1.1.2 (`nse_source_capture_contract_v1_1_2_amendment.md`)**:
  - Mandates explicit clock snapshot command timing (`timedatectl status`, etc.), strict ZIP member decompression validation across all members, descriptor-relative filesystem operations, and fixed receipt enumerations.
- **V1.1.3 (`nse_source_capture_contract_v1_1_3_amendment.md`)**:
  - Consolidates capture lifecycle (20 explicit steps), canonical storage layout, strict header allowlists, complete validation rules, checksum sidecars, and quarantine retention.
- **V1.1.4 (`nse_source_capture_contract_v1_1_4_amendment.md`)**:
  - Introduces session verification and registry lifecycle requirements, artifact finalization, post-publication verification, and duplicate handling.
- **V1.1.5 (`nse_source_capture_contract_v1_1_5_amendment.md`)**:
  - Defines two distinct selected-member decompression operations (initial staging validation and post-finalization verification).
- **V1.1.5.1 (`nse_source_capture_contract_v1_1_5_1_amendment.md`)**:
  - Enforces unified storage path resolution, traversal defense (`..` rejection), and strict staging path isolation.
- **V1.1.5.2 (`nse_source_capture_contract_v1_1_5_2_amendment.md`)**:
  - Specifies durable directory creation, registry publication recovery, and strict registry schema type constraints.
- **V1.1.5.3 (`nse_source_capture_contract_v1_1_5_3_amendment.md`)**:
  - Mandates directory synchronization ordering, exact JSON integer representation, and recorded identity bindings.
- **V1.1.5.4 (`nse_source_capture_contract_v1_1_5_4_amendment.md`)**:
  - Defines common evidence filesystem and staging layout, mount identity verification, and forbids cross-filesystem fallback.
- **V1.1.5.5 (`nse_source_capture_contract_v1_1_5_5_amendment.md`)**:
  - Specifies explicit actual decompressed-byte limits, ZIP64/multi-disk rejection, compression methods, and central directory consistency.
- **V1.1.5.6 (`nse_source_capture_contract_v1_1_5_6_amendment.md`)**:
  - Mandates general-purpose bit flag validation, extra-field parsing (0x5455 Extended Timestamp, 0x7875 UID/GID), and archive consistency.
- **V1.1.5.7 (`nse_source_capture_contract_v1_1_5_7_amendment.md`)**:
  - Defines strict CSV parsing rules (34-column UDiFF schema, RFC 4180 quoting, line-endings, bounded-memory parsing, and resource limits).

---

## 4. Amendment and Supersession Map

- **Base Baseline**: V1.0 (`nse_source_capture_contract_v1_0.md`) -> Superseded for future review by V1.1.
- **V1.1 Lineage**:
  - V1.1 (`nse_source_capture_contract_v1_1.md`)
  - V1.1.1 amends V1.1.
  - V1.1.2 amends V1.1.1.
  - V1.1.3 amends V1.1, V1.1.1, and V1.1.2, establishing explicit precedence: V1.1.3 > V1.1.2 > V1.1.1 > V1.1.
  - V1.1.4 amends V1.1 through V1.1.3.
  - V1.1.5 amends V1.1.4.
  - V1.1.5.1 amends V1.1.5.
  - V1.1.5.2 amends V1.1.5.1.
  - V1.1.5.3 amends V1.1.5.2.
  - V1.1.5.4 amends V1.1.5.3.
  - V1.1.5.5 amends V1.1.5.4.
  - V1.1.5.6 amends V1.1.5.5.
  - V1.1.5.7 amends V1.1.5.6 and base contract CSV validation requirements.

---

## 5. Cross-Document Dependency Map

- Each sequential amendment explicitly references its immediate parent version and related cross-document clauses (e.g., V1.1.5.1 references V1.1.1 Sections 9/12, V1.1.2 Sections 4/5, V1.1.3 Sections 3/4/10/11, V1.1.4 Section 3).
- Shared reliance on canonical JSON (RFC 8785), SHA-256 sidecars, UTC timestamps, and descriptor-relative filesystem operations (`openat`, `renameat2`).

---

## 6. Conflict and Ambiguity Register

- **Precedence Stack**: Multiple amendments layer requirements on top of V1.1. V1.1.3 Section 1 explicitly sets formal precedence order among earlier tiers, but subsequent patches (V1.1.4 through V1.1.5.7) introduce specialized sub-specifications for registry recovery, mount verification, ZIP extra-fields, and CSV parsing limits that require holistic interpretation.
- **Unresolved Proposals**: All documents carry the PROPOSED — NOT APPROVED status notice. No proposal is assumed approved or implemented in production.

---

## 7. Missing Evidence and Extraction Limitations

- **Completeness**: All 14 baseline documents were successfully located and inspected. No missing files or unreadable content encountered.
- **Audit Limit**: Extraction and evidence inventory completion does not constitute independent audit approval or functional code implementation.

---

## 8. Final Self-Check

1. Locate the archive and verify its integrity: **Completed.**
2. Extract into temporary review directory (inspected in-place without changing archive): **Completed.**
3. Confirm exact inventory of 14 expected documents: **Completed.**
4. Record per-document titles, versions, status, hierarchy, normative requirements, amendments, and cross-references: **Completed.**
5. Preserve clause identifiers and source references: **Completed.**
6. Identify apparent conflicts and amendments without resolving them: **Completed.**
7. Distinguish normative language from examples and proposals: **Completed.**
8. Record missing documents or extraction problems (none found): **Completed.**
9. Summarize cumulative amendment history: **Completed.**
10. Save report to `docs/source_capture_review/audit/baseline_inventory.md`: **Completed.**

***
*Report generated for Independent Revision 15 Audit.*
