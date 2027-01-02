
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.http import FileResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_http_methods

from .models import (
    JobSearchProfile,
    Skill,
    ProfileKeyword,
    ProfileLocation,
    ProfileJobTitle,
    ProfileJobType,
    ProfileExperienceLevel,
    ProfileWorkMode,
    ProfileCareerField,
    UserEducation,
    UserResume,
)

from .forms import (
    JobSearchProfileForm,
    SkillForm,
    ProfileKeywordForm,
    ProfileLocationForm,
    ProfileJobTitleForm,
    ProfileJobTypeForm,
    ProfileExperienceLevelForm,
    ProfileWorkModeForm,
    ProfileCareerFieldForm,
    UserEducationForm,
    UserResumeForm,
)


# ==================================================
# Shared helper functions
# ==================================================

def _save_form_safely(form):
    try:
        with transaction.atomic():
            return form.save()

    except IntegrityError:
        form.add_error(
            None,
            'This entry already exists or conflicts with an existing entry.'
        )
        return None


def _profile_form_context(profile):
    return {
        'profile': profile,
        'keywords': profile.keywords.all(),
        'locations': profile.locations.all(),
        'job_titles': profile.job_titles.all(),
        'career_fields': profile.career_fields.all(),
        'job_types': profile.job_types.all(),
        'experience_levels': profile.experience_levels.all(),
        'work_modes': profile.work_modes.all(),
    }


def _profile_child_form(
    request,
    profile_pk,
    form_class,
    model,
    item_pk=None,
):
    profile = get_object_or_404(
        JobSearchProfile,
        pk=profile_pk,
        user=request.user,
    )

    instance = None

    if item_pk is not None:
        instance = get_object_or_404(
            model,
            pk=item_pk,
            profile=profile,
        )

    if request.method == 'POST':
        form = form_class(
            request.POST,
            instance=instance,
        )

        if form.is_valid():
            try:
                with transaction.atomic():
                    obj = form.save(commit=False)
                    obj.profile = profile
                    obj.save()

                return redirect(
                    'profile_edit',
                    pk=profile.pk,
                )

            except IntegrityError:
                form.add_error(
                    None,
                    'This entry already exists or conflicts with an existing entry.'
                )

    else:
        form = form_class(instance=instance)

    return render(
        request,
        'profiles/related_object_form.html',
        {
            'form': form,
            'profile': profile,
            'object': instance,
            'object_label': model._meta.verbose_name,
            'is_edit': instance is not None,
        },
    )


def _profile_child_delete(
    request,
    profile_pk,
    model,
    item_pk,
    object_label,
):
    profile = get_object_or_404(
        JobSearchProfile,
        pk=profile_pk,
        user=request.user,
    )

    obj = get_object_or_404(
        model,
        pk=item_pk,
        profile=profile,
    )

    if request.method == 'POST':
        obj.delete()

        return redirect(
            'profile_edit',
            pk=profile.pk,
        )

    return render(
        request,
        'profiles/related_object_confirm_delete.html',
        {
            'profile': profile,
            'object': obj,
            'object_label': object_label,
        },
    )


# ==================================================
# Job Search Profile CRUD
# ==================================================

@login_required
def profile_list(request):
    profiles = JobSearchProfile.objects.filter(
        user=request.user
    ).order_by('-created_at')

    resumes = UserResume.objects.filter(
        user=request.user
    )

    skills = Skill.objects.filter(
        user=request.user
    )

    educations = UserEducation.objects.filter(
        user=request.user
    )

    return render(
        request,
        'profiles/profile_list.html',
        {
            'profiles': profiles,
            'resumes': resumes,
            'skills': skills,
            'educations': educations,
        },
    )


@login_required
@require_http_methods(['GET', 'POST'])
def profile_create(request):
    if request.method == 'POST':
        form = JobSearchProfileForm(
            request.POST,
            user=request.user,
        )

        if form.is_valid():
            form.save()
            return redirect('profile_list')

    else:
        form = JobSearchProfileForm(user=request.user)

    return render(
        request,
        'profiles/profile_form.html',
        {'form': form},
    )


@login_required
@require_http_methods(['GET', 'POST'])
def profile_edit(request, pk):
    profile = get_object_or_404(
        JobSearchProfile,
        pk=pk,
        user=request.user,
    )

    if request.method == 'POST':
        form = JobSearchProfileForm(
            request.POST,
            instance=profile,
            user=request.user,
        )

        if form.is_valid():
            form.save()
            return redirect('profile_list')

    else:
        form = JobSearchProfileForm(
            instance=profile,
            user=request.user,
        )

    return render(
        request,
        'profiles/profile_form.html',
        {
            'form': form,
            **_profile_form_context(profile),
        },
    )


@login_required
@require_http_methods(['GET', 'POST'])
def profile_delete(request, pk):
    profile = get_object_or_404(
        JobSearchProfile,
        pk=pk,
        user=request.user,
    )

    if request.method == 'POST':
        profile.delete()
        return redirect('profile_list')

    return render(
        request,
        'profiles/profile_confirm_delete.html',
        {'profile': profile},
    )


# ==================================================
# Keyword Management
# ==================================================

@login_required
@require_http_methods(['GET', 'POST'])
def keyword_create(request, profile_pk):
    return _profile_child_form(
        request,
        profile_pk,
        ProfileKeywordForm,
        ProfileKeyword,
    )


@login_required
@require_http_methods(['GET', 'POST'])
def keyword_edit(request, profile_pk, keyword_pk):
    return _profile_child_form(
        request,
        profile_pk,
        ProfileKeywordForm,
        ProfileKeyword,
        keyword_pk,
    )


@login_required
@require_http_methods(['GET', 'POST'])
def keyword_delete(request, profile_pk, keyword_pk):
    return _profile_child_delete(
        request,
        profile_pk,
        ProfileKeyword,
        keyword_pk,
        'keyword',
    )


# ==================================================
# Location Management
# ==================================================

@login_required
@require_http_methods(['GET', 'POST'])
def location_create(request, profile_pk):
    return _profile_child_form(
        request,
        profile_pk,
        ProfileLocationForm,
        ProfileLocation,
    )


@login_required
@require_http_methods(['GET', 'POST'])
def location_edit(request, profile_pk, location_pk):
    return _profile_child_form(
        request,
        profile_pk,
        ProfileLocationForm,
        ProfileLocation,
        location_pk,
    )


@login_required
@require_http_methods(['GET', 'POST'])
def location_delete(request, profile_pk, location_pk):
    return _profile_child_delete(
        request,
        profile_pk,
        ProfileLocation,
        location_pk,
        'location',
    )


# ==================================================
# Job Title Management
# ==================================================

@login_required
@require_http_methods(['GET', 'POST'])
def job_title_create(request, profile_pk):
    return _profile_child_form(
        request,
        profile_pk,
        ProfileJobTitleForm,
        ProfileJobTitle,
    )


@login_required
@require_http_methods(['GET', 'POST'])
def job_title_edit(request, profile_pk, job_title_pk):
    return _profile_child_form(
        request,
        profile_pk,
        ProfileJobTitleForm,
        ProfileJobTitle,
        job_title_pk,
    )


@login_required
@require_http_methods(['GET', 'POST'])
def job_title_delete(request, profile_pk, job_title_pk):
    return _profile_child_delete(
        request,
        profile_pk,
        ProfileJobTitle,
        job_title_pk,
        'job title',
    )


# ==================================================
# Career Field Management
# ==================================================

@login_required
@require_http_methods(['GET', 'POST'])
def career_field_create(request, profile_pk):
    return _profile_child_form(
        request,
        profile_pk,
        ProfileCareerFieldForm,
        ProfileCareerField,
    )


@login_required
@require_http_methods(['GET', 'POST'])
def career_field_edit(request, profile_pk, career_field_pk):
    return _profile_child_form(
        request,
        profile_pk,
        ProfileCareerFieldForm,
        ProfileCareerField,
        career_field_pk,
    )


@login_required
@require_http_methods(['GET', 'POST'])
def career_field_delete(request, profile_pk, career_field_pk):
    return _profile_child_delete(
        request,
        profile_pk,
        ProfileCareerField,
        career_field_pk,
        'career field',
    )


# ==================================================
# Job Type Management
# ==================================================

@login_required
@require_http_methods(['GET', 'POST'])
def job_type_create(request, profile_pk):
    return _profile_child_form(
        request,
        profile_pk,
        ProfileJobTypeForm,
        ProfileJobType,
    )


@login_required
@require_http_methods(['GET', 'POST'])
def job_type_edit(request, profile_pk, job_type_pk):
    return _profile_child_form(
        request,
        profile_pk,
        ProfileJobTypeForm,
        ProfileJobType,
        job_type_pk,
    )


@login_required
@require_http_methods(['GET', 'POST'])
def job_type_delete(request, profile_pk, job_type_pk):
    return _profile_child_delete(
        request,
        profile_pk,
        ProfileJobType,
        job_type_pk,
        'job type',
    )


# ==================================================
# Experience Level Management
# ==================================================

@login_required
@require_http_methods(['GET', 'POST'])
def experience_level_create(request, profile_pk):
    return _profile_child_form(
        request,
        profile_pk,
        ProfileExperienceLevelForm,
        ProfileExperienceLevel,
    )


@login_required
@require_http_methods(['GET', 'POST'])
def experience_level_edit(request, profile_pk, experience_level_pk):
    return _profile_child_form(
        request,
        profile_pk,
        ProfileExperienceLevelForm,
        ProfileExperienceLevel,
        experience_level_pk,
    )


@login_required
@require_http_methods(['GET', 'POST'])
def experience_level_delete(request, profile_pk, experience_level_pk):
    return _profile_child_delete(
        request,
        profile_pk,
        ProfileExperienceLevel,
        experience_level_pk,
        'experience level',
    )


# ==================================================
# Work Mode Management
# ==================================================

@login_required
@require_http_methods(['GET', 'POST'])
def work_mode_create(request, profile_pk):
    return _profile_child_form(
        request,
        profile_pk,
        ProfileWorkModeForm,
        ProfileWorkMode,
    )


@login_required
@require_http_methods(['GET', 'POST'])
def work_mode_edit(request, profile_pk, work_mode_pk):
    return _profile_child_form(
        request,
        profile_pk,
        ProfileWorkModeForm,
        ProfileWorkMode,
        work_mode_pk,
    )


@login_required
@require_http_methods(['GET', 'POST'])
def work_mode_delete(request, profile_pk, work_mode_pk):
    return _profile_child_delete(
        request,
        profile_pk,
        ProfileWorkMode,
        work_mode_pk,
        'work mode',
    )


# ==================================================
# Skill Management
# ==================================================

@login_required
@require_http_methods(['GET', 'POST'])
def skill_create(request):
    if request.method == 'POST':
        form = SkillForm(
            request.POST,
            user=request.user,
        )

        if form.is_valid():
            skill = _save_form_safely(form)

            if skill is not None:
                return redirect('profile_list')

    else:
        form = SkillForm(user=request.user)

    return render(
        request,
        'profiles/related_object_form.html',
        {
            'form': form,
            'object_label': 'skill',
        },
    )


@login_required
@require_http_methods(['GET', 'POST'])
def skill_edit(request, skill_pk):
    skill = get_object_or_404(
        Skill,
        pk=skill_pk,
        user=request.user,
    )

    if request.method == 'POST':
        form = SkillForm(
            request.POST,
            instance=skill,
            user=request.user,
        )

        if form.is_valid():
            updated_skill = _save_form_safely(form)

            if updated_skill is not None:
                return redirect('profile_list')

    else:
        form = SkillForm(
            instance=skill,
            user=request.user,
        )

    return render(
        request,
        'profiles/related_object_form.html',
        {
            'form': form,
            'object': skill,
            'object_label': 'skill',
            'is_edit': True,
        },
    )


@login_required
@require_http_methods(['GET', 'POST'])
def skill_delete(request, skill_pk):
    skill = get_object_or_404(
        Skill,
        pk=skill_pk,
        user=request.user,
    )

    if request.method == 'POST':
        skill.delete()
        return redirect('profile_list')

    return render(
        request,
        'profiles/related_object_confirm_delete.html',
        {
            'object': skill,
            'object_label': 'skill',
        },
    )


# ==================================================
# Education Management
# ==================================================

@login_required
@require_http_methods(['GET', 'POST'])
def education_create(request):
    if request.method == 'POST':
        form = UserEducationForm(request.POST)

        if form.is_valid():
            education = form.save(commit=False)
            education.user = request.user

            try:
                with transaction.atomic():
                    education.save()

                return redirect('profile_list')

            except IntegrityError:
                form.add_error(
                    None,
                    'Unable to save this education record.',
                )

    else:
        form = UserEducationForm()

    return render(
        request,
        'profiles/related_object_form.html',
        {
            'form': form,
            'object_label': 'education',
        },
    )


@login_required
@require_http_methods(['GET', 'POST'])
def education_edit(request, education_pk):
    education = get_object_or_404(
        UserEducation,
        pk=education_pk,
        user=request.user,
    )

    if request.method == 'POST':
        form = UserEducationForm(
            request.POST,
            instance=education,
        )

        if form.is_valid():
            updated_education = form.save(commit=False)
            updated_education.user = request.user

            try:
                with transaction.atomic():
                    updated_education.save()

                return redirect('profile_list')

            except IntegrityError:
                form.add_error(
                    None,
                    'Unable to update this education record.',
                )

    else:
        form = UserEducationForm(instance=education)

    return render(
        request,
        'profiles/related_object_form.html',
        {
            'form': form,
            'object': education,
            'object_label': 'education',
            'is_edit': True,
        },
    )


@login_required
@require_http_methods(['GET', 'POST'])
def education_delete(request, education_pk):
    education = get_object_or_404(
        UserEducation,
        pk=education_pk,
        user=request.user,
    )

    if request.method == 'POST':
        education.delete()
        return redirect('profile_list')

    return render(
        request,
        'profiles/related_object_confirm_delete.html',
        {
            'object': education,
            'object_label': 'education',
        },
    )


# ==================================================
# Resume Management
# ==================================================

@login_required
@require_http_methods(['GET', 'POST'])
def resume_upload(request):
    if request.method == 'POST':
        form = UserResumeForm(
            request.POST,
            request.FILES,
            user=request.user,
        )

        if form.is_valid():
            resume = _save_form_safely(form)

            if resume is not None:
                return redirect('profile_list')

    else:
        form = UserResumeForm(user=request.user)

    return render(
        request,
        'profiles/resume_upload.html',
        {'form': form},
    )


@login_required
@require_http_methods(['GET', 'POST'])
def resume_edit(request, pk):
    resume = get_object_or_404(
        UserResume,
        pk=pk,
        user=request.user,
    )

    if request.method == 'POST':
        form = UserResumeForm(
            request.POST,
            request.FILES,
            instance=resume,
            user=request.user,
        )

        if form.is_valid():
            updated_resume = _save_form_safely(form)

            if updated_resume is not None:
                return redirect('profile_list')

    else:
        form = UserResumeForm(
            instance=resume,
            user=request.user,
        )

    return render(
        request,
        'profiles/resume_upload.html',
        {
            'form': form,
            'resume': resume,
            'is_edit': True,
        },
    )


@login_required
@require_http_methods(['GET', 'POST'])
def resume_delete(request, pk):
    resume = get_object_or_404(
        UserResume,
        pk=pk,
        user=request.user,
    )

    if request.method == 'POST':
        resume.delete()
        return redirect('profile_list')

    return render(
        request,
        'profiles/related_object_confirm_delete.html',
        {
            'object': resume,
            'object_label': 'resume',
        },
    )


@login_required
def resume_download(request, pk):
    resume = get_object_or_404(
        UserResume,
        pk=pk,
        user=request.user,
    )

    file = resume.resume_file.open('rb')
    filename = resume.resume_file.name.rsplit('/', 1)[-1]

    return FileResponse(
        file,
        as_attachment=True,
        filename=filename,
    )
