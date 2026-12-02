from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.views import LoginView, PasswordChangeView
from django.utils.decorators import method_decorator
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy

from .access import dashboard_url_for, role_for_user
from .decorators import role_required
from .forms import AdminAuthenticationForm, ReceptionistAuthenticationForm, ReceptionistCreateForm, ReceptionistUpdateForm, SignUpForm, UserProfileForm
from .models import UserProfile


User = get_user_model()


class RoleBasedLoginView(LoginView):
    template_name = 'accounts/login.html'
    authentication_form = ReceptionistAuthenticationForm

    def get_success_url(self):
        return dashboard_url_for(self.request.user)


class AdminLoginView(LoginView):
    template_name = 'accounts/admin_login.html'
    authentication_form = AdminAuthenticationForm

    def get_success_url(self):
        return reverse_lazy('visitor_analytics')


@role_required(UserProfile.ADMIN)
def admin_profile(request):
    return _profile_page(request)


@role_required(UserProfile.ADMIN, UserProfile.RECEPTIONIST)
def _profile_page(request):
    form = UserProfileForm(request.POST or None, request.FILES or None, instance=request.user)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Your profile was updated.')
        return redirect('my_profile')
    return render(request, 'accounts/profile.html', {
        'form': form,
        'role_label': 'Administrator' if role_for_user(request.user) == UserProfile.ADMIN else 'Receptionist',
    })


@role_required(UserProfile.ADMIN, UserProfile.RECEPTIONIST)
def my_profile(request):
    return _profile_page(request)


def signup_view(request):
    if request.user.is_authenticated:
        return redirect(dashboard_url_for(request.user))
    form = SignUpForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Your account request was submitted. An administrator must activate it before you can sign in.')
        return redirect('login')
    return render(request, 'accounts/signup.html', {'form': form})


@method_decorator(role_required(UserProfile.ADMIN), name='dispatch')
class SecurePasswordChangeView(PasswordChangeView):
    template_name = 'accounts/password_change.html'
    success_url = reverse_lazy('my_profile')

    def form_valid(self, form):
        messages.success(self.request, 'Your password was changed.')
        return super().form_valid(form)


@role_required(UserProfile.ADMIN)
def receptionist_list(request):
    users = User.objects.filter(profile__role=UserProfile.RECEPTIONIST).order_by('username')
    return render(request, 'accounts/receptionist_list.html', {'receptionists': users})


@role_required(UserProfile.ADMIN)
def receptionist_create(request):
    form = ReceptionistCreateForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        messages.success(request, f'Receptionist account {user.username} was created.')
        return redirect('receptionist_list')
    return render(request, 'accounts/receptionist_form.html', {'form': form, 'page_title': 'Add receptionist', 'button_text': 'Create account'})


@role_required(UserProfile.ADMIN)
def receptionist_update(request, pk):
    user = get_object_or_404(User, pk=pk, profile__role=UserProfile.RECEPTIONIST)
    form = ReceptionistUpdateForm(request.POST or None, request.FILES or None, instance=user)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Receptionist account {user.username} was updated.')
        return redirect('receptionist_list')
    return render(request, 'accounts/receptionist_form.html', {'form': form, 'page_title': f'Edit {user.username}', 'button_text': 'Save changes', 'receptionist': user})
