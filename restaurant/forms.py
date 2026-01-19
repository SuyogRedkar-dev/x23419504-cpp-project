from django import forms
from cppvalidate.cppvalidate import Validator

class RestaurantLoginForm(forms.Form):
    email = forms.EmailField(
        validators=[Validator.is_valid_email],
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Enter email'})
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Enter password'})
    )

class RestaurantSignUpForm(forms.Form):
    name = forms.CharField(max_length=100, widget=forms.TextInput(attrs={'class':'form-control','placeholder':'Restaurant Name'}))
    email = forms.EmailField(
        validators=[Validator.is_valid_email],
        widget=forms.EmailInput(attrs={'class':'form-control','placeholder':'Email'}))
    password = forms.CharField(
        validators=[Validator.is_strong_password],
        max_length=100, widget=forms.PasswordInput(attrs={'class':'form-control','placeholder':'password'}))
    confirm_password = forms.CharField(
        validators=[Validator.is_strong_password],
        max_length=100, widget=forms.PasswordInput(attrs={'class':'form-control','placeholder':'confirm password'}))
    
class restaurantProfileForm(forms.Form):
    name = forms.CharField(max_length=100, widget=forms.TextInput(attrs={'class':'form-control','placeholder':'Restaurant Name'}))
    email = forms.EmailField(
        validators=[Validator.is_valid_email],
        widget=forms.EmailInput(attrs={'class':'form-control','placeholder':'Email'}))
    password = forms.CharField(required = True,max_length=100, widget=forms.PasswordInput(attrs={'class':'form-control','placeholder':'password'}))
    phone = forms.CharField(
        validators=[Validator.is_valid_phone],
        max_length=10, widget=forms.TextInput(attrs={'class':'form-control','placeholder':'Phone'}))
    address =forms.CharField(max_length=100, widget=forms.TextInput(attrs={'class':'form-control','placeholder':'Address'}))
    profile =forms.ImageField(required=False,
        widget=forms.ClearableFileInput(attrs={'class': 'form-control'}))

class RestaurantMenuForm(forms.Form):
    name = forms.CharField(max_length=25, widget=forms.TextInput(attrs={'class':'form-control','placeholder':'Item Name'}))
    description = forms.CharField(max_length=100, widget=forms.TextInput(attrs={'class':'form-control','placeholder':'Item Description'}))
    price = forms.DecimalField(widget=forms.NumberInput(attrs={'class':'form-control','placeholder':'Item Price'}))
    itemimg =forms.ImageField(required=True,
        widget=forms.ClearableFileInput(attrs={'class': 'form-control'}))
        

class EditMenuForm(forms.Form):
    name = forms.CharField(max_length=25, widget=forms.TextInput(attrs={'class':'form-control','placeholder':'Item Name'}))
    description = forms.CharField(max_length=100, widget=forms.TextInput(attrs={'class':'form-control','placeholder':'Item Description'}))
    price = forms.DecimalField(widget=forms.NumberInput(attrs={'class':'form-control','placeholder':'Item Price'}))
    item_img =forms.ImageField(required=True,
        widget=forms.ClearableFileInput(attrs={'class': 'form-control'}))
        
class OfferForm(forms.Form):
    title = forms.CharField(
        max_length=255,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Offer Title'})
    )
    description = forms.CharField(
        widget=forms.Textarea(attrs={'class': 'form-control', 'placeholder': 'Offer Description'})
    )
    