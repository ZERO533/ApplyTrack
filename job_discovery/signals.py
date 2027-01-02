
from django.db.models.signals import (
    pre_save,
    post_save,
    pre_delete,
    post_delete,
    m2m_changed,
)
from django.dispatch import receiver

from profiles.models import (
    JobSearchProfile,
    ProfileKeyword,
    ProfileLocation,
    ProfileJobTitle,
    ProfileCareerField,
    ProfileJobType,
    ProfileExperienceLevel,
    ProfileWorkMode,
    Skill,
)

from .models import JobListing
from .queue_services import queue_job, queue_profile


MATCHING_FIELDS = (
    "title",
    "description",
    "location",
    "is_active",
    "salary_minimum",
    "salary_maximum",
    "salary_currency",
    "salary_period",
    "job_type",
    "experience_level",
    "work_mode",
    "compensation_status",
)


PROFILE_MATCHING_FIELDS = (
    "required_keyword_match",
    "is_active",
    "salary_minimum",
    "salary_maximum",
    "salary_currency",
    "salary_period",
    "salary_filter_mode",
    "allow_unpaid",
)


@receiver(pre_save, sender=JobListing)
def store_previous_job_values(sender, instance, raw=False, **kwargs):
    if raw or not instance.pk:
        instance._previous_matching_values = None
        return

    instance._previous_matching_values = (
        sender.objects.filter(pk=instance.pk)
        .values(*MATCHING_FIELDS)
        .first()
    )


@receiver(post_save, sender=JobListing)
def job_listing_saved(
    sender,
    instance,
    created,
    raw=False,
    update_fields=None,
    **kwargs,
):
    if raw:
        return

    if created:
        queue_job(instance.pk)
        return

    previous_values = getattr(
        instance,
        "_previous_matching_values",
        None,
    )

    if previous_values is None:
        return

    fields_to_check = MATCHING_FIELDS

    if update_fields is not None:
        fields_to_check = tuple(
            field
            for field in MATCHING_FIELDS
            if field in update_fields
        )

    matching_fields_changed = any(
        previous_values[field] != getattr(instance, field)
        for field in fields_to_check
    )

    if matching_fields_changed:
        queue_job(instance.pk)


@receiver(pre_save, sender=JobSearchProfile)
def store_previous_profile_values(
    sender,
    instance,
    raw=False,
    **kwargs,
):
    if raw or not instance.pk:
        instance._previous_matching_values = None
        return

    instance._previous_matching_values = (
        sender.objects.filter(pk=instance.pk)
        .values(*PROFILE_MATCHING_FIELDS)
        .first()
    )


@receiver(post_save, sender=JobSearchProfile)
def profile_saved(
    sender,
    instance,
    created,
    update_fields=None,
    raw=False,
    **kwargs,
):
    if raw:
        return

    if created:
        queue_profile(instance.pk)
        return

    previous_values = getattr(
        instance,
        "_previous_matching_values",
        None,
    )

    if previous_values is None:
        return

    fields_to_check = PROFILE_MATCHING_FIELDS

    if update_fields is not None:
        fields_to_check = tuple(
            field
            for field in PROFILE_MATCHING_FIELDS
            if field in update_fields
        )

    matching_fields_changed = any(
        sender._meta.get_field(field).to_python(
            previous_values[field]
        )
        != sender._meta.get_field(field).to_python(
            getattr(instance, field)
        )
        for field in fields_to_check
    )

    if matching_fields_changed:
        queue_profile(instance.pk)


@receiver(post_save, sender=ProfileKeyword)
def profile_keyword_saved(sender, instance, raw=False, **kwargs):
    if not raw:
        queue_profile(instance.profile_id)


@receiver(post_delete, sender=ProfileKeyword)
def profile_keyword_deleted(sender, instance, **kwargs):
    queue_profile(instance.profile_id)


@receiver(post_save, sender=ProfileLocation)
def profile_location_saved(sender, instance, raw=False, **kwargs):
    if not raw:
        queue_profile(instance.profile_id)


@receiver(post_delete, sender=ProfileLocation)
def profile_location_deleted(sender, instance, **kwargs):
    queue_profile(instance.profile_id)


@receiver(post_save, sender=ProfileJobTitle)
def profile_job_title_saved(sender, instance, raw=False, **kwargs):
    if not raw:
        queue_profile(instance.profile_id)


@receiver(post_delete, sender=ProfileJobTitle)
def profile_job_title_deleted(sender, instance, **kwargs):
    queue_profile(instance.profile_id)


@receiver(post_save, sender=ProfileCareerField)
def profile_career_field_saved(
    sender,
    instance,
    raw=False,
    **kwargs,
):
    if not raw:
        queue_profile(instance.profile_id)


@receiver(post_delete, sender=ProfileCareerField)
def profile_career_field_deleted(sender, instance, **kwargs):
    queue_profile(instance.profile_id)


@receiver(post_save, sender=ProfileJobType)
def profile_job_type_saved(sender, instance, raw=False, **kwargs):
    if not raw:
        queue_profile(instance.profile_id)


@receiver(post_delete, sender=ProfileJobType)
def profile_job_type_deleted(sender, instance, **kwargs):
    queue_profile(instance.profile_id)


@receiver(post_save, sender=ProfileExperienceLevel)
def profile_experience_level_saved(
    sender,
    instance,
    raw=False,
    **kwargs,
):
    if not raw:
        queue_profile(instance.profile_id)


@receiver(post_delete, sender=ProfileExperienceLevel)
def profile_experience_level_deleted(sender, instance, **kwargs):
    queue_profile(instance.profile_id)


@receiver(post_save, sender=ProfileWorkMode)
def profile_work_mode_saved(sender, instance, raw=False, **kwargs):
    if not raw:
        queue_profile(instance.profile_id)


@receiver(post_delete, sender=ProfileWorkMode)
def profile_work_mode_deleted(sender, instance, **kwargs):
    queue_profile(instance.profile_id)


def get_profiles_using_skill(skill_id):
    through = JobSearchProfile.skills.through

    profile_field = (
        JobSearchProfile.skills.field.m2m_field_name()
    )

    skill_field = (
        JobSearchProfile.skills.field.m2m_reverse_field_name()
    )

    profile_id_field = through._meta.get_field(
        profile_field
    ).attname

    skill_id_field = through._meta.get_field(
        skill_field
    ).attname

    return list(
        through.objects.filter(
            **{skill_id_field: skill_id}
        ).values_list(
            profile_id_field,
            flat=True,
        )
    )


@receiver(
    m2m_changed,
    sender=JobSearchProfile.skills.through,
)
def profile_skills_changed(
    sender,
    instance,
    action,
    reverse,
    pk_set,
    **kwargs,
):
    if action == "pre_clear":
        if reverse:
            instance._profiles_to_queue_after_skill_clear = (
                get_profiles_using_skill(instance.pk)
            )
        else:
            instance._profiles_to_queue_after_skill_clear = [
                instance.pk
            ]

        return

    if action == "post_clear":
        profile_ids = getattr(
            instance,
            "_profiles_to_queue_after_skill_clear",
            [],
        )

        for profile_id in profile_ids:
            queue_profile(profile_id)

        return

    if action not in ("post_add", "post_remove"):
        return

    if reverse:
        for profile_id in pk_set or set():
            queue_profile(profile_id)
    else:
        queue_profile(instance.pk)


@receiver(pre_save, sender=Skill)
def skill_before_save(sender, instance, raw=False, **kwargs):
    if raw:
        return

    if instance.pk:
        instance._previous_name = (
            sender.objects.filter(pk=instance.pk)
            .values_list("name", flat=True)
            .first()
        )
    else:
        instance._previous_name = None


@receiver(post_save, sender=Skill)
def skill_after_save(
    sender,
    instance,
    created,
    raw=False,
    update_fields=None,
    **kwargs,
):
    if raw or created:
        return

    if update_fields is not None and "name" not in update_fields:
        return

    previous_name = getattr(
        instance,
        "_previous_name",
        None,
    )

    if previous_name == instance.name:
        return

    profile_ids = get_profiles_using_skill(instance.pk)

    for profile_id in profile_ids:
        queue_profile(profile_id)


@receiver(pre_delete, sender=Skill)
def skill_before_delete(sender, instance, **kwargs):
    instance._affected_profile_ids = (
        get_profiles_using_skill(instance.pk)
    )


@receiver(post_delete, sender=Skill)
def skill_after_delete(sender, instance, **kwargs):
    profile_ids = getattr(
        instance,
        "_affected_profile_ids",
        [],
    )

    for profile_id in profile_ids:
        queue_profile(profile_id)
