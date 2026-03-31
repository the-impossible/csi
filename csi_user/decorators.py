# My django imports
from django.core.exceptions import ObjectDoesNotExist
from django.shortcuts import redirect
from django.contrib import messages

# My app imports
from csi_subscription.models import SubscriptionStatus, UserSubscription
from csi_trx.models import *
from csi_auth.models import *

def has_active_subscription(func):
    def wrapper_func(request, *args, **kwargs):
        try:
            active_status = SubscriptionStatus.objects.get(subscription_status="Active")

            subscription = UserSubscription.objects.filter(
                user=request.user,
                status=active_status
            ).first()

            if subscription:
                # Check expiry
                if subscription.expires_at and subscription.expires_at < timezone.now():

                    if subscription.wallet_enabled:

                        status = SubscriptionStatus.objects.filter(subscription_status="Expired").first()
                        subscription.wallet_enabled = False
                        subscription.status = status
                        subscription.save()

                    messages.info(request, 'Your subscription has expired. Please renew.')
                    return redirect('sub:plans')

                return func(request, *args, **kwargs)

            if request.user.is_staff:
                return func(request, *args, **kwargs)

            messages.info(request, 'You need an active subscription to access this feature.')
            return redirect('sub:plans')

        except SubscriptionStatus.DoesNotExist:
            messages.info(request, 'Subscription configuration error.')
            return redirect('auth:login')

        except ObjectDoesNotExist:
            messages.info(request, 'No active subscription found')
            return redirect('sub:plans')

    return wrapper_func

def has_subscription_enabled(func):
    def wrapper_func(request, *args, **kwargs):
        try:
            active_status = SubscriptionStatus.objects.get(subscription_status="Active")

            subscription = UserSubscription.objects.filter(
                user=request.user,
                status=active_status
            ).first()

            if subscription:

                if subscription.wallet_enabled:
                    messages.info(request, 'You have an active subscription.')
                    return redirect('user:dashboard')
                return func(request, *args, **kwargs)

            if request.user.is_staff:
                return func(request, *args, **kwargs)

            messages.info(request, 'You need an active subscription to access this feature.')
            return redirect('sub:plans')

        except SubscriptionStatus.DoesNotExist:
            messages.info(request, 'Subscription configuration error.')
            return redirect('auth:login')

        except ObjectDoesNotExist:
            messages.info(request, 'No active subscription found')
            return redirect('sub:plans')

    return wrapper_func

def email_verified(func):

    def wrapper_func(request, *args, **kwargs):
        if request.user.is_authenticated:
            user = request.user

            # Check if user email is verified
            if not user.is_verified:
                messages.info(request, 'You need to verify your email address!')
                return redirect('auth:reverify_email')

            # All checks passed, proceed to the view
            return func(request, *args, **kwargs)

        return redirect('auth:login')

    return wrapper_func

def has_pending_subscription(func):
    def wrapper_func(request, *args, **kwargs):

        if not request.user.is_authenticated:
            return redirect('auth:login')

        # Get pending status safely
        pending_status = SubscriptionStatus.objects.filter(
            subscription_status="Pending"
        ).first()

        if not pending_status:
            messages.error(request, 'Subscription configuration error.')
            return redirect('auth:login')

        # Check if user already has a pending subscription
        pending_subscription = UserSubscription.objects.filter(
            user=request.user,
            status=pending_status
        ).exists()

        if pending_subscription:
            messages.info(
                request,
                'You already have a pending payment. Please wait for confirmation or check your history.'
            )
            return redirect('sub:subscription_history')

        return func(request, *args, **kwargs)

    return wrapper_func

def has_binded_wallet(func):
    def wrapper_func(request, *args, **kwargs):

        if not request.user.is_authenticated:
            return redirect('auth:login')

        user_wallet = UserWithdrawalAddress.objects.filter(
            user=request.user)

        if not user_wallet:
            messages.error(request, 'You have to bind a Withdrawal Addresses.')
            return redirect('user:wallet_details')

        return func(request, *args, **kwargs)

    return wrapper_func
