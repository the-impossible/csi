# My Django app imports
from django import forms
from phonenumber_field.formfields import SplitPhoneNumberField
from phonenumber_field.widgets import PhoneNumberPrefixWidget

# My App imports
from csi_auth.models import *
from csi_user.models import *
from csi_trx.models import *

class SubscriptionEnquiryForm(forms.Form):

    payment_method = forms.ModelChoiceField(queryset=CryptoWalletDetail.objects.all(), empty_label="(Select payment_method)", required=True, widget=forms.Select(
        attrs={
            'class': 'form-control input-height',
        }
    ))

class CompleteSubscriptionEnquiryForm(forms.Form):

    payment_proof = forms.ImageField(widget=forms.FileInput(
        attrs={
            'class': 'form-control',
            'type': 'file',
            'accept': 'image/png, image/jpeg',
            'id': 'paymentProof',
        }
    ))
