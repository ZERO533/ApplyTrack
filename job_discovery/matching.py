from django.db import transaction
import re

from profiles.models import (
    JobSearchProfile,
    ProfileKeyword,
    ProfileLocation,
    ProfileJobTitle,
    ProfileJobType,
    ProfileExperienceLevel,
    ProfileWorkMode,
    ProfileCareerField,
)

from .models import JobListing, ProfileJobMatch


def normalize_text(value):
    """
    Convert text to lowercase and remove extra spaces.
    """

    if not isinstance(value, str):
        return ""

    return " ".join(value.lower().split())


def contains_phrase(text, phrase):
    """
    Check whether a complete word or phrase exists in text.
    """

    normalized_text = normalize_text(text)
    normalized_phrase = normalize_text(phrase)

    if not normalized_text or not normalized_phrase:
        return False

    pattern = r"(?<!\w)" + re.escape(normalized_phrase) + r"(?!\w)"

    return re.search(pattern, normalized_text) is not None


def match_keywords(profile, job_text):

    keywords = profile.keywords.all()

    required_keywords = []
    preferred_keywords = []
    excluded_keywords = []

    for keyword in keywords:

        if keyword.keyword_type == "REQUIRED":
            required_keywords.append(keyword.keyword)

        elif keyword.keyword_type == "PREFERRED":
            preferred_keywords.append(keyword.keyword)

        elif keyword.keyword_type == "EXCLUDED":
            excluded_keywords.append(keyword.keyword)

    for keyword in excluded_keywords:

        if contains_phrase(job_text, keyword):
            return {
                "matched": False,
                "score": 0,
                "reasons": [],
            }

    matched_required = []

    for keyword in required_keywords:

        if contains_phrase(job_text, keyword):
            matched_required.append(keyword)

    if required_keywords:

        if profile.required_keyword_match == "ALL":
            if len(matched_required) != len(required_keywords):
                return {
                    "matched": False,
                    "score": 0,
                    "reasons": [],
                }

        elif len(matched_required) == 0:
            return {
                "matched": False,
                "score": 0,
                "reasons": [],
            }

    matched_preferred = []

    for keyword in preferred_keywords:

        if contains_phrase(job_text, keyword):
            matched_preferred.append(keyword)

    reasons = []

    for keyword in matched_required:
        reasons.append(f"Required keyword matched: {keyword}")

    for keyword in matched_preferred:
        reasons.append(f"Preferred keyword matched: {keyword}")

    score = 0

    if required_keywords:
        score += int(
            (len(matched_required) / len(required_keywords)) * 60
        )

    if preferred_keywords:
        score += int(
            (len(matched_preferred) / len(preferred_keywords)) * 20
        )

    return {
        "matched": True,
        "score": score,
        "reasons": reasons,
    }



def match_skills(profile, job_text):

    profile_skills = profile.skills.all()

    matched_skills = []

    for skill in profile_skills:

        if contains_phrase(job_text, skill.name):
            matched_skills.append(skill.name)

    score = len(matched_skills) * 10

    reasons = []

    for skill in matched_skills:
        reasons.append(f"Skill matched: {skill}")

    return {
        "score": score,
        "reasons": reasons,
        "matched_skills": matched_skills,
    }
