from django.shortcuts import render,redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth import logout
from django.views.decorators.http import require_POST



# Create your views here.
@login_required
def dashboard(request):
    return render(request, 'dashboard.html')

@require_POST
def logout_view(request):
    logout(request)
    return redirect('login')