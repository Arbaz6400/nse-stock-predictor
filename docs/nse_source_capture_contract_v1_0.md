# NSE Source Capture Contract V1.0

**Status: PROPOSED — NOT APPROVED**  
**Version:** 1.0  
**Purpose:** Prospective preservation of official NSE Capital Market UDiFF daily bhavcopy source evidence  
**Proposed implementation:** `src/data/capture_nse_evidence_v1.py`  
**Proposed storage root:** `data/nse_source_evidence/v1/`

---

## 1. Purpose and authority

This document specifies a proposed, prospective-only process for acquiring and preserving official National Stock Exchange of India (NSE) Capital Market UDiFF daily bhavcopy ZIP files and evidence about their retrieval.

It is a design contract only. It does not authorize implementation, live downloads, historical backfill, training, prediction generation, or changes to existing data.

The process is intended to preserve:
- the exact HTTP response body containing the source ZIP;
- the extracted source CSV member;
- a canonical capture receipt linking the source artifacts to the retrieval event; and
- supporting evidence about the local system clock around retrieval.

A capture establishes what the collector received and when the collector recorded receiving it, subject to the limitations in this contract. It does not by itself establish that the date was an NSE trading session, that a particular security was eligible for a verified observation, or that the source was first published at the retrieval time.

### 1.1 Non-goals

The process must not:
- create or amend the NSE session register;
- create availability-evidence records for training observations;
- declare a ticker observation PRESENT or ABSENT;
- calculate features, labels, returns, or targets;
- train, evaluate, or generate predictions from a model;
- backfill historical availability timestamps;
- download or use Yahoo Finance data;
- support legacy NSE bhavcopy formats in V1;
- invoke cloud services or hosted processing services; or
- modify historical market data, training data, prospective features, or existing NSE bhavcopy archives.

## 2. Scope

### 2.1 Source

V1 supports only the official NSE Capital Market UDiFF daily bhavcopy ZIP source.

The expected archive URL pattern is:

`https://nsearchives.nseindia.com/content/cm/BhavCopy_NSE_CM_0_0_0_YYYYMMDD_F_0000.csv.zip`

The exact URL for a requested date must be constructed from the requested trading date and checked against the expected official HTTPS host and path pattern before retrieval. Redirects, if any, must remain on HTTPS and on an explicitly permitted NSE host. The implementation must not follow a redirect to an arbitrary host.

The collector must not silently substitute another NSE endpoint, an unofficial mirror, or a cached local file.

### 2.2 Project ticker universe

The five project tickers are:
- `HDFCBANK`
- `INFY`
- `ITC`
- `RELIANCE`
- `TCS`

The collector may validate the structural presence and uniqueness of these ticker rows in the extracted file as a basic file-quality check. Such a check is not a determination that the date was a trading session or that the ticker observation is independently verified.

### 2.3 Explicit exclusions

Legacy CM bhavcopy CSV/ZIP formats, Yahoo Finance, other exchanges and segments, derivatives, corporate-action files, and historical source acquisition are outside V1 scope.

## 3. Capture lifecycle

A successful capture consists of one immutable capture directory containing:
1. the original ZIP response body, saved without modification;
2. the single expected CSV member extracted from that ZIP;
3. a canonical JSON receipt; and
4. clock evidence captured before and after the HTTP retrieval.

The capture process must:
1. validate the requested date and construct the expected source URL;
2. confirm that the local clock is synchronized before retrieval;
3. record the retrieval-start timestamp and pre-retrieval clock evidence;
4. retrieve the response over HTTPS with certificate verification enabled;
5. record the retrieval-completion timestamp and post-retrieval clock evidence immediately after the response body is fully received;
6. validate the HTTP response and archive;
7. preserve the original ZIP response bytes exactly;
8. verify ZIP integrity and identify exactly one expected CSV member;
9. extract that member without transforming its bytes;
10. validate the CSV structure and required columns;
11. calculate exact byte sizes and SHA-256 hashes;
12. write the canonical receipt; and
13. finalize the capture without overwriting any existing artifact.

The implementation must use a temporary staging directory on the same filesystem as the final storage root. A capture is not successful until all artifacts are written, verified, and atomically moved into a previously unused final capture directory. On failure, no final capture directory may be presented as complete. Any retained failed-attempt diagnostics must be clearly separated from successful captures and must not be mistaken for a valid receipt.

## 4. Storage layout

Proposed layout:

```text
data/
└── nse_source_evidence/
    └── v1/
        ├── captures/
        │   └── YYYY-MM-DD_<capture_uuid>/
        │       ├── source.zip
        │       ├── source.csv
        │       └── capture_receipt.json
        └── failed_attempts/
            └── <attempt_uuid>/
                └── failure_record.json
```

The `failed_attempts/` directory is optional. If implemented, failure records must not use the successful receipt schema or imply that a source was captured successfully.

All paths recorded in a receipt must be repository-root-relative, use forward slashes, contain no `.` or `..` path components, and resolve within the repository root. Absolute paths, drive-letter paths, home-directory paths, and symlink escapes are prohibited.

The receipt must reference the two artifact paths relative to the repository root, for example:

- `data/nse_source_evidence/v1/captures/YYYY-MM-DD_<capture_uuid>/source.zip`
- `data/nse_source_evidence/v1/captures/YYYY-MM-DD_<capture_uuid>/source.csv`

The capture UUID must be a UUID version 4. A destination directory must be unique and must not already exist. Existing captures must never be reused or overwritten.

## 5. Capture receipt V1.0

### 5.1 Serialization and exact top-level schema

The receipt is one JSON object with exactly these top-level keys:

```json
{
  "schema_version": "1.0",
  "capture_id": "UUID4",
  "trading_date": "YYYY-MM-DD",
  "source_type": "NSE_CM_UDIFF_DAILY_BHAVCOPY",
  "source": {},
  "retrieval": {},
  "http_response": {},
  "artifacts": {},
  "clock_evidence": {},
  "availability_interpretation": {}
}
```

No additional top-level keys are permitted in V1.0. All keys and nested keys are case-sensitive. Unknown keys must be rejected by a conforming validator.

### 5.2 Exact nested keys and types

#### `source`

Exactly these keys:

| Key | Type | Requirement |
|---|---|---|
| `requested_url` | string | Absolute HTTPS URL matching the approved NSE UDiFF URL pattern for `trading_date`. |
| `final_url` | string | Absolute HTTPS URL after redirects; host must be permitted. |
| `redirect_history` | array of objects | Ordered redirect chain. Empty when no redirect occurred. |

Each `redirect_history` object has exactly:
- `status_code`: integer HTTP redirect status;
- `url`: string absolute HTTPS URL for that redirect response;
- `location`: string absolute HTTPS URL for the next destination.

Credentials, user-info components, fragments, and non-HTTPS URLs are prohibited in all recorded URLs.

#### `retrieval`

Exactly these keys:

| Key | Type | Requirement |
|---|---|---|
| `started_at_utc` | string | ISO 8601 timestamp with explicit `+00:00` offset. |
| `started_at_ist` | string | Same instant with explicit `+05:30` offset. |
| `completed_at_utc` | string | ISO 8601 timestamp with explicit `+00:00` offset. |
| `completed_at_ist` | string | Same instant with explicit `+05:30` offset. |

Timestamps must include seconds and may include fractional seconds. The paired UTC and IST timestamps must represent the same instants. `completed_at` must not precede `started_at`.

`completed_at` is recorded only after the complete HTTP response body has been received. The implementation must not substitute the time at which the CSV was extracted, the receipt was written, or the process was started.

#### `http_response`

Exactly these keys:

| Key | Type | Requirement |
|---|---|---|
| `status_code` | integer | Successful response status; V1 success requires HTTP 200. |
| `headers` | object | Allowlisted response headers only. |

The header object may contain only these lower-case keys, each with a string value when present:

- `content-type`
- `content-length`
- `date`
- `last-modified`
- `etag`
- `content-encoding`
- `cache-control`
- `expires`
- `server`

Missing allowlisted headers are omitted. Header names must be normalized to lower case. Header values must be preserved as received after safe text decoding and must not be used as executable instructions.

The following must never be stored: `set-cookie`, `cookie`, `authorization`, `proxy-authorization`, request authentication material, API keys, credentials, or arbitrary unallowlisted headers. Request headers, including the user-agent, are not part of the receipt in V1.0.

`date` and `last-modified` are source-response metadata only. They are not proof of original publication time, first availability, or historical availability.

#### `artifacts`

Exactly these keys:

| Key | Type | Requirement |
|---|---|---|
| `zip` | object | Metadata for the exact original HTTP response body. |
| `csv` | object | Metadata for the exact extracted ZIP member. |

`zip` has exactly:
- `relative_path`: repository-root-relative safe path string;
- `size_bytes`: non-negative integer;
- `sha256`: 64-character lower-case hexadecimal SHA-256 digest.

`csv` has exactly:
- `relative_path`: repository-root-relative safe path string;
- `size_bytes`: non-negative integer;
- `sha256`: 64-character lower-case hexadecimal SHA-256 digest;
- `zip_member_name`: exact member name as stored in the ZIP central directory.

The ZIP file must contain the original response bytes exactly. The CSV file must contain the exact uncompressed bytes of the selected member; newline conversion, text decoding/re-encoding, column rewriting, sorting, normalization, or other transformation is prohibited.

`zip_member_name` must be a safe relative member path. Absolute paths, drive-letter paths, backslashes used as path separators, `.` or `..` components, and directory traversal are prohibited. The member must be a regular file and must not be a directory or symbolic link.

#### `clock_evidence`

Exactly these keys:

| Key | Type | Requirement |
|---|---|---|
| `timezone` | string | Literal `Asia/Kolkata`. |
| `synchronization_required` | boolean | Must be `true`. |
| `pre_retrieval` | object | Clock evidence captured before the request. |
| `post_retrieval` | object | Clock evidence captured immediately after response-body receipt. |
| `interpretation` | string | Required fixed limitation statement. |

Each pre/post object has exactly:
- `captured_at_utc`: ISO 8601 timestamp with explicit `+00:00` offset;
- `captured_at_ist`: ISO 8601 timestamp with explicit `+05:30` offset;
- `timedatectl_status_exit_code`: integer;
- `timedatectl_status_output`: string containing complete command output;
- `timedatectl_show_timesync_exit_code`: integer;
- `timedatectl_show_timesync_output`: string containing complete command output.

Both commands must complete successfully. The parsed status must indicate `System clock synchronized: yes`, and the time synchronization service must be active. The collector must fail closed if these requirements cannot be established. Command output must be captured as text without truncation. Secrets, if unexpectedly present in command output, must be redacted before storage; redaction must be explicit and must not remove the synchronization fields needed for validation.

The `interpretation` value must be exactly:

`Clock synchronization snapshots are supporting evidence only; they are not cryptographic proof of wall-clock accuracy or of source publication time.`

The collector must not claim that NTP status proves a cryptographically trusted timestamp. The clock evidence is supporting context for the recorded retrieval timestamps.

#### `availability_interpretation`

Exactly these keys:

| Key | Type | Requirement |
|---|---|---|
| `observed_available_at_utc` | string | Exact same instant as `retrieval.completed_at_utc`, explicit `+00:00`. |
| `observed_available_at_ist` | string | Exact same instant as `retrieval.completed_at_ist`, explicit `+05:30`. |
| `basis` | string | Required fixed interpretation. |

The `basis` value must be exactly:

`Observed by this collector no later than retrieval completion; not asserted to be the original NSE publication time or first-availability time.`

No field in V1.0 may be named or interpreted as `published_at`, `first_published_at`, or historical `available_at`.

### 5.3 Canonical JSON

The receipt must be serialized using RFC 8785 JSON Canonicalization Scheme (JCS), using the repository-pinned `rfc8785==0.1.4` dependency and existing ledger JSON conventions.

Requirements:
- UTF-8 encoding, no byte-order mark;
- RFC 8785 canonical serialization;
- no insignificant whitespace or trailing newline;
- duplicate object keys rejected;
- non-finite numbers (`NaN`, positive infinity, negative infinity) rejected;
- object keys must be strings;
- timestamps, paths, hashes, URLs, and other identifiers are strings;
- `size_bytes`, HTTP status codes, and process exit codes are JSON integers within the safe integer range;
- booleans are JSON booleans, not strings or integers;
- no implicit type coercion or silent normalization;
- the exact canonical bytes are written to `capture_receipt.json`.

A receipt validator must parse strictly, re-canonicalize the parsed object, and require byte-for-byte equality with the stored receipt. The SHA-256 of each artifact is calculated over the exact stored bytes. The receipt does not hash itself in V1.0; its own integrity may be established by a separately maintained package manifest in a later version, not by changing this schema silently.

## 6. Source archive and CSV validation

### 6.1 HTTP retrieval

- HTTPS is mandatory.
- TLS certificate verification must remain enabled; disabling verification is prohibited.
- V1 success requires HTTP status 200.
- Redirects must be recorded in order and remain on HTTPS and on the permitted NSE host allowlist.
- A response from an unexpected host, an unexpected final URL, or an unsupported status is a failure.
- A response body must be treated as untrusted input.
- The collector must impose documented finite connection and read timeouts and a maximum response size to avoid indefinite hangs or unbounded downloads.
- The complete response body must be received before `completed_at` is recorded.
- The response body must be preserved before archive extraction or any other transformation.

### 6.2 ZIP validation

- The original response body must be written exactly to `source.zip`.
- The ZIP central directory must be readable.
- `ZipFile.testzip()` or an equivalent full CRC validation must complete without reporting a corrupt member.
- Exactly one regular-file member must match the expected date-specific UDiFF filename:
  `BhavCopy_NSE_CM_0_0_0_YYYYMMDD_F_0000.csv`
- The archive must not contain multiple matching members.
- The matching member must not be encrypted, a directory, a symbolic link, or a path traversal entry.
- The extracted CSV bytes must be written without modification.
- ZIP size, member uncompressed size, and compression ratio must be checked against documented limits before extraction to mitigate ZIP bombs.

### 6.3 CSV structural validation

The extracted CSV must be readable using strict CSV parsing and UTF-8 decoding according to the source format. The implementation must validate:
- the expected UDiFF header and required columns;
- consistent field counts for every parsed record;
- non-empty data records;
- valid ISO trading-date values in `TradDt`, consistent with the requested date;
- non-empty `TckrSymb` and `SctySrs` fields;
- no duplicate `(TckrSymb, SctySrs)` keys;
- no malformed quoting or invalid CSV records; and
- the five project tickers, where present, have at most one row each and use the expected `EQ` series.

The required UDiFF columns include at least:
`TradDt`, `BizDt`, `Sgmt`, `FinInstrmTp`, `TckrSymb`, `SctySrs`, `OpnPric`, `HghPric`, `LwPric`, `ClsPric`, and `TtlTradgVol`.

The exact required-column set must be fixed in the implementation and tested. Additional columns may be allowed to preserve compatibility with NSE adding fields, but missing required columns must fail validation.

This is structural validation only. It does not independently verify prices, volumes, corporate actions, the exchange calendar, source publication time, or whether a ticker should have traded on that date.

## 7. Failure handling

The collector must fail closed. It must not create a successful capture receipt for a failed attempt.

| Failure condition | Required behavior |
|---|---|
| Clock synchronization unavailable, inactive, or reports unsynchronized | Abort before retrieval; do not create a successful capture. |
| Clock evidence command fails or required fields cannot be parsed | Abort; do not infer synchronization. |
| Invalid date or date-specific URL | Reject before network access. |
| Non-HTTPS URL, invalid TLS certificate, unexpected redirect host | Abort retrieval. |
| Connection failure, timeout, incomplete body, or size limit exceeded | Abort; no successful capture. |
| HTTP status other than 200 | Abort; do not interpret an error page as a ZIP. |
| Missing or invalid ZIP central directory | Abort. |
| ZIP CRC failure | Abort. |
| Zero or multiple expected CSV members | Abort. |
| Unsafe ZIP member path, encrypted member, directory, or symlink | Abort. |
| CSV decoding, parsing, header, row-width, date, or duplicate-key failure | Abort. |
| Existing capture destination or artifact path | Abort; never overwrite or reuse. |
| Hash or byte-size mismatch after writing | Abort and mark attempt failed. |
| Canonical receipt serialization or round-trip validation failure | Abort; no successful capture. |
| Repository-root path containment failure | Abort. |
| Unexpected exception | Abort safely; do not publish a partial successful capture. |

Failure diagnostics must not contain credentials, cookies, or unrestricted HTTP headers. If failed attempts are retained, they must be stored separately from successful captures and clearly marked as failures.

## 8. Immutability and filesystem safety

- Capture IDs are UUID4 values.
- A capture directory is created only if it does not already exist.
- The collector must not overwrite existing files, including through atomic replacement.
- Temporary files must be created within a private staging directory and finalized atomically.
- The final directory must be verified not to exist immediately before finalization; a race or collision is a hard failure.
- All receipt paths must be safe repository-relative paths and must resolve within the repository root.
- Symlinks in any path component are prohibited for capture output and referenced artifacts.
- Artifact hashes and sizes must be recomputed from the finalized files and compared with the receipt before the capture is reported successful.
- The collector must not alter, move, rename, or delete pre-existing files.
- No automatic cleanup may delete earlier captures.
- A later correction must create a new capture with a new UUID; it must not revise the old receipt or artifacts.
- Filesystem permissions should restrict unintended modification where supported, but permissions alone do not provide cryptographic immutability.

## 9. Relationship to existing project contracts

This proposed capture contract is subordinate to, and does not amend:
- `docs/availability_evidence_contract_v1_0.md`;
- `docs/nse_session_evidence_register_v1_0.md`;
- `docs/prediction_ledger_schema_v1.md`;
- `docs/prediction_ledger_serialization_clarification_v1_1.md`; or
- `docs/prospective_evaluation_protocol_v1.md`.

A future integration may reference a successful capture as source evidence only after the applicable session-register and availability-evidence requirements are independently satisfied. A capture receipt alone must not be accepted as proof of a session close, a ticker's PRESENT status, a verified label, or historical availability.

The proposed collector must not modify:
- `src/data/prepare_volume_audit_batch.py`;
- `src/data/prepare_jump_audit_batch.py`;
- `src/features/build_prospective_features_v1.py`;
- existing `data/nse_bhavcopy/` contents;
- `data/clean_v4/`;
- `data/processed_v1/` or `data/processed_v2/`;
- `data/prospective_v1/`;
- any training, evaluation, or prediction artifacts.

## 10. Test plan

No implementation or test execution is authorized by this design document. A future implementation must include automated tests for at least the following cases.

| Test area | Required test cases |
|---|---|
| Successful capture | Valid HTTPS response, valid ZIP, exactly one expected CSV, valid required columns, receipt and artifacts finalized. |
| Source URL | Correct date-specific URL; reject malformed date, wrong host, HTTP URL, unexpected path, credential-bearing URL. |
| HTTP response | HTTP 200 success; reject 3xx not safely followed, 4xx, 5xx, unexpected content, timeout, connection reset, incomplete body, oversized response. |
| Redirects | Record ordered redirect chain; reject non-HTTPS redirect and non-allowlisted host. |
| Response headers | Preserve only allowlisted headers; normalize names; omit missing headers; ensure cookies and authorization material never appear in receipt. |
| ZIP integrity | Valid archive; truncated ZIP; invalid central directory; CRC failure; encrypted member; directory or symlink member; path traversal; oversized member; excessive compression ratio. |
| Expected member | Exactly one expected date-specific member; reject no match, duplicate match, wrong date, unexpected member path. |
| CSV schema | Required columns present; required column missing; malformed quoting; invalid UTF-8; inconsistent row widths; empty file; invalid date; wrong `TradDt`; duplicate keys; malformed ticker/series fields. |
| Project tickers | No duplicate project-ticker rows; EQ series validation; do not infer ABSENT or trading-session status from missing rows. |
| Timestamps | UTC/IST offsets explicit; paired timestamps represent same instant; completion not before start; observed availability equals completion; no naive timestamps; no `Z` where explicit `+00:00` is required. |
| Clock evidence | Both commands succeed; synchronized and active status accepted; unsynchronized, inactive, missing command, non-zero exit, malformed output, or missing snapshots rejected. |
| Hashes and sizes | ZIP and CSV SHA-256 and byte sizes match exact stored bytes; altered byte, truncated file, or incorrect receipt hash rejected. |
| Canonical JSON | Exact RFC 8785 bytes; duplicate keys rejected; non-finite numbers rejected; unknown/missing keys rejected; non-canonical whitespace or key order rejected by validator. |
| Duplicate captures | Existing UUID directory, existing destination, and concurrent destination collision all fail without overwriting existing content. |
| Path safety | Absolute path, `..`, backslash traversal, symlink escape, and path outside repository root rejected. |
| Immutability | Existing capture bytes remain unchanged after a later capture; failed attempt cannot appear as successful; no automatic deletion or replacement. |
| Scope isolation | Tests assert no writes to existing NSE archive, clean data, processed data, prospective features, training data, or prediction artifacts. |
| Failure atomicity | Injected failures at each stage leave no finalized successful capture directory. |

Tests must use synthetic HTTP responses and synthetic ZIP/CSV fixtures. Unit and integration tests must not require live NSE network access. A separate explicitly invoked manual smoke test may be considered later, but it must not be part of the default test suite.

## 11. Approval and implementation gate

This document remains **PROPOSED — NOT APPROVED** until the user explicitly approves the complete contract.

After approval, implementation must be a separate change and must:
1. add the collector without altering existing source acquisition or feature-generation scripts;
2. add an independent receipt validator;
3. add synthetic tests covering the test plan;
4. prove path isolation and no-overwrite behavior;
5. demonstrate that the existing ledger contracts remain unchanged; and
6. pass the complete project test suite.

Approval of this document does not authorize a live download. Live capture requires a separate explicit user instruction after implementation and tests have been reviewed.
