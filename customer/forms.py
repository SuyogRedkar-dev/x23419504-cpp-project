from django import forms
from cppvalidate.cppvalidate import Validator

class LoginForm(forms.Form):
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Enter email'})
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Enter password'})
    )
class SignUpForm(forms.Form):
    name = forms.CharField(max_length=100, widget=forms.TextInput(
        attrs={'class':'form-control','placeholder':'Name'}))
    email = forms.EmailField(validators=[Validator.is_valid_email],
    widget=forms.EmailInput(attrs={'class':'form-control','placeholder':'Email'}))
    password = forms.CharField(
         validators=[Validator.is_strong_password],
         required = True,max_length=100, widget=forms.PasswordInput(
         attrs={'class':'form-control','placeholder':'password'}))
    confirm_password = forms.CharField(
        max_length=100, widget=forms.PasswordInput
        (attrs={'class':'form-control','placeholder':'confirm password'}))
class customerProfileForm(forms.Form):
    name = forms.CharField(
        max_length=100, widget=forms.TextInput(
            attrs={'class':'form-control','placeholder':'Restaurant Name'}))
    email = forms.EmailField(
        validators=[Validator.is_valid_email],
        widget=forms.EmailInput(
        attrs={'class':'form-control','placeholder':'Email'}))
    password = forms.CharField(
         validators=[Validator.is_strong_password],
         required = True,max_length=100, widget=forms.PasswordInput(
         attrs={'class':'form-control','placeholder':'password'}))
    phone = forms.CharField(
        validators=[Validator.is_valid_phone],
        max_length=10, widget=forms.TextInput(
        attrs={'class':'form-control','placeholder':'Phone'}))
    address =forms.CharField(
        max_length=100, widget=forms.TextInput(
        attrs={'class':'form-control','placeholder':'Address'}))
        