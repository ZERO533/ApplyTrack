
from django.core.exceptions import ValidationError
from django.core.validators import URLValidator

from .job_metadata.constants import METADATA_FIELDS
from .job_metadata.normalizers import normalize_job_metadata
from .job_metadata.validators import validate_job_metadata
from .models import JobListing


class JobImportError(Exception):
    pass


def validate_job_data(job_data):

    if not isinstance(job_data, dict):
        raise JobImportError("Job data must be a dictionary.")

    required_fields = [
        "title",
        "company_name",
        "job_url",
        "source",
    ]

    for field in required_fields:

        value = job_data.get(field)

        if not isinstance(value, str) or not value.strip():
            raise JobImportError(
                f"Missing or invalid required field: {field}"
            )

    validate_url = URLValidator()

    try:
        validate_url(job_data["job_url"])
    except ValidationError:
        raise JobImportError("Invalid job URL.")

    optional_text_fields = {
        "description": None,
        "location": 255,
        "external_id": 255,
    }

    for field, max_length in optional_text_fields.items():

        value = job_data.get(field)

        if value is not None and not isinstance(value, str):
            raise JobImportError(
                f"Invalid data type for field: {field}"
            )

        if max_length and value and len(value) > max_length:
            raise JobImportError(
                f"{field} exceeds maximum length of {max_length}."
            )

    field_limits = {
        "title": 255,
        "company_name": 255,
        "job_url": 1000,
        "source": 100,
    }

    for field, max_length in field_limits.items():

        if len(job_data[field]) > max_length:
            raise JobImportError(
                f"{field} exceeds maximum length of {max_length}."
            )

    try:
        validate_job_metadata(job_data)
    except (ValueError, TypeError) as error:
        raise JobImportError(str(error)) from error

    return True


def normalize_job_data(job_data):

    normalized_data = job_data.copy()

    text_fields = [
        "title",
        "company_name",
        "job_url",
        "source",
        "location",
        "external_id",
    ]

    for field in text_fields:

        value = normalized_data.get(field)

        if isinstance(value, str):
            normalized_data[field] = value.strip()

    normalized_data = normalize_job_metadata(normalized_data)

    return normalized_data


def prepare_job_data(job_data):

    normalized_data = normalize_job_data(job_data)

    validate_job_data(normalized_data)

    return normalized_data


def import_job(job_data):

    prepared_data = prepare_job_data(job_data)

    allowed_fields = [
        "title",
        "company_name",
        "description",
        "location",
        "job_url",
        "source",
        "external_id",
    ]

    job_fields = {}

    for field in allowed_fields:
        if field in prepared_data:
            job_fields[field] = prepared_data[field]

    for field in METADATA_FIELDS:
        if field in job_data:
            job_fields[field] = prepared_data[field]

    external_id = job_fields.get("external_id")

    if external_id:
        lookup_fields = {
            "source": job_fields["source"],
            "external_id": external_id,
        }
    else:
        lookup_fields = {
            "source": job_fields["source"],
            "job_url": job_fields["job_url"],
        }

    job, _ = JobListing.objects.update_or_create(
        **lookup_fields,
        defaults=job_fields,
    )

    return job
