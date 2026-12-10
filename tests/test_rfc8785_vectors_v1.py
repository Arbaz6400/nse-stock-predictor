import hashlib

import rfc8785


VECTORS = [
    (
        "key_ordering",
        {"z": 1, "a": 2},
        b'{"a":2,"z":1}',
        "c2985c5ba6f7d2a55e768f92490ca09388e95bc4cccb9fdf11b15f4d42f93e73",
    ),
    (
        "nested_arrays",
        {
            "version": 1,
            "items": [
                {"ticker": "HDFCBANK", "date": "2026-12-10"},
                {"ticker": "INFY", "date": "2026-12-10"},
            ],
        },
        b'{"items":[{"date":"2026-12-10","ticker":"HDFCBANK"},{"date":"2026-12-10","ticker":"INFY"}],"version":1}',
        "a8f96782c333db2c74161c5ae8e5434281ffed686ef2cd48dbc017180ad47e12",
    ),
    (
        "financial_decimal_strings",
        {"volume": "1000", "return": "-0.0125", "price": "123.45"},
        b'{"price":"123.45","return":"-0.0125","volume":"1000"}',
        "2b1b47a101e05f4eda0023930eb9b7b117077d33e2ab6a4c22e37773411a14ff",
    ),
    (
        "unicode_and_escaping",
        {
            "quote": 'say "hello"',
            "line": "first\nsecond",
            "currency": "₹",
        },
        '{"currency":"₹","line":"first\\nsecond","quote":"say \\"hello\\""}'.encode("utf-8"),
        "4d6a5439dd93a87a976a3afebd882f7767f892938ef79e793230092a7a71a8f1",
    ),
]


def test_rfc8785_canonicalization_vectors():
    for name, value, expected_bytes, expected_hash in VECTORS:
        actual_bytes = rfc8785.dumps(value)

        assert actual_bytes == expected_bytes, name
        assert hashlib.sha256(actual_bytes).hexdigest() == expected_hash, name


def test_rfc8785_rejects_invalid_values():
    cases = [
        ("nan", float("nan"), "FloatDomainError"),
        ("positive_infinity", float("inf"), "FloatDomainError"),
        ("negative_infinity", float("-inf"), "FloatDomainError"),
        ("large_integer", 9007199254740992, "IntegerDomainError"),
        ("bytes", b"x", "CanonicalizationError"),
        ("non_string_key", {1: "value"}, "CanonicalizationError"),
        ("lone_surrogate", "\ud800", "CanonicalizationError"),
    ]

    for name, value, expected_exception in cases:
        try:
            rfc8785.dumps(value)
        except Exception as exc:
            assert type(exc).__name__ == expected_exception, (
                name,
                type(exc).__name__,
                expected_exception,
            )
        else:
            raise AssertionError(f"{name}: invalid value was accepted")
