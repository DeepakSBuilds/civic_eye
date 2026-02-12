from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from .models import Profile, GENERATED_WARD_CHOICES
from .models import Ticket

# --- THIS FORM IS FOR ADMINS ---
class CustomUserCreationForm(UserCreationForm):
    email = forms.EmailField(required=True)
    first_name = forms.CharField(max_length=30, required=True)
    last_name = forms.CharField(max_length=30, required=True)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = UserCreationForm.Meta.fields + ('first_name', 'last_name', 'email',)

    def save(self, commit=True):
        user = super().save(commit=False)
        user.is_staff = True  # <-- THIS IS THE FIX
        if commit:
            user.save()
        return user


# --- THIS FORM IS FOR PUBLIC USERS ---
class UserRegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)
    first_name = forms.CharField(max_length=30, required=True)
    last_name = forms.CharField(max_length=30, required=True)
    mobile_number = forms.CharField(max_length=15, required=True)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'first_name', 'last_name', 'email')

    def save(self, commit=True):
        user = super().save(commit=False)
        # This form correctly does NOT set is_staff
        if commit:
            user.save()
            user.profile.mobile_number = self.cleaned_data.get('mobile_number')
            user.profile.save()
        return user

class PublicAuthenticationForm(AuthenticationForm):
    """
    A custom login form that blocks admins and superusers.
    """
    def clean(self):
        cleaned_data = super().clean()
        user = self.get_user() # This gets the user if credentials are correct

        if user is not None:
            # This is our custom check
            if user.is_staff or user.is_superuser:
                raise forms.ValidationError(
                    "Official accounts must use the admin login page.",
                    code='admin_login_not_allowed'
                )
        return cleaned_data


# dashboard/forms.py

class UserEditForm(forms.ModelForm):
    """
    A form for Super Admins to edit a staff member's details.
    """
    email = forms.EmailField(required=True)
    first_name = forms.CharField(max_length=30, required=True)
    last_name = forms.CharField(max_length=30, required=True)
    mobile_number = forms.CharField(max_length=15, required=True)

    # NEW: Add the Ward Dropdown linked to Profile choices
    ward = forms.ChoiceField(
        choices=GENERATED_WARD_CHOICES,
        required=False,
        label="Assigned Ward"
    )

    class Meta:
        model = User
        fields = ('username', 'first_name', 'last_name', 'email', 'mobile_number', 'ward')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Pre-fill mobile number and ward from the user's existing profile
        if self.instance and hasattr(self.instance, 'profile'):
            self.fields['mobile_number'].initial = self.instance.profile.mobile_number
            self.fields['ward'].initial = self.instance.profile.ward

    def save(self, commit=True):
        # Save the User model data
        user = super().save(commit=commit)

        # Save the Profile model data
        if commit:
            user.profile.mobile_number = self.cleaned_data.get('mobile_number')
            user.profile.ward = self.cleaned_data.get('ward')
            user.profile.save()

        return user


class TicketForm(forms.ModelForm):
    class Meta:
        model = Ticket
        # Ensure 'ward' is added to this list!
        fields = ['problem', 'description', 'photo', 'ward', 'location', 'latitude', 'longitude']

        # Optional: Hide the lat/long widgets since JS handles them
        widgets = {
            'latitude': forms.HiddenInput(),
            'longitude': forms.HiddenInput(),
        }