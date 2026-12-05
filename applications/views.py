
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import logout
from django.views.decorators.http import require_POST, require_http_methods
from django.http import JsonResponse
from django.conf import settings

from .forms import JobApplicationForm
from .models import JobApplication
from .services import search_companies

import requests
from django.core import signing


# Dashboard
@login_required
def dashboard(request):
    applications = JobApplication.objects.filter(user=request.user)

    return render(
        request,
        'dashboard.html',
        {
            'applications': applications,
            'logodev_public_key': settings.LOGODEV_PUBLIC_KEY
        }
    )


# Add Application
@login_required
@require_http_methods(["GET", "POST"])
def add_application(request):

    if request.method == 'POST':
        form = JobApplicationForm(request.POST)

        if form.is_valid():
            application = form.save(commit=False)
            application.user = request.user
            selected_company = request.session.get("selected_company")
            if (
                selected_company
                and selected_company["name"].casefold()
                == form.cleaned_data["company_name"].strip().casefold()
            ):
                application.company_name = selected_company["name"]
                application.company_domain = selected_company["domain"]
                        

            application.save()

            request.session.pop("selected_company", None)
            request.session.pop("company_search_results", None)

            return redirect('dashboard')

    else:
        # Clear any previous selection when starting a new application
        request.session.pop("selected_company", None)
        request.session.pop("company_search_results", None)

        form = JobApplicationForm()

    return render(
        request,
        'applications/add_application.html',
        {'form': form}
    )


# Update Application
@login_required
@require_http_methods(["GET", "POST"])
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


# Delete Application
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


# Company Suggestions
@login_required
def company_suggestions(request):
    company_name = request.GET.get("q", "").strip()

    if len(company_name) < 2:
        
        return JsonResponse({"companies": []})

    try:
        companies = search_companies(company_name)

        
        results = [
        {
        "name": company["name"],
        "domain": company["domain"],
        "logo_url": company["logo_url"],
        "selection_token": signing.dumps({
            "name": company["name"],
            "domain": company["domain"]
        })
        }
        for company in companies
        ]

        return JsonResponse({"companies": results})

    except requests.exceptions.RequestException:
        return JsonResponse(
            {"error": "Company search is currently unavailable."},
            status=503
        )


# Select Company

# Select Company
@login_required
@require_POST
def select_company(request):

    selection_token = request.POST.get("selection_token")
    if not selection_token:
        return JsonResponse(
            {"error": "Company selection token is missing."},
            status=400
        )

    try:
        selected_company = signing.loads(
            selection_token,
            max_age=300
        )

    except signing.BadSignature:
        return JsonResponse(
            {"error": "Invalid or expired company selection."},
            status=400
        )

    request.session["selected_company"] = selected_company

    return JsonResponse({
        "success": True,
        "company": selected_company
    })


# Logout
@require_POST
def logout_view(request):
    logout(request)
    return redirect('login')
