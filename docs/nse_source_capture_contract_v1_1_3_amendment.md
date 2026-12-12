# NSE Source Capture Contract V1.1.3 Amendment

**Status: PROPOSED — NOT APPROVED**
**Version:** 1.1.3
**Date:** 2026-12-11
**Amends:** V1.1, V1.1.1, and V1.1.2
**Purpose:** Resolve precedence conflicts and establish one deterministic interpretation of the complete proposed capture contract.

---

## 1. Authority and precedence

This amendment supplements:

- `docs/nse_source_capture_contract_v1_1.md`
- `docs/nse_source_capture_contract_v1_1_1_amendment.md`
- `docs/nse_source_capture_contract_v1_1_2_amendment.md`

If approved, all four documents constitute one contract package.

For any conflicting requirement, the precedence order is:

1. V1.1.3
2. V1.1.2
3. V1.1.1
4. V1.1

A later document supersedes only the specific earlier requirements it
explicitly addresses. All other compatible requirements remain in force.

This amendment does not modify any approved project contract.

It does not authorize implementation, network access, historical
backfill, live NSE retrieval, model training, or prediction generation.

## 2. Independent contract and receipt versions

The contract-document version and receipt-schema version are independent.

The contract package version is V1.1.3.

The receipt must use:

`schema_version = "1.2"`

This supersedes V1.1.1's requirement for receipt schema version `"1.1"`.

The receipt schema version advances because the clock-evidence structure
has changed incompatibly.

No implementation may accept both schema versions as interchangeable
under the same validator.

A future receipt schema change requires a separately reviewed amendment.

## 3. Canonical storage layout

The evidence root is:

`data/nse_source_evidence/v1/`

Successful captures must be stored beneath:

`data/nse_source_evidence/v1/captures/YYYY-MM-DD/<capture_uuid>/`

The capture directory must contain exactly:

- `source.zip`
- `source.csv`
- `capture_receipt.json`
- `capture_receipt.sha256`

The receipt artifact paths are exactly:

- ZIP: `source.zip`
- CSV: `source.csv`

These paths are relative to the capture directory.

Failed attempts, if explicitly retained, must be stored beneath:

`data/nse_source_evidence/v1/failed_attempts/YYYY-MM-DD/<attempt_uuid>/`

This layout supersedes both the V1.1 single-directory date/UUID layout
and any ambiguous interpretation of the V1.1.1 evidence-root layout.

Every successful capture directory must use a unique UUIDv4.

No existing capture, receipt, ZIP, CSV, or failed-attempt record may be
overwritten, replaced, or silently repaired.

All descriptor-relative filesystem safety requirements in V1.1.2
apply throughout the lifecycle.

## 4. Authoritative capture lifecycle and event ordering

The following sequence is mandatory:

1. Validate the requested date and configured evidence root.
2. Create a unique attempt UUID and isolated staging directory.
3. Construct and validate the exact requested NSE URL.
4. Execute the complete pre-retrieval clock snapshot.
5. Record retrieval start timestamps.
6. Issue the HTTPS request with automatic redirects disabled.
7. Validate and record every redirect before following it.
8. Stream the complete response body to `source.zip` in staging while
   hashing and counting exact response-body bytes.
9. Close the response stream successfully.
10. Record retrieval completion timestamps.
11. Execute the complete post-retrieval clock snapshot.
12. Validate HTTP response status, headers, and body size.
13. Validate every ZIP member and enforce actual decompression limits.
14. Extract only the expected CSV member to `source.csv`.
15. Validate the complete CSV structure and applicable semantics.
16. Verify the receipt-to-artifact relationship.
17. Construct the canonical receipt.
18. Write and verify the receipt checksum sidecar.
19. Verify all staged files and permissions.
20. Atomically publish the capture directory using
    `renameat2(RENAME_NOREPLACE)` relative to the validated parent
    directory descriptor.
21. Reopen the finalized directory using descriptor-relative operations.
22. Independently reverify the receipt, sidecar, ZIP, CSV, hashes,
    sizes, paths, and permissions.
23. Print the verified receipt SHA-256 digest to the operator.

The pre-retrieval clock snapshot must finish before retrieval start.

Retrieval completion must represent successful receipt of the complete
response body and successful closure of the response stream.

The post-retrieval clock snapshot must start after retrieval completion.

All timestamp pairs and command-level ordering requirements in
V1.1.1 and V1.1.2 remain mandatory.

Use monotonic time internally to verify event ordering and durations.
Use aware wall-clock timestamps for receipt evidence.

A wall-clock rollback during capture must fail closed.

If any required step fails, no successful capture may be published.

## 5. HTTP header precedence

This section supersedes V1.1 Section 5.5's instruction to join repeated
allowlisted header values.

Use the V1.1.1 allowlist:

- `content-length`
- `content-type`
- `content-encoding`
- `date`
- `last-modified`
- `etag`

Normalize header names to lowercase.

For every allowlisted header, duplicate occurrences must be rejected.
Do not join, select, or silently discard duplicate values.

The implementation must detect duplicates before any HTTP library
combines header values. If it cannot establish duplicate detection,
it must fail closed.

Missing headers must be omitted from the receipt.

Unallowlisted headers must not be recorded.

Sensitive headers, cookies, credentials, authorization values, and
secrets must never be included.

A present `content-encoding` must equal `identity`.

## 6. Authoritative URL and redirect validation

The exact approved host is:

`nsearchives.nseindia.com`

The exact expected URL path is:

`/content/cm/BhavCopy_NSE_CM_0_0_0_YYYYMMDD_F_0000.csv.zip`

The date must equal the requested trading date.

All URL validation requirements in V1.1.1 Section 6 apply, including
component-level validation, rejection of encoded separators, malformed
percent escapes, dot segments, backslashes, control characters,
unexpected normalization, and hostname tricks.

Automatic redirect handling must remain disabled.

Each redirect must be validated before it is followed.

The redirect chain must be continuous and must end at the actual final
response URL.

Maximum redirects remain three.

A duplicate or missing Location value, invalid redirect, loop, or
unapproved destination must fail closed.

## 7. Authoritative ZIP validation sequence

This section resolves the sequence ambiguity between V1.1 and the
later amendments.

The archive must be processed in this order:

1. Validate that the saved response body is a valid ZIP archive.
2. Validate member count and all declared metadata against configured
   limits.
3. Validate every member name and file type.
4. Reject encrypted entries, directories, symbolic links, unsafe paths,
   and unsupported entry types.
5. Stream every member through decompression validation.
6. Count actual decompressed bytes for each member.
7. Enforce actual per-member and aggregate decompressed-byte limits
   during streaming.
8. Verify decompression completion and CRC for every member.
9. Compare actual decompressed sizes with declared sizes.
10. Enforce the configured compression-ratio policy.
11. Confirm exactly one expected date-specific CSV member exists.
12. Confirm that the expected member has been fully validated.
13. Write only that member's exact bytes to `source.csv` in staging.
14. Verify the extracted CSV byte count and SHA-256 independently.

Unselected members must be validated but must never be written to disk.

A corrupt unselected member invalidates the entire archive.

The aggregate actual decompressed-byte budget applies to every member,
not only the selected CSV.

All configured limits must be enforced while streaming, not after
decompression completes.

The limits from V1.1 Section 6.1 remain:

- Maximum 20 members.
- Maximum aggregate declared uncompressed size 262,144,000 bytes.
- Maximum selected CSV declared size 262,144,000 bytes.
- Maximum compression ratio 100:1.
- Maximum response body 52,428,800 bytes.

Actual decompressed-byte limits must be enforced in addition to declared
metadata limits.

Any invalid metadata, decompression error, CRC failure, size mismatch,
or resource-limit breach rejects the archive.

## 8. Authoritative UDiFF CSV profile

The observed 34-column UDiFF profile defined in V1.1.1 Section 7 is
the required profile for this contract version.

The exact column names and order in that section must be enforced.

The implementation must also enforce:

- Strict UTF-8 decoding.
- No BOM under this profile.
- No duplicate columns.
- Exactly 34 fields per data row.
- Valid `TradDt` and `BizDt`.
- `TradDt` equal to the requested date.
- `Sgmt=CM` for every row.
- `FinInstrmTp=STK` for every row.
- Non-empty, unique `FinInstrmId` values.
- Strict CSV quoting and record structure.
- Applicable project-ticker EQ-series validation.

Multiple valid security series are permitted. Do not require all rows
to have `SctySrs=EQ`.

Do not require all five project tickers to appear.

A missing ticker must never be converted into an ABSENT conclusion.

The expected member name remains:

`BhavCopy_NSE_CM_0_0_0_YYYYMMDD_F_0000.csv`

The observed profile is based on the five independently inspected
official NSE sample files dated 2026-12-01, 2026-12-02, 2026-12-03,
2026-12-04, and 2026-12-07.

Those samples do not guarantee that NSE will never change the format.

Before implementation approval, the profile must be checked against
current official NSE format documentation.

An unknown or changed schema must fail closed. It must not be silently
accepted or automatically adapted.

## 9. Authoritative clock evidence and receipt schema

The receipt must use schema version `"1.2"`.

All exact top-level and nested schemas from V1.1.1 remain applicable,
except that the clock snapshot structure is replaced by V1.1.2
Section 2.

The clock evidence object contains exactly:

- `timezone`
- `synchronization_required`
- `pre_retrieval`
- `post_retrieval`

`timezone` equals `Asia/Kolkata`.

`synchronization_required` is boolean true.

Each snapshot contains exactly:

- `commands`

The `commands` array contains exactly two records, in this order:

1. `timedatectl status`
2. `timedatectl show-timesync --all`

Each command record contains exactly:

- `command`
- `started_at_utc`
- `started_at_ist`
- `completed_at_utc`
- `completed_at_ist`
- `exit_code`
- `stdout`
- `stderr`

The command-level timestamps must use the exact six-fractional-digit
timestamp formats specified in V1.1.1 Section 4.

UTC and IST representations must identify the same instant.

Command execution ordering must be verified with monotonic time.

Both commands must exit successfully and produce complete output.

The parser must use explicitly tested WSL-compatible output profiles.
Unknown, missing, contradictory, or unparseable synchronization evidence
must fail closed.

The implementation must not claim independent external clock accuracy.

All other exact receipt nested schemas, fixed enumerations, artifact
paths, canonical JSON rules, RFC 8785 dependency pin, and sidecar
requirements from V1.1.1 and V1.1.2 remain applicable.

The fixed values are:

`source_type = "NSE_CM_UDIFF_DAILY_BHAVCOPY"`

`availability_interpretation = "RETRIEVED_DURING_THIS_CAPTURE_ONLY"`

All values are case-sensitive.

The receipt must not claim publication time, first availability,
historical availability, or market-open availability.

## 10. Authoritative filesystem publication

Linux `renameat2` with `RENAME_NOREPLACE` is mandatory.

The exact flag value is 1.

Use descriptor-relative operations and validated directory file
descriptors throughout the capture lifecycle.

The implementation must not use:
- Check-then-rename.
- Ordinary replacing rename.
- Silent fallback to a weaker publication mechanism.
- Path traversal that follows symbolic links.
- Unvalidated path re-resolution after descriptor validation.

Staging and final directories must be on the same filesystem.

Concurrent publication tests must prove that exactly one attempt can
publish to a shared destination and that losing attempts cannot alter
the winner.

Unsupported syscalls, flags, filesystem behavior, or descriptor-relative
operations must cause a fail-closed result.

The actual WSL evidence filesystem must be tested before implementation
can be accepted.

Restrictive permissions are an accidental-modification control only.
They do not establish tamper-proof immutability.

The colocated receipt checksum sidecar remains an internal consistency
check, not an independent trust anchor.

## 11. Failure handling and diagnostics

All failure handling and failed-attempt retention requirements from
V1.1 and V1.1.1 remain applicable.

Incomplete response bodies must not be retained by default.

If diagnostic retention is explicitly enabled, it must use the
V1.1.1 failed-attempt layout and schema.

Failed attempts must never be represented as successful captures or
consumed as successful session evidence.

Cleanup failures must be reported.

No failed attempt may modify a prior successful capture.

## 12. Required offline test coverage

The combined test suite must cover all requirements in V1.1,
V1.1.1, V1.1.2, and this amendment.

At minimum, it must prove:

1. Exact URL and redirect-chain validation.
2. Duplicate HTTP header rejection.
3. Strict timestamp parsing and UTC/IST equivalence.
4. Command-level clock timing and monotonic ordering.
5. Clock rollback rejection.
6. Exact receipt schema version 1.2 and all nested schemas.
7. Exact source type and availability enumeration values.
8. Exact UDiFF header, field counts, date, segment, and instrument type.
9. Duplicate security identifier rejection.
10. Full validation of every ZIP member.
11. Actual per-member and aggregate decompressed-byte limits.
12. CRC validation for selected and unselected members.
13. Exact selected CSV extraction and artifact binding.
14. Receipt and sidecar canonical-byte verification.
15. Descriptor-relative filesystem operations.
16. Symlink and hard-link rejection.
17. Concurrent atomic no-replace publication.
18. Post-publication artifact re-verification.
19. Failure isolation and cleanup.
20. No writes outside the approved evidence root.

All tests must use synthetic offline fixtures.

No test may contact live NSE.

No test may modify existing source datasets, clean data, processed data,
research snapshots, training artifacts, or frozen contracts.

The complete existing project test suite must also pass.

## 13. Implementation and authorization boundary

The complete contract package remains:

**PROPOSED — NOT APPROVED**

Before approval, the user must review all four documents together.

Approval of the contract package does not itself authorize implementation.

Implementation authorization must be explicit and separate.

Live NSE retrieval must remain prohibited until:
- Implementation is complete.
- Synthetic offline tests pass.
- The full existing project test suite passes.
- An independent audit confirms conformance.
- The user separately authorizes live capture.

No historical backfill, model training, prediction generation,
deployment, or modification of existing research datasets is
authorized by this package.

Passing implementation tests does not prove future stock-return
prediction reliability.

---

**End of NSE Source Capture Contract V1.1.3 Amendment**
