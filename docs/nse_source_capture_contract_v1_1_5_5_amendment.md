# NSE Source Capture Contract V1.1.5.5 Amendment

**Status: PROPOSED — NOT APPROVED**
**Version:** 1.1.5.5
**Date:** 2026-12-11
**Amends:** V1.1.5.4
**Related requirements:** V1.1 Sections 6.1–6.2; V1.1.1 Section 8; V1.1.2 Section 3; V1.1.3 Section 7; V1.1.4 ZIP resource-accounting clarifications; V1.1.5 selected-member decompression reconciliation.

---

## 1. Authority and precedence

This amendment supplements the existing NSE Source Capture Contract.

For ZIP resource limits, ZIP format acceptance, and ZIP structural validation, this amendment takes precedence over conflicting earlier requirements.

All compatible requirements in V1.1 and its amendments remain applicable.

This amendment does not replace or weaken the existing requirements for:
- validation of every archive member;
- actual decompressed-byte accounting;
- CRC and end-of-stream verification;
- exact expected CSV member selection;
- selected-member staging and hashing;
- independent post-finalization ZIP verification;
- artifact binding and durable publication.

All requirements remain proposed until the complete contract package is explicitly approved.

## 2. Explicit actual decompressed-byte limits

The following actual decompressed-byte limits are mandatory:

| Limit | Maximum |
|---|---:|
| Actual decompressed bytes per member | 262,144,000 bytes |
| Actual aggregate decompressed bytes across the complete archive | 262,144,000 bytes |
| Actual selected CSV bytes | 262,144,000 bytes |

These are binary MiB limits: 250 × 1,048,576 bytes.

The selected CSV is subject to both the per-member limit and the selected CSV limit.

The aggregate limit includes every member, including unselected members that are validated and discarded.

The implementation must maintain independent counters for:
- actual decompressed bytes emitted for each member;
- aggregate actual decompressed bytes emitted across all members;
- actual bytes emitted for the selected CSV.

Counters must use checked integer arithmetic. Overflow, underflow, invalid accounting, or inability to enforce a limit must reject the archive.

Limits must be enforced during decompression, before accepting bytes that would cause a limit to be exceeded. The implementation must not decompress an entire member and check its size afterward.

A member or aggregate exactly at its applicable limit may be accepted if all other validation succeeds. One byte above any applicable limit must cause rejection.

Declared metadata limits from earlier contract versions remain mandatory preflight checks. They do not replace these actual runtime limits.

## 3. ZIP64 and multi-disk archives

The accepted archive profile is classic, single-disk ZIP.

Reject:
- ZIP64 end-of-central-directory records;
- ZIP64 end-of-central-directory locator records;
- ZIP64 extra fields (header ID `0x0001`);
- ZIP64 sentinel values in classic size, count, or offset fields;
- any archive requiring ZIP64 interpretation to determine a size, count, disk number, or offset;
- split or multi-disk archives;
- nonzero disk numbers or inconsistent per-disk and total entry counts;
- central-directory structures that span multiple disks.

The implementation must not silently fall back to ZIP64 interpretation.

All accepted member counts, compressed sizes, uncompressed sizes, and offsets must be representable and validated using the classic ZIP fields without sentinel substitution.

## 4. Permitted compression methods

Only the following ZIP compression methods are permitted:

- Method 0: STORE.
- Method 8: DEFLATE.

Reject every other compression method, including methods that the installed ZIP library happens to support.

Reject encrypted entries and unsupported encryption features.

The implementation must verify the compression method independently for every member, including unselected members.

## 5. Local-header and central-directory consistency

For every member, the local file header and corresponding central-directory entry must be structurally consistent.

At minimum, validate:
- the local-header signature;
- the central-directory signature;
- the local-header offset;
- the member filename bytes;
- general-purpose bit flags;
- compression method;
- CRC-32 and compressed/uncompressed size fields;
- the location and extent of compressed member data;
- any data descriptor associated with the member.

The local filename bytes must match the corresponding central-directory filename bytes exactly.

The general-purpose bit flags and compression method must agree between the local header and central-directory entry.

When the data-descriptor flag is not set, local CRC-32 and size fields must agree with the central-directory values.

When the data-descriptor flag is set:
- the data descriptor must be present immediately after the compressed data;
- its CRC-32 and compressed and uncompressed sizes must agree with the central-directory values;
- local CRC and size fields may be zero or equal to the corresponding central-directory values;
- any other inconsistent values must cause rejection.

The implementation must parse and validate the data descriptor's structure and length at the exact position immediately following the compressed data. It must not locate a descriptor by searching arbitrary compressed bytes for a signature.

Because the optional data-descriptor signature can be confused with a CRC-32 value, the parser must validate both structurally possible forms against the central-directory CRC-32 and size values and the validated archive boundaries. It must accept only one unambiguous valid interpretation. If neither form or more than one form is valid, the archive must be rejected.

Any contradictory, malformed, ambiguous, or unsupported local-header/central-directory relationship must reject the archive.

## 6. Member data ranges, offsets, and overlap

For every member, calculate and validate the complete byte ranges occupied by:
- its local file header;
- its filename and extra-field data;
- its compressed data;
- its data descriptor, when present.

All calculations must use checked arithmetic.

Every referenced range must lie entirely within the saved ZIP artifact and must not overlap:
- another member's local-header/data/descriptor range;
- the central directory;
- the end-of-central-directory structures;
- any other structural record that the parser recognizes.

Reject:
- overlapping member ranges;
- duplicate or conflicting local-header offsets;
- offsets outside the archive;
- offsets pointing into another member's data;
- offsets pointing into the central directory or end records;
- truncated headers, data, descriptors, or directory records;
- impossible lengths or ranges;
- structures whose boundaries cannot be determined unambiguously.

The central directory must be fully readable and its declared entry count, size, and offset must be consistent with the actual parsed structures.

No parser recovery, guessed offset, or permissive interpretation may be used to accept an ambiguous archive.

## 7. Archive boundaries and comments

The accepted archive must begin at byte offset zero with its first local file header.

Reject prepended bytes, self-extracting prefixes, and unexplained data before the first ZIP structure.

The end-of-central-directory record must be valid and must terminate exactly at the end of the saved ZIP artifact.

Reject trailing bytes, unexplained records after the end-of-central-directory record, and truncated or inconsistent end records.

The archive comment length must be zero. Reject non-empty archive comments.

Reject unsupported archive-level structural records or extensions that prevent deterministic validation of the archive boundaries and member ranges.

## 8. Complete-member validation remains mandatory

All members must continue to be inspected and validated, including unselected members.

For every member:
- validate its name and file type;
- reject unsafe paths, directories, symbolic links, encrypted entries, and unsupported types;
- validate permitted compression method and structural relationships;
- stream decompression to completion;
- count actual decompressed bytes;
- enforce per-member and aggregate limits while streaming;
- verify CRC-32 and end-of-stream integrity;
- compare actual sizes with declared metadata.

Only the exact expected date-specific CSV member may be written to the controlled staging location.

Unselected members must be validated without being written to disk.

A failure in any member invalidates the complete archive.

The selected member must be decompressed only according to the lifecycle and independent-verification sequence established by V1.1.5 and its applicable amendments.

## 9. Required offline tests

The offline test suite must include, at minimum:

### 9.1 Actual resource limits
- Member exactly at the actual per-member limit.
- Member one byte above the actual per-member limit.
- Archive exactly at the actual aggregate limit.
- Aggregate one byte above the actual aggregate limit.
- Selected CSV exactly at its actual limit.
- Selected CSV one byte above its actual limit.
- Multiple unselected members collectively exceeding the aggregate limit.
- Integer overflow and invalid counter handling.
- Declared metadata within limits but actual decompression exceeding a limit.

### 9.2 ZIP64 and multi-disk rejection
- ZIP64 end-of-central-directory record.
- ZIP64 locator.
- ZIP64 extra field.
- ZIP64 sentinel values.
- Split archive.
- Nonzero disk number.
- Inconsistent disk entry counts.

### 9.3 Compression methods and encryption
- Valid STORE member.
- Valid DEFLATE member.
- Each unsupported compression method rejected.
- Encrypted member rejected.
- Unsupported encryption flags rejected.
- Unsupported method or encryption in an unselected member rejected.

### 9.4 Structural consistency
- Local and central filenames match.
- Local and central filenames differ.
- Local and central flags differ.
- Local and central compression methods differ.
- Local CRC or sizes contradict central-directory values.
- Valid data descriptor with signature.
- Valid data descriptor without signature.
- Missing, truncated, malformed, or inconsistent data descriptor.
- Duplicate or conflicting local-header offsets.
- Corrupt local-header signature.
- Corrupt central-directory signature.

### 9.5 Range and boundary validation
- Overlapping member data ranges.
- Member data overlapping the central directory.
- Offset outside the archive.
- Offset into another member's data.
- Truncated member data.
- Truncated central directory.
- Invalid central-directory size or offset.
- Prepended bytes.
- Trailing bytes.
- Non-empty archive comment.
- Unsupported archive-level structural record.
- Valid archive ending exactly at the artifact boundary.

### 9.6 Failure behavior
- Any invalid unselected member rejects the archive.
- No unselected member is written to disk.
- No successful receipt is produced after any ZIP validation failure.
- Failure cleanup follows the identity-checked rules in the applicable filesystem amendments.

Tests must use deterministic synthetic archives and must not require live NSE retrieval.

## 10. Approval boundary

This amendment is proposed only.

It does not authorize:
- implementation;
- live NSE retrieval;
- historical backfill;
- modification of source market data;
- training;
- prediction generation;
- deployment.

Implementation must not begin until the complete contract package, including this amendment, has completed independent review and has been explicitly approved.

