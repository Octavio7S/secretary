from django import forms

from .models import Establishment


class EstablishmentForm(forms.ModelForm):
    class Meta:
        model = Establishment
        fields = ('name', 'address', 'phone_number', 'email', 'slug')
