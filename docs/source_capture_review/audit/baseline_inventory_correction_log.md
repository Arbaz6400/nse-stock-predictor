# Correction Log and Defect Register: NSE Source Capture Baseline Inventory Revision 2

## 1. Scope and Purpose

This correction log documents all discrepancies, omissions, and classification errors identified in the initial baseline inventory (`baseline_inventory.md`) and its subsequent independent self-audit (`baseline_inventory_independent_audit.md`), providing verified corrections based on direct inspection of the 14 original baseline source documents.

---

## 2. Comprehensive Defect Register

### DEF-01: Lifecycle Sequence Granularity and Omission
- **Source Document**: `docs/nse_source_capture_contract_v1_1_3_amendment.md` (Section 4) and `docs/nse_source_capture_contract_v1_1_5_1_amendment.md` (Section 3).
- **Original Inventory Section**: Section 3 (Capture Lifecycle).
- **Nature of Discrepancy**: The initial inventory summarized the capture lifecycle in broad paragraphs without capturing the precise multi-step operational sequences (the 20-step lifecycle in V1.1.3 and the 30-step lifecycle in V1.1.5.1).
- **Self-Audit Identification**: Identified as a medium-severity gap in the independent audit report, but omitted from the audit's formal defect table.
- **Verified Correction**: The revised inventory (`baseline_inventory_v2.md`) explicitly records both the 20-step lifecycle (V1.1.3 Section 4) and the 30-step publication & registry lifecycle (V1.1.5.1 Section 3) with exact step-by-step numbering and source references.
- **Severity**: Medium.

### DEF-02: ZIP Resource Limits and Decompression Specifications
- **Source Document**: `docs/nse_source_capture_contract_v1_1_5_amendment.md` and `docs/nse_source_capture_contract_v1_1_5_5_amendment.md`.
- **Original Inventory Section**: Section 3 & Section 6.
- **Nature of Discrepancy**: The initial inventory summarized ZIP validation too broadly, missing specific multi-pass validation rules (initial staging validation vs. post-finalization re-extraction), explicit byte limits, ZIP64/multi-disk rejection, and local/central directory consistency checks.
- **Self-Audit Identification**: Identified in self-audit narrative and defect table (DEF-02).
- **Verified Correction**: The revised inventory explicitly details:
  - Two distinct selected-member decompression operations (V1.1.5).
  - Explicit actual decompressed-byte limits and rejection of ZIP64 / multi-disk archives (V1.1.5.5).
  - Post-finalization re-extraction and hash binding checks.
- **Severity**: Medium.

### DEF-03: CSV Schema, Dialect, and Parser Resource Limits
- **Source Document**: `docs/nse_source_capture_contract_v1_1_5_7_amendment.md`.
- **Original Inventory Section**: Section 3.
- **Nature of Discrepancy**: The initial inventory did not fully itemize the strict CSV parsing rules, exact 34-column UDiFF schema, RFC 4180 quoting requirements, record-width consistency, and memory bounding.
- **Self-Audit Identification**: Identified in self-audit narrative and defect table (DEF-03).
- **Verified Correction**: The revised inventory details V1.1.5.7 rules, distinguishing mandatory schema validation from proposed memory/size limits (e.g., 64 KiB field and 1 MiB logical record limits as proposals requiring explicit approval).
- **Severity**: Low.

### DEF-04: HTTP Header Allowlist and Duplicate Rejection Omission
- **Source Document**: `docs/nse_source_capture_contract_v1_1_1_amendment.md` (Section 5) and `docs/nse_source_capture_contract_v1_1_3_amendment.md` (Section 5).
- **Original Inventory Section**: Section 3 & Section 5.
- **Nature of Discrepancy**: The initial inventory omitted the specific HTTP response header allowlist and duplicate-header rejection rules. Although the independent self-audit noted this omission in its narrative, it **failed to include it in its formal defect table**.
- **Self-Audit Identification**: Mentioned in self-audit Section 3 narrative, but omitted from the formal defect table (internal audit inconsistency investigated below).
- **Verified Correction**: The revised inventory explicitly records the 6 allowlisted headers (`content-length`, `content-type`, `content-encoding`, `date`, `last-modified`, `etag`), mandatory lowercase normalization, strict rejection of duplicate headers for singletons, and prohibitions against sensitive headers (cookies, authorization, unlisted headers).
- **Severity**: Medium.

---

## 3. Investigation of Self-Audit Narrative vs. Formal Defect Table Discrepancy

- **Observation**: The independent audit report (`baseline_inventory_independent_audit.md`) explicitly noted in Section 3 that the HTTP header allowlist was missing from the initial inventory. However, the formal defect table in Section 8 of that same audit report only listed DEF-01, DEF-02, and DEF-03, omitting DEF-04 (the HTTP header allowlist omission).
- **Root Cause**: Oversight during the formatting of the initial self-audit defect table where the narrative finding was not successfully mapped into a tabular defect entry.
- **Resolution**: Corrected in `baseline_inventory_v2.md` and this correction log by fully incorporating DEF-04 into the formal inventory and defect register.

---

## 4. Summary of Verification Status

- **Source Documents Inspected**: 14 / 14.
- **Defects Corrected**: 4 major gaps addressed.
- **Status of Corrections**: Verified directly against original source clauses without modifying source files or existing audit reports.
