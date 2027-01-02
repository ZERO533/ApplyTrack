
import re

from .models import JobListing, ProfileJobMatch
from .matching_penalties import calculate_metadata_penalty


def normalize_text(value):
    if not isinstance(value, str):
        return ""

    return " ".join(value.lower().split())


def contains_phrase(text, phrase):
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
                "reasons": [
                    f"Excluded keyword found: {keyword}"
                ],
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

    if required_keywords and preferred_keywords:
        required_score = (
            len(matched_required) / len(required_keywords)
        ) * 20

        preferred_score = (
            len(matched_preferred) / len(preferred_keywords)
        ) * 10

        score = int(required_score + preferred_score)

    elif required_keywords:
        score = int(
            (len(matched_required) / len(required_keywords)) * 30
        )

    elif preferred_keywords:
        score = int(
            (len(matched_preferred) / len(preferred_keywords)) * 30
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

    score = 0

    if profile_skills.exists():
        score = int(
            (len(matched_skills) / profile_skills.count()) * 30
        )

    reasons = []

    for skill in matched_skills:
        reasons.append(f"Skill matched: {skill}")

    return {
        "matched": True,
        "score": score,
        "reasons": reasons,
        "matched_skills": matched_skills,
    }


def match_job_titles(profile, job_title):
    target_titles = profile.job_titles.all()

    matched_titles = []

    for target in target_titles:
        if contains_phrase(job_title, target.title):
            matched_titles.append(target.title)

    reasons = []

    for title in matched_titles:
        reasons.append(f"Target job title matched: {title}")

    score = 0

    if target_titles.exists():
        score = int(
            (len(matched_titles) / target_titles.count()) * 20
        )

    return {
        "matched": True,
        "score": score,
        "reasons": reasons,
        "matched_titles": matched_titles,
    }


def match_locations(profile, job_location):
    preferred_locations = profile.locations.all()

    if not preferred_locations.exists():
        return {
            "matched": True,
            "score": 0,
            "reasons": [],
        }

    if not job_location or not job_location.strip():
        return {
            "matched": True,
            "score": 0,
            "reasons": ["Job location is not specified."],
        }

    normalized_job_location = normalize_text(job_location)

    for location in preferred_locations:
        if location.is_international and "remote" in normalized_job_location:
            return {
                "matched": True,
                "score": 10,
                "reasons": ["International remote location matched."],
            }

        if location.is_remote and "remote" in normalized_job_location:
            return {
                "matched": True,
                "score": 10,
                "reasons": ["Remote location preference matched."],
            }

        city_matches = (
            location.city
            and contains_phrase(normalized_job_location, location.city)
        )

        country_matches = contains_phrase(
            normalized_job_location,
            location.country,
        )

        if city_matches and country_matches:
            return {
                "matched": True,
                "score": 10,
                "reasons": [
                    f"Location matched: {location.city}, {location.country}"
                ],
            }

        if not location.city and country_matches:
            return {
                "matched": True,
                "score": 10,
                "reasons": [
                    f"Country matched: {location.country}"
                ],
            }

    return {
        "matched": False,
        "score": 0,
        "reasons": [],
    }


def match_career_fields(profile, job_text):
    career_fields = profile.career_fields.all()

    matched_fields = []

    for field in career_fields:
        if contains_phrase(job_text, field.field_name):
            matched_fields.append(field.field_name)

    reasons = []

    for field in matched_fields:
        reasons.append(f"Career field matched: {field}")

    score = 0

    if career_fields.exists():
        score = int(
            (len(matched_fields) / career_fields.count()) * 10
        )

    return {
        "matched": True,
        "score": score,
        "reasons": reasons,
        "matched_fields": matched_fields,
    }


def calculate_job_match(profile, job_listing):
    job_text = job_listing.description or ""
    job_location = job_listing.location or ""

    positive_keywords = [
        keyword
        for keyword in profile.keywords.all()
        if keyword.keyword_type in ["REQUIRED", "PREFERRED"]
    ]

    if job_text.strip():
        keyword_result = match_keywords(profile, job_text)

        if not keyword_result["matched"]:
            return {
                "matched": False,
                "score": 0,
                "reasons": keyword_result["reasons"],
            }

    else:
        keyword_result = {
            "matched": True,
            "score": 0,
            "reasons": [],
        }

    location_result = match_locations(
        profile,
        job_location,
    )

    if not location_result["matched"]:
        return {
            "matched": False,
            "score": 0,
            "reasons": location_result["reasons"],
        }

    skill_result = match_skills(profile, job_text)

    title_result = match_job_titles(
        profile,
        job_listing.title,
    )

    career_result = match_career_fields(
        profile,
        job_text,
    )

    earned_points = 0
    available_points = 0

    if profile.skills.all() and job_text.strip():
        earned_points += skill_result["score"]
        available_points += 30

    if positive_keywords and job_text.strip():
        earned_points += keyword_result["score"]
        available_points += 30

    if profile.job_titles.exists():
        earned_points += title_result["score"]
        available_points += 20

    if profile.locations.exists() and job_location.strip():
        earned_points += location_result["score"]
        available_points += 10

    if profile.career_fields.exists() and job_text.strip():
        earned_points += career_result["score"]
        available_points += 10

    if available_points > 0:
        base_score = int(
            (earned_points / available_points) * 100
        )
    else:
        base_score = 0

    metadata_result = calculate_metadata_penalty(
        profile,
        job_listing,
    )

    final_score = max(
        0,
        base_score - metadata_result["penalty"],
    )

    reasons = (
        keyword_result["reasons"]
        + skill_result["reasons"]
        + title_result["reasons"]
        + location_result["reasons"]
        + career_result["reasons"]
        + metadata_result["reasons"]
    )

    return {
        "matched": True,
        "score": final_score,
        "base_score": base_score,
        "metadata_penalty": metadata_result["penalty"],
        "reasons": reasons,
    }
