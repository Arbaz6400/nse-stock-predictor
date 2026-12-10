import json
import math

import rfc8785


_MAX_SAFE_INTEGER = (2**53) - 1


def validate_json_value(value) -> None:
    """
    Recursively validate values permitted by the JSON data model
    and the project's RFC 8785 serialization rules.

    Financial and feature values must separately be validated as
    canonical decimal strings.
    """
    value_type = type(value)

    if value is None or value_type is bool:
        return

    if value_type is str:
        try:
            value.encode("utf-8")
        except UnicodeEncodeError as exc:
            raise ValueError("invalid Unicode string") from exc
        return

    if value_type is int:
        if not -_MAX_SAFE_INTEGER <= value <= _MAX_SAFE_INTEGER:
            raise ValueError("integer exceeds the safe JSON integer range")
        return

    if value_type is float:
        if not math.isfinite(value):
            raise ValueError("non-finite JSON numbers are not permitted")

        if value == 0.0 and math.copysign(1.0, value) < 0:
            raise ValueError("negative zero is not permitted")

        return

    if value_type is list:
        for item in value:
            validate_json_value(item)
        return

    if value_type is dict:
        for key, item in value.items():
            if type(key) is not str:
                raise TypeError("JSON object keys must be strings")

            try:
                key.encode("utf-8")
            except UnicodeEncodeError as exc:
                raise ValueError("invalid Unicode object key") from exc

            validate_json_value(item)
        return

    raise TypeError(
        f"unsupported JSON value type: {value_type.__name__}"
    )


def _reject_duplicate_keys(pairs):
    result = {}

    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON object key: {key!r}")

        result[key] = value

    return result


def _reject_json_constant(value):
    raise ValueError(f"invalid JSON numeric constant: {value}")


def _parse_json_integer(value):
    if value == "-0":
        raise ValueError("negative zero is not permitted")

    parsed = int(value)

    if not -_MAX_SAFE_INTEGER <= parsed <= _MAX_SAFE_INTEGER:
        raise ValueError("integer exceeds the safe JSON integer range")

    return parsed


def parse_json_strict(text: str):
    """
    Parse JSON while rejecting duplicate keys, invalid constants,
    negative zero integers and unsafe integer values.
    """
    if type(text) is not str:
        raise TypeError("JSON input must be a string")

    value = json.loads(
        text,
        object_pairs_hook=_reject_duplicate_keys,
        parse_constant=_reject_json_constant,
        parse_int=_parse_json_integer,
    )

    validate_json_value(value)
    return value


def canonicalize_json(value) -> bytes:
    """
    Validate a JSON data model and serialize it using RFC 8785.

    Returns canonical UTF-8 bytes.
    """
    validate_json_value(value)
    return rfc8785.dumps(value)
