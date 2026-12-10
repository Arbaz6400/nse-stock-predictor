import re


_CANONICAL_DECIMAL_PATTERN = re.compile(
    r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]*[1-9])?\Z",
    flags=re.ASCII,
)


def validate_canonical_decimal(value: str) -> str:
    """
    Validate a V1.1 canonical decimal string.

    Returns the original string unchanged.
    Raises TypeError for non-string input.
    Raises ValueError for non-canonical decimal strings.
    """
    if not isinstance(value, str):
        raise TypeError("canonical decimal value must be a string")

    if not _CANONICAL_DECIMAL_PATTERN.fullmatch(value):
        raise ValueError("non-canonical decimal string")

    if value == "-0":
        raise ValueError("negative zero is not canonical")

    return value
