# NSE Source Capture Contract V1.1.5.4 Amendment

**Status: PROPOSED — NOT APPROVED**
**Version:** 1.1.5.4
**Date:** 2026-12-11
**Amends:** V1.1.5.3
**Related requirements:** V1.1.3 Section 10; V1.1.5.1 Sections 2 and 3; V1.1.5.2 Section 2; V1.1.5.3 Section 2.

---

## 1. Authority and precedence

This amendment clarifies the same-filesystem requirement for the
revised multi-stage publication lifecycle.

It takes precedence over conflicting wording in V1.1.5.3 and its
predecessors only for the filesystem-placement and filesystem-identity
requirements addressed here.

All compatible requirements remain unchanged.

This amendment does not authorize implementation, live retrieval,
or successful-capture production.

## 2. Common evidence filesystem and staging layout

The following namespaces must reside on the same validated evidence
filesystem and mount instance:

- `data/nse_source_evidence/v1/staging/`
- `data/nse_source_evidence/v1/pending_verification/`
- `data/nse_source_evidence/v1/captures/`
- `data/nse_source_evidence/v1/successful_captures/`

The requirement applies to all trading-date directories and
per-attempt or per-capture directories created beneath these
namespaces.

The private staging directory layout is:

`data/nse_source_evidence/v1/staging/YYYY-MM-DD/<attempt_uuid>/<capture_uuid>/`

The date component must be the requested trading date in exact
`YYYY-MM-DD` format.

The attempt component must use the unique attempt UUID required by
the governing contract.

The capture component must use the unique canonical UUIDv4 assigned
to that capture.

All staging directory components must be created using the existing
descriptor-relative, no-follow, exclusive-creation and durable
directory-creation requirements.

The staging directory must remain private and must not be treated as
a provisional or successful capture.

The requirement applies to both directory publication operations
defined by V1.1.5.1:

1. Private staging directory to the pending-verification namespace.
2. Pending-verification directory to the captures namespace.

The registry namespace, including each
`successful_captures/YYYY-MM-DD/` registry date directory, must
also reside on the same validated filesystem and mount instance.

This clarification does not change the four-artifact capture
directory schema or the separate registry-record schema.

## 3. Filesystem and mount identity verification

Before each directory rename, the collector must independently
verify the filesystem and mount identity of:

- The validated source directory.
- The validated destination parent directory.

The checks must use the already validated directory file descriptors.
They must not depend on unvalidated path re-resolution or
symbolic-link-following operations.

The collector must establish both:

1. Equal filesystem device identifiers (`st_dev`) for the source
   directory and destination parent.
2. Equal Linux mount identifiers for the source directory and
   destination parent, obtained through a supported descriptor-based
   interface such as `statx` with `AT_EMPTY_PATH` and the applicable
   mount-ID reporting flag.

The exact syscall, flags, structure fields, runtime support and
error handling must be documented and tested for the actual WSL
kernel and evidence filesystem.

A missing, unsupported, unavailable or ambiguous mount-identity
result must cause a fail-closed result. Equal `st_dev` values alone
are insufficient to establish that a rename will remain within the
same mount instance.

The collector must repeat these checks immediately before each
publication operation. A previous successful check does not replace
the check preceding a later rename.

The collector must also retain the validated directory descriptors
and use them for the required descriptor-relative
`renameat2(RENAME_NOREPLACE)` operation.

The collector must fail closed if:

- Filesystem or mount identity cannot be established.
- Source and destination parent identities differ.
- A directory descriptor no longer identifies the validated object.
- Required metadata checks fail.
- The required atomic no-replace operation is unsupported.

No directory publication may proceed after such a failure.

## 4. No cross-filesystem or cross-mount fallback

The collector must not attempt to work around a filesystem or mount
mismatch by:

- Copying the staging directory into the pending namespace.
- Copying the pending directory into the captures namespace.
- Reconstructing artifacts in the destination filesystem.
- Using ordinary replacing rename.
- Silently substituting a weaker publication operation.

The required Linux `renameat2(RENAME_NOREPLACE)` operation remains
mandatory for both directory publication steps.

A cross-filesystem or cross-mount rename failure is a failed capture
attempt.

Failure handling and cleanup must follow the identity-checked
requirements in the governing contract. Cleanup must not weaken
the no-overwrite, no-follow or containment requirements.

## 5. Required additional offline tests

The implementation test suite must prove:

1. Staging and pending-verification directories on the same
   filesystem and mount instance permit the required publication.
2. Pending-verification and captures directories on the same
   filesystem and mount instance permit the required publication.
3. A staging-to-pending filesystem mismatch is detected before
   publication.
4. A pending-to-captures filesystem mismatch is detected before
   publication.
5. A mount-instance mismatch is detected even when `st_dev`
   values are equal.
6. Filesystem and mount identity are checked independently before
   both publication operations.
7. Missing or unsupported mount-identity information prevents
   publication.
8. A filesystem identity verification failure prevents publication.
9. No copy, replacing rename or weaker fallback occurs after
   a filesystem or mount mismatch.
10. The actual WSL evidence filesystem supports the required
    operations and passes the applicable atomicity and durability
    tests.

These tests must be offline and must not contact NSE.

## 6. Approval boundary

This amendment remains proposed and unapproved.

It does not authorize implementation, live NSE retrieval, historical
backfill, training, prediction generation or deployment.

Implementation and testing require separate explicit approval
after the complete contract package has passed independent review.
