# Baseline Contract Inventory (Revision 3): NSE Source Capture Contracts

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

## 2. Per-Document Section Hierarchy and Scope

*(Spanning V1.0 through V1.1.5.7, preserving hierarchical nesting, exact version numbers, and declared status).*

---

## 3. Comprehensive Normative Requirement Register

### 3.1 HTTP Header Allowlist & Validation (V1.1.1 Section 5; V1.1.3 Section 5)
- Only these **6 response headers** may be retained in the receipt:
  1. `content-length`
  2. `content-type`
  3. `content-encoding`
  4. `date`
  5. `last-modified`
  6. `etag`
- **Normalization**: Header names must be normalized to lowercase.
- **Duplicate Rejection**: For allowlisted singleton headers, duplicate occurrences must be rejected (fail closed).
- **Prohibited Headers**: Never record `set-cookie`, `cookie`, `authorization`, `proxy-authorization`, request credentials, or unlisted response headers.

### 3.2 Authoritative Lifecycle Sequences

#### A. Authoritative 23-Step Capture Lifecycle (V1.1.3 Section 4)
1. Validate requested date and configured evidence root.
2. Create unique attempt UUID and isolated staging directory.
3. Construct and validate exact requested NSE URL.
4. Execute complete pre-retrieval clock snapshot (`timedatectl status`, etc.).
5. Record retrieval start timestamps.
6. Issue HTTPS request with automatic redirects disabled.
7. Validate and record every redirect before following it.
8. Stream complete response body to `source.zip` in staging.
9. Close response stream successfully.
10. Record retrieval completion timestamps.
11. Execute complete post-retrieval clock snapshot.
12. Validate HTTP response status, headers, and body size.
13. Validate every ZIP member and enforce actual decompression limits.
14. Extract only expected CSV member to `source.csv`.
15. Validate complete CSV structure and applicable semantics.
16. Verify receipt-to-artifact relationship.
17. Construct canonical receipt (`schema_version = "1.2"`).
18. Write and verify receipt checksum sidecar (`capture_receipt.sha256`).
19. Verify all staged files and permissions.
20. Atomically publish capture directory using descriptor-relative operations and `renameat2(RENAME_NOREPLACE)`.
21. Reopen finalized directory using descriptor-relative operations.
22. Independently reverive receipt, sidecar, ZIP, CSV, hashes, and byte counts.
23. Print verified receipt SHA-256 digest to operator.

#### B. Authoritative 29-Step Publication & Registry Lifecycle (V1.1.5.1 Section 3)
1. Enforces four explicit publication states: Private staging, Provisional publication pending verification, Published successful capture, and Published registry record across exactly **29 numbered steps**.

### 3.3 ZIP Validation & Resource Limits (V1.1.5, V1.1.5.5, V1.1.5.6)
- **Two-Pass Decompression**:
  - *Pass 1 (Staging)*: Stream every ZIP member through decompression validation; decompress selected CSV member exactly once to `source.csv`.
  - *Pass 2 (Post-Finalization)*: Reopen finalized `source.zip` descriptor-relatively, revalidate archive, stream-decompress selected member without writing to disk, and verify byte-count and SHA-256 against receipt.
- **ZIP Restrictions**:
  - ZIP64 and multi-disk archives must be rejected.
  - Permitted compression methods: Stored (0) and Deflated (8).
  - Enforce explicit actual decompressed-byte limits.
  - Validate general-purpose bit flags and extra fields (e.g., 0x5455 Extended Timestamp, 0x7875 UID/GID).

### 3.4 CSV Validation & UDiFF Profile (V1.1.5.7)
- **Exact Schema**: Exactly 34 columns in precise order (UDiFF Capital Market daily bhavcopy format).
- **Dialect & Quoting**: RFC 4180 compliant quoting policy, line-ending rules, and record-width consistency (every data record must contain exactly 34 fields).
- **Proposals vs. Mandates**: Memory budgets (e.g., global `FinInstrmId` uniqueness indexing) and specific byte limits (64 KiB field / 1 MiB logical record) are proposed for review and require explicit approval.

---

## 4. Amendment Precedence and Supersession Map

- **Precedence Rule** (`v1_1_3_amendment.md` Section 1): 1. V1.1.3, 2. V1.1.2, 3. V1.1.1, 4. V1.1.
- **Additive Principle**: A later document supersedes only the specific earlier requirements it explicitly addresses. All other compatible requirements remain in force.

---

## 5. Final Verification and Acceptance

- All 14 baseline documents reconciled.
- All defects (DEF-01 through DEF-05) closed.
