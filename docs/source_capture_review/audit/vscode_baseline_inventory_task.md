# VS Code AI Task: Baseline Contract Inventory

## Objective
Create an evidence-based inventory of all 14 NSE Source Capture Contract baseline documents for an independent Revision 15 audit.

## Role
You are the local repository inspection and documentation executor.
ChatGPT is the specification owner and independent auditor.
The user retains final approval authority.

## Scope
Locate the baseline archive and inspect these 14 documents:

1. nse_source_capture_contract_v1_0.md
2. nse_source_capture_contract_v1_1.md
3. nse_source_capture_contract_v1_1_1_amendment.md
4. nse_source_capture_contract_v1_1_2_amendment.md
5. nse_source_capture_contract_v1_1_3_amendment.md
6. nse_source_capture_contract_v1_1_4_amendment.md
7. nse_source_capture_contract_v1_1_5_amendment.md
8. nse_source_capture_contract_v1_1_5_1_amendment.md
9. nse_source_capture_contract_v1_1_5_2_amendment.md
10. nse_source_capture_contract_v1_1_5_3_amendment.md
11. nse_source_capture_contract_v1_1_5_4_amendment.md
12. nse_source_capture_contract_v1_1_5_5_amendment.md
13. nse_source_capture_contract_v1_1_5_6_amendment.md
14. nse_source_capture_contract_v1_1_5_7_amendment.md

## Required actions

1. Locate the archive and verify its integrity.
2. Extract it into a temporary review directory, without changing the archive.
3. Confirm the exact inventory of the 14 expected documents.
4. Record each document's:
   - Exact filename
   - Title and version
   - Declared status
   - Section and subsection hierarchy
   - Normative requirements
   - Explicit amendments to earlier requirements
   - Cross-references to other documents
   - Any stated precedence or supersession rules
5. Preserve exact clause identifiers and provide source file and section references for every extracted requirement.
6. Identify apparent conflicts, duplicated requirements, changed wording, and superseded provisions. Do not resolve them.
7. Distinguish explicit normative language from explanatory text, examples, recommendations, and unresolved proposals.
8. Record missing documents, unreadable content, ambiguous clause references, and extraction problems.
9. Create a concise summary of the cumulative amendment history.
10. Save the report to:
   docs/source_capture_review/audit/baseline_inventory.md

## Strict restrictions

- Do not modify, rename, delete, or overwrite any baseline document.
- Do not modify the source archive.
- Do not edit Revision 15 or create a replacement contract.
- Do not implement any capture functionality.
- Do not access the network or external services.
- Do not change datasets, model files, Git history, or project configuration.
- Do not assume any proposal is approved.
- All 14 baseline documents are marked PROPOSED — NOT APPROVED unless the source text establishes otherwise.
- Do not invent missing requirements or clause references.
- Do not claim an audit is complete merely because extraction succeeded.

## Output requirements

Create baseline_inventory.md with:

1. Archive verification and exact document inventory.
2. Per-document section hierarchy.
3. Normative requirement register with exact source references.
4. Amendment and supersession map.
5. Cross-document dependency map.
6. Conflict and ambiguity register.
7. Missing evidence and extraction limitations.
8. A final self-check confirming which actions were actually completed.

For each finding, include the source filename and exact section/clause.
Use quotations sparingly; prefer faithful summaries.

Do not claim independent approval or certification.
At completion, report the output path, document count, requirement count, and any limitations.
