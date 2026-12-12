# NSE Source Capture Contract V1.1.5.7 Amendment

**Status: PROPOSED — NOT APPROVED**
**Version:** 1.1.5.7
**Date:** 2026-12-11
**Amends:** V1.1.5.6 and base contract CSV validation requirements
**Scope:** CSV validation strictness, field count enforcement, CSV dialect definition, quoting policy, line-ending rules, duplicate security row handling, bounded-memory parsing, and resource limits.

---

## 1. Authority and precedence

This amendment supplements V1.1.5.6 and prior amendments in the NSE source capture contract package.

For CSV decoding, dialect definition, quoting policy, line-ending rules, structural validation, field-count consistency, global `FinInstrmId` uniqueness, project ticker validation, bounded-memory parsing, and parser resource controls, this amendment takes precedence over conflicting earlier requirements.

All compatible requirements in V1.1 and its amendments remain applicable.

This amendment does not weaken strict UTF-8 decoding, ZIP integrity checks, resource limits, artifact binding, or atomic finalization.

All requirements remain proposed until the complete contract package is explicitly approved.

## 2. Observed Source Facts vs. Proposed Accepted Format

### 2.1 Observed facts from December 2026 UDiFF fixtures
Inspection of the five saved December 2026 official NSE Capital Market UDiFF ZIP archives (`20261201.zip`, `20261202.zip`, `20261203.zip`, `20261204.zip`, `20261207.zip`) established the following observed empirical facts for those specific files:
- **Encoding:** Strict UTF-8 without byte-order mark (BOM).
- **Line Endings:** All five independently inspected December 2026 fixtures used Unix line feeds (`\n`) exclusively. Neither CRLF (`\r\n`) nor lone carriage returns (`\r`) were observed in these files.
- **Delimiter:** Comma (`,`).
- **Quoting:** Fields in the observed fixtures were unquoted.
- **Header:** Exactly 34 columns in precise order:
  `TradDt`, `BizDt`, `Sgmt`, `Src`, `FinInstrmTp`, `FinInstrmId`, `ISIN`, `TckrSymb`, `SctySrs`, `XpryDt`, `FininstrmActlXpryDt`, `StrkPric`, `OptnTp`, `FinInstrmNm`, `OpnPric`, `HghPric`, `LwPric`, `ClsPric`, `LastPric`, `PrvsClsgPric`, `UndrlygPric`, `SttlmPric`, `OpnIntrst`, `ChngInOpnIntrst`, `TtlTradgVol`, `TtlTrfVal`, `TtlNbOfTxsExctd`, `SsnId`, `NewBrdLotQty`, `Rmks`, `Rsvd1`, `Rsvd2`, `Rsvd3`, `Rsvd4`.
- **Record Width:** Every data row following the header contained exactly 34 fields.

### 2.2 Disclaimer on future format stability
The observed characteristics of five December 2026 files are empirical observations and do not constitute a guarantee by NSE or the project that future daily bhavcopy files will never introduce CRLF line endings, quoted fields, escaped characters, or alternative formatting variations. The accepted CSV format defined below establishes strict parsing rules for V1 captures while remaining robust to standard RFC 4180 variations and common exchange conventions.

## 3. CSV Parsing, Dialect, and Structural Integrity Rules

The selected CSV member extracted from the validated ZIP archive must be parsed under the following normative rules:

1. **Decoding:** The file must be decoded as strict UTF-8 (`utf-8-sig` is prohibited; no Byte Order Mark `\xef\xbb\xbf` is accepted). Invalid byte sequences must cause immediate failure without silent replacement or error-ignoring fallback.
2. **CSV Dialect, Line-Ending, and Record-Boundary Policy:**
   - **Delimiter:** Commas outside quoted fields act as normal CSV field delimiters separating adjacent fields.
   - **Record Terminators & Mixed Endings:** Both Unix line feeds (`\n`) and Windows CRLF (`\r\n`) are accepted. Mixing LF and CRLF record terminators within the same CSV file is permitted for robustness. Acceptance of Unix LF (`\n`) serves as an explicit compatibility extension to RFC 4180's strict CRLF convention.
   - **Bare Carriage Return Policy:** Lone carriage return characters (`\r` not immediately followed by `\n`) are strictly rejected anywhere in the input stream, including inside quoted fields.
   - **Final Record without Terminator:** A final logical record that lacks a trailing record terminator (EOF immediately following the final field) is accepted.
   - **Blank Record Policy:** Completely blank lines or empty records (zero fields or entirely whitespace/empty lines between record terminators) are strictly rejected.
3. **Quoting and Escaping Policy:**
   - **Unquoted fields:** Standard unquoted fields are accepted. Unquoted fields must not contain unescaped quote characters (`"`); any quote character appearing inside an unquoted field must cause strict parsing failure.
   - **Quoted fields:** Standard double-quote (`"`) quoting (e.g., `"value"`) is accepted in accordance with RFC 4180.
   - **Escaped quotes:** Doubled double-quotes (`""`) inside quoted fields are accepted and decoded as a single literal double-quote character.
   - **Quoted embedded commas:** Commas enclosed within properly double-quoted fields are treated strictly as field content rather than column delimiters.
   - **Quoted embedded newlines:** Newlines (`\n` or `\r\n`) enclosed within properly double-quoted fields are treated strictly as field content and do not terminate the CSV record.
   - **Malformed quoting rejection:** Unclosed quotes (e.g., `"value`), invalid characters appearing immediately after a closing quote before a delimiter or record terminator (e.g., `"value"abc`), and unquoted embedded commas or delimiters must cause immediate strict parsing failure. Furthermore, because every logical record must contain exactly 34 fields, unintended extra delimiters resulting from malformed quoting will alter the field count and trigger mandatory field-count rejection.
   - **Distinction:** Record terminators (`\n` or `\r\n` outside quotes) strictly define logical CSV record boundaries, whereas commas and newlines inside properly quoted fields are part of the field content.
4. **Header Validation:** The header row must match the exact 34-column UDiFF schema in precise order, as defined in Section 2.1. Extra columns, missing columns, or reordered columns must cause immediate failure.
5. **Record Width Consistency:** Every data record following the header must have exactly the same number of fields as the header (34 fields). Inconsistent record lengths must be rejected immediately.
6. **Date, Segment, and Instrument-Type Validation:**
   - `TradDt` and `BizDt` must be validated as valid ISO calendar dates (`YYYY-MM-DD`).
   - `TradDt` must equal the explicitly requested trading date.
   - Segment (`Sgmt`) and instrument type (`FinInstrmTp`) values must match the approved official UDiFF sample profile.
7. **Exact Global Uniqueness of `FinInstrmId` and Memory Architecture:**
   - **Exact Uniqueness Requirement:** `FinInstrmId` uniqueness checking must be exact and never probabilistic. A Bloom filter is strictly prohibited as an authoritative uniqueness mechanism.
   - **Uniqueness Mechanisms:** Exact duplicate detection across the complete CSV (including non-adjacent duplicate rows separated by thousands of intervening records) must be implemented using either:
     - An exact disk-backed index with bounded RAM/cache; or
     - An exact in-memory index, permitted only if its maximum memory use is formally bounded and verified against the approved input limits.
   - **Parser Working Memory vs. Uniqueness Index Memory:** Parser working memory (required for streaming bytes, quote-aware state machines, and constructing current fields/records) and the memory or storage required for global `FinInstrmId` uniqueness tracking must be provisioned and analyzed separately. No arbitrary numerical RAM limit is assumed or invented.
   - **No Historical Bounds Assumption:** Historical identifier counts from December 2026 (~4,000 rows) do not establish a binding upper bound for future exchange files; the uniqueness mechanism must handle any file meeting the 250 MiB file size limit.
8. **Project Ticker Validation (`TckrSymb` & `SctySrs`):**
   - Project tickers must be evaluated using `TckrSymb` and restricted to the expected equity series `EQ`.
   - If a project ticker row appears, it must be unique within the session and have `SctySrs` equal to `EQ`.
   - A missing project ticker row is not a capture failure by itself and must not be misinterpreted as ABSENT, delisted, or non-trading.
9. **Parser Resource Controls and Byte-Count Semantics:**
   - **Selected CSV File Size Limit:** Maximum declared and actual uncompressed CSV size is bounded at 262,144,000 bytes (250 MiB), as established in V1.1 Section 6.1.
   - **Proposed Field Byte Limits:** Individual CSV fields are proposed to be limited to a maximum of 65,536 raw UTF-8 bytes (64 KiB). Field byte counts include opening and closing quote bytes (if quoted) and any escape syntax bytes (`""`), measured strictly in raw UTF-8 encoded bytes (not characters).
   - **Proposed Record Byte Limits:** Individual logical CSV records are proposed to be limited to a maximum of 1,048,576 raw UTF-8 bytes (1 MiB). Logical record byte counts include all field content bytes, opening/closing quotes, escape syntax bytes, internal delimiters (commas), and embedded newlines. Record terminator bytes (`\n` or `\r\n`) that bound the logical record are excluded from the record byte count. All measurements are raw UTF-8 encoded bytes.
   - **Exact-Limit Acceptance and Rejection:** A field of exactly 65,536 raw bytes or a logical record of exactly 1,048,576 raw bytes is accepted. A field of 65,537 raw bytes or a logical record of 1,048,577 raw bytes is strictly rejected.
   - **Streaming Enforcement:** Resource limits (file size, field size, and logical record size) must be enforced incrementally during streaming decoding and parsing, before unbounded allocation occurs.
   - **Logical-Record Streaming Architecture:** The parser must use a quote-aware streaming state machine to parse fields and determine logical record boundaries incrementally, handling quoted embedded newlines correctly without relying on physical line boundaries.

## 4. Mandatory Offline Tests

The implementation test suite must include deterministic offline tests covering:
1. **Compatibility Tests (Against the Five Saved NSE Archives):**
   - Verification that all five official December 2026 UDiFF archives (`20261201.zip`, `20261202.zip`, `20261203.zip`, `20261204.zip`, `20261207.zip`) parse successfully without normalization, validating correct UTF-8 decoding, LF line endings, 34-column headers, uniform record widths, and unique security rows.
2. **Adversarial and Synthetic Tests:**
   - **Line-Ending Policy & Mixed Endings:** Testing files with mixed LF and CRLF terminators, files lacking a final newline at EOF, files containing blank records (rejected), and files containing bare carriage returns (`\r` not followed by `\n` anywhere, including inside quotes — rejected).
   - **Quoting & Escaping Semantics:** Testing valid double-quoted fields, escaped quotes (`""`), quoted embedded commas, quoted embedded newlines, unclosed quotes, invalid trailing characters after closing quotes, unquoted fields containing quote characters, and unquoted embedded commas/delimiters resulting in field count mismatches.
   - **Structural Integrity:** Testing reordered, missing, or extra header columns, and inconsistent field counts (ragged rows).
   - **Date & Segment Validation:** Testing strict ISO date validation and segment/instrument-type checks.
   - **Exact Global Uniqueness of `FinInstrmId`:** Testing immediate failure on duplicate `FinInstrmId` values, including non-adjacent duplicates separated by thousands of intervening records, and verifying that probabilistic filters (such as Bloom filters) are not used.
   - **Project Ticker Semantics:** Testing unique `EQ` series validation and proper handling of missing project ticker rows.
   - **Resource Limits & Byte-Count Semantics:** Testing exact acceptance at 64 KiB field size / 1 MiB record size and strict rejection at 64 KiB + 1 byte / 1 MiB + 1 byte, verifying raw UTF-8 byte counting and incremental streaming enforcement.
   - **Bounded-Memory Streaming & Memory Architecture:** Testing quote-aware streaming parser execution on large synthetic CSV fixtures while keeping parser working memory and uniqueness-index memory requirements strictly segregated.

All tests must use synthetic offline fixtures or the saved local NSE archives, and must not require live NSE access or modify existing datasets.

## 5. Unresolved Questions

1. **Exchange Format Evolution:** While current December 2026 fixtures do not use quoted fields or embedded commas, allowing RFC 4180 quoting ensures forward compatibility, but future exchange structural changes not captured by UDiFF V1 specifications remain subject to subsequent contract amendments.
2. **Approval of Proposed Byte Limits:** The specific 64 KiB field and 1 MiB logical record limits are proposed for review and require explicit approval before implementation.
3. **Exact Numerical Memory Budget for Uniqueness Indexing:** A defensible numerical RAM ceiling for global `FinInstrmId` uniqueness tracking across adversarial maximum-row files remains unresolved pending formal runtime memory profiling.

## 6. Approval Boundary

This amendment remains:

**PROPOSED — NOT APPROVED**

It does not authorize implementation, live retrieval, historical backfill, source-data modification, model training, prediction generation, or deployment.

The complete contract package must be reviewed and explicitly approved before implementation begins.

---

**End of NSE Source Capture Contract V1.1.5.7 Amendment**
