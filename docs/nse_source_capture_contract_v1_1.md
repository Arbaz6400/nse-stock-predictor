# NSE Source Capture Contract V1.1

**Status: PROPOSED — NOT APPROVED**
**Version:** 1.1
**Date:** 2026-12-11
**Supersedes for future review:** `docs/nse_source_capture_contract_v1_0.md`

---

## 1. Purpose

This contract defines a controlled, reproducible, prospective process for
capturing official NSE Capital Market daily UDiFF bhavcopy evidence.

The collector must preserve:

- The exact HTTP response representation body received after HTTP transfer
  framing has been removed.
- The exact extracted CSV member bytes.
- The source URL and complete validated redirect chain.
- HTTP response metadata required for audit.
- Retrieval start and completion timestamps.
- Pre-retrieval and post-retrieval clock evidence.
- A canonical receipt describing the capture.
- SHA-256 integrity information for all captured artifacts.

The purpose is to establish verifiable source evidence for future research.
It is not to establish historical publication or availability times for
previously downloaded files.

## 2. Scope and restrictions

### 2.1 In scope

The collector supports only:

- NSE India.
- Capital Market segment.
- Official UDiFF daily bhavcopy ZIP files.
- The five project tickers:
  - HDFCBANK
  - INFY
  - ITC
  - RELIANCE
  - TCS

Expected source URL pattern:

`https://nsearchives.nseindia.com/content/cm/BhavCopy_NSE_CM_0_0_0_YYYYMMDD_F_0000.csv.zip`

The requested date must be supplied explicitly.

### 2.2 Out of scope

The collector must not:

- Download historical backfill.
- Use Yahoo Finance or another market-data provider.
- Use legacy NSE bhavcopy formats.
- Capture derivatives or other exchange segments.
- Capture corporate-action files.
- Build features, labels, or training datasets.
- Create prediction observations or training evidence.
- Infer PRESENT or ABSENT from missing ticker rows.
- Modify existing raw, clean, processed, or research snapshot data.
- Train, evaluate, or deploy a model.
- Commit or push files to Git.
- Claim that retrieval completion proves first publication or first availability.

### 2.3 Approval boundary

This document is a proposed specification.

Its existence does not authorize implementation or live network retrieval.

Implementation requires explicit approval of this contract. Live capture
requires a separate explicit instruction from the user after implementation
and offline tests have been reviewed.

## 3. Collector and storage

Proposed collector:

`src/data/capture_nse_evidence_v1.py`

Evidence root:

`data/nse_source_evidence/v1/`

Each successful capture must use a unique UUIDv4:

`data/nse_source_evidence/v1/captures/YYYY-MM-DD_<capture_uuid>/`

The directory must contain exactly:

- `source.zip`
- `source.csv`
- `capture_receipt.json`
- `capture_receipt.sha256`

Failed attempts, if retained, must be stored separately under:

`data/nse_source_evidence/v1/failed_attempts/`

A failed attempt must never be represented as a successful capture.

The collector must not overwrite an existing capture directory or any
existing evidence artifact.

## 4. Capture lifecycle

The required sequence is:

1. Validate the requested date.
2. Construct the exact expected source URL.
3. Capture pre-retrieval clock evidence.
4. Record retrieval start timestamps.
5. Issue the HTTPS request using the transport rules in Section 5.
6. Validate every redirect.
7. Stream the complete response body to a staging file while hashing it.
8. Record retrieval completion timestamps only after the complete body has
   been received and the response stream has closed successfully.
9. Capture post-retrieval clock evidence.
10. Validate HTTP status and response metadata.
11. Validate ZIP structure and resource limits.
12. Extract only the expected CSV member.
13. Validate CSV encoding, structure, and applicable row semantics.
14. Calculate artifact sizes and SHA-256 hashes.
15. Construct the canonical receipt.
16. Write and verify the receipt checksum sidecar.
17. Atomically finalize the capture directory without replacing an existing
    directory.
18. Re-open the finalized directory and independently verify its artifacts.

Any failure must stop finalization. A partial or failed capture must not
receive a successful receipt.

## 5. HTTP and transport requirements

### 5.1 URL validation

The only permitted hostname is:

`nsearchives.nseindia.com`

Every requested, redirected, and final URL must satisfy all of these:

- Scheme is exactly `https`.
- Hostname is exactly `nsearchives.nseindia.com`.
- Port is absent or 443.
- No username or password.
- No query string.
- No fragment.
- Path exactly matches the expected date-specific ZIP path.
- No alternate hostname, IP address, or non-HTTPS destination.

The expected path is:

`/content/cm/BhavCopy_NSE_CM_0_0_0_YYYYMMDD_F_0000.csv.zip`

The date in the path must equal the requested trading date.

### 5.2 Redirect handling

Only these redirect status codes are permitted:

- 301
- 302
- 303
- 307
- 308

Maximum redirects: 3.

Every redirect target must independently pass URL validation.

The recorded redirect chain must be continuous:

- The first redirect's source URL equals `requested_url`.
- Each subsequent source URL equals the previous redirect's Location.
- The final response URL equals the last redirect target.
- If there are no redirects, `final_url` equals `requested_url`.

Reject:

- Redirect loops.
- Missing Location headers.
- Multiple or ambiguous Location values.
- Unsupported redirect status codes.
- Redirects to any unapproved URL.
- Redirect chains exceeding the limit.

Automatic redirect handling must not bypass these checks.

### 5.3 Request and response encoding

The request must include:

`Accept-Encoding: identity`

If a Content-Encoding response header is present, its value must be
`identity`.

Reject gzip, deflate, br, or any other content encoding.

The saved ZIP must contain the exact response representation body after
HTTP transfer framing has been removed. For example, HTTP chunk framing is
not part of the saved body.

Do not describe this artifact as a packet capture or TLS wire capture.

### 5.4 Timeouts and size limits

- Connection timeout: no greater than 10 seconds.
- Read timeout: no greater than 30 seconds.
- Maximum response body: 52,428,800 bytes (50 MiB).

The body must be streamed to disk and hashed incrementally. Do not load the
entire response body into memory.

If Content-Length is present:

- It must be a non-negative decimal integer.
- It must not exceed the configured response limit.
- The received body size must match the declared length when the transport
  provides a complete and reliable body.

Enforce the size limit while streaming, not only after download completion.

A response exceeding the limit must fail without successful finalization.

### 5.5 HTTP status and headers

Successful capture requires HTTP status 200.

Only explicitly allowlisted response headers may be recorded.

Header names must be normalized to lowercase.

Repeated values for an allowlisted header must be represented in received
order, joined with `", "`.

Reject invalid control characters.

Do not store arbitrary headers, cookies, authorization data, or secrets.

The collector must not store request credentials or browser session data.

## 6. ZIP validation and extraction

The downloaded file must be a valid ZIP archive.

The collector must validate the archive before extracting any content.

### 6.1 Resource limits

- Maximum ZIP members: 20.
- Maximum total declared uncompressed size: 262,144,000 bytes (250 MiB).
- Maximum selected CSV declared size: 262,144,000 bytes (250 MiB).
- Maximum compression ratio: 100:1.

The limits must be checked before extraction.

Reject negative, inconsistent, or otherwise invalid size metadata.

### 6.2 Member validation

The archive must contain exactly one member with the expected date-specific
CSV filename.

The expected filename is:

`BhavCopy_NSE_CM_0_0_0_YYYYMMDD_F_0000.csv`

Reject archives containing:

- No expected member.
- More than one expected member.
- Encrypted entries.
- Directory entries.
- Symbolic-link entries.
- Absolute paths.
- Drive-prefixed paths.
- Backslashes in member paths.
- Empty path components.
- `.` or `..` path components.
- Unsafe or ambiguous member names.

All archive member paths must be validated, not just the selected member.

Run CRC validation after checking resource limits.

Extract only the selected expected CSV member.

The actual extracted byte count must equal the member's declared uncompressed
size.

Do not extract arbitrary archive paths into the repository.

## 7. CSV validation

The selected CSV must be decoded as strict UTF-8.

Do not silently replace invalid bytes or normalize the original evidence file.

The saved `source.csv` must contain the exact extracted member bytes.

Parsing must use strict CSV handling.

Reject:

- Invalid UTF-8.
- Malformed CSV.
- Duplicate column names.
- Missing required columns.
- Inconsistent field counts.
- Invalid date values.
- Duplicate security keys.
- Invalid or ambiguous segment values.
- Invalid or ambiguous series values where applicable.

The required UDiFF columns must be explicitly fixed in the implementation
after inspecting an independently obtained official NSE sample.

The implementation must not guess column names or accept arbitrary
near-matches.

### 7.1 Date and segment checks

Validate `TradDt` and `BizDt` as valid ISO calendar dates.

`TradDt` must equal the requested trading date.

The expected segment value must be verified against an official NSE sample
and fixed in the implementation.

Do not assume an unverified `FinInstrmTp` value.

### 7.2 Project ticker semantics

Inspect rows for the five project tickers.

If a project ticker appears, its relevant security row must be unique and
must have the expected equity series `EQ`.

A missing project ticker row is not a capture failure by itself.

A missing row must not be interpreted as:

- ABSENT.
- Not listed.
- No trading.
- No market observation.
- A valid training exclusion.

The capture receipt records source-file integrity and retrieval facts.
Ticker-level session interpretation belongs to a separately approved
validation process.

## 8. Clock evidence

The collector must capture pre-retrieval and post-retrieval clock evidence.

Timezone:

`Asia/Kolkata`

Both clock snapshots must include the complete outputs and exit codes of:

- `timedatectl status`
- `timedatectl show-timesync --all`

Both commands must exit successfully.

### 8.1 Synchronization validation

The implementation must use an explicit, tested parser for the actual
command output.

The parser must establish:

- `System clock synchronized: yes`.
- `SystemNTP=yes`.
- The applicable time synchronization service is active.

Missing, contradictory, or unrecognized fields must cause failure.

Do not use generic substring matching as proof of synchronization.

Do not hardcode a particular NTP server or machine hostname.

Do not truncate command output.

Do not silently redact arbitrary command output. If a documented,
deterministic redaction rule becomes necessary, it must be specified and
tested before implementation.

### 8.2 Ordering

The pre-retrieval snapshot must complete before `started_at_utc`.

The post-retrieval snapshot must begin after `completed_at_utc`.

The receipt timestamps must use explicit UTC and Asia/Kolkata representations.

The collector must preserve enough precision to establish ordering.

Clock evidence supports the local system's reported synchronization state.
It does not independently prove the correctness of an external clock source.

If synchronization cannot be established, fail closed.

## 9. Receipt schema

The receipt must be canonical JSON using RFC 8785 JSON Canonicalization
Scheme.

Pinned dependency:

`rfc8785==0.1.4`

The implementation must use the pinned dependency and tests must verify
the exact canonical output bytes.

The receipt must use UTF-8.

Reject:

- Duplicate JSON keys.
- NaN.
- Infinity.
- Negative infinity.
- Unsupported JSON values.
- Non-string object keys.
- Invalid Unicode.
- Non-canonical serialization.

The receipt must contain exactly these top-level keys:

1. `schema_version`
2. `capture_id`
3. `trading_date`
4. `source_type`
5. `source`
6. `retrieval`
7. `http_response`
8. `artifacts`
9. `clock_evidence`
10. `availability_interpretation`

### 9.1 Schema version and identity

`schema_version` must equal `"1.1"`.

`capture_id` must be a valid UUIDv4.

`trading_date` must equal the explicitly requested date.

`source_type` must identify the official NSE Capital Market UDiFF daily
bhavcopy source.

### 9.2 Source object

The `source` object must contain exactly:

- `requested_url`
- `final_url`
- `redirect_history`

Each redirect record must contain exactly:

- `status_code`
- `url`
- `location`

The URLs must satisfy Section 5.

An empty redirect history is valid only when `final_url` equals
`requested_url`.

### 9.3 Retrieval object

The `retrieval` object must contain exactly:

- `started_at_utc`
- `started_at_ist`
- `completed_at_utc`
- `completed_at_ist`

Timestamps must be explicit timezone-aware ISO 8601 timestamps.

UTC timestamps must use UTC.

IST timestamps must use the explicit `+05:30` offset.

The start time must precede completion time.

Completion must represent completion of the full response body, not merely
receipt of response headers.

### 9.4 HTTP response object

The `http_response` object must contain exactly:

- `status_code`
- `headers`

`status_code` must equal 200.

`headers` may contain only the documented allowlisted response headers.

### 9.5 Artifacts object

The `artifacts` object must contain exactly:

- `zip`
- `csv`

Each artifact record must contain exactly:

- `relative_path`
- `size_bytes`
- `sha256`

The CSV record must additionally contain:

- `member_name`

Paths must be safe repository-relative paths.

Sizes must be non-negative integers within the configured limits.

SHA-256 values must be lowercase hexadecimal strings of exactly 64
characters.

The ZIP hash must match the exact saved response body.

The CSV hash must match the exact extracted member bytes.

### 9.6 Clock evidence object

The `clock_evidence` object must contain exactly:

- `timezone`
- `synchronization_required`
- `pre_retrieval`
- `post_retrieval`

`timezone` must equal `Asia/Kolkata`.

`synchronization_required` must be boolean `true`.

Each snapshot must contain the complete command evidence, including command
names, exit codes, and untruncated outputs.

The exact nested snapshot schema must be fixed in implementation and tested.

### 9.7 Availability interpretation

The value must explicitly state that the source was observed and retrieved
during this capture.

It must not claim:

- First publication time.
- First availability time.
- Historical availability.
- Historical observation availability.
- Market-open availability.
- That retrieval completion equals publication time.

The receipt must distinguish retrieval completion from source publication.

## 10. Receipt integrity and limitations

The receipt itself must not contain its own hash.

After writing the canonical receipt bytes, calculate SHA-256 over the exact
receipt bytes.

Write the lowercase hexadecimal digest followed by one LF character to:

`capture_receipt.sha256`

The collector must then:

1. Re-read the receipt bytes.
2. Verify that they are canonical.
3. Recalculate the receipt SHA-256.
4. Verify the sidecar contents exactly.
5. Re-open and re-hash `source.zip`.
6. Re-open and re-hash `source.csv`.
7. Verify the recorded sizes.

The receipt sidecar is stored beside the receipt. It is not an independent
trust anchor.

An attacker who can replace both files can replace the receipt and its
sidecar consistently.

Therefore, this design establishes internal checksum consistency, not
independent tamper-proof integrity.

The collector must print the receipt SHA-256 digest to the operator after
successful finalization.

External anchoring, such as a separately reviewed Git commit or an
independent append-only integrity register, is a separate operator action.

The collector must never automatically commit or push evidence.

## 11. Atomicity and immutability

All work must initially occur in a uniquely named staging directory under
the same filesystem as the final capture directory.

The staging directory must not be treated as a successful capture.

The final directory must be created using an atomic no-replace operation or
an equivalent operating-system mechanism whose no-replace behavior is
proven by tests.

A check-then-rename sequence alone is insufficient because another process
could create the destination between the check and rename.

If atomic no-replace behavior cannot be established on the target filesystem,
the collector must fail closed.

After finalization:

- Never overwrite a prior capture.
- Never replace a prior receipt.
- Never modify a prior ZIP.
- Never modify a prior CSV.
- Never delete or rewrite a previous capture.
- Never silently repair existing evidence.

The final directory must be reopened and verified after finalization.

File permissions must be restrictive enough to prevent accidental
modification by unrelated processes.

The collector must not write outside its explicitly approved evidence root,
except for temporary operating-system resources required by the runtime.

## 12. Failure handling

The collector must fail closed.

Failures include:

- Invalid requested date.
- Clock synchronization failure.
- Network failure.
- Timeout.
- TLS verification failure.
- Invalid URL.
- Invalid redirect.
- Unsupported status code.
- Response encoding failure.
- Response size limit exceeded.
- Content-Length mismatch.
- Invalid ZIP.
- ZIP resource limit exceeded.
- Unsafe ZIP member.
- CRC failure.
- Missing or duplicate expected CSV member.
- CSV decoding or parsing failure.
- Invalid receipt.
- Hash mismatch.
- Sidecar mismatch.
- Atomic finalization failure.
- Existing final capture directory.

A failure must not create a successful receipt.

By default, partial response bodies must not be retained.

If partial diagnostics are explicitly retained, they must be stored under
`failed_attempts`, clearly marked as incomplete, and never represented as
successful source evidence.

Failure diagnostics must not expose credentials, cookies, or secrets.

A failed attempt must not modify an existing successful capture.

## 13. Relationship to other project contracts

This contract governs only prospective capture of official NSE source files.

It does not replace or modify:

- Prediction Ledger Schema V1.0.
- Prediction Ledger Serialization Clarification V1.1.
- Availability Evidence Contract V1.0.
- NSE Session Evidence Register V1.0.
- Prospective Evaluation Protocol V1.

A successful source capture may later be referenced by a separately
validated session evidence register.

A capture receipt alone does not prove:

- That a ticker was present or absent.
- That the market session closed.
- That a label matured.
- That a source was available at a historical time.
- That a prediction observation was eligible for training.

Any such interpretation requires its own approved evidence and validation.

## 14. Offline test requirements

Before any live capture, the implementation must pass synthetic offline
tests.

Tests must not depend on live NSE availability.

### 14.1 URL and redirect tests

Test:

- Exact expected URL.
- Wrong hostname.
- HTTP instead of HTTPS.
- Unexpected port.
- Query or fragment.
- Username or password.
- Incorrect date in path.
- Valid redirect chain.
- Maximum redirect count.
- Redirect loop.
- Missing Location.
- Invalid redirect target.
- Unsupported redirect status.
- Incorrect final URL.

### 14.2 HTTP transport tests

Test:

- HTTP 200.
- Non-200 status.
- TLS verification failure.
- Connection timeout.
- Read timeout.
- Missing Content-Length.
- Invalid Content-Length.
- Content-Length mismatch.
- Exact response size boundary.
- Response exceeding size limit.
- Identity content encoding.
- Rejection of gzip, deflate, br, and unknown encodings.
- Streaming hash equals independent hash of saved bytes.
- No successful receipt for incomplete responses.

### 14.3 ZIP tests

Test:

- Valid archive.
- Invalid ZIP bytes.
- CRC failure.
- Missing expected CSV.
- Duplicate expected CSV.
- Multiple unrelated members within limits.
- Too many members.
- Total uncompressed size limit.
- Selected CSV size limit.
- Compression ratio limit.
- Encrypted entry.
- Directory entry.
- Symbolic link.
- Absolute path.
- Drive-prefixed path.
- Backslash path.
- Dot and dot-dot path components.
- Extracted size mismatch.
- Only the selected member is extracted.

### 14.4 CSV tests

Test:

- Valid UTF-8 CSV.
- Invalid UTF-8.
- Malformed CSV.
- Duplicate columns.
- Missing required columns.
- Inconsistent field counts.
- Invalid TradDt.
- Invalid BizDt.
- TradDt mismatch.
- Segment mismatch.
- Duplicate security keys.
- Valid project EQ rows.
- Missing project ticker row.
- Missing ticker is not converted into ABSENT.
- Unexpected series value.

The expected segment and security-type values must be based on an
independently inspected official NSE sample, not invented test assumptions.

### 14.5 Clock tests

Test:

- Valid synchronized output.
- Clock not synchronized.
- SystemNTP disabled.
- Service inactive.
- Non-zero command exit.
- Missing synchronization field.
- Contradictory values.
- Unknown output format.
- Pre-snapshot ordering.
- Post-snapshot ordering.
- No truncation of captured command output.

### 14.6 Receipt and integrity tests

Test:

- Exact top-level schema.
- Exact nested schemas.
- Unknown key rejection.
- Missing key rejection.
- Wrong schema version.
- Invalid timestamps.
- UTC/IST consistency.
- Canonical RFC 8785 bytes.
- Duplicate JSON key rejection.
- NaN and Infinity rejection.
- Artifact size mismatch.
- Artifact hash mismatch.
- Receipt hash sidecar mismatch.
- Receipt canonicalization mismatch.
- Re-read verification.

### 14.7 Atomicity and isolation tests

Test:

- Successful atomic finalization.
- Existing destination rejection.
- Concurrent attempts targeting the same destination.
- No replacement of existing files.
- Failure before finalization.
- Failure during finalization.
- Staging cleanup or isolation.
- No writes outside the evidence root.
- Re-verification after finalization.

### 14.8 Test constraints

All tests must use synthetic fixtures.

No test may require a live NSE download.

No test may modify existing source datasets.

No test may modify clean data, processed data, snapshots, or training
artifacts.

## 15. Implementation acceptance criteria

Implementation may be considered ready for review only when:

1. Every requirement in this contract has a corresponding test or an
   explicitly documented platform limitation.
2. All synthetic offline tests pass.
3. The full existing project test suite passes.
4. Existing data and feature-generation scripts remain unchanged.
5. No historical backfill has been performed.
6. No model training or prediction generation has occurred.
7. No live NSE retrieval has occurred during implementation testing.
8. A separate independent audit confirms the implementation matches this
   contract.
9. The collector has demonstrated no-overwrite behavior under concurrent
   tests.
10. The final implementation and test results are reviewed before any live
    capture is authorized.

Passing tests does not prove that a future model will be reliable.

## 16. Approval gate

This document remains:

**PROPOSED — NOT APPROVED**

No implementation or live retrieval is authorized by this document alone.

Approval requires the user to review the complete document and explicitly
approve V1.1.

Implementation authorization and live-capture authorization remain
separate decisions.

---

**End of NSE Source Capture Contract V1.1**
