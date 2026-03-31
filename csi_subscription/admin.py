from django.contrib import admin
from csi_subscription.models import *

# Register your models here.
admin.site.register(SubscriptionStatus)
admin.site.register(Feature)
admin.site.register(BillingCycle)
admin.site.register(SubscriptionPlan)
admin.site.register(UserSubscription)
admin.site.register(SubscriptionPayment)