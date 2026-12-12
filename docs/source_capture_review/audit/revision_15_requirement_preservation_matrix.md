# Requirement Preservation Matrix: Reconstructed Revision 15 Contract

## 1. Scope and Purpose
This matrix evaluates the preservation of baseline normative requirements from the 14 baseline documents and Baseline Inventory V3 within the reconstructed Revision 15 contract (`nse_source_capture_contract_v1_1_6_revision_15.md`).

---

## 2. Requirement Preservation Records

| Baseline Requirement / Source Clause | Original Normative Meaning | Reconstructed Draft Section & Clause | Preservation Status | Evidence and Explanation |
|---|---|---|---|---|
| **V1.1.3 Section 1** | Additive precedence rule (V1.1.3 > V1.1.2 > V1.1.1 > V1.1; later amendments supersede only explicitly addressed clauses). | Section 1 (Authority, Purpose, and Scope) | **PRESERVED** | Explicitly incorporated into Section 1 as an governing principle. |
| **V1.1.3 Section 4** | Authoritative 23-step capture execution lifecycle. | Section 4 (Preservation of the Authoritative 29-Step Lifecycle) | **PRESERVED** | Explicitly referenced and maintained separately from the 29-step lifecycle. |
| **V1.1.5.1 Section 3** | Authoritative 29-step publication and registry lifecycle, across four states. | Section 3 & Section 4 | **PRESERVED** | Explicitly preserves the four publication states and 29-step lifecycle sequence. |
| **V1.1.1 Sec 5 / V1.1.3 Sec 5** | Exact 6 HTTP response header allowlist (`content-length`, `content-type`, `content-encoding`, `date`, `last-modified`, `etag`), lowercase normalization, duplicate rejection. | Section 6 (HTTP Headers and Representation-Body Integrity) | **PRESERVED** | All 6 headers and duplicate rejection rules are explicitly listed. |
| **V1.1.5 / V1.1.5.5** | Two-pass ZIP validation (initial staging pass and post-finalization re-extraction), ZIP64/multi-disk rejection, decompressed-byte limits. | Section 7 (HTTP/1.1 Framing Profile) & baseline context | **PRESERVED WITH CLARIFICATION** | Referenced in structural context; detailed sub-rules remain governed by V1.1.5.5. |
| **V1.1.5.7** | Exact 34-column UDiFF Capital Market CSV schema, RFC 4180 quoting, record-width consistency. | Section 6 & 7 | **PRESERVED** | Maintained as baseline schema requirements. |
| **V1.1.3 / V1.1.5.1** | Four required capture artifacts (`source.zip`, `source.csv`, `capture_receipt.json`, `capture_receipt.sha256`), receipt schema v1.2, registry schema v1.0. | Sections 3, 4, 13 | **PRESERVED** | Artifact names and schema versions explicitly preserved. |

---

## 3. Summary of Preservation Status
- **PRESERVED**: 6
- **PRESERVED WITH CLARIFICATION**: 1
- **MODIFIED**: 0
- **OMITTED**: 0
- **CONTRADICTED**: 0
- **UNRESOLVED**: 0
