import uuid

from django.db import models

from csi_auth.models import User
from csi_trx.models import CryptoWalletDetail, TransactionStatus

# Create your models here.
class SubscriptionStatus(models.Model):

    subscription_status = models.CharField(max_length=20, unique=True)

    def __str__(self):
        return self.subscription_status

    class Meta:
        verbose_name_plural = 'Subscription Status'

class Feature(models.Model):
    feature_title = models.CharField(max_length=150)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.feature_title

class BillingCycle(models.Model):
    cycle_title = models.CharField(max_length=150)
    duration_days = models.IntegerField(default=7)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.cycle_title

class SubscriptionPlan(models.Model):
    name = models.CharField(max_length=100)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    billing_cycle = models.ForeignKey(BillingCycle, on_delete=models.CASCADE, related_name="plans")

    description = models.TextField(blank=True)
    features = models.ManyToManyField(Feature, related_name="plans")
    withdrawal_limit = models.DecimalField(max_digits=12, decimal_places=2,default=20000)
    is_active = models.BooleanField(default=True)
    is_popular = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} | {self.is_active}"

class UserSubscription(models.Model):

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="user_subs")
    plan = models.ForeignKey(SubscriptionPlan, on_delete=models.SET_NULL, null=True)
    status = models.ForeignKey(SubscriptionStatus, on_delete=models.CASCADE, related_name="user_status")
    wallet_enabled = models.BooleanField(default=False)

    started_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user} - {self.plan}"

class SubscriptionPayment(models.Model):

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="sub_payment")
    subscription = models.ForeignKey(UserSubscription, on_delete=models.CASCADE, related_name="payments")
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.ForeignKey(TransactionStatus, on_delete=models.CASCADE, related_name="sub_payment_status")

    trx_reference = models.CharField(max_length=255, blank=True)

    wallet_type = models.ForeignKey(to=CryptoWalletDetail, on_delete=models.CASCADE, blank=True, null=True, related_name='sub_details')

    transaction_image = models.ImageField(upload_to='uploads/crypto/', null=True, blank=True)

    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user} - {self.status}"
