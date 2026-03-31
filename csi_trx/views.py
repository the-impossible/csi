# My django imports
from django.shortcuts import get_object_or_404, render, redirect
from django.views.generic import *
from django.views import View
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.template.loader import render_to_string
from django.http import HttpResponse
from django.db import transaction
from django.contrib.auth.hashers import make_password, check_password
from decimal import Decimal
from django.core.exceptions import ObjectDoesNotExist
from django.utils.decorators import method_decorator
import random, string
from datetime import date, timedelta

# My app imports
from csi_user.models import *
from csi_trx.models import *
from csi_user.forms import *
from csi_trx.forms import *
from csi_trx.decorators import *
from csi_user.decorators import *
from csi_email.mailer import *

# Create your views here
def generate_transaction_reference():
    # Generate a random UUID
    while True:
        unique_id = uuid.uuid4().hex[:16].upper()
        if not Withdrawal.objects.filter(trx_reference=str(unique_id)).exists():
            return str(unique_id)

@method_decorator([email_verified, has_active_subscription], name='dispatch')
class WalletBindingDepositView(LoginRequiredMixin, TemplateView, SuccessMessageMixin):
    template_name = "backend/trx/deposit.html"
    form_class = WalletBindingEnquiryForm

    def dispatch(self, request, *args, **kwargs):
        pop_list = ['withdrawal_crypto_type', 'binding_fee_method', 'wallet_address', 'charges']
        [request.session.pop(item, None) for item in pop_list]
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)


        context['form'] = self.form_class()
        context['object_list'] = UserWithdrawalAddress.objects.filter(
            user=self.request.user
        ).order_by('-timestamp')

        return context

@method_decorator([email_verified, has_active_subscription], name='dispatch')
class WalletBindingCompleteDepositView(LoginRequiredMixin, View, SuccessMessageMixin):
    template_name = "backend/trx/complete_deposit.html"
    form = CompleteWalletBindingEnquiryForm

    def get(self, request, *args, **kwargs):
        return redirect('trx:wallet_binding_deposit')

    def post(self, request, *args, **kwargs):
        form = self.form(request.POST)

        if 'bind_payment' in request.POST:

            request.session['withdrawal_crypto_type'] = request.POST.get('withdrawal_crypto_type')
            request.session['binding_fee_method'] = request.POST.get('binding_fee_method')
            request.session['wallet_address'] = request.POST.get('withdrawal_address')

            wallet_details = CryptoWalletDetail.objects.filter(pk=request.session['binding_fee_method']).first()
            charges = WalletBindingCharges.objects.filter(crypto_type=request.session['withdrawal_crypto_type']).first()

            if UserWithdrawalAddress.objects.filter(
                withdrawal_address=request.session['wallet_address']
            ).exists():
                messages.error(request, 'This wallet address is already in use.')
                return redirect('trx:wallet_binding_deposit')

            request.session['charges'] = charges.id

            context = {
                'form': self.form,
                'wallet_address': wallet_details,
                'charges': charges,
            }

            return render(request, self.template_name, context)

        elif 'complete_payment' in request.POST:

            form = self.form(request.POST, request.FILES)

            if form.is_valid():

                payment_proof = form.cleaned_data.get('payment_proof')

                with transaction.atomic():

                    pending = TransactionStatus.objects.get(transaction_status='Pending')

                    try:

                        payment = UserWithdrawalAddress.objects.create(
                            user=request.user,
                            crypto_type=get_object_or_404(CryptoType, id=request.session['withdrawal_crypto_type']),
                            withdrawal_address=request.session['wallet_address'],
                            binding_fee=get_object_or_404(WalletBindingCharges, id=request.session['charges']),
                            status=pending,
                            trx_reference=generate_transaction_reference(),
                            payment_proof=payment_proof,
                        )

                        user_details = {
                            'email':payment.user.email,
                            'username':payment.user.username,
                            'crypto_amount': payment.binding_fee.amount,
                            'crypto_type':payment.crypto_type.crypto_network,
                            'wallet_address': payment.withdrawal_address,
                            'date': payment.timestamp,
                        }

                        Email.send(user_details, 'bind_crypto_deposit_processing')
                        Email.send(user_details, 'bind_admin_crypto_deposit_processing')

                        messages.success(request, 'Our team will verify your payment. Once confirmed, your wallet will be binded.')

                        return redirect('trx:wallet_binding_deposit')

                    except Exception as e:

                        messages.error(
                            request,
                            'Something went wrong while processing your request. Please try again.'
                        )
                        return redirect('trx:wallet_binding_deposit')
            else:
                messages.error(request, 'There was an error with your submission. Please try again.')
                context = {
                    'form': form,
                    'wallet_address': wallet_details,
                    'charges': charges,
                }
                return render(request, self.template_name, context)
        else:

            messages.error(request, "Couldn't handle request, Try again!")
            return redirect('trx:wallet_binding_deposit')

@method_decorator([email_verified, has_active_subscription, has_binded_wallet], name='dispatch')
class WalletWithdrawalView(LoginRequiredMixin, View, SuccessMessageMixin):
    template_name = "backend/transfer/wallet_withdrawal.html"
    form = WithdrawEnquiryForm

    def get(self, request):

        user =self.request.user
        context = {
            'form':self.form(user=user),
            'withdrawal_limit':WithdrawalLimit.objects.filter(user=user).first().amount,
            'wallet_balance':Balance.objects.filter(user=user).first().amount,
            'object_list' : Withdrawal.objects.filter(user=self.request.user).order_by('-timestamp')
        }
        return render(request, self.template_name, context)

    def post(self, request):

        user =self.request.user
        form = self.form(request.POST, user=user)

        if form.is_valid():

            amount = form.cleaned_data.get('withdrawal_amount')
            fee = amount * Decimal("0.10")
            withdrawal_address = form.cleaned_data.get('withdrawal_address')
            withdrawal_fee_payment_method = form.cleaned_data.get('withdrawal_fee_payment_method')

            context = {
                'fee':str(fee),
                'amount':str(amount),
                'withdrawal_address':str(withdrawal_address.id),
                'withdrawal_fee_payment_method':str(withdrawal_fee_payment_method.id),
            }

            request.session['withdraw_data'] = context
            return redirect('trx:confirm_wallet_withdrawal')

        else:

            messages.error(request, 'There was an error with your request. Please try again.')
            context = {
                'form':form,
                'withdrawal_limit':WithdrawalLimit.objects.filter(user=user).first().amount,
                'wallet_balance':Balance.objects.filter(user=user).first().amount,
                'object_list' : Withdrawal.objects.filter(user=self.request.user).order_by('-timestamp')
            }
            return render(request, self.template_name, context)

@method_decorator([email_verified, has_active_subscription, has_binded_wallet, has_transaction_pin, has_withdraw_data], name='dispatch')
class ConfirmWalletWithdrawView(LoginRequiredMixin, View, SuccessMessageMixin):
    template_name = "backend/transfer/confirm_wallet_withdrawal.html"
    form = CompleteWithdrawEnquiryForm

    def get(self, request):

        data = request.session.get('withdraw_data')

        context = {
            'form': self.form,
            'withdraw_data':data,
            'wallet_address': UserWithdrawalAddress.objects.filter(id=data['withdrawal_address']).first(),
            'fee_address': CryptoWalletDetail.objects.filter(id=data['withdrawal_fee_payment_method']).first().crypto_address,
        }

        return render(request, self.template_name, context)

    def post(self, request):

        data = request.session.get('withdraw_data')

        withdraw_data = request.session.get('withdraw_data')
        transaction_pin = request.POST['transaction_pin']

        withdrawal_wallet = UserWithdrawalAddress.objects.filter(id=data['withdrawal_address']).first()
        withdrawal_fee = data['fee']
        withdrawal_fee_wallet = CryptoWalletDetail.objects.filter(id=data['withdrawal_fee_payment_method']).first()

        form = self.form(request.POST, request.FILES)

        if form.is_valid():
            payment_proof = form.cleaned_data.get('payment_proof')

            # Get sender balance and verify if transaction is posible
            sender_balance = Balance.objects.filter(user=request.user).first()
            total_amount = Decimal(withdraw_data['amount'])

            status = TransactionStatus.objects.filter(transaction_status="Pending").first()

            if sender_balance.amount >= total_amount:

                # Check if transaction_pin is valid
                storePin = TransactionPin.objects.get(user=request.user)
                tPin_valid = check_password(transaction_pin, storePin.pin)

                if tPin_valid:

                    with transaction.atomic():

                        total_deduction = sender_balance.amount - total_amount
                        sender_balance.amount = Decimal(total_deduction)
                        sender_balance.save()

                        # Create Withdrawal Record
                        withdrawal = Withdrawal.objects.create(
                            user=request.user,
                            amount=total_amount,
                            withdrawal_wallet=withdrawal_wallet,
                            withdrawal_fee=withdrawal_fee,
                            withdrawal_fee_wallet=withdrawal_fee_wallet,
                            trx_reference=generate_transaction_reference(),
                            status=status,
                            payment_proof=payment_proof,
                        )

                        user_details = {
                            'sender_email':request.user.email,
                            'username':request.user.username,
                            'amount':str(withdraw_data['amount']),
                            'date': withdrawal.timestamp,
                            'wallet_address':withdrawal_wallet.withdrawal_address,
                            'crypto_type':withdrawal_wallet.crypto_type,
                            'fee_amount':withdrawal_fee,
                        }

                        Email.send(user_details, 'withdrawal')

                        del request.session['withdraw_data']

                        messages.success(request, 'Transaction Successful')
                        return redirect('trx:wallet_withdrawal')

                else:

                    if not tPin_valid:
                        messages.error(request, 'Invalid transaction pin!! ')

                    context = {
                        'form': form,
                        'withdraw_data': withdraw_data,
                        'wallet_address': UserWithdrawalAddress.objects.filter(id=data['withdrawal_address']).first(),
                        'fee_address': CryptoWalletDetail.objects.filter(id=data['withdrawal_fee_payment_method']).first().crypto_address
                    }
                    return render(request, self.template_name, context)
            else:

                del request.session['withdraw_data']

                messages.error(request, 'Insufficient balance !! ')
                return redirect('trx:wallet_withdrawal')
        else:

            messages.error(request, 'There was an error with your submission. Please try again.')

            context = {
                'form': form,
                'withdraw_data':data,
                'wallet_address': UserWithdrawalAddress.objects.filter(id=data['withdrawal_address']).first(),
                'fee_address': CryptoWalletDetail.objects.filter(id=data['withdrawal_fee_payment_method']).first().crypto_address
            }
            return render(request, self.template_name, context)

@method_decorator([email_verified], name='dispatch')
class CryptoDepositView(LoginRequiredMixin, TemplateView, SuccessMessageMixin):
    template_name = "backend/crypto/deposit.html"
    form = DepositEnquiryForm

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form'] = self.form
        context['object_list'] = CryptoDeposit.objects.all().order_by('-timestamp')
        return context

@method_decorator([email_verified], name='dispatch')
class CompleteCryptoDepositView(LoginRequiredMixin, View, SuccessMessageMixin):
    template_name = "backend/crypto/complete_deposit.html"
    form = CompleteDepositEnquiryForm

    def post(self, request):
        form = self.form(request.POST)

        if 'crypto_deposit' in request.POST:
            deposit_amount = request.POST.get('deposit_amount')
            payment_method = request.POST.get('payment_method')

            wallet_details = ClientWalletDetail.objects.filter(pk=payment_method).first()

            context = {
                'form': self.form,
                'wallet_address': wallet_details,
                'deposit_amount': deposit_amount,
            }

            return render(request, self.template_name, context)

        elif 'complete_payment' in request.POST:

            form = self.form(request.POST, request.FILES)
            wallet = request.POST.get('wallet')
            deposit_amount = request.POST.get('deposit_amount')
            crypto_type = ClientWalletDetail.objects.filter(pk=wallet).first()
            status = TransactionStatus.objects.filter(transaction_status="Pending").first()

            if form.is_valid():

                payment_proof = form.cleaned_data.get('payment_proof')


                with transaction.atomic():

                    crypto = CryptoDeposit.objects.create(
                        user=request.user,
                        trx_reference=generate_transaction_reference(),
                        user_wallet=crypto_type,
                        amount=deposit_amount,
                        trx_status=status,
                        transaction_image=payment_proof
                    )

                    user_details = {
                        'username': crypto.user.username,
                        'email':crypto.user.email,
                        'crypto_amount': crypto.amount,
                        'crypto_type':crypto.user_wallet.crypto_type,
                        'wallet_address': crypto.user_wallet.crypto_address,
                        'date': crypto.timestamp,
                    }

                    Email.send(user_details, 'wallet_deposit_processing')
                    Email.send(user_details, 'admin_wallet_deposit_processing')

                messages.success(request, 'Our team will verify your payment. Once confirmed, your account will be credited.')

                return redirect('trx:wallet_deposit')
            else:
                messages.error(request, 'There was an error with your submission. Please try again.')
                context = {
                    'form': form,
                    'wallet_address': wallet_details,
                    'deposit_amount': deposit_amount,
                }
                return render(request, self.template_name, context)
        else:
            messages.error(request, "Couldn't handle request, Try again!")

            return render(request, self.template_name, context)

@method_decorator([email_verified], name='dispatch')
class DepositHistoryPage(LoginRequiredMixin, View, SuccessMessageMixin):
    template_name = "backend/trx/deposit_history.html"

    def get(self, request):

        context = {
            'object_list' : CryptoDeposit.objects.filter(user=request.user).order_by('-timestamp')
        }
        return render(request, self.template_name, context)

@method_decorator([email_verified], name='dispatch')
class WithdrawalHistoryPage(LoginRequiredMixin, View, SuccessMessageMixin):
    template_name = "backend/trx/withdrawal_history.html"

    def get(self, request):

        context = {
            'object_list' : Withdrawal.objects.filter(user=request.user).order_by('-timestamp')
        }
        return render(request, self.template_name, context)
