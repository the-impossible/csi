# My django imports
from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import *
from django.views import View
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.contrib.auth.hashers import make_password, check_password
from django.utils.decorators import method_decorator

# My app imports
from csi_auth.forms import RegisterAccount, UpdateAccount
from csi_email.mailer import *
from csi_user.models import *
from csi_user.forms import *
from csi_trx.models import *
from csi_user.decorators import *

#Email
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.contrib.sites.shortcuts import get_current_site
from django.utils.encoding import force_bytes, force_str, DjangoUnicodeDecodeError

# Create your views here.
@method_decorator([email_verified, has_active_subscription], name='dispatch')
class DashboardPageView(LoginRequiredMixin, TemplateView, SuccessMessageMixin):
    template_name = "backend/dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if self.request.user.is_staff:
            context['total_crypto'] = CryptoDeposit.total_deposit_amount()
            context['total_withdrawal'] = Withdrawal.total_withdrawed_amount()
            context['failed_trxs'] = Withdrawal.failed_transactions()
            context['signed_up_today'] = User.users_signed_up_today()
            context['object_list'] = Withdrawal.objects.all().order_by('-timestamp')[:20]
        else:
            context['wallet'] = ClientWalletDetail.objects.first()
            active_status = get_object_or_404(SubscriptionStatus, subscription_status="Active")
            context['subscription'] = UserSubscription.objects.filter(user=self.request.user, status=active_status).first()
            context['object_list'] = Withdrawal.objects.filter(user=self.request.user).order_by('-timestamp')[:20]

        return context

@method_decorator([email_verified, has_active_subscription], name='dispatch')
class WalletDetailPageView(LoginRequiredMixin, TemplateView, SuccessMessageMixin):
    template_name = "backend/users/wallet.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['wallets'] = ClientWalletDetail.objects.all()
        context['withdrawal_addresses'] = UserWithdrawalAddress.objects.filter(user=self.request.user, is_active=True)
        return context

class AccountManagerView(LoginRequiredMixin, TemplateView, SuccessMessageMixin):
    template_name = "backend/account_manager.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['object'] = AccountManagerInfo.objects.all().first()
        return context

class UserAccountPageView(LoginRequiredMixin, View, SuccessMessageMixin):

    form = UpdateAccount
    template_name = "backend/users/account_details.html"
    update_details = ''
    change_password = ''
    change_pin = ''

    def get(self, request):
        user = request.user

        # Retrieve existing records tied to the user
        personal_info_instance = User.objects.filter(username=user).first()
        form = self.form(instance=personal_info_instance)

        context = {
            'account_form': form,
            'personal_info': personal_info_instance,
            'update_details': 'active',
            'change_password': self.change_password,
            'change_pin': self.change_pin,
            'user': user,
        }

        return render(request, self.template_name, context)

    def post(self, request):

        user = request.user

        # Retrieve existing records tied to the user
        personal_info_instance = User.objects.filter(username=user).first()
        old_email = personal_info_instance.email
        # Bind the forms with POST data and the existing instances
        form = self.form(request.POST, request.FILES, instance=personal_info_instance)

        if 'account_details' in request.POST:

            if form.is_valid():

                updated_user = form.save(commit=False)

                # Check if email changed
                if old_email != updated_user.email:
                    updated_user.is_verified = False
                    updated_user.save()

                    current_site = get_current_site(request).domain

                    # Send email
                    user_details = {
                        'username': user.username,
                        'email': updated_user.email,

                        'domain':current_site,
                        'uid': urlsafe_base64_encode(force_bytes(user.user_id)),
                        'token': email_activation_token.make_token(user),
                    }

                    Email.send(user_details, 're_verify_email')

                    messages.success(request, 'Account details updated. Please verify your new email address')
                    return redirect('user:account_details')

                updated_user.save()

                messages.success(request, 'Account details updated successfully!')
                return redirect('user:account_details')

            else:
                self.update_details = 'active'

                messages.error(request, 'Please correct the errors below.')
                context = {
                    'account_form': form,
                    'personal_info': personal_info_instance,
                    'update_details': self.update_details,
                }

                return render(request, self.template_name, context)

        elif 'change_password' in request.POST:

            # self.object = User.objects.filter(user_id=request.user.user_id).first()

            self.change_password = 'active'
            oldPassword = request.POST.get('oldPassword')
            newPassword = request.POST.get('newPassword')
            confirmPassword = request.POST.get('confirmPassword')

            context = {
                'account_form': form,
                'oldPassword': oldPassword,
                'newPassword': newPassword,
                'confirmPassword': confirmPassword,
                'change_password': self.change_password,
                'personal_info': personal_info_instance,
            }

            route = render(request, template_name=self.template_name, context=context)

            if (newPassword != confirmPassword):
                messages.error(
                    request, 'New password and confirm password does not match!')
                return route

            if (len(confirmPassword) < 6):
                messages.error(
                    request, 'password too short! should not be less than 6 characters')
                return route

            if not user.check_password(oldPassword):
                messages.error(request, 'Old password incorrect!')
                return route

            user.set_password(newPassword)
            user.save()

            messages.success(
                request, 'Password reset successful, you can now login!!')

            return redirect('auth:login')

        elif 'create_pin' in request.POST:

            self.change_pin = 'active'
            newPin = request.POST.get('newPin')
            confirmPin = request.POST.get('confirmPin')

            context = {
                'account_form': form,
                'newPin': newPin,
                'confirmPin': confirmPin,
                'change_pin':self.change_pin,
                'personal_info': personal_info_instance,
            }

            route = render(request, template_name=self.template_name, context=context)

            if (newPin != confirmPin):
                messages.error(
                    request, 'New pin and confirm pin does not match!')
                return route

            if (len(confirmPin) != 4):
                messages.error(
                    request, 'pin should be exactly four digits')
                return route

            tPin = TransactionPin.objects.get_or_create(user=request.user, pin=make_password(confirmPin))

            messages.success(request, 'Pin created successfully!')

            return redirect('user:account_details')

        elif 'update_pin' in request.POST:

            self.change_pin = 'active'
            oldPin = request.POST.get('oldPin')
            newPin = request.POST.get('newPin')
            confirmPin = request.POST.get('confirmPin')

            context = {
                'account_form': form,
                'oldPin': oldPin,
                'newPin': newPin,
                'confirmPin': confirmPin,
                'change_pin':self.change_pin,
                'personal_info': personal_info_instance,
            }

            route = render(request, template_name=self.template_name, context=context)

            if (newPin != confirmPin):
                messages.error(
                    request, 'New pin and confirm pin does not match!')
                return route

            if (len(confirmPin) != 4):
                messages.error(
                    request, 'Transaction pin should be exactly four digits')
                return route

            storePin = TransactionPin.objects.get(user=request.user)
            if check_password(oldPin, storePin.pin):
                messages.success(request, 'Transaction pin updated successfully!')
                storePin.pin = make_password(confirmPin)
                storePin.save()
                return redirect('user:account_details')
            else:
                messages.error(request, 'Old password incorrect!')
                return route

        else:
            messages.error(request, 'Unable to process request!')
            return route


