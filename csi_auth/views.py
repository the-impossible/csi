# Django imports
from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import *
from django.views import View
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin

# My app imports
from csi_auth.models import *
from csi_auth.forms import *
from csi_email.mailer import *

#Email
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.contrib.sites.shortcuts import get_current_site
from django.utils.encoding import force_bytes, force_str, DjangoUnicodeDecodeError

from csi_trx.models import Balance, WithdrawalLimit

# Create your views here.
class LoginPageView(View):
    template_name = "backend/auth/signin.html"

    def get(self, request):
        return render(request, self.template_name)

    def post(self, request):
        username = request.POST.get('username').strip()
        password = request.POST.get('password').strip()

        if username and password:
            # Authenticate user
            user = authenticate(
                request, username=username.upper(), password=password)
            if user:
                if user.is_active:
                    login(request, user)
                    messages.success(request, f'You are now signed in {user.email}')
                    nxt = request.GET.get('next', None)

                    if nxt is None:
                        return redirect('user:dashboard')
                    return redirect(self.request.GET.get('next', None))
                else:
                    messages.warning(
                        request, 'Account not active contact the administrator')
                    return redirect('auth:login')
            messages.warning(request, 'Invalid login credentials')
            return redirect('auth:login')
        else:
            messages.error(request, 'All fields are required!!')
            return redirect('auth:login')

class RegisterPageView(View):
    template_name = "backend/auth/signup.html"
    form = RegisterAccount

    def get(self, request):
        context = {
            'form': self.form
        }
        return render(request, self.template_name, context)

    def post(self, request):
        form = self.form(request.POST)

        if form.is_valid():

            full_name = form.cleaned_data.get('full_name')
            username = form.cleaned_data.get('username')
            phone_number = form.cleaned_data.get('phone_number')
            email = form.cleaned_data.get('email')
            password = form.cleaned_data.get('password')

            # Create user using manager to ensure username is auto-generated
            user = User.objects.create_user(full_name=full_name, username=username, phone_number=phone_number, email=email, password=password)

            # Then create related records
            Balance.objects.create(user=user)
            WithdrawalLimit.objects.create(user=user)

            current_site = get_current_site(request).domain

            # Send email
            user_details = {
                'username': user.username,
                'email': email,

                'domain':current_site,
                'uid': urlsafe_base64_encode(force_bytes(user.user_id)),
                'token': email_activation_token.make_token(user),
            }

            Email.send(user_details, 'welcome')
            messages.success(request, "Account created successfully, You will receive an email with your wallet details shortly.")

            return redirect('auth:login')

        else:

            context = {
                'form':form
            }

            messages.error(request, form.errors.as_text())
            return render(request, self.template_name, context)

class EmailPreviewPageView(View):
    template_name = "email/crypto_deposit_failed.html"

    def get(self, request):
        user_details = {
            'email':'richardemmanuel45@gmail.com',
            'user':'richard',
        }
        Email.send(user_details, 'test')
        return render(request, self.template_name)

class SignOutPageView(TemplateView):
    template_name = "backend/auth/signout.html"

class LogoutView(LoginRequiredMixin, View):
    login_url = 'auth:login'
    def post(self, request):
        logout(request)
        messages.success(request, 'You are successfully logged out, to continue login again')
        return redirect('auth:signout')

class ForgotPasswordPageView(View):

    template_name = "backend/auth/forgot-password.html"

    def get(self, request):
        return render(request, self.template_name)

    def post(self, request):
        email = request.POST.get('email').lower()
        if email:
            user = User.objects.filter(email=email)
            if user.exists():
                current_site = get_current_site(request).domain
                data = user[0]
                user_details = {
                    'fullname':data.full_name,
                    'email': data.email,
                    'domain':current_site,
                    'uid': urlsafe_base64_encode(force_bytes(data.user_id)),
                    'token': email_activation_token.make_token(data),
                }
                Email.send(user_details, 'reset')
                messages.success(request, 'A mail has been sent to your mailbox to enable you reset your password!')
            else:
                messages.error(request, "Email address doesn't exist!")
        return render(request, self.template_name)

class ResetPasswordPageView(View):
    template_name = "backend/auth/reset-password.html"

    def get(self, request, uidb64, token):
        context = {
            'uidb64':uidb64,
            'token':token
        }
        user_id = force_str(force_bytes(urlsafe_base64_decode(uidb64)))
        try:
            user = User.objects.get(user_id=user_id)
            if email_activation_token.check_token(user, token):
                messages.info(request, 'Create a password for your account!')
                return render(request, self.template_name, context)
            else:
                messages.info(request, 'Link broken or Invalid reset link, Please Request a new one!')
                return redirect('auth:forget-password')

        except User.DoesNotExist:
            messages.error(request, 'Oops User not found, hence password cannot be changed, kindly request for a new link!')
            return redirect('auth:forget-password')

    def post(self, request, uidb64, token):

        user_id = force_str(force_bytes(urlsafe_base64_decode(uidb64)).decode())
        context = {
            'uidb64':uidb64,
            'token':token
        }

        try:
            user = User.objects.get(user_id=user_id)
            password1 = request.POST['password']
            password2 = request.POST['confirmPassword']

            if(password1 != password2):
                messages.error(request, 'Password don\'t match!')
                return render(request, self.template_name, context)

            if(len(password1) < 6):
                messages.error(request, 'Password too short!')
                return render(request, self.template_name, context)

            user.set_password(password1)
            user.save()
            messages.success(request, 'Password Changed you can now login with new password')

            return redirect('auth:login')

        except User.DoesNotExist:
            messages.error(request, 'Oops user does not exist!')
            return redirect('auth:forget-password')

class EmailVerificationView(View):
    """Validate user account after verifying token validity."""

    template_name = "backend/dashboard.html"


    def get(self, request, uidb64, token):
        """Verify email verification link."""

        try:
            # Get uidb64
            uid = force_str(force_bytes(urlsafe_base64_decode(uidb64)))
            user = User.objects.get(user_id=uid)

        except (User.DoesNotExist, ValueError, OverflowError, TypeError):
            user = None

        if user is not None and email_activation_token.check_token(user, token):

            # Activate Email
            user.is_verified = True
            user.save()

            # Reset Email Send Count
            count, _ = EmailSendCount.objects.get_or_create(user=user)
            count.resetCount
            count.save()

            messages.success(request, 'Email verified successfully!')

            return redirect('user:dashboard')

        else:
            # Invalid or Expired Link
            messages.info(request, 'Link broken please login and request a new one!')
            return redirect('user:dashboard')

class ReVerifyEmailView(LoginRequiredMixin, View, SuccessMessageMixin):

    template_name = "backend/users/reverify_email.html"

    def get(self, request, *args, **kwargs):

        user = request.user

        # Get or create EmailSendCount
        count, _ = EmailSendCount.objects.get_or_create(user=user)

        context = {
            'email':user.email,
            'has_exceeded':False
        }

        # Check if limit exceeded
        if count.getCount >= 9:
            messages.warning(request, (f'Email address cannot be Verified, verification has exceeded it limit'))
            context['has_exceeded'] = True
            return render(request, self.template_name, context)

        # Increase count and save
        count.increaseCount
        count.save()

        # Send Email Reverification mail
        current_site = get_current_site(request).domain

        user_details = {
            'username': user.username,
            'domain': current_site,
            'email': user.email,
            'uid': urlsafe_base64_encode(force_bytes(user.user_id)),
            'token': email_activation_token.make_token(user),
        }

        Email.send(user_details, 're_verify_email')

        messages.success(request, 'Email 📧 has been sent to your mailbox 📫, kindly verify')

        return render(request, self.template_name, context)

