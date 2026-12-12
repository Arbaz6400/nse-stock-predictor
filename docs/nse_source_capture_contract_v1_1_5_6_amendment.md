# NSE Source Capture Contract V1.1.5.6 Amendment

**Status: PROPOSED — NOT APPROVED**
**Version:** 1.1.5.6
**Date:** 2026-12-11
**Amends:** V1.1.5.5
**Scope:** ZIP general-purpose flags and extra-field validation.

---

## 1. Authority and precedence

This amendment supplements V1.1.5.5.

For general-purpose ZIP flags and extra-field acceptance and validation,
this amendment takes precedence over conflicting earlier requirements.

All compatible requirements in V1.1 and its amendments remain applicable.

This amendment does not weaken ZIP64 rejection, compression-method
restrictions, complete-member validation, resource limits, CRC checks,
archive-boundary validation, or the selected-member lifecycle.

All requirements remain proposed until the complete contract package
is explicitly approved.

## 2. General-purpose bit flags

The accepted general-purpose bit-flag profile is deliberately narrow.

Only the following bits may be set:

- Bit 3 (value `0x0008`): data descriptor follows compressed member data.
- Bit 11 (value `0x0800`): filename and comment fields use UTF-8 encoding.

All other general-purpose bits must be zero.

In particular, reject:
- traditional encryption;
- enhanced or strong encryption;
- patched-data and masked-header features;
- unsupported compression-option bits;
- reserved or unknown general-purpose bits.

The permitted mask is exactly `0x0808`.

For every member:
- local-header flags and central-directory flags must match exactly;
- bit 3 must be handled using the data-descriptor rules in V1.1.5.5;
- when bit 11 is set, filename bytes must decode as strict UTF-8;
- when bit 11 is clear, filename bytes must be decoded using the ZIP
  default CP437 interpretation;
- the central-directory per-member comment length must be zero;
- no per-member comment content is accepted, regardless of bit 11;
- the decoded member name must still pass all existing exact-name,
  path-safety, and file-type requirements.

The expected date-specific CSV filename must match exactly after
decoding. No Unicode normalization, case folding, replacement
characters, or permissive decoding is permitted.

A flag combination outside this profile rejects the complete archive,
including when it occurs in an unselected member.

## 3. Extra-field parsing

Every local-header and central-directory extra-field area must be
parsed as a complete sequence of records.

Each record consists of:
- a two-byte little-endian header ID;
- a two-byte little-endian data length;
- exactly that many payload bytes.

Reject:
- truncated record headers;
- payloads shorter than their declared lengths;
- trailing bytes that cannot form a complete record;
- duplicate header IDs within one extra-field area;
- unknown or unsupported header IDs;
- ZIP64 extra fields;
- contradictory or malformed field representations.

No parser may skip malformed bytes, ignore an incomplete trailing
record, or recover by searching for a later plausible header.

The only permitted extra-field IDs under this profile are:
- `0x5455`: Extended Timestamp;
- `0x7875`: New Unix UID/GID.

Each permitted ID may occur at most once in each extra-field area.

For the selected expected CSV member, both fields must be present
exactly once in both the local header and the corresponding
central-directory entry, following the formats defined in Sections 4
and 5.

For unselected members, both extra-field areas may be empty. If an
unselected member contains extra fields, only the permitted IDs are
accepted, and every present field must pass the same structural and
local/central consistency checks defined in this amendment. Neither
field is required to be present in an unselected member.

A future source archive that changes the selected member's required
fields or introduces an unsupported extra-field representation must
not be accepted automatically. Its format requires separate review.

## 4. Extended Timestamp field: 0x5455

For any member containing this field, its local-header occurrence
must use the following NSE-profile form. The selected expected CSV
member is required to contain this field:

- Header ID: `0x5455`.
- Data length: 9 bytes.
- Flags byte: `0x03`.
- Four-byte little-endian modification timestamp.
- Four-byte little-endian access timestamp.

For any member containing this field, its central-directory
occurrence must use the following NSE-profile form. The selected
expected CSV member is required to contain this field:

- Header ID: `0x5455`.
- Data length: 5 bytes.
- Flags byte: `0x03`.
- Four-byte little-endian modification timestamp.

The central-directory flags byte refers to the timestamp fields
present in the local-header record. The central-directory payload
contains only the modification timestamp; it does not contain the
local access timestamp.

The local and central modification timestamps must match exactly.

The local access timestamp is structurally validated but is not used
as capture time, source publication time, retrieval time, or evidence
of market-data availability.

Reject any other flags value, payload length, duplicate field,
truncated timestamp, or local/central modification-time mismatch.

These rules define the currently accepted NSE source profile; they do
not authorize permissive acceptance of other Extended Timestamp
variants.

## 5. New Unix UID/GID field: 0x7875

For any member containing `0x7875`, exactly one occurrence must
appear in each of its local-header and central-directory extra-field
areas. The selected expected CSV member is required to contain this
field.

Each field must have exactly 11 payload bytes with this structure:

- Version: one byte, value `1`.
- UID length: one byte, value `4`.
- UID: four bytes, unsigned little-endian.
- GID length: one byte, value `4`.
- GID: four bytes, unsigned little-endian.

The local and central payloads must match byte-for-byte.

The parser must validate the version, lengths, complete payload,
and exact field boundary before accepting the field.

UID and GID values are informational archive metadata only. They must
not determine filesystem ownership, permissions, authorization,
identity, or the location of extracted files.

The implementation must not apply ownership metadata from this field
to any created file or directory.

Any other version, UID/GID length, payload size, duplicate field,
or local/central mismatch rejects the archive.

This is an explicit accepted-source-profile rule based on the NSE
archives inspected for this contract. It must not be generalized to
unreviewed ZIP producers or future NSE format changes.

## 6. Cross-field and archive consistency

For every member, the implementation must:
- parse local and central extra fields independently;
- enforce the mandatory-presence rule for the selected expected CSV
  member and the optional-presence rule for unselected members;
- validate every extra field that is present against its exact
  field-specific format in Sections 4 and 5;
- verify the required local/central relationship for every present
  field;
- include all extra-field bytes in the validated local-header and
  central-directory range calculations;
- reject extra-field lengths that overflow or exceed their enclosing
  structural boundaries.

An unselected member may have no extra fields. If it contains one
permitted field, that field must occur in both its local and central
extra-field areas and must satisfy the applicable format and
consistency requirements. It is not required to contain the other
permitted field.

The implementation must not require the complete local and central
extra-field byte sequences to be identical. The two `0x5455`
representations intentionally have different lengths.

No extra-field content may override the authoritative filename,
compression method, flags, CRC, sizes, offsets, or member type from
the validated ZIP structures.

## 7. Required offline tests

The cumulative offline tests required by V1.1 and all amendments
remain mandatory. This section adds tests for this amendment.

### 7.1 General-purpose flags

- Flags `0x0000` accepted.
- Bit 3 accepted with a structurally valid data descriptor.
- Bit 11 accepted with a strictly valid UTF-8 filename.
- Bit 3 and bit 11 together accepted when all related structures
  are valid.
- With bit 3 set, local CRC and both local size fields all zero.
- With bit 3 set, local CRC and both local size fields equal the
  corresponding central-directory values.
- With bit 3 set, mixed zero and matching local CRC/size placeholders.
- With bit 3 set, any contradictory nonzero local CRC or size value
  rejected.
- Every other individual general-purpose bit rejected.
- Multiple unsupported bits rejected.
- Local and central flags differing rejected.
- Unsupported flags in an unselected member reject the archive.
- Invalid UTF-8 when bit 11 is set rejected.
- Invalid filename decoding under the selected encoding rejected.
- Nonzero central-directory per-member comment length rejected,
  whether bit 11 is set or clear.

### 7.2 Extra-field record parsing

- Valid sequence containing exactly the two permitted fields.
- Truncated extra-field header.
- Declared payload longer than remaining bytes.
- Incomplete trailing bytes.
- Duplicate `0x5455`.
- Duplicate `0x7875`.
- Unknown extra-field ID.
- ZIP64 extra-field ID `0x0001`.
- Extra-field length crossing its enclosing header boundary.
- Invalid extra fields in an unselected member.

### 7.3 Extended Timestamp

- Exact accepted local representation.
- Exact accepted central representation.
- Matching local and central modification timestamps.
- Local and central modification timestamps differing.
- Wrong flags byte.
- Wrong local payload length.
- Wrong central payload length.
- Missing modification timestamp.
- Truncated access timestamp.
- Duplicate timestamp field.

### 7.4 New Unix UID/GID

- Exact accepted 11-byte payload.
- Unsupported version.
- UID length other than four.
- GID length other than four.
- Truncated UID or GID.
- Extra payload bytes.
- Local and central payloads differing.
- Duplicate UID/GID field.
- Ownership metadata is never applied to extracted files.

### 7.5 Combined and source-profile tests

- Single-member archive matching the inspected NSE profile.
- Multi-member archive whose selected CSV has both required fields
  and whose unselected member has empty extra-field areas.
- Multi-member archive whose selected CSV has both required fields
  and whose unselected member has valid permitted extra fields.
- Unselected member with only one of the permitted fields, validated
  according to the same structural and consistency rules.
- Archive with valid timestamp and invalid UID/GID field.
- Archive with valid UID/GID and invalid timestamp field.
- Archive with both fields valid but local/central relationships invalid.
- Archive with an unsupported extra field in an unselected member.
- All five saved December 2026 NSE ZIP archives pass the offline
  compatibility test without live network access.

Tests must be deterministic and must not require live NSE retrieval.

## 8. Approval boundary

This amendment is proposed only.

It does not authorize:
- implementation;
- live NSE retrieval;
- historical backfill;
- modification of source market data;
- training;
- prediction generation;
- deployment.

Implementation must not begin until the complete contract package,
including this amendment, has completed independent review and has
been explicitly approved.
