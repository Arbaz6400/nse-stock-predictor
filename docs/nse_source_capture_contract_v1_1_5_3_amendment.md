# NSE Source Capture Contract V1.1.5.3 Amendment

**Status: PROPOSED — NOT APPROVED**
**Version:** 1.1.5.3
**Date:** 2026-12-11
**Amends:** V1.1.5.2
**Related requirements:** V1.1.2, V1.1.5.1, V1.1.5.2

---

## 1. Authority and precedence

This amendment clarifies:

- Directory creation and synchronization ordering.
- Registry recovery semantics after interrupted publication.
- Exact integer representation limits for registry identifiers.
- The distinction between recorded identity bindings and
  independently enforced filesystem policy checks.

For these subjects, this amendment takes precedence over conflicting
wording in V1.1.5.2 and its predecessors.

All requirements not explicitly amended remain unchanged.

This amendment does not authorize implementation or live retrieval.

## 2. Directory creation and synchronization ordering

This section clarifies V1.1.5.2 Section 2.

Directory creation must follow a parent-before-child sequence.

For every newly created directory:

1. Open and validate its existing parent directory using the
   required descriptor-relative and no-follow protections.
2. Create the child directory without following symlinks.
3. Open the child directory using descriptor-relative,
   no-follow operations.
4. Verify its type, ownership, permissions, and filesystem identity
   against the applicable contract requirements.
5. Synchronize the parent directory using `fsync`.
6. Do not rely on the new directory entry for a subsequent
   publication operation until the parent synchronization succeeds.

When creating multiple nested directory levels, the collector must
complete the required parent synchronization for each newly created
directory entry before relying on that entry to create or publish
further descendants.

After entries have been created inside a directory, synchronize that
directory when required to make those entries durable.

For a newly created directory tree, synchronization must cover every
new directory entry in its containing parent. Synchronizing only the
deepest directory is insufficient.

The implementation must explicitly identify every directory
creation and synchronization operation in its lifecycle and recovery
logic.

If a required synchronization operation fails:

- The attempt must fail closed.
- No successful-capture result may be returned.
- The collector must not assume that the affected directory entry
  is durable.
- Cleanup must follow the applicable identity-checked failure rules.

These requirements apply to the evidence root and all namespaces,
date directories, staging directories, pending directories, capture
directories, registry directories, and failed-attempt directories
created by the implementation.

## 3. Registry recovery semantics

This section clarifies V1.1.5.2 Section 3 and V1.1.5.1 Sections 4.5
through 4.8.

A registry record that survives process interruption is not, by
itself, proof that the original collector completed its success
return path.

The consumer's recovery decision is based on the current durable
filesystem state and complete validation of the registry record and
its capture bindings.

When a candidate registry record may have been published during an
interrupted operation, the consumer must:

1. Open and validate the registry date directory using
   descriptor-relative, no-follow operations.
2. Synchronize the registry date directory using `fsync`.
3. Reopen the final registry record using descriptor-relative,
   no-follow operations.
4. Verify the record's required file type, link count, ownership,
   permissions, and filesystem identity.
5. Read the complete record.
6. Validate its exact canonical JSON encoding and schema.
7. Validate the trading date, UUID, expected capture path,
   directory identity, and all four artifact bindings.
8. Revalidate the receipt and receipt checksum sidecar.
9. Accept the capture only if every required check succeeds.

Successful completion of this recovery procedure establishes that
the registry record and its referenced capture are currently
durable and satisfy the contract's validation requirements.

It does not establish that the original collector returned success
before interruption.

The durable registry record remains the authoritative eligibility
evidence. A consumer must not infer success from a prior in-memory
result, a collector process exit status, or capture directory
presence alone.

If the candidate record is absent after reopening, malformed,
noncanonical, conflicting, or fails any binding check, the capture
must remain ineligible for consumption.

If synchronization, reopening, or validation fails, the consumer
must fail closed. It must not repair, recreate, replace, or silently
adopt the candidate record.

A recovered record must never be modified as part of recovery.

## 4. Exact JSON integer representation

This section clarifies V1.1.5.2 Section 4.

The registry uses canonical JSON serialization. All integer values
stored in registry identity and size fields must be exactly
representable as interoperable JSON integers.

The permitted integer range is:

`0` through `9007199254740991`, inclusive.

This range applies to:

- `capture_directory_identity.device`
- `capture_directory_identity.inode`
- Every artifact `size_bytes`
- Every artifact `device`
- Every artifact `inode`

All these fields must be JSON integers, not booleans, floating-point
values, or strings.

The implementation must verify the range before serialization and
must verify exact equality after parsing and round-tripping through
the canonical JSON implementation.

If any filesystem identifier or size exceeds the permitted range,
the collector must fail closed.

It must not:

- Round or truncate the value.
- Convert the value to a string.
- Encode it as a floating-point number.
- Substitute another identifier.
- Omit the field.
- Publish a registry record with a lossy representation.

Consumers must enforce the same range and type requirements before
comparing registry values with filesystem metadata.

The canonical JSON serialization requirements in V1.1.5.1 remain
unchanged.

## 5. Recorded identity bindings and filesystem policy checks

This section clarifies the relationship between registry identity
fields and filesystem checks.

The registry record binds:

- The capture directory's device and inode identifiers.
- Each required artifact's exact basename, size, SHA-256 digest,
  device identifier, and inode identifier.
- The exact capture-relative path.
- The receipt SHA-256 digest.

These fields establish the registry's recorded identity and
content bindings.

Ownership, permissions, file type, link count, path containment,
no-follow behavior, and descriptor-relative access remain mandatory
filesystem policy and integrity checks.

They must be independently checked:

- Before provisional publication.
- During provisional verification.
- After successful-capture directory promotion.
- During registry publication and validation.
- Whenever a consumer validates a registry record.
- During recovery after process interruption.

Ownership and permissions are not implicitly verified merely
because device, inode, size, and SHA-256 values match.

The implementation must not treat a matching registry record as
permission to bypass any filesystem policy check.

A failure of any required filesystem policy check makes the capture
ineligible for consumption and must follow the applicable
fail-closed behavior.

## 6. Required additional offline tests

The implementation test suite must include synthetic offline tests
for:

1. Parent-before-child directory creation ordering.
2. Parent synchronization after every newly created directory entry.
3. Refusal to rely on a new directory before parent synchronization
   succeeds.
4. Correct synchronization of nested directory trees.
5. Failure of synchronization at each directory creation boundary.
6. Registry recovery after interruption before date-directory
   synchronization.
7. Registry recovery after synchronization and complete validation.
8. Confirmation that recovery does not claim the original collector
   returned success.
9. Rejection of a registry record when any recovery check fails.
10. Acceptance only after current durability and complete binding
    validation succeed.
11. Acceptance of the maximum permitted integer value.
12. Rejection of an integer value above the permitted maximum.
13. Rejection of negative, boolean, floating-point, and string values
    in integer fields.
14. Exact integer round-trip validation through canonical JSON.
15. Fail-closed behavior when filesystem metadata cannot be
    represented exactly.
16. Rejection when ownership, permissions, file type, link count,
    or containment checks fail despite matching registry hashes.

All tests must use synthetic offline fixtures.

No test may contact live NSE or modify existing research datasets,
snapshots, frozen contracts, or training artifacts.

## 7. Approval boundary

This amendment remains:

**PROPOSED — NOT APPROVED**

It does not authorize implementation, live retrieval, historical
backfill, model training, prediction generation, or deployment.

The complete contract package must be reviewed and explicitly
approved before implementation begins.

---

**End of NSE Source Capture Contract V1.1.5.3 Amendment**
