import re
from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from .models import Stock, Patient, Donor, BloodRequest, BloodDonate, BLOOD_GROUP_CHOICES


class StockForm(forms.ModelForm):
    """
    Form to allow admin to add or update blood stock entries.
    """
    class Meta:
        model = Stock
        fields = ['bloodgroup', 'unit']
        widgets = {
            'bloodgroup': forms.Select(attrs={
                'class': 'form-select form-select-lg',
                'required': 'required'
            }),
            'unit': forms.NumberInput(attrs={
                'class': 'form-control form-control-lg',
                'min': '0',
                'placeholder': 'Enter number of units (e.g. 10)',
                'required': 'required'
            }),
        }
        labels = {
            'bloodgroup': 'Blood Group',
            'unit': 'Blood Units (Bags)',
        }


class PatientUserForm(forms.ModelForm):
    """
    Collects and validates User credentials for patient registration.
    """
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Choose a strong password',
            'autocomplete': 'new-password'
        }),
        help_text='At least 6 characters recommended.'
    )

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'username', 'email', 'password']
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'First Name', 'required': 'required'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Last Name', 'required': 'required'}),
            'username': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Unique Username', 'required': 'required'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'name@example.com', 'required': 'required'}),
        }

    def clean_username(self):
        username = self.cleaned_data.get('username', '').strip()
        if len(username) < 3:
            raise forms.ValidationError('Username must be at least 3 characters long.')
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError('This username is already taken. Please choose another.')
        return username

    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip()
        if not email:
            raise forms.ValidationError('Email address is required.')
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email

    def clean_password(self):
        password = self.cleaned_data.get('password', '')
        if len(password) < 6:
            raise forms.ValidationError('Password must be at least 6 characters long.')
        return password


class PatientForm(forms.ModelForm):
    """
    Collects and validates Patient medical and contact details (uses provided Patient model).
    """
    class Meta:
        model = Patient
        fields = ['age', 'bloodgroup', 'disease', 'doctorname', 'address', 'mobile', 'profile_pic']
        widgets = {
            'age': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Age', 'min': '1', 'max': '120', 'required': 'required'}),
            'bloodgroup': forms.Select(attrs={'class': 'form-select', 'required': 'required'}),
            'disease': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Reason / Disease (e.g., Anemia, Surgery)', 'required': 'required'}),
            'doctorname': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Consulting Doctor Name', 'required': 'required'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Current Residential Address', 'required': 'required'}),
            'mobile': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '10-digit Mobile Number', 'required': 'required'}),
            'profile_pic': forms.FileInput(attrs={'class': 'form-control'}),
        }
        labels = {
            'bloodgroup': 'Blood Group Needed',
            'disease': 'Reason / Disease',
            'doctorname': "Doctor's Name",
            'mobile': 'Contact Mobile',
            'profile_pic': 'Profile Picture (Optional)'
        }

    def clean_age(self):
        age = self.cleaned_data.get('age')
        if age is None or age < 1 or age > 120:
            raise forms.ValidationError('Please enter a valid age between 1 and 120.')
        return age

    def clean_mobile(self):
        mobile = self.cleaned_data.get('mobile', '').strip()
        digits_only = re.sub(r'[\s\-+]', '', mobile)
        if not digits_only.isdigit() or len(digits_only) < 10 or len(digits_only) > 15:
            raise forms.ValidationError('Please enter a valid mobile number (10 to 15 digits).')
        return mobile


class DonorUserForm(forms.ModelForm):
    """
    Collects and validates User credentials for donor registration.
    """
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Choose a strong password',
            'autocomplete': 'new-password'
        }),
        help_text='At least 6 characters recommended.'
    )

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'username', 'email', 'password']
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'First Name', 'required': 'required'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Last Name', 'required': 'required'}),
            'username': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Unique Username', 'required': 'required'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'name@example.com', 'required': 'required'}),
        }

    def clean_username(self):
        username = self.cleaned_data.get('username', '').strip()
        if len(username) < 3:
            raise forms.ValidationError('Username must be at least 3 characters long.')
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError('This username is already taken. Please choose another.')
        return username

    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip()
        if not email:
            raise forms.ValidationError('Email address is required.')
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email

    def clean_password(self):
        password = self.cleaned_data.get('password', '')
        if len(password) < 6:
            raise forms.ValidationError('Password must be at least 6 characters long.')
        return password


class DonorForm(forms.ModelForm):
    """
    Collects and validates Donor details (blood group, contact, address, profile pic).
    """
    class Meta:
        model = Donor
        fields = ['bloodgroup', 'address', 'mobile', 'profile_pic']
        widgets = {
            'bloodgroup': forms.Select(attrs={'class': 'form-select', 'required': 'required'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Current Residential Address', 'required': 'required'}),
            'mobile': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '10-digit Mobile Number', 'required': 'required'}),
            'profile_pic': forms.FileInput(attrs={'class': 'form-control'}),
        }
        labels = {
            'bloodgroup': 'Blood Group',
            'mobile': 'Contact Mobile',
            'profile_pic': 'Profile Picture (Optional)'
        }

    def clean_mobile(self):
        mobile = self.cleaned_data.get('mobile', '').strip()
        digits_only = re.sub(r'[\s\-+]', '', mobile)
        if not digits_only.isdigit() or len(digits_only) < 10 or len(digits_only) > 15:
            raise forms.ValidationError('Please enter a valid mobile number (10 to 15 digits).')
        return mobile


# ==========================================
# OTP Verification Forms (Tasks 1 & 3)
# ==========================================
class PatientEmailOTPForm(forms.Form):
    """
    Task 1: Form where patients can enter their registered email to receive OTP.
    """
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'class': 'form-control form-control-lg',
            'placeholder': 'Enter registered email address (e.g. name@example.com)',
            'required': 'required',
            'autocomplete': 'email',
            'autofocus': 'autofocus'
        }),
        label='Registered Patient Email'
    )

    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip().lower()
        if not email:
            raise forms.ValidationError('Email address is required.')

        user = User.objects.filter(email__iexact=email).first()
        if not user:
            raise forms.ValidationError('No registered account found with this email address. Please register as a patient first.')

        # Ensure user has a patient profile or belongs to PATIENT group
        if not (hasattr(user, 'patient_profile') or user.groups.filter(name='PATIENT').exists()):
            raise forms.ValidationError('This email is not associated with a registered patient account.')

        self.user = user
        return email


class OTPVerificationForm(forms.Form):
    """
    Task 3: Verification form for entering the 6-digit OTP code.
    """
    otp = forms.CharField(
        max_length=6,
        min_length=6,
        widget=forms.TextInput(attrs={
            'class': 'form-control form-control-lg text-center fw-bold fs-3 letter-spacing',
            'placeholder': '••••••',
            'maxlength': '6',
            'autocomplete': 'one-time-code',
            'required': 'required',
            'autofocus': 'autofocus'
        }),
        label='6-Digit OTP Code'
    )

    def clean_otp(self):
        otp = self.cleaned_data.get('otp', '').strip()
        if not otp.isdigit():
            raise forms.ValidationError('OTP must contain only numbers.')
        if len(otp) != 6:
            raise forms.ValidationError('OTP must be exactly 6 digits.')
        return otp


class PatientPasswordResetForm(forms.Form):
    """
    Task 2: Form to update the patient password securely after OTP verification.
    """
    new_password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control form-control-lg',
            'placeholder': 'Enter new password',
            'autocomplete': 'new-password',
            'required': 'required',
            'autofocus': 'autofocus'
        }),
        min_length=6,
        label='New Password',
        help_text='At least 6 characters required.'
    )
    confirm_password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control form-control-lg',
            'placeholder': 'Confirm new password',
            'autocomplete': 'new-password',
            'required': 'required'
        }),
        min_length=6,
        label='Confirm New Password'
    )

    def clean(self):
        cleaned_data = super().clean()
        new_password = cleaned_data.get('new_password')
        confirm_password = cleaned_data.get('confirm_password')

        if new_password and confirm_password and new_password != confirm_password:
            raise forms.ValidationError('Passwords do not match. Please enter identical passwords.')
        return cleaned_data


class DonorForgotPasswordForm(forms.Form):
    """
    Task 3: Build a donor forgot password form for email input.
    """
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'class': 'form-control form-control-lg',
            'placeholder': 'Enter registered donor email (e.g. name@example.com)',
            'required': 'required',
            'autocomplete': 'email',
            'autofocus': 'autofocus'
        }),
        label='Registered Donor Email'
    )

    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip().lower()
        if not email:
            raise forms.ValidationError('Email address is required.')

        user = User.objects.filter(email__iexact=email).first()
        if not user:
            raise forms.ValidationError('No registered donor account found with this email address.')

        if not (hasattr(user, 'donor_profile') or user.groups.filter(name='DONOR').exists()):
            raise forms.ValidationError('This email is not associated with a registered donor account.')

        self.user = user
        return email


class DonorOTPVerificationForm(OTPVerificationForm):
    """
    Task 2: Verification form for donors entering the 6-digit OTP code.
    """
    pass


class DonorPasswordResetForm(PatientPasswordResetForm):
    """
    Task 1: Secure password reset form for donors with password strength validation.
    """
    def clean(self):
        cleaned_data = super().clean()
        new_password = cleaned_data.get('new_password')
        if new_password:
            try:
                validate_password(new_password)
            except DjangoValidationError as exc:
                self.add_error('new_password', exc)
        return cleaned_data


class BloodRequestForm(forms.ModelForm):
    """
    Task 2: Form for patients to request blood (fields: age, bloodgroup, reason, unit).
    """
    class Meta:
        model = BloodRequest
        fields = ['age', 'bloodgroup', 'reason', 'unit']
        widgets = {
            'age': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter patient age (1-120)',
                'min': '1',
                'max': '120',
                'required': 'required',
            }),
            'bloodgroup': forms.Select(attrs={
                'class': 'form-select',
                'required': 'required',
            }),
            'reason': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Specify the medical reason for requesting blood...',
                'required': 'required',
            }),
            'unit': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Number of units required (e.g. 2)',
                'min': '1',
                'max': '50',
                'required': 'required',
            }),
        }
        labels = {
            'age': 'Patient Age',
            'bloodgroup': 'Required Blood Group',
            'reason': 'Reason / Medical Purpose',
            'unit': 'Units Required',
        }

    def clean_age(self):
        age = self.cleaned_data.get('age')
        if age is None or age < 1 or age > 120:
            raise forms.ValidationError('Please enter a valid age between 1 and 120.')
        return age

    def clean_reason(self):
        reason = self.cleaned_data.get('reason', '').strip()
        if len(reason) < 3:
            raise forms.ValidationError('Please provide a valid reason (at least 3 characters).')
        return reason

    def clean_unit(self):
        unit = self.cleaned_data.get('unit')
        if unit is None or unit < 1 or unit > 50:
            raise forms.ValidationError('Please request between 1 and 50 units of blood.')
        return unit


class DonationForm(forms.ModelForm):
    """
    Task 3: Create a donation form with fields: age, bloodgroup, disease, unit.
    """
    class Meta:
        model = BloodDonate
        fields = ['age', 'bloodgroup', 'disease', 'unit']
        widgets = {
            'age': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Donor Age (18-65)',
                'min': '18',
                'max': '65',
                'required': 'required',
            }),
            'bloodgroup': forms.Select(attrs={
                'class': 'form-select',
                'required': 'required',
            }),
            'disease': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Any disease / medical condition (or "Nothing")',
                'required': 'required',
            }),
            'unit': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Units to donate (e.g. 1)',
                'min': '1',
                'max': '10',
                'required': 'required',
            }),
        }
        labels = {
            'age': 'Donor Age',
            'bloodgroup': 'Blood Group',
            'disease': 'Disease / Medical Condition',
            'unit': 'Units to Donate',
        }

    def clean_age(self):
        age = self.cleaned_data.get('age')
        if age is None or age < 18 or age > 65:
            raise forms.ValidationError('Eligible donor age must be between 18 and 65 years.')
        return age

    def clean_disease(self):
        disease = self.cleaned_data.get('disease', '').strip()
        if not disease:
            raise forms.ValidationError('Please specify any disease or enter "Nothing".')
        return disease

    def clean_unit(self):
        unit = self.cleaned_data.get('unit')
        if unit is None or unit < 1 or unit > 10:
            raise forms.ValidationError('Please enter a valid donation quantity between 1 and 10 units.')
        return unit



