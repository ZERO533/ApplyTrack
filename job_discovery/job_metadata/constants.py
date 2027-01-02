SALARY_PERIODS = (
    "HOURLY",
    "MONTHLY",
    "YEARLY",
)

JOB_TYPES = (
    "INTERNSHIP",
    "FULL_TIME",
    "PART_TIME",
    "CONTRACT",
    "FREELANCE",
    "APPRENTICESHIP",
)

EXPERIENCE_LEVELS = (
    "STUDENT",
    "FRESHER",
    "ENTRY",
    "JUNIOR",
    "MID",
    "SENIOR",
)

WORK_MODES = (
    "REMOTE",
    "HYBRID",
    "ONSITE",
)

COMPENSATION_STATUSES = (
    "PAID",
    "UNPAID",
    "UNKNOWN",
)

METADATA_FIELDS = (
    "salary_minimum",
    "salary_maximum",
    "salary_currency",
    "salary_period",
    "job_type",
    "experience_level",
    "work_mode",
    "compensation_status",
)

ENUM_FIELDS = {
    "salary_period": SALARY_PERIODS,
    "job_type": JOB_TYPES,
    "experience_level": EXPERIENCE_LEVELS,
    "work_mode": WORK_MODES,
    "compensation_status": COMPENSATION_STATUSES,
}

ENUM_ALIASES = {
    "salary_period": {
        "PER_HOUR": "HOURLY",
        "PER_MONTH": "MONTHLY",
        "PER_YEAR": "YEARLY",
    },
    "job_type": {
        "FULLTIME": "FULL_TIME",
        "PARTTIME": "PART_TIME",
    },
    "experience_level": {
        "ENTRY_LEVEL": "ENTRY",
        "MID_LEVEL": "MID",
        "SENIOR_LEVEL": "SENIOR",
    },
    "work_mode": {
        "ON_SITE": "ONSITE",
    },
}