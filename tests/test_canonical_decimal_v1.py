import pytest

from src.ledger.decimal_validation import validate_canonical_decimal


VALID_VALUES = [
    "0",
    "1",
    "12",
    "-12",
    "0.0125",
    "-0.0125",
    "100.25",
    "0.0001",
    "-0.0001",
    "10.01",
    "0.001",
]


INVALID_VALUES = [
    "",
    "00",
    "00.5",
    "01",
    "01.2",
    "1.0",
    "1.20",
    "1.2500",
    "0.0",
    "-0",
    "-0.0",
    ".25",
    "1.",
    "1e-4",
    "1E-4",
    "1e+2",
    "+1.5",
    "NaN",
    "Infinity",
    "-Infinity",
    " 1",
    "1 ",
    "1 2",
    "１２",
    "١",
    "-00.1",
]


@pytest.mark.parametrize("value", VALID_VALUES)
def test_canonical_decimal_accepts_valid_strings(value):
    assert validate_canonical_decimal(value) == value


@pytest.mark.parametrize("value", INVALID_VALUES)
def test_canonical_decimal_rejects_invalid_strings(value):
    with pytest.raises(ValueError):
        validate_canonical_decimal(value)


@pytest.mark.parametrize("value", [1, 1.25, None, True, b"1"])
def test_canonical_decimal_requires_string_input(value):
    with pytest.raises(TypeError):
        validate_canonical_decimal(value)
