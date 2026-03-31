from django.shortcuts import render

# Create your views here.
# My django imports
from django.shortcuts import render, redirect, get_object_or_404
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
from django.utils.decorators import method_decorator
from django.utils import timezone
from datetime import timedelta

# My app imports
from csi_subscription.models import SubscriptionPayment, SubscriptionStatus, UserSubscription
from csi_user.models import *
from csi_auth.models import *
from csi_trx.models import *
from csi_user.forms import *
from csi_trx.forms import *
from csi_admin.decorators import *
from csi_email.mailer import *

@method_decorator([is_admin], name='dispatch')
class ManageCryptoDepositView(LoginRequiredMixin, View, SuccessMessageMixin):
    template_name = "backend/admin/manage_crypto_deposit.html"

    def get(self, request):
        context = {
            'object_list':SubscriptionPayment.objects.all().order_by('-timestamp')
        }
        return render(request, self.template_name, context)

    def post(self, request):

        try:
            sub_id = request.POST.get('sub_id')
            sub_payment = SubscriptionPayment.objects.get(id=sub_id)

            with transaction.atomic():

                if 'approve' in request.POST:

                    # Get required statuses
                    completed_status = TransactionStatus.objects.get(transaction_status='Completed')
                    active_status = SubscriptionStatus.objects.get(subscription_status='Active')

                    # Get related user subscription
                    user_sub = get_object_or_404(UserSubscription, id=sub_payment.subscription.id)

                    # Approve subscription payment
                    sub_payment.status = completed_status
                    sub_payment.save()

                    # Activate subscription
                    user_sub.wallet_enabled = True
                    user_sub.status = active_status
                    user_sub.started_at = timezone.now()


                    # Calculate expiration based on subscription plan's billing cycle duration in days
                    user_sub.expires_at = user_sub.started_at + timedelta(days=user_sub.plan.billing_cycle.duration_days)
                    user_sub.save()

                    messages.success(request, 'Subscription has been approved, and the wallet has been enabled.')

                    # Prepare email context
                    user_details = {
                        'email': sub_payment.user.email,
                        'username': sub_payment.user.username,
                        'crypto_amount': sub_payment.amount,
                        'crypto_type': sub_payment.wallet_type.crypto_network,
                        'wallet_address': sub_payment.wallet_type.crypto_address,
                        'date': sub_payment.timestamp,
                    }

                    # Send approval email
                    Email.send(user_details, 'approve_crypto_deposit')

                elif 'disapprove' in request.POST:

                    failed = TransactionStatus.objects.get(transaction_status='Failed')
                    user_sub = get_object_or_404(UserSubscription, id=sub_payment.subscription.id)
                    print(user_sub)
                    failed_status = SubscriptionStatus.objects.filter(subscription_status="Failed").first()
                    print(failed_status)
                    # DisApprove crypto deposit
                    sub_payment.status = failed
                    user_sub.status = failed_status
                    user_sub.save()
                    sub_payment.save()

                    messages.success(request, 'Subscription payment has been disapproved.')

                    user_details = {
                        'email': sub_payment.user.email,
                        'username': sub_payment.user.username,
                        'crypto_amount': sub_payment.amount,
                        'crypto_type': sub_payment.wallet_type.crypto_network,
                        'wallet_address': sub_payment.wallet_type.crypto_address,
                        'date': sub_payment.timestamp,
                    }

                    # Send disapproval email
                    Email.send(user_details, 'disapprove_crypto_deposit')

                return redirect('adm:manage_crypto_deposit')

        except (CryptoDeposit.DoesNotExist, TransactionStatus.DoesNotExist):

            context = {
                'object_list':CryptoDeposit.objects.all().order_by('-timestamp')
            }

            messages.error(request, 'There was an error with your submission. Please try again.')
            return render(request, self.template_name, context)

@method_decorator([is_admin], name='dispatch')
class ManageCryptoWalletView(LoginRequiredMixin, View, SuccessMessageMixin):
    template_name = "backend/admin/manage_crypto_wallet.html"

    def get(self, request):
        context = {
            'object_list':UserWithdrawalAddress.objects.all().order_by('-timestamp')
        }
        return render(request, self.template_name, context)

    def post(self, request):

        try:
            wallet_id = request.POST.get('wallet_id')
            user_wallet = UserWithdrawalAddress.objects.get(id=wallet_id)

            with transaction.atomic():

                if 'approve' in request.POST:

                    # Get required statuses
                    completed_status = TransactionStatus.objects.get(transaction_status='Completed')

                    # Activate subscription
                    user_wallet.is_active = True
                    user_wallet.status = completed_status
                    user_wallet.save()

                    messages.success(request, 'Wallet binding has been approved, and the wallet has been activated.')

                    # Prepare email context
                    user_details = {
                        'email': user_wallet.user.email,
                        'username': user_wallet.user.username,
                        'binding_amount': user_wallet.binding_fee.amount,
                        'wallet_type': user_wallet.crypto_type.crypto_network,
                        'wallet_address': user_wallet.withdrawal_address,
                        'date': user_wallet.timestamp,
                    }

                    # Send approval email
                    Email.send(user_details, 'approve_crypto_wallet_binding')

                elif 'disapprove' in request.POST:

                    failed = TransactionStatus.objects.get(transaction_status='Failed')

                    # DisApprove crypto deposit
                    user_wallet.status = failed
                    user_wallet.save()

                    messages.success(request, 'Wallet binding has been disapproved.')

                    user_details = {
                        'email': user_wallet.user.email,
                        'username': user_wallet.user.username,
                        'binding_amount': user_wallet.binding_fee.amount,
                        'wallet_type': user_wallet.crypto_type.crypto_network,
                        'wallet_address': user_wallet.withdrawal_address,
                        'date': user_wallet.timestamp,
                    }

                    # Send disapproval email
                    Email.send(user_details, 'disapprove_crypto_wallet_binding')

                return redirect('adm:manage_crypto_wallet')

        except (UserWithdrawalAddress.DoesNotExist, TransactionStatus.DoesNotExist):

            context = {
                'object_list':UserWithdrawalAddress.objects.all().order_by('-timestamp')
            }

            messages.error(request, 'There was an error with your request. Please try again.')
            return render(request, self.template_name, context)

@method_decorator([is_admin], name='dispatch')
class ManageWalletWithdrawalView(LoginRequiredMixin, View, SuccessMessageMixin):
    template_name = "backend/admin/manage_withdrawal.html"

    def get(self, request):
        context = {
            'object_list':Withdrawal.objects.all().order_by('-timestamp')
        }
        return render(request, self.template_name, context)

    def post(self, request):

        try:
            object_id = request.POST.get('object_id')
            withdrawal = Withdrawal.objects.get(id=object_id)

            with transaction.atomic():

                if 'approve' in request.POST:

                    # Get required statuses
                    completed_status = TransactionStatus.objects.get(transaction_status='Completed')
                    withdrawal.status = completed_status
                    withdrawal.save()

                    messages.success(request, 'Withdrawal has been approved successfully.')

                    # Prepare email context
                    user_details = {
                        'email': withdrawal.user.email,
                        'username': withdrawal.user.username,
                        'amount': withdrawal.amount,
                        'date': withdrawal.timestamp,
                        'wallet_address': withdrawal.withdrawal_wallet.withdrawal_address,
                        'fee_amount': withdrawal.withdrawal_fee,
                        'crypto_type': withdrawal.withdrawal_wallet.crypto_type.crypto_network,
                    }

                    # Send approval email
                    Email.send(user_details, 'approve_withdrawal')

                elif 'disapprove' in request.POST:

                    failed = TransactionStatus.objects.get(transaction_status='Failed')

                    # Update balance crypto deposit
                    sender_balance = Balance.objects.filter(user=withdrawal.user).first()
                    withdrawed_amount = withdrawal.amount
                    withdrawed_fee = withdrawal.withdrawal_fee
                    total_withdrawed = withdrawed_amount + withdrawed_fee

                    sender_balance.amount = Decimal(total_withdrawed) + Decimal(sender_balance.amount)
                    sender_balance.save()

                    withdrawal.status = failed
                    withdrawal.save()

                    messages.success(request, 'Withdrawal has been disapproved.')

                    user_details = {
                        'email': withdrawal.user.email,
                        'username': withdrawal.user.username,
                        'amount': withdrawal.amount,
                        'date': withdrawal.timestamp,
                        'wallet_address': withdrawal.withdrawal_wallet.withdrawal_address,
                        'fee_amount': withdrawal.withdrawal_fee,
                        'crypto_type': withdrawal.withdrawal_wallet.crypto_type.crypto_network,
                    }

                    # Send disapproval email
                    Email.send(user_details, 'disapprove_withdrawal')

                return redirect('adm:manage_withdrawals')

        except (UserWithdrawalAddress.DoesNotExist, TransactionStatus.DoesNotExist):

            context = {
                'object_list':UserWithdrawalAddress.objects.all().order_by('-timestamp')
            }

            messages.error(request, 'There was an error with your request. Please try again.')
            return render(request, self.template_name, context)

@method_decorator([is_admin], name='dispatch')
class ManageWalletDepositView(LoginRequiredMixin, View, SuccessMessageMixin):
    template_name = "backend/admin/manage_deposit.html"

    def get(self, request):
        context = {
            'object_list': CryptoDeposit.objects.all().order_by('-timestamp')
        }
        return render(request, self.template_name, context)

    def post(self, request):

        try:
            object_id = request.POST.get('object_id')
            deposit = CryptoDeposit.objects.get(id=object_id)

            with transaction.atomic():

                if 'approve' in request.POST:

                    # Get required statuses
                    completed_status = TransactionStatus.objects.get(transaction_status='Completed')
                    deposit.trx_status = completed_status
                    deposit.save()

                    # Update balance crypto deposit
                    sender_balance = Balance.objects.filter(user=deposit.user).first()
                    deposited_amount = deposit.amount

                    sender_balance.amount = Decimal(deposited_amount) + Decimal(sender_balance.amount)
                    sender_balance.save()

                    messages.success(request, 'Users deposit has been approved successfully.')

                    # Prepare email context
                    user_details = {
                        'email': deposit.user.email,
                        'username': deposit.user.username,
                        'amount': deposit.amount,
                        'date': deposit.timestamp,
                        'wallet_address': deposit.user_wallet.crypto_address,
                        'crypto_type': deposit.user_wallet.crypto_network,
                    }

                    # Send approval email
                    Email.send(user_details, 'approve_deposit')

                elif 'disapprove' in request.POST:

                    failed = TransactionStatus.objects.get(transaction_status='Failed')

                    deposit.trx_status = failed
                    deposit.save()

                    messages.success(request, 'User Deposit has been disapproved.')

                    user_details = {
                        'email': deposit.user.email,
                        'username': deposit.user.username,
                        'amount': deposit.amount,
                        'date': deposit.timestamp,
                        'wallet_address': deposit.user_wallet.crypto_address,
                        'crypto_type': deposit.user_wallet.crypto_network,
                    }

                    # Send disapproval email
                    Email.send(user_details, 'disapprove_deposit')

                return redirect('adm:manage_deposit')

        except (CryptoDeposit.DoesNotExist, TransactionStatus.DoesNotExist):

            context = {
                'object_list':CryptoDeposit.objects.all().order_by('-timestamp')
            }

            messages.error(request, 'There was an error with your request. Please try again.')
            return render(request, self.template_name, context)

@method_decorator([is_admin], name='dispatch')
class ManageUsersView(LoginRequiredMixin, View, SuccessMessageMixin):

    template_name = "backend/admin/manage_users.html"

    def get(self, request):

        context = {
            'object_list':User.objects.filter(is_staff=False).order_by('-date_joined'),
        }

        return render(request, self.template_name, context)

    def post(self, request):

        user_id = request.POST['user_id']

        if 'top_up' in request.POST:

            balance_amount = request.POST['balance_amount']

            try:

                user = User.objects.filter(user_id=user_id).first()

                user_balance = Balance.objects.filter(user=user).first()

                current_balance = Decimal(user_balance.amount)
                topup_balance = Decimal(balance_amount)

                total_balance = current_balance + topup_balance

                user_balance.amount = total_balance

                # DEFAULT RULE (10%)
                default_limit = total_balance * Decimal("0.50")
                # CHECK ADMIN OVERRIDE
                user_limit_obj = WithdrawalLimit.objects.filter(user=user).first()

                if user_limit_obj and user_limit_obj.amount:
                    withdrawal_limit = user_limit_obj.amount
                else:
                    withdrawal_limit = default_limit

                user_limit_obj.amount = withdrawal_limit

                user_balance.save()
                user_limit_obj.save()

                messages.success(request, 'Balance has been updated')
                return redirect('adm:manage_users')

            except (User.DoesNotExist):
                messages.error(request, 'Failed to get user, Try again.')
            except AttributeError as e:
                messages.error(request, 'Balance not available.')

            context = {
                'object_list':User.objects.filter(is_staff=False).order_by('-date_joined'),
            }

            return render(request, self.template_name, context)

        elif 'deduct' in request.POST:

            balance_amount = request.POST['deduct_amount']

            try:

                user = User.objects.filter(user_id=user_id).first()

                user_balance = Balance.objects.filter(user=user).first()
                current_balance = Decimal(user_balance.amount)
                deduct_amount = Decimal(balance_amount)

                # Prevent negative balance
                if deduct_amount > current_balance:
                    messages.error(request, 'Insufficient funds. Cannot deduct more than available balance.')
                    return redirect('adm:manage_users')

                total_balance = current_balance - deduct_amount
                user_balance.amount = total_balance
                user_balance.save()

                messages.success(request, 'Balance has been updated')
                return redirect('adm:manage_users')

            except (User.DoesNotExist):
                messages.error(request, 'Failed to get user, Try again.')

            except AttributeError as e:
                messages.error(request, 'User balance not found')

        elif 'change_pin' in request.POST:

            new_pin = request.POST['tpin']

            try:

                user = User.objects.filter(user_id=user_id).first()
                transaction_pin = TransactionPin.objects.filter(user=user).first()

                if transaction_pin:
                    transaction_pin.pin = make_password(new_pin)
                    transaction_pin.save()

                    messages.success(request, 'Transaction pin updated')
                else:
                    TransactionPin.objects.create(user=user, pin=make_password(new_pin))
                    messages.success(request, 'Transaction pin created')

                return redirect('adm:manage_users')

            except (User.DoesNotExist):
                messages.error(request, 'Failed to get user, Try again.')

        else:
            messages.error(request, 'Cannot process request, Try again!')

        context = {
            'object_list':User.objects.filter(is_staff=False).order_by('-date_joined'),
        }

        return render(request, self.template_name, context)
