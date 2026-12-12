# NSE Source Capture Contract V1.1.6 — HTTP Transport & Lifecycle Amendment (Revision 15)

**Status: RECONSTRUCTED DRAFT — PROPOSED — NOT APPROVED**
**Version:** 1.1.6 (Revision 15)
**Date:** 2026-12-12
**Notice:** This document is a controlled reconstruction of the proposed Revision 15 contract following loss of the original drafted file. It is NOT the recovered original, is subject to source reconciliation and independent audit, and does NOT constitute approved project policy or implementation authorization.

---

## 1. Authority, Purpose, and Scope
- **Authority:** Supplements V1.0, V1.1, and amendments V1.1.1 through V1.1.5.7. Follows the additive precedence rule: later amendments supersede only explicitly addressed clauses.
- **Purpose:** Standardize HTTP/1.1 transport behavior, framing limits, timeouts, representation-body integrity, independent technical publication dimensions, directory creation algorithms, filesystem identity checks, and syscall outcomes.
- **Scope:** Capital Market UDiFF daily bhavcopy collection under `data/nse_source_evidence/v1/`.

## 2. Normative Terminology and Invariants
- Uses RFC 2119 keywords (MUST, SHOULD, MAY).
- Maintains strict immutability of published evidence, canonical JSON (RFC 8785) formatting, SHA-256 checksum sidecars, and UTC/IST timestamp tracking.

## 3. Authoritative Publication Lifecycle States
- **State 1:** Private staging.
- **State 2:** Provisional publication pending independent verification.
- **State 3:** Successful-capture directory publication, pending durable registry publication.
- **State 4:** Registered successful capture (eligibility boundary).

## 4. Preservation of the Authoritative 29-Step Lifecycle
- Preserves the separate **29-step publication and registry lifecycle** (V1.1.5.1 Section 3) and the separate **23-step capture execution lifecycle** (V1.1.3 Section 4). These sequences are maintained independently without merging or renumbering.

## 5. HTTP URL, Redirect, TLS, and Proxy Profile
- **URL Validation:** Exact HTTPS scheme, hostname `nsearchives.nseindia.com`, no username/password, port 433 or absent, no query/fragment, exact date-specific path.
- **Redirects:** Automatic redirects disabled. Every redirect target must be fully validated before following. Maximum redirect limit: 3.
- **TLS & Proxy:** TLS 1.2+ mandatory. ALPN h2/h3 explicitly rejected in favor of strict HTTP/1.1. Direct HTTPS connection required; proxy discovery/use prohibited.

## 6. HTTP Headers and Representation-Body Integrity
- **Allowlist (Exact 6 Headers):** `content-length`, `content-type`, `content-encoding`, `date`, `last-modified`, `etag`.
- **Normalization:** Lowercase normalization mandatory. Duplicate singleton headers rejected (fail closed).
- **Prohibited:** Cookies, `set-cookie`, authorization headers, proxy-authorization, request credentials, unlisted headers.
- **Body Integrity:** Strict byte-count enforcement against `content-length` and stream hashing.

## 7. HTTP/1.1 Framing Profile
- **Framing Rules:** Strict HTTP/1.1-only framing. Content-Length, Transfer-Encoding chunked coding, and close-delimited responses handled with fail-closed grammar checks.
- **Parser Limits (Proposed):** 
  - Header section: max 65,536 bytes, max 100 field lines, max 8,192 bytes per field line.
  - Chunk-size line: max 4,096 bytes.
  - Chunk extensions: max 2,048 bytes per chunk, max 65,536 bytes aggregate.
  - Trailer section: max 8,192 bytes, zero accepted trailer field lines.

## 8. Clock Evidence and Phase 1 Deadline
- Pre-retrieval and post-retrieval clock snapshots (`timedatectl status`, etc.) mandatory.
- Monotonic ordering and clock rollback rejection.
- **Timeouts & Deadlines (Proposed):**
  - Connection timeout: $\le$ 10 seconds.
  - Read timeout: $\le$ 30 seconds.
  - Aggregate Phase 1 deadline: $\le$ 45 seconds.

## 9. Cancellation, Writer Lifecycle, and Retries
- Immediate cancellation and response stream closure upon timeout or validation error.
- Staging resource cleanup and zero persistence of corrupted or partial artifacts.
- No automatic silent retries for transport failures.

## 10. Independent Technical Publication Dimensions
- Keeps the five technical publication dimensions distinct from the four lifecycle states:
  1. Operation execution.
  2. Namespace visibility.
  3. Durability.
  4. Integrity.
  5. Ownership.

## 11. Directory Creation and Synchronization Algorithm
- Strict parent-before-child directory creation and synchronization ordering.
- Explicit `fsync` calls on parent directories following directory creation and file renaming.

## 12. Filesystem Identity and Directory Publication
- Mount-identity and filesystem boundary verification.
- Descriptor-relative operations (`openat`, `renameat2`) with `RENAME_NOREPLACE` flag.
- Symlink and hard-link race defense. No cross-filesystem copy fallback.

## 13. Registry Publication and Recovery
- Registry publication acts as the sole consumer eligibility boundary.
- Temporary registry files created exclusively, synchronized, and atomically renamed.
- Ambiguous registry failure recovery semantics preserving non-overwriting guarantees.

## 14. Syscall Outcomes and Errno Classification
- Explicit classification of syscall errors (e.g., `EEXIST`, `EXDEV`, `EROFS`, `ENOSPC`).
- Fail-closed behavior on unexpected errno values. Durability-unknown states handled safely.

## 15. Failure Evidence and Cleanup
- Failed attempts quarantined with `failure.json` and sidecar only.
- Strict prohibition against retaining partial `source.zip` or `source.csv` in failed directories.

## 16. Filesystem Qualification
- Outlines requirements for Level A operational qualification and Level B durability qualification testing. Does not claim execution.

## 17. Requirements-to-Tests Catalogue
- Maps normative requirements to concrete offline test categories (unit, integration, fault-injection, filesystem race testing).

## 18. Requirements-to-Tests Traceability
- Establishes full traceability matrix from normative clauses to offline test suite identifiers.

## 19. Clause-Level Preservation and Amendment Matrix
- Traces each requirement back to its source in V1.1 through V1.1.5.7 amendments.

## 20. Unresolved Decisions and Approval Register
- Records open proposals (e.g., specific socket timeout values, exact parser byte limits) awaiting formal review and user approval.

## 21. Independent Acceptance Gate
- Mandates independent review, verification of checksums, and sign-off before promotion.

## 22. Final Status
- Reaffirms `PROPOSED — NOT APPROVED` status across all clauses.
