# NSE Source Capture Contract V1.1.4 Amendment

**Status: PROPOSED — NOT APPROVED**
**Version:** 1.1.4
**Date:** 2026-12-11
**Amends:** V1.1, V1.1.1, V1.1.2, and V1.1.3

---

## 1. Authority and precedence

This amendment supplements the NSE source capture contract package.

If approved, the precedence order is:

1. V1.1.4
2. V1.1.3
3. V1.1.2
4. V1.1.1
5. V1.1

This amendment resolves only the compression-ratio accounting and
selected-member staging ambiguities described below.

All compatible requirements in earlier documents remain applicable.

This amendment does not authorize implementation or live NSE retrieval.

## 2. Compression-ratio policy and resource accounting

V1.1.3 Section 7 is clarified as follows.

### 2.1 Declared-metadata preflight

Before decompression, inspect every ZIP member's declared compressed
and uncompressed sizes.

For each member, calculate the declared compression ratio as:

`declared_uncompressed_size / declared_compressed_size`

A member with a declared compressed size of zero and a non-zero
declared uncompressed size must be rejected.

A member with both sizes zero has a declared ratio of zero.

Reject any member whose declared compression ratio exceeds 100:1.

Reject invalid, negative, overflowing, or contradictory size metadata.

Declared metadata checks are preflight controls only. They are not
proof of actual decompressed size or actual compression ratio.

### 2.2 Actual decompression limits

During streaming decompression, count the exact bytes emitted for
each member and across the complete archive.

Enforce the configured per-member and aggregate decompressed-byte
limits immediately as bytes are emitted.

The actual decompressed-byte limits are authoritative.

Never rely on declared sizes or declared compression ratios instead
of counting actual emitted bytes.

Reject an archive if actual emitted bytes exceed any configured limit,
or if actual decompressed sizes disagree with declared uncompressed
sizes.

### 2.3 Actual compressed-byte accounting

The implementation may calculate an actual runtime compression ratio
only when it can measure the exact compressed bytes consumed for that
member using a documented and tested method.

It must not estimate compressed bytes from buffer sizes, network
read sizes, ZIP metadata, or unrelated file offsets.

If exact compressed-byte consumption cannot be measured reliably,
the implementation must record no runtime ratio measurement and must
not claim that one was verified.

The declared 100:1 preflight check and actual decompressed-byte limits
remain mandatory regardless.

If exact runtime compressed-byte accounting is implemented and a
measured ratio exceeds 100:1, reject the archive.

The response-body size limit remains an independent limit on the
complete downloaded ZIP body.

Tests must cover:
- Declared ratio above 100:1.
- Zero compressed size with non-zero uncompressed size.
- Both declared sizes zero.
- Actual decompressed-byte limit exceeded despite acceptable declared
  metadata.
- Declared and actual uncompressed-size mismatch.
- Runtime ratio measurement behavior when exact measurement is
  supported.
- No fabricated runtime ratio when exact measurement is unavailable.

## 3. Single-pass selected-member staging

V1.1.3 Section 7's extraction sequence is clarified.

The implementation must not decompress the selected CSV twice merely
to validate it and then extract it.

After the ZIP central directory and all member metadata have passed
preflight:

1. Create a private, uniquely named temporary file inside the
   descriptor-validated capture staging directory.
2. Stream every ZIP member through decompression validation.
3. For the single expected CSV member, write the exact emitted bytes
   to that private temporary file while counting and hashing them.
4. For every unselected member, count and validate emitted bytes but
   discard them without writing them to disk.
5. Verify CRC, end-of-stream integrity, actual sizes, and resource
   limits for every member.
6. Confirm that exactly one expected CSV member exists and that its
   complete stream passed validation.
7. Only after every member passes, publish the private temporary file
   as `source.csv` within the staging directory using a descriptor-
   relative, no-replace operation.
8. Reopen `source.csv` using descriptor-relative operations and
   independently verify its exact size and SHA-256.
9. Continue with CSV parsing and semantic validation.

The private temporary file must:
- Be created with exclusive creation and no-follow protections.
- Have a generated name that cannot collide with an existing entry.
- Remain inside the validated staging directory.
- Never be treated as a completed artifact.
- Never be included in the receipt.
- Be removed on every failure path.

If cleanup fails, report the cleanup failure and fail closed.

The temporary file must not be renamed to `source.csv` until every ZIP
member has passed complete validation.

No unselected member may ever be written to disk.

The final capture directory must contain only the four files specified
by V1.1.3 Section 3.

## 4. Required offline tests

In addition to all earlier contract tests, prove:

1. Selected CSV is decompressed only once.
2. Unselected members are fully validated and never written to disk.
3. A corrupt unselected member prevents publication of `source.csv`.
4. A CRC failure prevents publication of `source.csv`.
5. An aggregate resource-limit breach removes the private temporary
   file and prevents successful capture publication.
6. A successful archive publishes the exact selected bytes as
   `source.csv`.
7. Temporary-file cleanup is attempted on every failure path.
8. No temporary file appears in the final capture directory.
9. Declared ratio checks and actual decompressed-byte limits operate
   independently.
10. No runtime compression ratio is claimed without exact compressed-
    byte measurement.

All tests must use synthetic offline fixtures.

No test may contact live NSE or modify existing research datasets.

## 5. Approval boundary

This amendment remains:

**PROPOSED — NOT APPROVED**

It does not authorize implementation, live retrieval, historical
backfill, model training, prediction generation, or deployment.

The complete contract package must be reviewed and explicitly approved
before implementation begins.

---

**End of NSE Source Capture Contract V1.1.4 Amendment**
