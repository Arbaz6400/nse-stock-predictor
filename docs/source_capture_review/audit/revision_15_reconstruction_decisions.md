# Unresolved Decision Register: Revision 15 Reconstruction

## 1. Decision DEC-01: Socket and Connection Timeouts
- **Question**: What exact timeout values should govern connection and read operations?
- **Proposed Values**: Connection timeout $\le$ 10s, read timeout $\le$ 30s, aggregate Phase 1 deadline $\le$ 45s.
- **Status**: `AWAITING USER DECISION` (Proposed; requires operational profiling against NSE servers).

## 2. Decision DEC-02: Strict HTTP/1.1 Enforcement
- **Question**: Should HTTP/2 and HTTP/3 via ALPN be strictly prohibited in favor of HTTP/1.1?
- **Proposed Position**: Yes, enforce HTTP/1.1 to guarantee deterministic framing and avoid multiplexed stream ambiguity.
- **Status**: `AWAITING USER DECISION` (Proposed).

## 3. Decision DEC-03: Parser Memory and Buffer Limits
- **Question**: What exact byte limits should apply to header sections, chunk extensions, and trailer sections?
- **Proposed Values**: Header section 64 KiB, chunk-size line 4 KiB, trailer section 8 KiB.
- **Status**: `AWAITING USER DECISION` (Proposed).
