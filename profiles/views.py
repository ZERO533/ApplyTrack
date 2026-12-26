from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.shortcuts import render, redirect, get_object_or_404

from .models import JobSearchProfile
from .forms import JobSearchProfileForm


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