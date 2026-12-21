# NSE point-in-time dataset infrastructure V4

V4 is an isolated, offline research-data pipeline. Its configured core universe
is HDFCBANK, INFY, RELIANCE and TCS; ITC remains excluded. V4 does not read or
modify `data/clean_v4`, V1/V2/V3 datasets, research snapshots, source-capture
contracts or audit records. V2/V3 feature identities and artifacts remain
outside this package.

**Current status: infrastructure candidate only.** No production market data
has been built or qualified by this package. Passing synthetic tests proves
software behavior on fixtures; it does not establish source authenticity,
calendar completeness, legal corporate-action identity, or a predictive edge.

## Input contract (schema 4.1)

The builder consumes exactly five inputs plus a retained evidence root. Exact
column/key sets are declared in `schemas.py`; unexpected or missing fields are
rejected.

1. `raw.csv`: `Observation_ID,Date,Ticker,Open,High,Low,Close,Volume`.
   Values must be finite/positive, OHLC internally consistent, and ticker/date
   observations unique.
2. `source_manifest.json`: exact `SOURCE_MANIFEST_KEYS`; binds the raw CSV hash,
   source file, parser, calendar version, and action-ledger version. It must
   declare `schema_version=4.1`, `basis=UNADJUSTED_OHLCV`, and
   `verification_status=VERIFIED`.
3. `provenance.csv`: one row per raw observation. In addition to source identity
   and evidence fields, each row carries `Public_Available_At`,
   `Raw_Data_Captured_At`, `Parse_Completed_At`, and `QA_Completed_At`, all
   timezone-aware and monotonically ordered. Verified raw rows require both a
   source-evidence file/hash and a separate lifecycle-evidence JSON file/hash.
   The JSON must bind the exact observation ID and all four timestamp strings.
4. `calendar.csv`: every supplied date must be present in the declared span.
   Rows carry publication, session-close and QA timestamps, verification
   status, source evidence, and lifecycle-evidence JSON/hash. An `OPEN` row
   requires a timezone-aware close timestamp on that date; a `CLOSED` row must
   have an empty close timestamp. The lifecycle JSON binds date, session
   status and all timestamp values. Structural continuity does not prove the
   calendar's authoritative completeness.
5. `actions.csv`: version `4.1` ledger. It preserves both the source-reported
   event wording and a controlled normalized `Event_Type` (`SPLIT`, `BONUS`,
   `DIVIDEND`, `UNRESOLVED`) plus matching normalized `Classification`.
   Unsupported/unresolved/retracted events cannot assert event terms. Every
   revision has source evidence and a separate QA-evidence JSON/hash binding
   event ID, revision ID, publication and QA completion timestamps. Revision
   chains must be chronological and explicit.

All evidence paths are relative to `--evidence-root`, cannot escape that root,
and must match SHA-256. Lifecycle JSON content is parsed and compared to the
exact input values; a hash alone is not treated as proof that a timestamp is
supported. For a real dataset, the lifecycle records must themselves be
retained, authentic records of capture, parsing, QA and calendar/action review.
The synthetic fixtures demonstrate the binding contract, not the authenticity
of any production evidence.

## Point-in-time availability (PIT-08)

For each eligible observation, readiness is the maximum of its publication,
raw capture, parse completion, source QA, session close and calendar QA
completion. Source lifecycle order is mandatory. The raw capture must not
precede the exchange session close. Feature histories and target intervals
must contain only source and calendar dependencies ready by the applicable
cutoff. A corporate action that was public by the cutoff but had not completed
QA by that cutoff blocks any affected interval; it is not silently ignored.

The source, calendar and action lifecycle timestamps are bound to separate
hash-verified JSON evidence records. The output manifest binds all five input
files and all output artifacts. The independent verifier repeats the evidence
binding, lifecycle, schema, eligibility and value checks; rehashing a tampered
output artifact does not bypass semantic verification.

## Corporate-action taxonomy and price continuity (PIT-04)

The source-reported event wording is retained verbatim in
`Source_Reported_Event_Type`. `Event_Type` is the controlled normalized type;
`Classification` must agree with it. Only verified, explicitly classified
split/bonus terms can change historical share units. Only verified, explicitly
classified supported dividend events can feed the cash-held return. Unknown,
contradictory, unsupported, unresolved or retracted event revisions fail
closed. Numerical price/volume ratios are never used to infer legal event
identity.

## Features and targets

The V4 indicators are separate price-only identities:

- `Wilder_RSI_14_SBPO`: 14-change Wilder smoothing with an arithmetic seed.
- `Wilder_ATR_14_Pct_SBPO`: Wilder ATR divided by reconstructed close.
- `Daily_Return_1D`, `Momentum_5D`, `Close_vs_SMA20`, and `Volume_Ratio_20`.

Feature eligibility requires 21 consecutive verified open sessions with an
observation in each and all dependencies ready at the point-in-time cutoff.

`Price_Return_5_Session` remains the fifth-subsequent-verified-open-session
split/bonus-normalized price-only return. Dividends do not alter price
continuity or this target.

`Gross_Cash_Held_Return_5_Session` is a separate secondary label implementing
the approved gross cash-held convention: verified ordinary cash dividends in
INR, explicit `EX_DATE_SHARE` amount basis, record date not before ex-date,
ex-date entitlement, split/bonus-adjusted share entitlement, no reinvestment,
no tax/withholding and no interest/FX assumptions. The record date must be a
verified open session known by the target cutoff. A same-day dividend/share
action ordering ambiguity blocks only the gross cash-held label; it does not
silently alter the price-only target. Unsupported dividend terms block the
gross label. Later revisions are resolved as-of the target cutoff and cannot
rewrite earlier vintages.

The output manifest records the primary price-only target and the secondary
gross cash-held target separately, including separate eligibility counts and
separate `target_includes_dividends=false` / `secondary_target_includes_dividends=true`
flags.

## Known evidence blockers and fail-closed policies

- **PIT-01:** authentic, point-in-time unadjusted OHLCV source provenance has
  not been established for the current project data.
- **PIT-02:** RELIANCE is excluded ticker-wide from feature and target
  eligibility until historical adjustment identity and legal terms are
  resolved. Raw observations remain retained for audit.
- **PIT-03:** HDFCBANK features on/after 2025-08-26 and targets ending on/after
  that date remain quarantined pending event classification evidence.
- **B2:** at least 1,000 common contiguous verified exchange open sessions are
  required for the configured four-ticker coverage policy. Actual coverage
  qualification has not been demonstrated.

No four-ticker dataset can qualify while RELIANCE remains blocked. No three-
ticker replacement universe is implied or authorized. A passing builder and
verifier run is not permission to build `data/processed_v4`, modify protected
data, retrieve live market data, train/backtest, or generate predictions.

## Offline intake and coverage

`intake.py` validates retained NSE Bhavcopy CSV/ZIP structure and selected EQ
rows. `coverage.py` compares retained files against a caller-supplied verified
open-session list and reports contiguous coverage. Neither module authenticates
the exchange calendar or implements/approves a live source-capture contract.

## Build and independent verification

Run from the repository root with a new, non-existing output path:

```sh
python3 -m src.features.v4.build \
  --raw /path/to/qualified/raw.csv \
  --source-manifest /path/to/qualified/source_manifest.json \
  --provenance /path/to/qualified/provenance.csv \
  --calendar /path/to/qualified/calendar.csv \
  --actions /path/to/qualified/actions.csv \
  --evidence-root /path/to/retained/evidence \
  --output data/processed_v4/run_001

python3 -m src.features.v4.verify \
  --output data/processed_v4/run_001 \
  --raw /path/to/qualified/raw.csv \
  --source-manifest /path/to/qualified/source_manifest.json \
  --provenance /path/to/qualified/provenance.csv \
  --calendar /path/to/qualified/calendar.csv \
  --actions /path/to/qualified/actions.csv \
  --evidence-root /path/to/retained/evidence
```

Build version is `4.2.0`; output manifest schema is `4.2`. The builder refuses
an existing output directory and writes deterministic manifests and CSVs.
The verifier independently checks input/output hashes, evidence JSON bindings,
revision chains, schema, row coverage, feature values, price-only targets and
gross cash-held targets. No live network, training, backtesting or prediction
activity is performed.

## Approval and promotion status

This code is an isolated engineering candidate assembled from the supplied
active-baseline archive and approved isolated increments. The current test
suite uses synthetic fixtures only. It is not yet a qualified dataset or an
approved source-capture implementation. Before promotion, reviewers must
confirm the approved policy mapping, inspect the complete diff in the actual
Git repository, supply authentic lifecycle and legal event evidence, run the
required B2/source qualification, and complete the separate governance gate.
