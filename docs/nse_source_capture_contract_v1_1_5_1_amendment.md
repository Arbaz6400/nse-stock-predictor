# NSE Source Capture Contract V1.1.5.1 Amendment

**Status: PROPOSED — NOT APPROVED**
**Version:** 1.1.5.1
**Date:** 2026-12-11
**Amends:** V1.1.5
**Related requirements:** V1.1.1 Sections 9 and 12; V1.1.2 Sections 4 and 5; V1.1.3 Sections 3, 4, 10 and 11; V1.1.4 Section 3

---

## 1. Authority and precedence

This amendment supplements V1.1.5 and resolves the distinction between
provisional publication, post-publication verification, and successful
capture publication.

If approved, the precedence order is:

1. V1.1.5.1
2. V1.1.5
3. V1.1.4
4. V1.1.3
5. V1.1.2
6. V1.1.1
7. V1.1

Only requirements explicitly superseded or clarified by this amendment
are changed. All compatible earlier requirements remain applicable.

This amendment does not authorize implementation or live NSE retrieval.

## 2. Publication states

The capture lifecycle must distinguish four states:

1. Private staging.
2. Provisional publication pending independent verification.
3. Successful-capture directory publication, pending durable registry
   publication.
4. Registered successful capture.

A directory in any of the first three states must not be consumed as
successful evidence.

The successful-capture namespace is exclusively:

`data/nse_source_evidence/v1/captures/YYYY-MM-DD/<capture_uuid>/`

A provisional namespace is defined:

`data/nse_source_evidence/v1/pending_verification/YYYY-MM-DD/<capture_uuid>/`

A durable successful-capture registry namespace is defined:

`data/nse_source_evidence/v1/successful_captures/YYYY-MM-DD/<capture_uuid>.json`

The pending-verification namespace:

- Is reserved exclusively for captures awaiting independent verification.
- Must not be scanned or consumed by successful-capture consumers.
- Must not be interpreted as a successful capture.
- Must use the same capture UUID as the intended successful destination.
- Must contain exactly the four capture artifacts specified by V1.1.3
  Section 3.
- Must not contain additional markers, temporary files, or diagnostic files.

The successful-capture directory must also contain exactly the four
capture artifacts specified by V1.1.3 Section 3. The registry record
is stored separately and must never be placed inside the capture directory.

The registry namespace is the authoritative durable index of captures
eligible for consumption. A directory's presence under `captures/`
does not establish successful-capture status.

The evidence root, date directories, pending directories, capture
directories, and registry directories must be created and accessed
using the descriptor-relative filesystem protections already required
by V1.1.2.

Pending, captures, and registry namespaces must reside on the same
validated evidence filesystem. Registry publication must use atomic
no-replace semantics.

## 3. Authoritative publication and registry lifecycle

This section supersedes the publication ordering in V1.1.3 Section 4
and clarifies the artifact-binding sequence in V1.1.1 Section 9 and
V1.1.5 Sections 2 and 3.

The mandatory lifecycle is:

1. Validate the requested date and configured evidence root.
2. Create a unique attempt UUID, a unique capture UUIDv4, and an
   isolated staging directory.
3. Construct and validate the exact requested NSE URL.
4. Execute the complete pre-retrieval clock snapshot.
5. Record retrieval start timestamps.
6. Issue the HTTPS request with automatic redirects disabled.
7. Validate and record every redirect before following it.
8. Stream the complete response body into staging as `source.zip`,
   hashing and counting exact response-body bytes.
9. Close the response stream successfully.
10. Record retrieval completion timestamps.
11. Execute the complete post-retrieval clock snapshot.
12. Validate the HTTP response status, headers, and body size.
13. Perform the complete ZIP validation and selected-member staging
    operation required by V1.1.4 and V1.1.5.
14. Validate the complete CSV structure and applicable semantics.
15. Construct the canonical receipt and checksum sidecar.
16. Verify all staged files, receipt relationships, paths, and
    permissions.
17. Flush the staged artifact files and staging directory to durable
    storage using the required Linux synchronization operations.
18. Atomically publish the complete staging directory into
    `pending_verification/YYYY-MM-DD/<capture_uuid>/` using
    `renameat2(RENAME_NOREPLACE)` and the validated directory
    descriptors. Synchronize the affected parent directories.
    This is artifact finalization, not successful-capture publication.
19. Reopen the provisional directory using descriptor-relative,
    no-follow operations.
20. Independently verify the provisional directory's receipt,
    sidecar, ZIP, CSV, hashes, sizes, paths, file types, link counts,
    and permissions.
21. Perform the independent selected-member re-extraction from the
    provisional directory's saved `source.zip` as specified by
    V1.1.5, streaming and hashing without writing another CSV file
    or temporary artifact.
22. Require the re-extracted selected-member byte count and SHA-256
    to match the provisional `source.csv` and receipt.
23. If any verification fails, do not promote the directory into
    `captures/`.
24. If every provisional verification succeeds, atomically promote
    the complete provisional directory into
    `captures/YYYY-MM-DD/<capture_uuid>/` using
    `renameat2(RENAME_NOREPLACE)` and the validated directory
    descriptors. Synchronize the affected parent directories.
25. Reopen the promoted directory using descriptor-relative,
    no-follow operations. Verify the receipt, sidecar, ZIP, CSV,
    hashes, sizes, paths, file types, link counts, permissions,
    and directory and file identities against the verified
    provisional artifacts. This post-promotion verification must
    not decompress the ZIP again.
26. Construct the successful-capture registry record using the
    exact schema and bindings defined in Section 4. The record
    must be based on the post-promotion verification results.
27. Atomically publish the registry record using exclusive creation
    and `renameat2(RENAME_NOREPLACE)` within the validated registry
    date directory. Synchronize the registry record and its parent
    directory as specified in Section 4.
28. Reopen and validate the published registry record and verify
    that its capture path, receipt hash, directory identity, and
    artifact bindings still match the promoted capture.
29. Only after every check in step 28 succeeds may the collector
    return an explicit successful-capture result and print the
    verified receipt SHA-256 digest.

No successful-capture signal, success result, or successful-capture
record may be emitted before step 29 succeeds.

A capture is eligible for consumption only when its exact path is
referenced by a valid durable registry record and all registry
bindings still verify.

Consumers must never infer success by scanning or trusting directory
presence alone.

## 4. Verification, registry schema, and durability semantics

### 4.1 Artifact finalization

Artifact finalization is the atomic move from private staging into
the pending-verification namespace.

It makes the complete four-file directory available for independent
post-publication verification, but does not make it a successful
capture.

### 4.2 Post-publication verification

The independent ZIP-to-CSV re-extraction required by V1.1.5 must occur
after artifact finalization, against the saved ZIP in the
pending-verification directory.

The selected member must be streamed and hashed without writing another
CSV file or temporary artifact.

All receipt-to-artifact checks required before and after artifact
finalization must be completed before successful promotion.

### 4.3 Successful-capture publication and post-promotion verification

Successful-capture directory publication is the atomic no-replace
promotion from pending verification into the canonical captures
namespace.

After promotion, the collector must reopen the promoted directory and
independently recheck all receipt, sidecar, artifact, hash, size, path,
file-type, link-count, permission, and identity requirements.

The post-promotion checks must establish that the promoted directory
and its four files are the same verified directory and files that
were present in pending verification. The implementation must use
descriptor-relative operations and verify the relevant filesystem
identities; it must not rely only on path strings.

No additional ZIP decompression is required after successful promotion.
The post-promotion verification must independently hash the saved
artifacts and verify their bindings to the receipt.

Directory publication alone does not authorize consumption and does
not establish durable successful-capture status.

### 4.4 Successful-capture registry record

Exactly one registry record is defined for each successful capture:

`successful_captures/YYYY-MM-DD/<capture_uuid>.json`

The registry record must be canonical JSON encoded as UTF-8, with
object keys sorted, compact separators, no insignificant whitespace,
and no NaN or Infinity values.

The required schema is:

- `schema_version`: the literal string `1.0`.
- `trading_date`: the requested trading date in `YYYY-MM-DD`.
- `capture_uuid`: the capture UUIDv4.
- `capture_relative_path`: the exact normalized relative path from
  the evidence root to the successful capture directory.
- `receipt_sha256`: the lowercase SHA-256 digest of the exact
  `capture_receipt.json` bytes.
- `capture_directory_identity`: an object containing the verified
  filesystem device and inode identifiers for the promoted directory.
- `artifacts`: an array containing exactly four entries, one each
  for `source.zip`, `source.csv`, `capture_receipt.json`, and
  `capture_receipt.sha256`.

Each artifact entry must contain:

- `path`: the exact basename of the artifact.
- `size_bytes`: its exact byte size as a non-negative integer.
- `sha256`: the lowercase SHA-256 digest of its exact bytes.
- `device`: the verified filesystem device identifier.
- `inode`: the verified filesystem inode identifier.

Artifact entries must appear in the exact order listed above.
Duplicate or additional artifact entries are forbidden.

All paths must be safe relative paths. Absolute paths, parent
traversal, alternate separators, and paths resolving outside the
evidence root are forbidden.

The registry record is a durable local verification index, not an
independent cryptographic trust anchor. It does not make the local
evidence tamper-proof or protect against an administrator or process
with sufficient privileges.

### 4.5 Atomic and durable registry publication

The registry date directory must be securely created and opened
using descriptor-relative, no-follow operations.

The registry record must be written to a uniquely named temporary
file in that same validated date directory. The temporary file must
be created exclusively with no-follow protections.

The implementation must:

1. Write the complete canonical registry JSON.
2. Flush the registry file using `fsync`.
3. Atomically rename the temporary file to the final UUID-based
   registry filename using `renameat2(RENAME_NOREPLACE)`.
4. Flush the registry date directory using `fsync`.
5. Reopen the published registry record descriptor-relatively.
6. Validate its canonical serialization, exact schema, and all
   capture bindings.

The temporary registry file must be removed on failure where safe.
It must never be mistaken for a published registry record.

Before registry publication, the capture artifacts and containing
capture directory must have been synchronized to durable storage.
The successful-capture parent directory must also have been
synchronized after promotion.

A success result must not be returned until the registry file and
registry date directory synchronization operations have succeeded
and the published record has been reopened and verified.

### 4.6 Consumer verification

A consumer must discover eligible captures through valid registry
records, not by scanning the captures namespace.

For every candidate registry record, the consumer must:

1. Open the registry and capture paths using descriptor-relative,
   no-follow operations.
2. Validate the exact registry schema and canonical JSON encoding.
3. Validate the trading date, capture UUID, and exact expected
   relative capture path.
4. Verify the capture directory device and inode identifiers.
5. Verify that exactly the four required artifacts exist.
6. Verify each artifact's type, link count, device, inode, size,
   and SHA-256 against the registry record.
7. Verify the receipt sidecar and receipt-to-artifact bindings.
8. Reject the capture if any field, file, identity, permission,
   hash, or path check fails.

Missing, malformed, noncanonical, conflicting, or unverifiable
registry records must fail closed. Consumers must not reconstruct
success from capture directory presence after restart.

### 4.7 Collision and duplicate handling

Registry publication must never replace an existing record.

If the UUID-based registry destination already exists, publication
must fail closed. The implementation must not overwrite, merge,
repair, or silently adopt the existing record.

A conflicting or malformed existing registry record must be reported
as a registry collision or integrity failure.

A capture UUID collision must never cause an existing capture or
registry record to be modified.

### 4.8 Success boundary

The durable successful-capture boundary is the successful publication,
synchronization, reopening, and complete validation of the registry
record.

The collector may return success only after that boundary.

A crash before durable registry publication leaves the capture
unregistered and ineligible for consumption.

A crash after durable registry publication but before the caller
receives the return value leaves a registry record that consumers
may independently validate and use.

No additional ZIP decompression is required after promotion.

## 5. Failure handling

If any required operation before successful-capture registry
publication fails:

1. The attempt must never be reported as successful.
2. Pending or staging artifacts must be cleaned up where safe.
3. Cleanup failures must be reported explicitly.
4. If diagnostic retention is enabled, retain only the existing
   V1.1.1/V1.1.3 failed-attempt schema beneath:

   `data/nse_source_evidence/v1/failed_attempts/YYYY-MM-DD/<attempt_uuid>/`

5. A failed-attempt directory must contain only `failure.json` and
   optional bounded, explicitly allowlisted diagnostic text files.
6. The failed-attempt directory must not contain `source.zip`,
   `source.csv`, a purported successful receipt, or a success sidecar.
7. A pending-verification directory left behind because safe cleanup
   failed must remain ineligible for consumption and be reported
   as an unresolved provisional artifact.

If post-promotion verification fails:

1. The collector must not publish a registry record or return success.
2. The collector must attempt safe removal of the just-promoted
   directory using descriptor-relative operations.
3. Removal is permitted only after verifying that the directory
   identity is the exact directory created by this attempt and that
   the required no-follow and containment protections remain valid.
4. The collector must not remove, replace, or modify a directory
   whose identity cannot be established as belonging to this attempt.
5. If safe removal cannot be established or completed, the directory
   must be reported as an unresolved, unregistered publication.
6. The unregistered directory remains ineligible for consumption.

If registry publication or registry verification fails:

1. The collector must not return success.
2. It must not create a second or replacement registry record to
   bypass the failure.
3. It must attempt safe cleanup of any temporary registry file.
4. It may remove the promoted capture only if no valid registry
   record references it and its exact directory identity is
   established as belonging to this attempt.
5. If registry state is ambiguous, the collector must not delete
   the capture or any registry record. It must report the unresolved
   state and fail closed.
6. Any registry record that was durably published and validates
   against the capture remains a durable success record even if
   the process crashes before returning to its caller.

A process interruption before durable registry publication must
leave the capture ineligible for consumption.

A process interruption after durable registry publication must leave
a record that consumers can independently validate after restart.

No failed or pending attempt may modify an existing successful capture.
No registry publication may replace an existing registry record.

## 6. Required offline tests

Add tests proving:

1. Staging publication targets only the pending-verification namespace.
2. Pending directories are never recognized as successful captures.
3. Consumers discover eligible captures through registry records,
   not by scanning the captures namespace.
4. Consumers reject captures without a valid registry record.
5. The pending and successful capture directories each contain
   exactly the four required artifacts.
6. Independent post-publication re-extraction operates on the saved
   ZIP inside the pending directory.
7. Re-extraction writes no additional CSV or temporary artifact.
8. A selected-member byte-count or hash mismatch prevents promotion.
9. A CRC, decompression, receipt, sidecar, permission, or path
   verification failure before promotion prevents promotion.
10. Successful promotion uses descriptor-relative
    `renameat2(RENAME_NOREPLACE)`.
11. Successful promotion cannot overwrite an existing capture.
12. The promoted directory preserves the verified artifact contents
    and directory and file identities.
13. Post-promotion verification reopens the promoted directory and
    verifies receipt, sidecar, artifact hashes, sizes, paths, file
    types, link counts, permissions, and identities.
14. Post-promotion verification performs no additional ZIP
    decompression.
15. The registry record has the exact required schema, canonical
    serialization, artifact order, and path constraints.
16. Registry artifact hashes, sizes, device identifiers, inode
    identifiers, receipt hash, and capture-directory identity match
    the promoted capture.
17. Registry temporary files are exclusive, no-follow, and never
    mistaken for published registry records.
18. Registry publication uses atomic descriptor-relative
    `renameat2(RENAME_NOREPLACE)`.
19. Registry publication synchronizes the registry file and parent
    directory before success is returned.
20. Registry publication cannot overwrite an existing record.
21. Missing, malformed, noncanonical, conflicting, or corrupt
    registry records cause consumers to fail closed.
22. A post-promotion verification mismatch prevents registry
    publication and prevents success.
23. Registry publication failure prevents success and follows the
    specified safe cleanup and unresolved-state rules.
24. A process interruption before durable registry publication
    leaves the capture ineligible for consumption.
25. A process interruption after durable registry publication
    leaves a record that consumers can validate after restart.
26. No success signal or receipt digest is emitted before the
    registry record is durably published and verified.
27. Failed attempts are retained only according to the existing
    failed-attempt schema.
28. Cleanup failure leaves no false success indication and reports
    unresolved pending, promoted, or registry artifacts.
29. Concurrent capture and registry publication attempts cannot
    overwrite or alter an existing successful capture or record.
30. Both directory publication operations and registry publication
    fail closed if required Linux filesystem semantics are unavailable.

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

**End of NSE Source Capture Contract V1.1.5.1 Amendment**
