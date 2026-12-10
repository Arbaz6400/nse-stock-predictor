import pytest

from src.ledger.json_validation import (
    canonicalize_json,
    parse_json_strict,
    validate_json_value,
)


MAX_SAFE_INTEGER = (2**53) - 1


@pytest.mark.parametrize(
    "value",
    [
        None,
        True,
        False,
        "HDFCBANK",
        0,
        123,
        -123,
        MAX_SAFE_INTEGER,
        -MAX_SAFE_INTEGER,
        1.25,
        0.0,
        [],
        {},
        ["HDFCBANK", "INFY"],
        {"ticker": "HDFCBANK", "return": "0.0125"},
    ],
)
def test_validate_json_accepts_supported_values(value):
    assert validate_json_value(value) is None


@pytest.mark.parametrize(
    "value",
    [
        MAX_SAFE_INTEGER + 1,
        -(MAX_SAFE_INTEGER + 1),
        float("nan"),
        float("inf"),
        float("-inf"),
        -0.0,
        b"value",
        (1, 2),
        {1, 2},
        {"key": object()},
    ],
)
def test_validate_json_rejects_invalid_values(value):
    with pytest.raises((TypeError, ValueError)):
        validate_json_value(value)


def test_validate_json_rejects_non_string_object_keys():
    with pytest.raises(TypeError):
        validate_json_value({1: "value"})


def test_validate_json_rejects_nested_non_string_object_keys():
    with pytest.raises(TypeError):
        validate_json_value({"outer": {1: "value"}})


def test_validate_json_preserves_nested_values():
    value = {
        "ticker": "HDFCBANK",
        "features": ["0.0125", "-0.0025"],
        "metadata": {"version": 1},
    }

    assert validate_json_value(value) is None
    assert value["features"] == ["0.0125", "-0.0025"]


@pytest.mark.parametrize(
    "text",
    [
        '{"a":1,"a":2}',
        '{"outer":{"a":1,"a":2}}',
        '{"a":1,"\\u0061":2}',
        '{"value":NaN}',
        '{"value":Infinity}',
        '{"value":-Infinity}',
        "-0",
        "9007199254740992",
        "-9007199254740992",
        "-0.0",
        "not json",
    ],
)
def test_parse_json_strict_rejects_invalid_json(text):
    with pytest.raises((TypeError, ValueError)):
        parse_json_strict(text)


def test_parse_json_strict_rejects_non_string_input():
    with pytest.raises(TypeError):
        parse_json_strict(b'{"a":1}')


def test_parse_json_strict_accepts_valid_nested_json():
    text = '{"ticker":"HDFCBANK","features":["0.0125"],"version":1}'

    result = parse_json_strict(text)

    assert result == {
        "ticker": "HDFCBANK",
        "features": ["0.0125"],
        "version": 1,
    }


def test_canonicalize_json_produces_exact_rfc8785_bytes():
    value = {
        "z": 1,
        "a": "HDFCBANK",
        "return": "0.0125",
    }

    assert canonicalize_json(value) == (
        b'{"a":"HDFCBANK","return":"0.0125","z":1}'
    )


def test_canonicalize_json_rejects_negative_zero():
    with pytest.raises(ValueError):
        canonicalize_json(-0.0)


def test_parse_json_strict_rejects_lone_unicode_surrogate():
    with pytest.raises(ValueError):
        parse_json_strict('{"value":"\\ud800"}')


@pytest.mark.parametrize(
    "value",
    [
        "\ud800",
        {"\ud800": "value"},
    ],
)
def test_validate_json_rejects_lone_unicode_surrogates(value):
    with pytest.raises(ValueError):
        validate_json_value(value)


def test_parse_json_strict_rejects_lone_unicode_surrogate_key():
    with pytest.raises(ValueError):
        parse_json_strict('{"\\ud800":1}')
