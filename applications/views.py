from django.shortcuts import render,redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import logout
from django.views.decorators.http import require_POST
from .forms import JobApplicationForm
from .models import JobApplication


# Create your views here.
@login_required
def dashboard(request):
    applications = JobApplication.objects.filter(user=request.user)
    return render(
        request,
        'dashboard.html',
        {'applications': applications}
    )

@login_required
def add_application(request):
    if request.method == 'POST':
        form = JobApplicationForm(request.POST)
        if form.is_valid():
            application = form.save(commit=False)
            application.user = request.user
            application.save()
            return redirect('dashboard')
    else:
        form = JobApplicationForm()
    return render(request, 'applications/add_application.html', {'form': form})

@login_required
def update_application(request, pk):
    application = get_object_or_404(
    JobApplication,
    pk=pk,
    user=request.user
    )
    if request.method == 'POST':
        form = JobApplicationForm(request.POST, instance=application)
        if form.is_valid():
            form.save()
        return redirect('dashboard')
    else:
        form = JobApplicationForm(instance=application)
    return render(
        request,
        'applications/update_application.html',
        {'form': form, 'application': application}
)
    
@login_required
@require_POST
def delete_application(request, pk):
    application = get_object_or_404(
    JobApplication,
    pk=pk,
    user=request.user
    )
    application.delete()
    return redirect('dashboard')
@require_POST
def logout_view(request):
    logout(request)
    return redirect('login')