# Prediction Ledger Serialization Clarification V1.1

Status: APPROVED
Clarification version: 1.1
Applies to: Prediction Ledger Schema V1.0
Approval date: 2026-12-10

## 1. Purpose

This document supplements the approved Prediction Ledger Schema V1.0.

It defines deterministic serialization, null representation,
numeric handling, hashing inputs and path validation.

It does not replace or modify V1.0. Both documents must be followed
together.

## 2. Canonical JSON and decimal serialization

Canonical JSON serialization must follow RFC 8785
(JSON Canonicalization Scheme).

Implementations must use an RFC 8785-compliant library.
The exact library name and version must be pinned and recorded
in software-version evidence.

Python's standard json.dumps() alone is not a substitute for
RFC 8785 canonicalization.

### 2.1 JSON validation

Before canonicalization:

- Reject NaN and positive or negative Infinity.
- Reject unsupported values and non-string object keys.
- Reject duplicate object keys during parsing.
- Reject values that cannot be represented by the permitted
  JSON data types.
- Reject missing required fields.
- Do not silently round, truncate or otherwise modify values.

RFC 8785 canonicalization must produce identical canonical
UTF-8 bytes for the same valid JSON data model.

SHA-256 is calculated over those exact canonical UTF-8 bytes.

### 2.2 Financial and feature numeric values

All financial, price, return, volume-derived and feature numeric
values inside fingerprint payloads must be represented as JSON
strings containing canonical decimal values.

They must not be represented as JSON floating-point numbers.

The canonical decimal string format is:

- Optional leading minus sign.
- Integer part is either 0 or a non-zero digit followed by digits.
- Optional fractional part begins with a decimal point and
  contains at least one digit.
- No leading zeros in the integer part.
- No trailing zeros in the fractional part.
- No exponent notation.
- No leading plus sign or whitespace.
- Zero is represented only as "0"; negative zero is invalid.
- NaN and Infinity representations are invalid.

Examples:

- 0
- 12
- -12
- 0.0125
- -0.0125
- 100.25

Examples of invalid representations:

- 00.5
- 01
- 1.2500
- .25
- 1.
- 1e-4
- +1.5
- -0
- NaN
- Infinity

Values must be read from their exact stored decimal representation.
Fingerprint generation must not first convert them to binary
floating-point values.

Values must already conform to the canonical decimal string
format before fingerprint construction.

Non-canonical representations, including redundant trailing
fractional zeros and unnecessary leading zeros, must be rejected.
The fingerprint generator must not normalize, round, quantize
or otherwise modify decimal strings.

The canonical decimal strings are then included as JSON string
values and the complete payload is serialized using RFC 8785.

### 2.3 Other JSON numeric values

Non-financial structural numeric values, where permitted by
the schema, must comply with RFC 8785 and its IEEE 754
binary64 number requirements.

Integer values must be within the exact safe integer range
of -(2^53 - 1) through +(2^53 - 1).

Independent test vectors must verify byte-for-byte compatibility.

## 3. Null representation

### 3.1 JSON

JSON null values must use the JSON null literal.

An absent required field is invalid and must not be replaced
with null.

### 3.2 CSV

CSV null values must be represented by an empty field.

The literal strings "null", "None", and "NaN" are not null
representations and must be rejected where a null is expected.

Required fields must not be empty.

Empty strings are not valid substitutes for missing required data.

### 3.3 Baseline model artifacts

For Zero_Return, Training_Mean and Training_Median:

- model_artifact_path must be empty.
- model_artifact_sha256 must be empty.

Both fields must be empty together.

For fitted models, both fields are required and must identify
the exact serialized estimator artifact and its SHA-256.

## 4. CSV serialization

All ledger CSV files must use:

- UTF-8 encoding.
- Comma delimiter.
- LF line endings.
- A single header row.
- Exact schema-defined column names and order.
- No unexpected columns.
- No duplicate column names.
- No duplicate records where uniqueness is required.

CSV values must not be silently rounded or rewritten during
validation.

The validator must reject malformed files rather than repair them.

## 5. Numeric handling

All numeric values used in predictions, features and outcomes
must be finite. NaN and positive or negative Infinity are invalid.

Values must not be rounded, truncated or clipped before hashing.

Inside fingerprint JSON payloads, financial, price, return,
volume-derived and feature values must use canonical decimal
strings as specified in Section 2. They must not be converted
to JSON floating-point numbers.

The exact stored decimal representation must be preserved
without binary floating-point conversion or quantization.

Returns are decimal fractions, not percentages.

The canonical decimal string "0.0125" represents 1.25%.

## 6. Feature-row fingerprint

The feature-row fingerprint must cover:

- Canonical NSE ticker.
- Prediction date.
- Exact ordered V2 feature column names.
- Corresponding feature values in that exact order.

The payload must have exactly this structure:

{
  "ticker": "HDFCBANK",
  "prediction_date": "YYYY-MM-DD",
  "feature_columns": ["feature_1", "feature_2"],
  "feature_values": ["0.01", "0.02"]
}

The example feature names and values are illustrative.
Actual payloads must contain the exact 21 V2 feature names
and corresponding canonical decimal strings in Schema V1.0 order.

feature_columns and feature_values must have identical lengths.

Dates must be ISO 8601 date strings. Every feature value must
conform to the canonical decimal string format in Section 2.

Fingerprint generation must use the exact stored decimal
representations from the feature dataset. It must not convert
binary floating-point values to strings or round values
during fingerprint construction.

The complete payload must be serialized using Section 2
and hashed with SHA-256.

## 7. Training-data fingerprint

The training-data fingerprint must represent the complete,
exact set of eligible training observations.

The fingerprint payload must have exactly this structure:

{
  "columns": ["Ticker", "Date", "Target_End_Date"],
  "rows": [
    ["HDFCBANK", "YYYY-MM-DD", "YYYY-MM-DD"]
  ]
}

The example above is abbreviated. Actual payloads must contain
the complete fixed column list below and one corresponding
value for every column in each row.

The fixed column list is:

1. Ticker
2. Date
3. Target_End_Date
4. The exact 21 V2 feature columns in Schema V1.0 order
5. Target_Return_5D

Rows must be sorted by:

1. Ticker, ascending lexicographical order.
2. Date, ascending chronological order.

Each row must contain one value for every declared column.
Missing, duplicated or extra columns are invalid.

The pair (Ticker, Date) must be unique. Duplicate observations
must cause validation failure; they must never be silently
deduplicated.

Dates must be ISO 8601 date strings. Every financial, target
and feature numeric value must be represented as a canonical
decimal string conforming to Section 2.

Fingerprint generation must use the exact stored decimal
representations from the training dataset. It must not convert
binary floating-point values to strings or round values
during fingerprint construction.

The complete payload must be serialized using Section 2
and hashed with SHA-256.

The eligibility evidence record remains separate and must identify
the exact observations, their maturity, verification and
availability before generated_at.

## 8. File paths

Ledger file references must:

- Be relative paths.
- Use forward slashes.
- Contain no parent-directory traversal component (..).
- Not begin with a slash.
- Not be absolute paths.
- Resolve within the designated ledger or project root,
  as appropriate to the field.

Path validation must reject unsafe paths. It must not silently
rewrite or normalize them.

## 9. Checksum rules

All file checksums use SHA-256 over the exact file bytes.

The file size is the exact number of bytes.

The package root digest is the SHA-256 of the exact bytes
of checksums.json.

The checksums.json file must not contain its own checksum.

No file may be modified after its checksum has been verified
and the batch has been published.

## 10. Validation and compatibility

A V1.1-compliant implementation must:

- Validate the V1.0 required fields and constraints.
- Apply every serialization rule in this clarification.
- Reject ambiguous null representations.
- Reject non-finite numeric values.
- Reject unsafe paths.
- Recalculate hashes independently.
- Never silently repair invalid input.
- Preserve original evidence and rejected records.

This clarification does not authorize prediction generation,
model training, historical backfilling or publication by itself.

All V1.0 prospective evaluation restrictions remain in force.
