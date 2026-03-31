# My django imports
import uuid

from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import *
from django.views import View
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.db import transaction
from django.utils.decorators import method_decorator



from csi_email.mailer import Email
from csi_subscription.forms import CompleteSubscriptionEnquiryForm, SubscriptionEnquiryForm
from csi_subscription.models import SubscriptionPayment, SubscriptionPlan, SubscriptionStatus, UserSubscription
from csi_trx.models import CryptoDeposit, CryptoWalletDetail, TransactionStatus
from csi_user.decorators import email_verified, has_subscription_enabled, has_pending_subscription

def generate_transaction_reference():
    # Generate a random UUID
    while True:
        unique_id = uuid.uuid4().hex[:16].upper()
        if not SubscriptionPayment.objects.filter(trx_reference=str(unique_id)).exists():
            return str(unique_id)

# Create your views here.
class SubscriptionPageView(LoginRequiredMixin, TemplateView, SuccessMessageMixin):
    template_name = "backend/subscription/plans.html"

    def get_context_data(self, **kwargs):
        context =  super().get_context_data(**kwargs)
        object_list = SubscriptionPlan.objects.all()
        subscription = UserSubscription.objects.filter(wallet_enabled=True, user=self.request.user).first()
        context.update({'object_list':object_list, 'subscription':subscription})
        return context

@method_decorator([email_verified, has_pending_subscription, has_subscription_enabled],  name='dispatch')
class SubscriptionDepositView(LoginRequiredMixin, TemplateView, SuccessMessageMixin):
    template_name = "backend/subscription/deposit.html"
    form_class = SubscriptionEnquiryForm

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        object_id = self.kwargs.get('object_id')

        selected_subscription = get_object_or_404(
            SubscriptionPlan,
            id=object_id
        )

        context['form'] = self.form_class()
        context['subscription'] = selected_subscription
        context['object_list'] = SubscriptionPayment.objects.filter(
            user=self.request.user
        ).order_by('-timestamp')

        return context

@method_decorator([email_verified, has_pending_subscription, has_subscription_enabled],  name='dispatch')
class SubscriptionCompleteDepositView(LoginRequiredMixin, View, SuccessMessageMixin):
    template_name = "backend/subscription/complete_deposit.html"
    form = CompleteSubscriptionEnquiryForm

    def post(self, request, *args, **kwargs):
        form = self.form(request.POST)

        object_id = self.kwargs.get('object_id')

        selected_subscription = get_object_or_404(
            SubscriptionPlan,
            id=object_id
        )

        if 'sub_deposit' in request.POST:

            payment_method = request.POST.get('payment_method')

            wallet_details = CryptoWalletDetail.objects.filter(pk=payment_method).first()

            context = {
                'form': self.form,
                'wallet_address': wallet_details,
                'subscription_amount': selected_subscription.price,
            }

            return render(request, self.template_name, context)

        elif 'complete_payment' in request.POST:

            form = self.form(request.POST, request.FILES)
            wallet = request.POST.get('wallet')

            wallet_type = CryptoWalletDetail.objects.filter(pk=wallet).first()

            if form.is_valid():

                payment_proof = form.cleaned_data.get('payment_proof')

                with transaction.atomic():

                    status = SubscriptionStatus.objects.get(subscription_status='Pending')

                    users_sub = UserSubscription.objects.create(
                        user=request.user,
                        plan=selected_subscription,
                        status=status
                    )

                    pending = TransactionStatus.objects.get(transaction_status='Pending')

                    payment = SubscriptionPayment.objects.create(
                        user=request.user,
                        subscription=users_sub,
                        amount=selected_subscription.price,
                        status=pending,
                        wallet_type=wallet_type,
                        trx_reference=generate_transaction_reference(),
                        transaction_image=payment_proof,
                    )

                    user_details = {
                        'email':payment.user.email,
                        'username':payment.user.username,
                        'crypto_amount': payment.amount,
                        'crypto_type':payment.wallet_type.crypto_network,
                        'wallet_address': payment.wallet_type.crypto_address,
                        'date': payment.timestamp,
                    }

                    Email.send(user_details, 'crypto_deposit_processing')
                    Email.send(user_details, 'admin_crypto_deposit_processing')

                messages.success(request, 'Our team will verify your payment. Once confirmed, your wallet will be activated.')

                return redirect('sub:subscription_history')
            else:
                messages.error(request, 'There was an error with your submission. Please try again.')
                context = {
                    'form': form,
                    'wallet_address': wallet_details,
                    'subscription_amount': selected_subscription.price,
                }
                return render(request, self.template_name, context)
        else:
            messages.error(request, "Couldn't handle request, Try again!")
            return redirect('sub:subscription_deposit', object_id)

class SubscriptionHistoryView(LoginRequiredMixin, View, SuccessMessageMixin):
    template_name = "backend/subscription/subscription_history.html"

    def get(self, request):

        context = {
            'object_list' : SubscriptionPayment.objects.filter(
            user=self.request.user
        ).order_by('-timestamp')
        }
        return render(request, self.template_name, context)