# NSE Source Capture Contract V1.1.2 Amendment

**Status: PROPOSED — NOT APPROVED**
**Version:** 1.1.2
**Date:** 2026-12-11
**Amends:** V1.1.1 Amendment
**Base contract:** `docs/nse_source_capture_contract_v1_1.md`

---

## 1. Authority and precedence

This amendment supplements V1.1 and V1.1.1.

If approved, all three documents must be read together. Where this
amendment conflicts with V1.1.1, this amendment takes precedence for
the specific requirement concerned.

No earlier document is modified by this amendment.

This amendment does not authorize implementation, network access,
historical backfill, or live NSE retrieval.

## 2. Clock snapshot command timing

V1.1.1 Section 3.6 defines clock snapshots but does not sufficiently
distinguish the execution times of the commands within each snapshot.

Replace the V1.1.1 clock snapshot structure with the following exact
schema.

Each snapshot contains exactly:

- `commands`

`commands` is an array containing exactly two records, in this order:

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

All four timestamps must follow the strict timestamp format in
V1.1.1 Section 4.

For each command record:

- Start must precede completion.
- UTC and IST timestamps must represent the same instant.
- The complete stdout and stderr must be retained.
- Output must not be truncated.
- A non-zero exit code is a failure.
- Missing output, command execution failure, or invalid timestamps
  is a failure.

The first command's completion must precede the second command's start.

The pre-retrieval snapshot must complete before retrieval starts.

The post-retrieval snapshot must start after retrieval completes.

The implementation must capture timestamps immediately around each
command invocation using a monotonic clock for duration/order checks
and an aware wall clock for recorded timestamps.

Monotonic values are internal validation data and need not appear in
the receipt. Wall-clock timestamps alone must not be used to prove
command execution ordering.

If the wall clock moves backwards during a snapshot or retrieval,
the collector must fail closed.

## 3. ZIP member validation and actual resource accounting

V1.1.1 Section 8 is clarified as follows.

The collector must inspect every ZIP member and validate every member's
decompressed stream. It must not write unselected members to disk.

For every member:

- Validate its name and metadata.
- Reject encrypted members.
- Reject symbolic links and unsupported file types.
- Reject unsafe paths.
- Stream the member through decompression validation.
- Count actual decompressed bytes.
- Enforce the per-member and aggregate actual decompressed-byte limits.
- Verify CRC and end-of-stream integrity.
- Reject decompression errors or metadata inconsistencies.

The collector must enforce limits while reading, not after decompression
has completed.

Only the single expected CSV member may be written to the staging
directory. All other members must be validated without extraction to
disk.

The selected CSV must be hashed and counted from the exact bytes emitted
by decompression.

The aggregate decompressed-byte budget applies to all members, including
members that are not written to disk.

The implementation must not trust declared uncompressed sizes or
compression ratios as substitutes for actual byte counting.

If any member cannot be fully validated within the configured limits,
the complete archive must be rejected and no successful receipt may
be produced.

Tests must include:
- A valid archive with multiple members.
- A corrupt unselected member.
- A CRC failure in an unselected member.
- An unselected member exceeding its per-member limit.
- Aggregate decompressed bytes exceeding the limit across multiple
  members.
- A valid selected CSV alongside invalid unrelated content.
- Proof that unselected members are never written to disk.

## 4. Descriptor-relative filesystem operations

V1.1.1 Sections 2 and 10 require stronger protection against path
substitution and symlink races.

The implementation must use descriptor-relative filesystem operations
for evidence-root traversal, staging creation, artifact creation,
verification, and final publication.

The implementation must:

- Open the configured evidence root and retain its directory file
  descriptor.
- Reject a symbolic-link evidence root.
- Traverse child directories relative to already-open directory
  descriptors.
- Use no-follow behavior when opening path components.
- Create staging and final directories relative to the validated
  parent directory descriptor.
- Create files exclusively and without following symbolic links.
- Reopen artifacts relative to the capture directory descriptor.
- Verify file type and link count using file-descriptor metadata.
- Avoid resolving attacker-controlled path strings after validation.
- Avoid check-then-open sequences that permit path substitution.
- Keep the validated parent directory descriptor open through
  final publication.

The implementation must use appropriate Linux interfaces, such as
`openat`, `mkdirat`, `fstatat` with no-follow semantics, and
`renameat2`, with directory file descriptors.

The exact interfaces, flags, error handling, and supported Python or
native wrapper must be documented and tested.

Where the required safe behavior cannot be established, the collector
must fail closed.

Tests must include:
- Evidence root replaced by a symbolic link.
- Date directory replaced by a symbolic link.
- Staging directory replaced by a symbolic link.
- Artifact replaced by a symbolic link.
- Artifact replaced by a hard link.
- Concurrent path substitution attempts.
- Destination created concurrently.
- Descriptor-relative publication into the intended parent directory.
- No writes outside the configured evidence root.

The Linux `renameat2(RENAME_NOREPLACE)` requirement from V1.1.1
continues to apply. Descriptor-relative publication must use the
validated destination parent directory descriptor.

## 5. Fixed receipt enumerations

V1.1.1 Sections 3.1 and 3.7 leave some receipt values insufficiently
specified.

The following exact values are required.

`source_type` must equal:

`NSE_CM_UDIFF_DAILY_BHAVCOPY`

`availability_interpretation` must equal:

`RETRIEVED_DURING_THIS_CAPTURE_ONLY`

These values are case-sensitive and must be compared exactly.

No other value is permitted under this schema version.

These fields describe the source type and the limited meaning of this
capture. They do not establish publication time, first availability,
historical availability, or market-open availability.

A future change to either enumeration requires a separately reviewed
schema or contract amendment.

## 6. Revised test and acceptance requirements

The V1.1.1 offline test requirements must additionally cover every
requirement introduced by this amendment.

In particular:

1. Command-level clock timestamps and monotonic ordering must be tested.
2. Clock rollback must cause failure.
3. Every ZIP member must be decompression-validated.
4. Corruption in an unselected ZIP member must reject the archive.
5. Aggregate actual decompressed bytes must be counted across all
   members.
6. Unselected members must never be written to disk.
7. Filesystem operations must be descriptor-relative.
8. Symlink and path-substitution races must be tested.
9. Final publication must use the validated parent directory descriptor.
10. Exact receipt enumeration values must be enforced.
11. The full existing project test suite must pass.
12. Existing datasets, snapshots, training artifacts, and frozen
    contracts must remain unchanged.

All tests must be synthetic and offline. No live NSE retrieval is
permitted during implementation testing.

## 7. Approval gate

This amendment remains:

**PROPOSED — NOT APPROVED**

V1.1.2 does not authorize implementation, network access, historical
backfill, live NSE retrieval, model training, or prediction generation.

Approval of the complete V1.1 contract package must be explicit.

Implementation authorization and live-capture authorization remain
separate decisions.

---

**End of NSE Source Capture Contract V1.1.2 Amendment**
