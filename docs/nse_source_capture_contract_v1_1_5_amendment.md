# NSE Source Capture Contract V1.1.5 Amendment

**Status: PROPOSED — NOT APPROVED**
**Version:** 1.1.5
**Date:** 2026-12-11
**Amends:** V1.1.4
**Related requirements:** V1.1.1 Section 9; V1.1.3 Section 7

---

## 1. Authority and precedence

This amendment supplements the NSE source capture contract package.

If approved, the precedence order is:

1. V1.1.5
2. V1.1.4
3. V1.1.3
4. V1.1.2
5. V1.1.1
6. V1.1

This amendment resolves only the interaction between the
single-pass selected-member staging requirement and the
receipt-to-artifact re-extraction requirement.

All compatible requirements in earlier documents remain applicable.

This amendment does not authorize implementation or live NSE retrieval.

## 2. Two distinct selected-member decompression operations

V1.1.4 Section 3 requires a single-pass archive-validation and
selected-member staging operation.

V1.1.1 Section 9, item 11, separately requires re-extracting the
selected member from the saved ZIP and verifying that its bytes and
hash match the CSV artifact. Section 9 also requires receipt-to-artifact
checks before finalization and again after finalization.

These requirements are reconciled as follows.

### 2.1 Initial archive-validation and staging pass

The initial pass must follow V1.1.4 Section 3.

During this pass:

1. Every ZIP member must be streamed through decompression validation.
2. The selected CSV member must be decompressed exactly once.
3. Its emitted bytes must be written to the private staging temporary
   file while being counted and hashed.
4. Every unselected member must be validated and discarded without
   writing it to disk.
5. Every member must pass the required CRC, end-of-stream, size, and
   resource-limit checks before the selected temporary file is
   published as staging `source.csv`.

The initial pass must not decompress the selected member a second time
for the purpose of staging or initial validation.

### 2.2 Pre-finalization artifact binding

Before finalization, verify that:

- The selected member's byte count and SHA-256 recorded during the
  initial pass match the staged `source.csv`.
- The staged `source.csv` independently reopens and hashes to the
  same byte count and SHA-256.
- The receipt's CSV artifact fields match those verified values.
- The saved ZIP's byte count and SHA-256 match the receipt's ZIP
  artifact fields.

These checks do not require another decompression pass because the
selected member's emitted bytes were counted and hashed during the
initial pass.

### 2.3 Post-finalization independent re-extraction

After atomic finalization, perform a separate artifact-binding
verification against the finalized files.

1. Reopen the finalized `source.zip` using descriptor-relative,
   no-follow filesystem operations.
2. Revalidate the archive sufficiently to identify the exact expected
   date-specific CSV member safely.
3. Stream-decompress that selected member from the finalized ZIP.
4. Count and hash the exact emitted bytes without writing them to disk.
5. Verify decompression completion, CRC, and the selected member's
   actual size against its declared uncompressed size.
6. Independently reopen and hash the finalized `source.csv`.
7. Require the re-extracted member's byte count and SHA-256 to equal
   the finalized CSV's byte count and SHA-256.
8. Require both values to equal the corresponding receipt artifact
   fields.
9. Reverify the finalized ZIP's byte count and SHA-256 against the
   receipt.

The post-finalization re-extraction must not create another CSV file,
temporary file, or other artifact in the final capture directory.

A mismatch, decompression error, CRC failure, unsafe member structure,
or artifact-hash mismatch must cause verification to fail.

A failed post-finalization verification must not be reported as a
successful capture. Preserve the failed-attempt evidence according
to the applicable failure-handling requirements; do not silently
accept or repair the finalized capture.

## 3. Meaning of the single-pass requirement

V1.1.4 Section 3's prohibition on decompressing the selected CSV
twice applies to the initial archive-validation and staging operation.

It does not prohibit the separate post-finalization re-extraction
required by V1.1.1 Section 9.

Accordingly:

- Initial archive-validation and staging: one selected-member
  decompression.
- Pre-finalization artifact binding: reuse the initial pass's
  emitted-byte count and hash, and independently hash staged files.
- Post-finalization artifact binding: one additional selected-member
  decompression from the finalized saved ZIP, streamed without
  writing the member to disk.

No additional decompression is permitted beyond these defined
operations.

## 4. Required offline tests

Add tests proving:

1. The initial archive-validation pass decompresses the selected
   member exactly once.
2. All unselected members are fully validated during the initial pass
   and are never written to disk.
3. Pre-finalization artifact binding uses the initial pass's selected
   member byte count and hash and independently hashes staged files.
4. Post-finalization verification reopens the finalized ZIP and
   independently streams the selected member.
5. Post-finalization re-extraction writes no extracted CSV or
   temporary artifact to disk.
6. The post-finalization selected-member byte count and SHA-256 must
   match the finalized CSV and receipt.
7. A modified or corrupted finalized ZIP fails post-finalization
   verification.
8. A modified finalized CSV fails post-finalization verification.
9. CRC, decompression, size, and hash mismatches fail closed.
10. A post-finalization verification failure is never reported as a
    successful capture.
11. The final capture directory still contains exactly the four
    files specified by V1.1.3 Section 3.

All tests must use synthetic offline fixtures.

No test may contact live NSE or modify existing research datasets.

## 5. Approval boundary

This amendment remains:

**PROPOSED — NOT APPROVED**

It does not authorize implementation, live retrieval, historical
backfill, model training, prediction generation, or deployment.

The complete contract package must be reviewed and explicitly
approved before implementation begins.

---

**End of NSE Source Capture Contract V1.1.5 Amendment**
