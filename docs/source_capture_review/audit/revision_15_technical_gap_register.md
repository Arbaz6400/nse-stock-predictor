# Technical Gap Register: Reconstructed Revision 15 Contract

## 1. Scope and Purpose
This register independently challenges the technical correctness and completeness of HTTP transport, filesystem/registry, and test traceability clauses in the reconstructed Revision 15 contract.

---

## 2. Technical Challenge Findings

### A. HTTP Transport Challenges
1. **Transfer-Encoding and Chunked Framing Details**: While Section 7 mentions chunked framing, the reconstructed text summarizes chunk-size, chunk-extension, and trailer limits as proposed values without exhaustive ABNF grammars. *Correction Required*: Require formal ABNF reference to RFC 9110 / RFC 9112 in future revisions.
2. **ALPN and HTTP/2 Prohibition**: Section 5 explicitly prohibits ALPN h2/h3 and enforces strict HTTP/1.1. While technically sound for deterministic framing, it lacks explicit fallback guidance if the remote server negotiates TLS parameters unexpectedly. *Correction Required*: Specify fail-closed abort on non-HTTP/1.1 ALPN negotiation.

### B. Filesystem and Registry Challenges
1. **Durability UNKNOWN States**: Section 14 classifies syscall errors, but crash recovery during intermediate directory synchronization stages requires explicit journaling or atomic fsync procedures. *Correction Required*: Define explicit recovery states for interrupted parent-directory `fsync`.
2. **Mount Identity Verification**: Section 12 mandates mount identity checks, but specific platform system calls (`statfs` / `fstatfs` magic numbers or `/proc/self/mountinfo` parsing) are not detailed. *Correction Required*: Specify platform-specific mount ID acquisition mechanisms.

### C. Test Traceability Gaps
1. **Lack of Executable Test Scripts**: While Sections 17 and 18 outline logical requirement-to-test mappings, no executable test scripts currently exist in the repository to verify these requirements under fault-injection. *Correction Required*: Acknowledge test traceability as logical design mapping only.
