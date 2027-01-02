from decimal import Decimal, InvalidOperation

from .constants import ENUM_ALIASES, ENUM_FIELDS, METADATA_FIELDS


def normalize_enum_value(field, value):
    if value is None:
        return None

    if not isinstance(value, str):
        return value

    normalized = value.strip().upper()
    normalized = normalized.replace("-", "_").replace(" ", "_")

    aliases = ENUM_ALIASES.get(field, {})

    return aliases.get(normalized, normalized)


def normalize_salary_value(value):
    if value is None:
        return None

    if isinstance(value, str):
        value = value.strip()

    if value == "":
        return None

    try:
        return Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError("Salary values must be valid numbers.")

def normalize_job_metadata(job_data):
    normalized_data = job_data.copy()

    for field in METADATA_FIELDS:
        if field not in normalized_data:
            continue

        value = normalized_data[field]

        if field in ENUM_FIELDS:
            normalized_data[field] = normalize_enum_value(
                field,
                value,
            )

        elif field in ("salary_minimum", "salary_maximum"):
            normalized_data[field] = normalize_salary_value(value)

        elif field == "salary_currency":
            if isinstance(value, str):
                value = value.strip().upper()

            normalized_data[field] = value

    if not normalized_data.get("compensation_status"):
        normalized_data["compensation_status"] = "UNKNOWN"

    return normalized_data