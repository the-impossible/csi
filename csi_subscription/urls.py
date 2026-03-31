# My Django imports
from django.urls import path, include

app_name = 'sub'

# My App imports
from csi_subscription.views import *

# URL patterns for the csi_landing app
urlpatterns = [
    path('plans', SubscriptionPageView.as_view(), name="plans"),
    path('subscription_history', SubscriptionHistoryView.as_view(), name="subscription_history"),
    path('subscription_deposit/<int:object_id>', SubscriptionDepositView.as_view(), name="subscription_deposit"),
    path('subscription_complete_deposit/<int:object_id>', SubscriptionCompleteDepositView.as_view(), name="subscription_complete_deposit"),
]
