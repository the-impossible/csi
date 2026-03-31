# My Django app imports
from django import forms
from phonenumber_field.formfields import SplitPhoneNumberField
from phonenumber_field.widgets import PhoneNumberPrefixWidget

# My App imports
from csi_auth.models import *
from csi_user.models import *
from csi_trx.models import *

class WalletBindingEnquiryForm(forms.Form):

    withdrawal_crypto_type = forms.ModelChoiceField(queryset=CryptoType.objects.all(), empty_label="(Select crypto type)", required=True, widget=forms.Select(
        attrs={
            'class': 'form-control input-height',
        }
    ))

    withdrawal_address = forms.CharField(required=False, help_text="Enter withdrawal address", widget=forms.TextInput(
        attrs={
            'class': 'form-control',
            'placeholder': "(e.g., '0x5Ec09ccF5ec0121f2fBD043282b1E8E57C87398C')",
        }
    ))

    binding_fee_method = forms.ModelChoiceField(queryset=CryptoWalletDetail.objects.all(), empty_label="(Select Cryptocurrency for Binding Fee Payment)", required=True, widget=forms.Select(
        attrs={
            'class': 'form-control input-height',
        }
    ))

class CompleteWalletBindingEnquiryForm(forms.Form):

    payment_proof = forms.ImageField(widget=forms.FileInput(
        attrs={
            'class': 'form-control',
            'type': 'file',
            'accept': 'image/png, image/jpeg',
            'id': 'paymentProof',
        }
    ))

class WithdrawEnquiryForm(forms.Form):

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', '')
        super(WithdrawEnquiryForm, self).__init__(*args, **kwargs)

        if self.user:
            self.fields['withdrawal_address'].queryset = UserWithdrawalAddress.objects.filter(
                user=self.user)
            self.fields['withdrawal_address'].label_from_instance = lambda obj: f"{obj.crypto_type} - {obj.withdrawal_address}"
        else:
            self.fields['withdrawal_address'].queryset = UserWithdrawalAddress.objects.none()

    withdrawal_address = forms.ModelChoiceField(queryset=UserWithdrawalAddress.objects.none(), empty_label="(Select your receiving address)", required=True, widget=forms.Select(
        attrs={
            'class': 'form-control input-height',
        }
    ))

    withdrawal_amount = forms.IntegerField(help_text='Enter the withdrawal amount', min_value=1, widget=forms.NumberInput(
        attrs={
            'class': 'form-control',
            'type': 'number',
            'min': 1,
            'placeholder': 'Withdrawal amount',
        }
    ))

    withdrawal_fee_payment_method = forms.ModelChoiceField(queryset=CryptoWalletDetail.objects.all(), empty_label="(Select withdrawal fee payment method)", required=True, widget=forms.Select(
        attrs={
            'class': 'form-control input-height',
        }
    ))

    def clean_withdrawal_amount(self):
        withdrawal_amount = self.cleaned_data.get('withdrawal_amount')

        if not self.user:
            raise forms.ValidationError("User not found.")

        # Get user withdrawal limit
        user_limit = WithdrawalLimit.objects.filter(user=self.user).first()

        if user_limit and user_limit.amount:
            withdrawal_limit = user_limit.amount
        else:
            raise forms.ValidationError("User withdrawal limit not found.")

        # VALIDATION
        if Decimal(withdrawal_amount) > withdrawal_limit:
            raise forms.ValidationError(
                f"Withdrawal amount cannot exceed your limit of ${withdrawal_limit:.2f}"
            )

        return withdrawal_amount

class CompleteWithdrawEnquiryForm(forms.Form):

    payment_proof = forms.ImageField(widget=forms.FileInput(
        attrs={
            'class': 'form-control',
            'type': 'file',
            'accept': 'image/png, image/jpeg',
            'id': 'paymentProof',
        }
    ))

class DepositEnquiryForm(forms.Form):

    deposit_amount = forms.IntegerField(help_text='Enter the deposit_amount', min_value=1, widget=forms.NumberInput(
        attrs={
            'class': 'form-control',
            'type': 'number',
            'min': 1,
            'placeholder': 'Deposit Amount',
        }
    ))

    payment_method = forms.ModelChoiceField(queryset=ClientWalletDetail.objects.all(), empty_label="(Select payment_method)", required=True, widget=forms.Select(
        attrs={
            'class': 'form-control input-height',
        }
    ))


class CompleteDepositEnquiryForm(forms.Form):

    payment_proof = forms.ImageField(widget=forms.FileInput(
        attrs={
            'class': 'form-control',
            'type': 'file',
            'accept': 'image/png, image/jpeg',
            'id': 'paymentProof',
        }
    ))
