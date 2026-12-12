# NSE Source Capture Contract V1.1.5.2 Amendment

**Status: PROPOSED — NOT APPROVED**
**Version:** 1.1.5.2
**Date:** 2026-12-11
**Amends:** V1.1.5.1
**Related requirements:** V1.1.2, V1.1.5, V1.1.5.1

---

## 1. Authority and precedence

This amendment clarifies directory-creation durability, registry
recovery after interrupted publication, and registry schema typing.

For these subjects, this amendment takes precedence over conflicting
wording in V1.1.5.1 and its predecessors.

All requirements not explicitly amended remain unchanged.

This amendment does not authorize implementation or live retrieval.

## 2. Durable directory creation

Every directory created as part of the capture lifecycle must have
its creation made durable before the collector relies on that
directory for a subsequent publication step.

This requirement applies to:

- The configured evidence root, if created by the collector.
- The `v1` evidence namespace, if created by the collector.
- The `staging`, `pending_verification`, `captures`,
  `successful_captures`, and `failed_attempts` namespaces.
- Trading-date directories beneath those namespaces.
- Per-attempt staging directories.
- Any other directory created by the capture implementation.

For every newly created directory:

1. Open and validate its parent directory using the required
   descriptor-relative and no-follow protections.
2. Create the child directory without following symlinks.
3. Open the new child directory using descriptor-relative,
   no-follow operations.
4. Verify its type, ownership, permissions, and filesystem identity
   against the applicable contract requirements.
5. Synchronize the parent directory using `fsync` so the new
   directory entry is made durable.
6. Synchronize the new directory when required by the creation
   sequence or when its own entries have been created.

The collector must perform these operations for each newly created
directory level. Synchronizing only the deepest directory does not
replace synchronizing the parent directory whose entry names it.

When multiple directory levels are created, each newly created
directory entry must be synchronized in its containing parent before
the collector relies on that entry.

If any required directory synchronization fails, the attempt must
fail closed. The collector must not proceed to a successful-capture
result.

The implementation must not assume that a directory's existence
after process restart proves that its creation was durably recorded.

## 3. Registry publication recovery

V1.1.5.1 Section 4.5 defines the normal registry publication sequence.
This section adds mandatory recovery behavior for interruption during
that sequence.

A registry record is not accepted merely because its final filename
is visible.

When a consumer encounters a candidate registry record whose
publication may have been interrupted, it must:

1. Open the registry date directory using descriptor-relative,
   no-follow operations.
2. Synchronize that registry date directory using `fsync`.
3. Reopen the final registry record using descriptor-relative,
   no-follow operations.
4. Verify that the record is a regular file with the required
   file type, link count, ownership, permissions, and filesystem
   identity.
5. Read the complete record and validate its exact canonical JSON
   encoding and schema.
6. Validate the trading date, UUID, expected capture path,
   directory identity, and all four artifact bindings.
7. Revalidate the receipt and receipt checksum sidecar.
8. Accept the capture only if every required check succeeds.

The consumer must not accept a record based on a prior in-memory
success result, a partially completed publication, or directory
presence alone.

If the candidate record is absent after reopening, malformed,
noncanonical, conflicting, or fails any binding check, the capture
must remain ineligible for consumption.

If synchronization or reopening fails, the consumer must fail closed.
It must not repair, recreate, replace, or adopt the candidate record.

A record that becomes visible after an interrupted rename may be
recovered only through the complete synchronization and validation
procedure above.

If no valid record can be recovered, the capture remains
unregistered and ineligible for consumption.

A consumer must never infer that an interrupted publication
succeeded merely because the collector process terminated.

## 4. Registry schema type constraints

V1.1.5.1 Section 4.4 is clarified as follows.

The registry record must contain exactly the fields defined by
V1.1.5.1. Additional fields are forbidden unless a later approved
amendment explicitly changes the schema.

The following type and format constraints are mandatory:

- `schema_version`: JSON string exactly equal to `1.0`.
- `trading_date`: JSON string in exact `YYYY-MM-DD` format and
  representing a valid calendar date.
- `capture_uuid`: JSON string in canonical lowercase UUIDv4 format.
- `capture_relative_path`: JSON string containing the exact
  normalized relative capture path required by V1.1.5.1.
- `receipt_sha256`: JSON string containing exactly 64 lowercase
  hexadecimal characters.
- `capture_directory_identity`: JSON object containing exactly
  `device` and `inode`.
- `artifacts`: JSON array containing exactly the four required
  artifact entries in the order specified by V1.1.5.1.

For `capture_directory_identity.device` and
`capture_directory_identity.inode`:

- Both values must be JSON integers.
- Both values must be non-negative.
- Boolean values are forbidden, even though some programming
  languages represent booleans as integer subtypes.
- Floating-point and string representations are forbidden.

For every artifact entry:

- `path` must be a JSON string equal to the exact required basename.
- `size_bytes` must be a non-negative JSON integer.
- `sha256` must be a JSON string containing exactly 64 lowercase
  hexadecimal characters.
- `device` and `inode` must be non-negative JSON integers.
- Boolean, floating-point, and string representations are forbidden
  for integer fields.

The implementation must verify that filesystem device and inode
values can be represented and round-tripped exactly by the chosen
canonical JSON implementation.

If an identifier cannot be represented exactly, the collector must
fail closed. It must not round, truncate, stringify, or otherwise
transform the identifier.

Consumers must apply the same type and range checks before comparing
registry values with filesystem metadata.

UUID validation must verify the UUID version and variant, not merely
the textual shape of a UUID.

All SHA-256 values must use lowercase hexadecimal encoding.

Canonical JSON serialization requirements from V1.1.5.1 remain
unchanged.

## 5. Required additional offline tests

The implementation test suite must include synthetic offline tests
for:

1. Newly created evidence-root parent synchronization.
2. Synchronization after creation of each namespace directory.
3. Synchronization after creation of each trading-date directory.
4. Synchronization after creation of staging and per-capture
   directories.
5. Failure of any required parent-directory `fsync`.
6. Registry recovery after interruption immediately following
   the registry rename and before date-directory synchronization.
7. Recovery when the candidate registry record is absent after
   restart.
8. Recovery when the candidate registry record is visible and
   valid after synchronization.
9. Recovery rejection when the candidate record is malformed,
   noncanonical, conflicting, or has invalid artifact bindings.
10. Recovery rejection when registry-directory synchronization
    or reopening fails.
11. Rejection of boolean values in every integer field.
12. Rejection of negative, floating-point, and string values in
    integer fields.
13. Rejection of invalid UUID version or variant.
14. Rejection of uppercase, malformed, or incorrect-length
    SHA-256 strings.
15. Exact round-trip validation of device and inode identifiers.
16. Fail-closed behavior when filesystem identifiers cannot be
    represented exactly by the selected JSON implementation.

All tests must use synthetic offline fixtures.

No test may contact live NSE or modify existing research datasets,
snapshots, frozen contracts, or training artifacts.

## 6. Approval boundary

This amendment remains:

**PROPOSED — NOT APPROVED**

It does not authorize implementation, live retrieval, historical
backfill, model training, prediction generation, or deployment.

The complete contract package must be reviewed and explicitly
approved before implementation begins.

---

**End of NSE Source Capture Contract V1.1.5.2 Amendment**
