# NSE Source Capture Contract V1.1.1 Amendment

**Status: PROPOSED — NOT APPROVED**
**Version:** 1.1.1
**Date:** 2026-12-11
**Amends:** `docs/nse_source_capture_contract_v1_1.md`
**Purpose:** Resolve specification gaps identified during the V1.1 review.

---

## 1. Amendment authority and precedence

This document is an amendment proposal. It does not independently authorize
implementation, network access, or live NSE retrieval.

If approved, this amendment and V1.1 must be read together. Where a
requirement in this amendment conflicts with V1.1, this amendment takes
precedence for that requirement only.

Requirements in V1.1 not changed by this amendment remain in force.

V1.0 and all other approved project contracts remain unchanged.

## 2. Deterministic capture directory layout

The collector must receive one explicitly configured evidence root.

For a requested trading date `YYYY-MM-DD` and generated UUIDv4
`<capture_id>`, the final capture directory must be:

`<evidence_root>/YYYY-MM-DD/<capture_id>/`

The directory must contain exactly these four files:

1. `source.zip`
2. `source.csv`
3. `capture_receipt.json`
4. `capture_receipt.sha256`

No additional file or subdirectory is permitted in a successful capture.

The receipt artifact paths must be exactly:

- ZIP: `source.zip`
- CSV: `source.csv`

These paths are relative to the capture directory, not the repository root.

The collector must reject:
- Absolute paths.
- Parent-directory components.
- Empty path components.
- Backslash separators.
- Symbolic links.
- Hard-linked artifact files where link count is not exactly one.
- Unexpected files or directories in the final capture directory.

The evidence root itself must be resolved and validated before collection.
The collector must not follow a symbolic link when creating or accessing
the evidence root, date directory, staging directory, or final directory.

All staging and final directories must reside on the same filesystem.

## 3. Exact receipt schema

V1.1 Section 9.6 leaves the nested clock snapshot schema to implementation.
This amendment fixes that schema.

The receipt must contain exactly the top-level and nested keys specified
below. Unknown keys and missing keys must be rejected.

### 3.1 Top-level keys

Exactly:

- `schema_version`
- `capture_id`
- `trading_date`
- `source_type`
- `source`
- `retrieval`
- `http_response`
- `artifacts`
- `clock_evidence`
- `availability_interpretation`

### 3.2 Source object

Exactly:

- `requested_url`
- `final_url`
- `redirect_history`

Each redirect-history item contains exactly:

- `status_code`
- `url`
- `location`

`redirect_history` must be an array, including when empty.

### 3.3 Retrieval object

Exactly:

- `started_at_utc`
- `started_at_ist`
- `completed_at_utc`
- `completed_at_ist`

All four timestamps must use the timestamp format in Section 4.

### 3.4 HTTP response object

Exactly:

- `status_code`
- `headers`

`status_code` must be integer 200.

`headers` must be an object containing only the allowlisted normalized
header names in Section 5.

Header values must be strings. A missing header must be omitted, not
represented by null or an empty invented value.

### 3.5 Artifact objects

The `artifacts` object contains exactly:

- `zip`
- `csv`

The ZIP object contains exactly:

- `relative_path`
- `size_bytes`
- `sha256`

The CSV object contains exactly:

- `relative_path`
- `size_bytes`
- `sha256`
- `member_name`

`relative_path` values must be the exact paths in Section 2.

`size_bytes` must be a non-negative JSON integer, not a boolean or float.

`sha256` must be exactly 64 lowercase hexadecimal characters.

`member_name` must equal the expected date-specific NSE CSV member name
defined in Section 7.

### 3.6 Clock evidence object

Exactly:

- `timezone`
- `synchronization_required`
- `pre_retrieval`
- `post_retrieval`

`timezone` must equal `Asia/Kolkata`.

`synchronization_required` must be boolean true.

Each snapshot contains exactly:

- `captured_at_utc`
- `captured_at_ist`
- `commands`

`commands` must contain exactly two records, in this order:

1. `timedatectl status`
2. `timedatectl show-timesync --all`

Each command record contains exactly:

- `command`
- `exit_code`
- `stdout`
- `stderr`

`command` must equal the corresponding command string above.
`exit_code` must be an integer.
`stdout` and `stderr` must contain the complete untruncated output as
UTF-8 text.

A non-zero exit code, missing output, failed command, or unparseable
required field makes the snapshot invalid.

The parser must use explicit, version-tested output profiles. It must
not treat an unknown output format as success.

The parser must reject contradictory synchronization evidence. It must
not infer synchronization from timezone configuration, a successful
command exit alone, or the mere existence of an NTP-related service.

The implementation must document which synchronization fields it
requires from each supported output profile. If the current WSL
environment cannot provide sufficient evidence, capture must fail closed.

### 3.7 Availability interpretation

The value must be a fixed, implementation-defined enumerated string
stating that the source was retrieved during this capture.

It must not contain or imply a publication timestamp, first-availability
timestamp, historical-availability timestamp, or market-open timestamp.

The exact allowed value must be fixed in the implementation schema and
tested. Arbitrary free-form interpretations are prohibited.

## 4. Timestamp requirements

All receipt timestamps must be valid timezone-aware ISO 8601 timestamps.

For deterministic serialization, use exactly six fractional-second digits.

UTC format:

`YYYY-MM-DDTHH:MM:SS.ffffffZ`

IST format:

`YYYY-MM-DDTHH:MM:SS.ffffff+05:30`

Reject:
- Naive timestamps.
- Missing timezone offsets.
- Offsets other than `Z` for UTC fields or `+05:30` for IST fields.
- Invalid calendar dates or times.
- Leap-second values unless explicitly supported and tested.
- More or fewer than six fractional-second digits.
- Non-string timestamp values.

For every UTC/IST pair, parse both timestamps and verify that they
represent exactly the same instant.

The pre-retrieval clock snapshot must precede retrieval start.
Retrieval start must precede retrieval completion.
Retrieval completion must not precede the post-retrieval snapshot.

The clock snapshot timestamps must be generated from the same captured
instant as their associated command collection. The implementation must
document the ordering method and test it.

Timestamp formatting does not prove that the underlying system clock is
accurate. The receipt must not claim independent clock accuracy.

## 5. HTTP response header allowlist

Only these response headers may be retained in the receipt:

- `content-length`
- `content-type`
- `content-encoding`
- `date`
- `last-modified`
- `etag`

Header names must be normalized to lowercase.

For allowlisted singleton headers, duplicate occurrences must be rejected.
The implementation must not silently select the first or last occurrence.

If the HTTP library combines duplicate headers, the implementation must
use a transport/header interface that can detect duplicates before
combination, or fail closed.

Header values must be preserved as received after removal of protocol
framing, with leading and trailing optional whitespace handled according
to HTTP rules.

Never record:
- Cookies or Set-Cookie.
- Authorization headers.
- Proxy authorization.
- Request headers containing credentials.
- Unlisted response headers.
- TLS private material or secrets.

The response body must be treated as untrusted input.

## 6. URL and redirect validation clarification

URL validation must compare parsed components, not merely string prefixes
or substring matches.

For the requested URL and every redirect target, validate:

- Scheme is exactly HTTPS.
- Hostname is exactly `nsearchives.nseindia.com`, case-insensitively
  after standards-compliant hostname parsing.
- No username or password is present.
- Port is absent or exactly 443.
- No query string.
- No fragment.
- Path is exactly the expected date-specific path.
- No encoded path separators.
- No dot or dot-dot path segments.
- No backslashes.
- No control characters.
- No malformed percent escapes.
- No unexpected path normalization.

Reject trailing-dot hostname variants and other hostname forms that
normalize to the approved host but were not explicitly accepted by the
URL validation profile.

Every redirect response must be recorded with its status, source URL,
and single Location value.

Resolve relative Location values against the current URL, then validate
the fully resolved URL before following it.

Reject duplicate Location headers, missing Location, malformed Location,
redirect loops, unsupported redirect statuses, and redirect counts
exceeding the V1.1 maximum.

Automatic redirect following by the HTTP library must be disabled.
The collector must control and validate every redirect.

## 7. UDiFF CSV schema and validation profile

The inspected official NSE sample files for 2026-12-01, 2026-12-02,
2026-12-03, 2026-12-04, and 2026-12-07 contained this exact 34-column
header in this order:

1. `TradDt`
2. `BizDt`
3. `Sgmt`
4. `Src`
5. `FinInstrmTp`
6. `FinInstrmId`
7. `ISIN`
8. `TckrSymb`
9. `SctySrs`
10. `XpryDt`
11. `FininstrmActlXpryDt`
12. `StrkPric`
13. `OptnTp`
14. `FinInstrmNm`
15. `OpnPric`
16. `HghPric`
17. `LwPric`
18. `ClsPric`
19. `LastPric`
20. `PrvsClsgPric`
21. `UndrlygPric`
22. `SttlmPric`
23. `OpnIntrst`
24. `ChngInOpnIntrst`
25. `TtlTradgVol`
26. `TtlTrfVal`
27. `TtlNbOfTxsExctd`
28. `SsnId`
29. `NewBrdLotQty`
30. `Rmks`
31. `Rsvd1`
32. `Rsvd2`
33. `Rsvd3`
34. `Rsvd4`

This is an observed sample profile, not a claim that NSE guarantees
this schema indefinitely. Before implementation approval, the schema
must be checked against current official NSE format documentation.
Any future schema change requires a separately reviewed contract update;
the collector must not silently accept an unknown schema.

For this approved profile:

- The header must match all 34 names in the exact order.
- CSV decoding must be strict UTF-8.
- A UTF-8 BOM must be rejected unless a separately approved profile
  explicitly permits it.
- Duplicate column names must be rejected.
- Every data row must have exactly 34 fields.
- `TradDt` must be a valid date and equal the requested trading date.
- `BizDt` must be a valid date.
- Every row must have `Sgmt=CM`.
- Every row must have `FinInstrmTp=STK`.
- `FinInstrmId` must be non-empty and unique across the complete CSV.
- Empty or malformed required key fields must be rejected.
- CSV parsing must reject malformed quoting and invalid record structure.

Do not require every row's `SctySrs` to equal `EQ`. The inspected files
contain multiple security series.

For any project ticker present in the file, validate its expected
cash-market equity record using `TckrSymb` and `SctySrs=EQ`. The
collector must not require every project ticker to appear in every file.

A missing project ticker row must not be interpreted as proof of absence,
suspension, delisting, or non-tradability. Such conclusions require a
separate approved evidence process.

The expected CSV member name is exactly:

`BhavCopy_NSE_CM_0_0_0_YYYYMMDD_F_0000.csv`

where `YYYYMMDD` is the requested trading date.

The ZIP member name must match this value exactly.

## 8. ZIP extraction and resource accounting

Declared ZIP metadata is advisory and must never be the only resource
limit enforcement.

The implementation must enforce actual decompressed byte limits while
reading the selected member.

It must:
- Count actual bytes emitted by decompression.
- Stop immediately when the selected-member limit is exceeded.
- Enforce an actual aggregate decompressed-byte budget for all members
  inspected or decompressed.
- Enforce the member-count limit before processing entries.
- Enforce the compression-ratio limit using actual compressed and
  decompressed byte counts where meaningful.
- Reject integer overflow and invalid or contradictory ZIP metadata.
- Verify CRC and end-of-stream integrity.
- Never extract unselected members to disk.

If metadata claims a size that conflicts with actual decompressed bytes,
the archive must be rejected.

The selected CSV must be streamed into a controlled staging file.
The complete extracted bytes must be hashed and counted independently
of the declared ZIP metadata.

## 9. Receipt-to-artifact binding

Receipt validation must verify the complete relationship between the
receipt and the captured files.

At minimum, tests and runtime validation must establish that:

1. `trading_date` equals the requested date.
2. `requested_url` contains that same date in the exact expected path.
3. `final_url` is the final URL actually used to retrieve the response.
4. Every redirect record connects to the next URL in the redirect chain.
5. The ZIP file's actual byte count equals `artifacts.zip.size_bytes`.
6. The ZIP file's actual SHA-256 equals `artifacts.zip.sha256`.
7. The CSV member name equals the exact expected date-specific member.
8. The CSV bytes are the exact bytes extracted from that ZIP member.
9. The CSV actual byte count equals `artifacts.csv.size_bytes`.
10. The CSV SHA-256 equals `artifacts.csv.sha256`.
11. Re-extracting the selected member from the saved ZIP produces the
    same CSV bytes and hash.
12. The receipt sidecar digest equals the SHA-256 of the exact canonical
    receipt bytes followed by no additional bytes in the receipt itself.
13. The sidecar contains exactly 64 lowercase hexadecimal characters
    followed by one LF byte.
14. No artifact path resolves outside the final capture directory.

These checks must run before finalization and again after finalization.

A well-formed receipt with hashes that do not match the actual artifacts
must be rejected.

## 10. Atomic no-replace finalization on Linux

The target runtime is Linux under WSL.

The implementation must use the Linux `renameat2` operation with
`RENAME_NOREPLACE` for atomic publication of the completed staging
directory to its final destination.

Required behavior:

- Staging and final destination must be on the same filesystem.
- The final destination must not already exist.
- The operation must fail atomically if the destination exists.
- Concurrent attempts targeting the same destination must not replace
  or modify the winning capture.
- The collector must not fall back to check-then-rename.
- The collector must not fall back to ordinary replacing rename.
- Unsupported syscall, unsupported flag, unsupported filesystem, or
  other inability to prove no-replace behavior must cause a fail-closed
  result.

The implementation may call the Linux libc `renameat2` interface or
a directly tested equivalent syscall wrapper. The exact wrapper,
argument types, flags, error handling, and supported runtime must be
documented and tested.

`RENAME_NOREPLACE` must be passed as the exact Linux flag value 1.

Tests must verify:
- Destination absent: atomic publication succeeds.
- Destination exists: publication fails without changing it.
- Two concurrent publishers: exactly one succeeds.
- The losing publisher cannot alter the winner's files.
- Unsupported operation: fail closed.
- Staging and destination on different filesystems: reject before
  attempting publication.

Do not assume that a filesystem supports the required operation merely
because it is mounted under WSL. Test the actual evidence filesystem.

## 11. Permissions and immutability clarification

Restrictive file and directory permissions are an accidental-modification
control only.

They do not make files tamper-proof and do not protect against the owner,
administrator, root, or a process with sufficient privileges.

The collector must use restrictive permissions and must verify the
resulting permissions after finalization.

The documentation and receipt must not describe local files as
immutable, tamper-proof, or independently authenticated.

The V1.1 limitation remains: a colocated checksum sidecar is not an
independent trust anchor.

## 12. Failed-attempt retention policy

The default behavior is to delete incomplete staging data after a failed
attempt, where safe cleanup is possible.

If an operator explicitly enables diagnostic retention, incomplete
attempts may be stored only beneath:

`<evidence_root>/failed_attempts/<trading_date>/<attempt_uuid>/`

A failed-attempt directory must contain only:
- `failure.json`
- Optional bounded diagnostic text files explicitly allowlisted by
  the implementation.

It must never contain a purported successful receipt, a
`capture_receipt.sha256` success sidecar, or a directory named as a
successful capture.

`failure.json` must identify the attempt as failed and include:
- Schema version.
- Attempt UUID.
- Requested trading date.
- Failure stage.
- Stable error code.
- UTC and IST failure timestamps.
- Whether partial response bytes were received.
- Whether any partial bytes were retained.

It must not include credentials, cookies, authorization values, or
unfiltered response headers.

Partial response bodies must not be retained by default. If retention
is explicitly enabled for diagnostics, the maximum retained size must
be bounded, and the data must be clearly labelled incomplete and
untrusted.

Failed attempts must never be consumed by the session evidence register
as successful source captures.

Cleanup failure must be reported. It must not be concealed or converted
into a successful capture.

## 13. Additional offline tests

In addition to the V1.1 tests, the implementation must test:

### 13.1 Receipt schema and timestamps
- Every nested object has exact keys.
- Unknown nested keys are rejected.
- Wrong JSON types are rejected, including booleans used as integers.
- UTC and IST values represent the same instant.
- Invalid fractional-second precision is rejected.
- Naive timestamps are rejected.
- Timestamp ordering is enforced.
- Unknown clock output profiles fail closed.

### 13.2 HTTP headers and redirects
- Duplicate allowlisted headers are rejected.
- Unallowlisted headers are omitted.
- Sensitive headers never enter the receipt.
- Duplicate Location is rejected.
- Relative redirects are resolved and validated.
- Encoded separators and dot segments are rejected.
- Hostname trailing-dot and normalization tricks are rejected.
- The redirect chain is continuous and ends at `final_url`.

### 13.3 UDiFF CSV profile
- Exact 34-column header accepted.
- Reordered columns rejected.
- Extra or missing columns rejected.
- UTF-8 BOM rejected under this profile.
- Duplicate `FinInstrmId` rejected.
- Invalid `TradDt` and `BizDt` rejected.
- `TradDt` mismatch rejected.
- Segment and instrument-type mismatch rejected.
- Multiple valid `SctySrs` values are accepted.
- Missing project ticker does not create an ABSENT conclusion.

### 13.4 Actual ZIP resource limits
- Actual decompressed size at exact limit.
- Actual decompressed size one byte above limit.
- Metadata smaller than actual decompressed output.
- Metadata larger than actual decompressed output.
- Aggregate actual decompressed limit.
- CRC and end-of-stream validation.
- No unselected member is written to disk.

### 13.5 Artifact binding and finalization
- Receipt date does not match requested URL.
- Receipt ZIP hash does not match ZIP bytes.
- Receipt CSV hash does not match extracted bytes.
- Receipt CSV does not match the selected ZIP member.
- Receipt size does not match actual file size.
- Sidecar has extra bytes or missing LF.
- Symlink substitution is rejected.
- Hard-link substitution is rejected.
- Concurrent no-replace publication.
- Unsupported `renameat2` behavior fails closed.
- Post-finalization verification detects any altered artifact.

All tests must use synthetic offline fixtures. No live NSE access is
permitted during implementation tests.

## 14. Revised acceptance criteria

In addition to V1.1 Section 15, implementation review requires:

1. The exact nested receipt schema is implemented and tested.
2. The timestamp parser and UTC/IST consistency checks are implemented.
3. The HTTP header allowlist and duplicate detection are implemented.
4. URL and redirect validation covers encoded and normalized forms.
5. The observed UDiFF profile is implemented, with its official-format
   limitation documented.
6. Actual decompressed-byte limits are enforced.
7. Receipt-to-artifact binding is verified before and after finalization.
8. Linux `renameat2(RENAME_NOREPLACE)` is tested on the actual evidence
   filesystem.
9. Concurrent no-overwrite tests pass.
10. Failed-attempt retention follows Section 12.
11. Independent review confirms that no requirement has been weakened
    through implementation-specific interpretation.
12. The full existing project test suite passes.
13. Existing source datasets, clean data, processed data, snapshots,
    training artifacts, and frozen contracts remain unchanged.

Passing these criteria does not establish model reliability.

## 15. Approval gate

This amendment remains:

**PROPOSED — NOT APPROVED**

It does not authorize implementation, network access, historical
backfill, live NSE retrieval, model training, or prediction generation.

Approval of this amendment must be explicit.

After approval, implementation authorization must still be given
separately.

Live NSE capture must remain a separate authorization decision after
implementation and independent audit are complete.

---

**End of NSE Source Capture Contract V1.1.1 Amendment**
