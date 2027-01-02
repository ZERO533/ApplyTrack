
from .matching_metadata import (
    match_salary,
    match_job_type,
    match_experience_level,
    match_work_mode,
    match_compensation,
)


SALARY_STRICT_PENALTY = 10
SALARY_FLEXIBLE_PENALTY = 5
JOB_TYPE_PENALTY = 8
EXPERIENCE_PENALTY = 8
WORK_MODE_PENALTY = 8
UNPAID_PENALTY = 15

MAX_METADATA_PENALTY = 35


def calculate_metadata_penalty(profile, job):
    salary_mismatch = match_salary(profile, job)
    job_type_mismatch = match_job_type(profile, job)
    experience_mismatch = match_experience_level(profile, job)
    work_mode_mismatch = match_work_mode(profile, job)
    compensation_mismatch = match_compensation(profile, job)

    salary_penalty = 0

    if salary_mismatch:
        if profile.salary_filter_mode == "STRICT":
            salary_penalty = SALARY_STRICT_PENALTY
        else:
            salary_penalty = SALARY_FLEXIBLE_PENALTY

    breakdown = [
        {
            "category": "salary",
            "penalty": salary_penalty,
            "reason": salary_mismatch,
        },
        {
            "category": "job_type",
            "penalty": JOB_TYPE_PENALTY if job_type_mismatch else 0,
            "reason": job_type_mismatch,
        },
        {
            "category": "experience",
            "penalty": EXPERIENCE_PENALTY if experience_mismatch else 0,
            "reason": experience_mismatch,
        },
        {
            "category": "work_mode",
            "penalty": WORK_MODE_PENALTY if work_mode_mismatch else 0,
            "reason": work_mode_mismatch,
        },
        {
            "category": "compensation",
            "penalty": UNPAID_PENALTY if compensation_mismatch else 0,
            "reason": compensation_mismatch,
        },
    ]

    raw_penalty = sum(
        item["penalty"]
        for item in breakdown
    )

    total_penalty = min(
        raw_penalty,
        MAX_METADATA_PENALTY,
    )

    reasons = [
        item["reason"]
        for item in breakdown
        if item["reason"] is not None
    ]

    return {
        "penalty": total_penalty,
        "reasons": reasons,
        "breakdown": breakdown,
    }
