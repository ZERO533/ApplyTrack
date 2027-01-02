
def match_salary(profile, job):
    if (
        profile.salary_minimum is None
        and profile.salary_maximum is None
    ):
        return None

    if (
        job.salary_minimum is None
        and job.salary_maximum is None
    ):
        return None

    if not job.salary_currency or not job.salary_period:
        return None

    if profile.salary_currency != job.salary_currency:
        return None

    if profile.salary_period != job.salary_period:
        return None

    if (
        profile.salary_minimum is not None
        and job.salary_maximum is not None
        and job.salary_maximum < profile.salary_minimum
    ):
        return "Job salary is below your preferred minimum."

    if (
        profile.salary_maximum is not None
        and job.salary_minimum is not None
        and job.salary_minimum > profile.salary_maximum
    ):
        return "Job salary is above your preferred maximum."

    return None


def match_job_type(profile, job):
    preferred_types = set(
        profile.job_types.values_list("job_type", flat=True)
    )

    if not preferred_types or not job.job_type:
        return None

    if job.job_type not in preferred_types:
        return "Job type does not match your preferences."

    return None


def match_experience_level(profile, job):
    preferred_levels = set(
        profile.experience_levels.values_list(
            "experience_level",
            flat=True,
        )
    )

    if not preferred_levels or not job.experience_level:
        return None

    if job.experience_level not in preferred_levels:
        return "Experience level does not match your preferences."

    return None


def match_work_mode(profile, job):
    preferred_modes = set(
        profile.work_modes.values_list("work_mode", flat=True)
    )

    if not preferred_modes or not job.work_mode:
        return None

    if job.work_mode not in preferred_modes:
        return "Work mode does not match your preferences."

    return None


def match_compensation(profile, job):
    if job.compensation_status == "UNKNOWN":
        return None

    if job.compensation_status == "UNPAID" and not profile.allow_unpaid:
        return "This job is unpaid, but your profile does not allow unpaid jobs."

    return None


def match_job_metadata(profile, job):
    checks = [
        match_salary(profile, job),
        match_job_type(profile, job),
        match_experience_level(profile, job),
        match_work_mode(profile, job),
        match_compensation(profile, job),
    ]

    mismatches = [
        reason
        for reason in checks
        if reason is not None
    ]

    return {
        "matched": not mismatches,
        "mismatches": mismatches,
        "reasons": mismatches,
    }
