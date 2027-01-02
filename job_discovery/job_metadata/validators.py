from decimal import Decimal, InvalidOperation

from .constants import ENUM_FIELDS, METADATA_FIELDS


def validate_salary_value(field, value):
    if value is None:
        return

    try:
        salary = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError(
            f"{field} must be a valid number."
        )

    if not salary.is_finite():
        raise ValueError(
            f"{field} must be a finite number."
        )

    if salary < 0:
        raise ValueError(
            f"{field} cannot be negative."
        )

    decimal_places = max(-salary.as_tuple().exponent, 0)
    integer_digits = max(
        len(salary.as_tuple().digits) + salary.as_tuple().exponent,
        0,
    )

    if decimal_places > 2 or integer_digits + decimal_places > 12:
        raise ValueError(
            f"{field} must have at most 12 digits and 2 decimal places."
        )


def validate_job_metadata(job_data):
    for field in METADATA_FIELDS:
        if field not in job_data:
            continue

        value = job_data[field]

        if field in ("salary_minimum", "salary_maximum"):
            validate_salary_value(field, value)

        elif field == "salary_currency":
            if value is not None:
                if not isinstance(value, str):
                    raise ValueError(
                        "Salary currency must be text."
                    )

                if value and (
                    not value.isalpha()
                    or len(value) < 3
                    or len(value) > 10
                ):
                    raise ValueError(
                        "Salary currency must contain 3 to 10 letters."
                    )

        elif field in ENUM_FIELDS:
            if value is not None and value not in ENUM_FIELDS[field]:
                allowed_values = ", ".join(ENUM_FIELDS[field])

                raise ValueError(
                    f"Invalid {field}. Allowed values: {allowed_values}."
                )

    minimum = job_data.get("salary_minimum")
    maximum = job_data.get("salary_maximum")

    if minimum is not None and maximum is not None:
        if Decimal(str(maximum)) < Decimal(str(minimum)):
            raise ValueError(
                "Maximum salary cannot be lower than minimum salary."
            )

    return True