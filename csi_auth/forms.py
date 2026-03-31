# My Django app imports
from django import forms
import re

from phonenumber_field.formfields import SplitPhoneNumberField

# My App imports
from csi_auth.models import *
from csi_user.models import *

class UpdateAccount(forms.ModelForm):

    full_name = forms.CharField(help_text='Enter your full name', strip=True, empty_value=None, widget=forms.TextInput(
        attrs={
            'class': 'form-control',
            'type': 'text'
        }
    ))

    email = forms.EmailField(help_text='Enter a valid email address', empty_value=None, widget=forms.TextInput(
        attrs={
            'class': 'form-control',
            'placeholder': 'Email address',
            'type': 'email'
        }
    ))

    phone_number = SplitPhoneNumberField()

    pic = forms.ImageField(required=False, widget=forms.FileInput(
        attrs={
            'class': 'form-control',
            'type': 'file',
            'accept': 'image/png, image/jpeg'
        }
    ))

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if email:
            check = User.objects.filter(email=email.lower().strip())
            if self.instance:
                check = check.exclude(pk=self.instance.pk)
            if check.exists():
                raise forms.ValidationError('Email Already taken!')

        return email

    class Meta:
        model = User
        fields = ('full_name', 'email', 'phone_number', 'pic')

class RegisterAccount(forms.ModelForm):

    username = forms.CharField(help_text='can include numbers, dots, or underscores, 6-20 characters', widget=forms.TextInput(
        attrs={
            'class': 'form-control',
            'style': 'text-transform: lowercase;',
        }
    ))

    full_name = forms.CharField(help_text='Enter your full name', strip=True, empty_value=None, widget=forms.TextInput(
        attrs={
            'class': 'form-control',
            'type': 'text'
        }
    ))

    email = forms.EmailField(help_text='Enter a valid email address', empty_value=None, widget=forms.TextInput(
        attrs={
            'class': 'form-control',
            'placeholder': 'Email address',
            'type': 'email'
        }
    ))

    phone_number = SplitPhoneNumberField()

    password = forms.CharField(help_text='Enter Password', widget=forms.TextInput(
        attrs={
            'class': 'form-control',
            'type': 'password',
            'id':'password',
            'name':'password'
        }
    ))

    def clean_username(self):
        username = self.cleaned_data.get('username').lower().strip()

        if not username:
            raise forms.ValidationError('Username is required.')

        if not re.match(r'^[a-z0-9._]+$', username):
            raise forms.ValidationError(
                'Username may only contain lowercase letters, numbers, dots, and underscores.'
            )

        if len(username) < 6 or len(username) > 20:
            raise forms.ValidationError('Username must be between 6 and 20 characters long.')

        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError('This username is already taken.')

        return username

    def clean_password(self):
        password = self.cleaned_data.get('password')

        if password is None:
            raise forms.ValidationError("Password is required!")

        if len(password) < 6 :
            raise forms.ValidationError("Password is too short!")

        return password

    def clean_email(self):
        email = self.cleaned_data.get('email')

        if email and User.objects.filter(email=email.lower().strip()).exists():
            raise forms.ValidationError('Email Already taken!')

        return email

    class Meta:
        model = User
        fields = ('username', 'full_name', 'email', 'phone_number', 'password')