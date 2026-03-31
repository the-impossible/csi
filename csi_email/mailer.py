# My django imports
import threading #for enhancing page functionality
from django.core.mail import send_mail #for sending mails
from django.conf import settings #to gain access to variables from the settings
from django.views import View
from django.shortcuts import redirect, render
from django.urls import reverse
from django.template.loader import get_template #used for getting html template
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from six import text_type
from django.contrib import messages #for sending messages
from django.utils.html import strip_tags
from csi_user.models import *

# My App imports

class EmailThread(threading.Thread):
    def __init__(self, email_subject, email_body, receiver):
        self.email_subject = email_subject
        self.email_body = email_body
        self.sender = 'info@arctrustpay.com'
        self.receiver = receiver
        threading.Thread.__init__(self)

    def run(self):
        send_mail(
            self.email_subject,
            self.email_body,
            self.sender,
            self.receiver,
            html_message=self.email_body,
            fail_silently=False
        )

class AppTokenGenerator(PasswordResetTokenGenerator):
    def __make_hash_value(self, user, timestamp):
        return (text_type(user.is_active) + text_type(user.id)+text_type(timestamp))

email_activation_token = AppTokenGenerator()

class Mailer(View):

    def send_mail_directly(self, subject, body, recipient_list):
        send_mail(
            subject,
            strip_tags(body),  # Plain text fallback body (can be left empty if using HTML only)
            settings.DEFAULT_FROM_EMAIL,
            recipient_list,
            html_message=body,
            fail_silently=False
        )

    def send(self, user_details, which):
        welcome = f'Welcome to {settings.APP_NAME.upper()}'
        reset = f'Reset Your {settings.APP_NAME.upper()} Account Password'

        if which == 'welcome':
            link = reverse('auth:verify_email', kwargs={'uidb64':user_details['uid'], 'token':user_details['token']})
            verification_url = settings.HTTP+user_details['domain']+link

            activation_path = 'email/welcome.html'
            receiver = [user_details['email']]

            email_subject = welcome
            context_data = {'app_name':settings.APP_NAME, 'user': user_details['email'], 'username': user_details['username'], 'verification_url':verification_url}

            email_body = get_template(activation_path).render(context_data)
            self.send_mail_directly(email_subject, email_body, receiver)
            # EmailThread(email_subject, email_body, receiver).start()

        if which == 're_verify_email':
            link = reverse('auth:verify_email', kwargs={'uidb64':user_details['uid'], 'token':user_details['token']})
            verification_url = settings.HTTP+user_details['domain']+link

            activation_path = 'email/reverify_email.html'
            receiver = [user_details['email']]

            email_subject = f'Verify Your {settings.APP_NAME} Email address to Activate Your Account'
            context_data = {'app_name':settings.APP_NAME, 'username': user_details['username'], 'verification_url':verification_url}

            email_body = get_template(activation_path).render(context_data)
            self.send_mail_directly(email_subject, email_body, receiver)

        elif which == 'reset':
            link = reverse('auth:reset-password', kwargs={'uidb64':user_details['uid'], 'token':user_details['token']})
            activation_url = settings.HTTP+user_details['domain']+link
            activation_path = 'email/reset_password.html'
            receiver = [user_details['email']]
            email_subject = reset
            context_data = {'app_name':settings.APP_NAME, 'user': user_details['fullname'], 'activate': activation_url}
            email_body = get_template(activation_path).render(context_data)
            self.send_mail_directly(email_subject, email_body, receiver)

        elif which == 'wallet_deposit_processing':

            activation_path = 'email/wallet_deposit_processing.html'
            receiver = [user_details['email']]
            email_subject = f"Wallet Deposit in Process - ${user_details['crypto_amount'] } Under Review"
            context_data = {'app_name':settings.APP_NAME, 'username': user_details['username'], 'crypto_amount': user_details['crypto_amount'], 'crypto_type': user_details['crypto_type'], 'wallet_address': user_details['wallet_address'], 'date': user_details['date']}
            email_body = get_template(activation_path).render(context_data)
            self.send_mail_directly(email_subject, email_body, receiver)

        elif which == 'admin_wallet_deposit_processing':

            activation_path = 'email/admin_wallet_deposit_processing.html'
            company = AccountManagerInfo.objects.all().first()
            receiver = [company.email]

            email_subject = f"New Wallet Deposit Submitted - ${user_details['crypto_amount'] } by {user_details['username']}"
            context_data = {'app_name':settings.APP_NAME, 'username': user_details['username'], 'crypto_amount': user_details['crypto_amount'], 'crypto_type': user_details['crypto_type'], 'wallet_address': user_details['wallet_address'], 'date': user_details['date']}
            email_body = get_template(activation_path).render(context_data)
            self.send_mail_directly(email_subject, email_body, receiver)

        elif which == 'crypto_deposit_processing':

            activation_path = 'email/crypto_deposit_processing.html'
            receiver = [user_details['email']]
            email_subject = f"Received Subscription Deposit in Process - ${user_details['crypto_amount'] } Under Review"
            context_data = {'app_name':settings.APP_NAME, 'username': user_details['username'], 'crypto_amount': user_details['crypto_amount'], 'crypto_type': user_details['crypto_type'], 'wallet_address': user_details['wallet_address'], 'date': user_details['date']}
            email_body = get_template(activation_path).render(context_data)
            self.send_mail_directly(email_subject, email_body, receiver)

        elif which == 'bind_crypto_deposit_processing':

            activation_path = 'email/bind_crypto_deposit_processing.html'
            receiver = [user_details['email']]
            email_subject = f"Wallet Binding Payment Received - Verification in Progress"
            context_data = {'app_name':settings.APP_NAME, 'username': user_details['username'], 'crypto_amount': user_details['crypto_amount'], 'crypto_type': user_details['crypto_type'], 'wallet_address': user_details['wallet_address'], 'date': user_details['date']}
            email_body = get_template(activation_path).render(context_data)
            self.send_mail_directly(email_subject, email_body, receiver)

        elif which == 'admin_crypto_deposit_processing':

            activation_path = 'email/admin_crypto_deposit_processing.html'
            company = AccountManagerInfo.objects.all().first()
            receiver = [company.email]

            email_subject = f"New Subscription Deposit Submitted - ${user_details['crypto_amount'] } by {user_details['username']}"
            context_data = {'app_name':settings.APP_NAME, 'username': user_details['username'], 'crypto_amount': user_details['crypto_amount'], 'crypto_type': user_details['crypto_type'], 'wallet_address': user_details['wallet_address'], 'date': user_details['date']}
            email_body = get_template(activation_path).render(context_data)
            self.send_mail_directly(email_subject, email_body, receiver)

        elif which == 'bind_admin_crypto_deposit_processing':

            activation_path = 'email/admin_crypto_deposit_processing.html'
            company = AccountManagerInfo.objects.all().first()
            receiver = [company.email]

            email_subject = f"New Subscription Deposit Submitted - ${user_details['crypto_amount'] } by {user_details['username']}"
            context_data = {'app_name':settings.APP_NAME, 'username': user_details['username'], 'crypto_amount': user_details['crypto_amount'], 'crypto_type': user_details['crypto_type'], 'wallet_address': user_details['wallet_address'], 'date': user_details['date']}
            email_body = get_template(activation_path).render(context_data)
            self.send_mail_directly(email_subject, email_body, receiver)

        elif which == 'approve_crypto_deposit':
            activation_path = 'email/crypto_deposit.html'
            receiver = [user_details['email']]
            email_subject = f"Subscription Successful - ${user_details['crypto_amount']} {user_details['crypto_type']} Received"
            context_data = {'app_name':settings.APP_NAME, 'username': user_details['username'], 'crypto_amount': user_details['crypto_amount'], 'crypto_type': user_details['crypto_type'], 'wallet_address': user_details['wallet_address'], 'date': user_details['date']}
            email_body = get_template(activation_path).render(context_data)
            self.send_mail_directly(email_subject, email_body, receiver)

        elif which == 'approve_crypto_wallet_binding':
            activation_path = 'email/crypto_wallet_binding.html'
            receiver = [user_details['email']]
            email_subject = f"Wallet Binding Successful - ${user_details['binding_amount']} {user_details['wallet_type']} Received"
            context_data = {'app_name':settings.APP_NAME, 'username': user_details['username'], 'binding_amount': user_details['binding_amount'], 'wallet_type': user_details['wallet_type'], 'wallet_address': user_details['wallet_address'], 'date': user_details['date']}
            email_body = get_template(activation_path).render(context_data)
            self.send_mail_directly(email_subject, email_body, receiver)

        elif which == 'disapprove_crypto_wallet_binding':
            activation_path = 'email/crypto_wallet_binding_failed.html'
            receiver = [user_details['email']]
            email_subject = f"Wallet Binding Payment Failed - Action Required"
            context_data = {'app_name':settings.APP_NAME, 'username': user_details['username'], 'binding_amount': user_details['binding_amount'], 'wallet_type': user_details['wallet_type'], 'wallet_address': user_details['wallet_address'], 'date': user_details['date']}
            email_body = get_template(activation_path).render(context_data)
            self.send_mail_directly(email_subject, email_body, receiver)

        elif which == 'approve_withdrawal':

            activation_path = 'email/approve_withdrawal.html'
            receiver = [user_details['email']]

            email_subject = f"Your Withdrawal has Being Approved - ${ user_details['amount'] }"
            context_data = {'app_name':settings.APP_NAME, 'username': user_details['username'], 'amount': user_details['amount'], 'date': user_details['date'], 'wallet_address': user_details['wallet_address'], 'crypto_type': user_details['crypto_type'], 'fee_amount': user_details['fee_amount']}
            email_body = get_template(activation_path).render(context_data)
            self.send_mail_directly(email_subject, email_body, receiver)

        elif which == 'disapprove_withdrawal':

            activation_path = 'email/disapprove_withdrawal.html'
            receiver = [user_details['email']]

            email_subject = f"Your Withdrawal has Being Disapproved - ${ user_details['amount'] }"
            context_data = {'app_name':settings.APP_NAME, 'username': user_details['username'], 'amount': user_details['amount'], 'date': user_details['date'], 'wallet_address': user_details['wallet_address'], 'crypto_type': user_details['crypto_type'], 'fee_amount': user_details['fee_amount']}
            email_body = get_template(activation_path).render(context_data)
            self.send_mail_directly(email_subject, email_body, receiver)

        elif which == 'approve_deposit':

            activation_path = 'email/approve_deposit.html'
            receiver = [user_details['email']]

            email_subject = f"Your Deposit has Being Approved - ${ user_details['amount'] }"
            context_data = {'app_name':settings.APP_NAME, 'username': user_details['username'], 'amount': user_details['amount'], 'date': user_details['date'], 'wallet_address': user_details['wallet_address'], 'crypto_type': user_details['crypto_type']}
            email_body = get_template(activation_path).render(context_data)
            self.send_mail_directly(email_subject, email_body, receiver)

        elif which == 'disapprove_deposit':

            activation_path = 'email/disapprove_deposit.html'
            receiver = [user_details['email']]

            email_subject = f"Your Deposit has Being Disapproved - ${ user_details['amount'] }"
            context_data = {'app_name':settings.APP_NAME, 'username': user_details['username'], 'amount': user_details['amount'], 'date': user_details['date'], 'wallet_address': user_details['wallet_address'], 'crypto_type': user_details['crypto_type']}
            email_body = get_template(activation_path).render(context_data)
            self.send_mail_directly(email_subject, email_body, receiver)

        elif which == 'disapprove_crypto_deposit':
            activation_path = 'email/crypto_deposit_failed.html'
            receiver = [user_details['email']]
            email_subject = f"Subscription Payment Failed - Action Required"
            context_data = {'app_name':settings.APP_NAME, 'username': user_details['username'], 'crypto_amount': user_details['crypto_amount'], 'crypto_type': user_details['crypto_type'], 'wallet_address': user_details['wallet_address'], 'date': user_details['date']}
            email_body = get_template(activation_path).render(context_data)
            self.send_mail_directly(email_subject, email_body, receiver)

        elif which == 'request_support':
            activation_path = 'email/support_request.html'

            company = AccountManagerInfo.objects.all().first()
            receiver = [company.email]

            email_subject = f"New Support Request - from {user_details['name']}"
            context_data = {'app_name':settings.APP_NAME, 'name': user_details['name'], 'email': user_details['email'], 'subject': user_details['subject'], 'message': user_details['message']}
            email_body = get_template(activation_path).render(context_data)
            self.send_mail_directly(email_subject, email_body, receiver)

        elif which == 'withdrawal':

            activation_path = 'email/withdrawal.html'
            receiver = [user_details['sender_email']]

            email_subject = f"Your Withdrawal is Being Processed - ${ user_details['amount'] }"
            context_data = {'app_name':settings.APP_NAME, 'username': user_details['username'], 'amount': user_details['amount'], 'date': user_details['date'], 'wallet_address': user_details['wallet_address'], 'crypto_type': user_details['crypto_type'], 'fee_amount': user_details['fee_amount']}
            email_body = get_template(activation_path).render(context_data)
            self.send_mail_directly(email_subject, email_body, receiver)

        elif which == 'test':

            activation_path = 'email/test.html'
            receiver = ['osamudiamenjustine@gmail.com']

            email_subject = f"Test mail email"
            context_data = {'app_name':settings.APP_NAME, 'email': user_details['email'], 'user': user_details['user'],}
            email_body = get_template(activation_path).render(context_data)
            self.send_mail_directly(email_subject, email_body, receiver)

        else:
            pass

Email = Mailer()
