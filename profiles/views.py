from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.shortcuts import render, redirect, get_object_or_404

from .models import JobSearchProfile,UserResume
from .forms import JobSearchProfileForm,UserResumeForm
from django.http import FileResponse


@login_required
def profile_list(request):
    profiles = JobSearchProfile.objects.filter(
        user=request.user
    ).order_by('-created_at')

    return render(
        request,
        'profiles/profile_list.html',
        {'profiles': profiles}
    )

@login_required
def profile_create(request):

    if request.method == 'POST':
        form = JobSearchProfileForm(
            request.POST,
            user=request.user
        )

        if form.is_valid():
            form.save()
            return redirect('profile_list')

    else:
        form = JobSearchProfileForm(user=request.user)

    return render(
        request,
        'profiles/profile_form.html',
        {'form': form}
    )

@login_required
def profile_edit(request, pk):

    profile = get_object_or_404(
        JobSearchProfile,
        pk=pk,
        user=request.user
    )

    if request.method == 'POST':
        form = JobSearchProfileForm(
            request.POST,
            instance=profile,
            user=request.user
        )

        if form.is_valid():
            form.save()
            return redirect('profile_list')

    else:
        form = JobSearchProfileForm(
            instance=profile,
            user=request.user
        )

    return render(
        request,
        'profiles/profile_form.html',
        {
            'form': form,
            'profile': profile
        }
    )


@login_required
@require_http_methods(["GET", "POST"])
def profile_delete(request, pk):

    profile = get_object_or_404(
        JobSearchProfile,
        pk=pk,
        user=request.user
    )

    if request.method == 'POST':
        profile.delete()
        return redirect('profile_list')

    return render(
        request,
        'profiles/profile_confirm_delete.html',
        {'profile': profile}
    )
    
    
    
    
@login_required
@require_http_methods(["GET", "POST"])
def resume_upload(request):

    if request.method == 'POST':
        form = UserResumeForm(
            request.POST,
            request.FILES,
            user=request.user
        )

        if form.is_valid():
            form.save()
            return redirect('profile_list')

    else:
        form = UserResumeForm(user=request.user)

    return render(
        request,
        'profiles/resume_upload.html',
        {'form': form}
    )
    
    
    
@login_required
def resume_download(request, pk):

    resume = get_object_or_404(
        UserResume,
        pk=pk,
        user=request.user
    )

    file = resume.resume_file.open('rb')

    filename = resume.resume_file.name.rsplit('/', 1)[-1]

    return FileResponse(
        file,
        as_attachment=True,
        filename=filename
    )