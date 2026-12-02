from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.password_validation import validate_password
from django.core.cache import cache
from django.core.exceptions import ValidationError

from .access import role_for_user
from .models import UserProfile


User = get_user_model()


class ProfileImageInput(forms.ClearableFileInput):
    template_name = 'accounts/widgets/profile_image_input.html'


class ReceptionistAuthenticationForm(AuthenticationForm):
    """The standard sign-in page is reserved for Receptionist accounts."""

    def clean(self):
        result = super().clean()
        if role_for_user(self.get_user()) != UserProfile.RECEPTIONIST:
            raise ValidationError('This sign-in is for Receptionist accounts. Use Admin Access for administrator accounts.')
        return result


class AdminAuthenticationForm(AuthenticationForm):
    """Django authentication with username/email lookup and server-side role gate."""
    username = forms.CharField(label='Username or email')

    def clean(self):
        key = 'securevisit-admin-login:' + self.request.META.get('REMOTE_ADDR', 'unknown')
        if cache.get(key, 0) >= 5:
            raise ValidationError('Too many sign-in attempts. Try again in 10 minutes.')
        identifier = self.cleaned_data.get('username', '').strip()
        if '@' in identifier:
            account = User.objects.filter(email__iexact=identifier).first()
            if account:
                self.cleaned_data['username'] = account.get_username()
        try:
            result = super().clean()
        except ValidationError:
            cache.set(key, cache.get(key, 0) + 1, 600)
            raise
        if role_for_user(self.get_user()) != UserProfile.ADMIN:
            cache.set(key, cache.get(key, 0) + 1, 600)
            raise ValidationError('Invalid administrator credentials.')
        cache.delete(key)
        return result


class SignUpForm(UserCreationForm):
    first_name = forms.CharField(max_length=150, required=True)
    last_name = forms.CharField(max_length=150, required=False)
    email = forms.EmailField(required=True)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('first_name', 'last_name', 'username', 'email', 'password1', 'password2')

    def clean_email(self):
        email = self.cleaned_data['email'].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('This email is already registered.')
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.is_active = False
        if commit:
            user.save()
            user.profile.role = 'RECEPTIONIST'
            user.profile.save(update_fields=['role'])
        return user


class ReceptionistCreateForm(UserCreationForm):
    first_name = forms.CharField(max_length=150, required=True)
    last_name = forms.CharField(max_length=150, required=False)
    email = forms.EmailField(required=True)
    image = forms.ImageField(required=False, label='Profile image', widget=ProfileImageInput())

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'first_name', 'last_name', 'email', 'password1', 'password2')

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('This email is already in use.')
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
            user.profile.role = 'RECEPTIONIST'
            user.profile.image = self.cleaned_data.get('image')
            user.profile.save(update_fields=['role', 'image'])
        return user


class ReceptionistUpdateForm(forms.ModelForm):
    image = forms.ImageField(required=False, label='Profile image', widget=ProfileImageInput())
    new_password1 = forms.CharField(
        required=False,
        label='New password',
        widget=forms.PasswordInput,
        help_text='Leave blank to keep the current password.',
    )
    new_password2 = forms.CharField(
        required=False,
        label='Confirm new password',
        widget=forms.PasswordInput,
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['image'].initial = self.instance.profile.image

    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'email', 'is_active')

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if email and User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError('This email is already in use.')
        return email

    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get('new_password1')
        password2 = cleaned_data.get('new_password2')
        if password1 or password2:
            if password1 != password2:
                self.add_error('new_password2', 'The passwords do not match.')
            elif password1:
                try:
                    validate_password(password1, self.instance)
                except ValidationError as error:
                    self.add_error('new_password1', error)
        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=commit)
        if commit:
            if self.cleaned_data.get('image'):
                user.profile.image = self.cleaned_data['image']
                user.profile.save(update_fields=['image'])
            if self.cleaned_data.get('new_password1'):
                user.set_password(self.cleaned_data['new_password1'])
                user.save(update_fields=['password'])
        return user


class UserProfileForm(forms.ModelForm):
    image = forms.ImageField(required=False, label='Profile image', widget=ProfileImageInput())

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['image'].initial = self.instance.profile.image

    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'email')

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if email and User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError('This email is already in use.')
        return email

    def save(self, commit=True):
        user = super().save(commit=commit)
        if commit and self.cleaned_data.get('image'):
            user.profile.image = self.cleaned_data['image']
            user.profile.save(update_fields=['image'])
        return user
