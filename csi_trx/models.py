from django.db import models
from django.conf import settings
from decimal import Decimal
from django.db.models import Sum
import uuid

# My app imports
from csi_auth.models import User
from csi_user.models import *

# Create your models here.
def generate_transaction_reference():
    # Generate a random UUID
    while True:
        unique_id = uuid.uuid4().hex[:16].upper()
        if not Transaction.objects.filter(trx_reference=str(unique_id)).exists():
            return str(unique_id)

def get_pending_status():
    object, _ = TransactionStatus.objects.get_or_create(transaction_status="Pending")
    return object.pk

class TransactionType(models.Model):

    transaction_type = models.CharField(max_length=20, unique=True)

    def __str__(self):
        return self.transaction_type

    class Meta:
        db_table = 'Transaction Type'
        verbose_name_plural = 'Transaction Type'

class TransactionStatus(models.Model):

    transaction_status = models.CharField(max_length=20, unique=True)

    def __str__(self):
        return self.transaction_status

    class Meta:
        db_table = 'Transaction Status'
        verbose_name_plural = 'Transaction Status'


class TransactionMethod(models.Model):

    method = models.CharField(max_length=20, unique=True)

    def __str__(self):
        return self.method

    class Meta:
        db_table = 'Transaction Method'
        verbose_name_plural = 'Transaction Method'


class CryptoType(models.Model):

    crypto_type = models.CharField(max_length=30, unique=True)
    crypto_network = models.CharField(max_length=100)

    def __str__(self):
        return f"{self.crypto_type} - {self.crypto_network}"

    class Meta:
        verbose_name_plural = 'Crypto Type'

class WalletBindingCharges(models.Model):

    amount = models.DecimalField(max_digits=10, decimal_places=2)
    crypto_type = models.ForeignKey(CryptoType, on_delete=models.CASCADE, related_name="wallet_type")

    def __str__(self):
        return f"{self.crypto_type} Binding Fee - {self.amount}"

    class Meta:
        verbose_name_plural = "Wallet Binding Charges"

class CryptoWalletDetail(models.Model):

    crypto_type = models.CharField(max_length=30)
    crypto_network = models.CharField(max_length=100)
    crypto_address = models.CharField(max_length=100)

    def __str__(self):
        return f'{self.crypto_type} - {self.crypto_network}'

    class Meta:
        db_table = 'Crypto Wallet Detail'
        verbose_name_plural = 'Crypto Wallet Detail'

class ClientWalletDetail(models.Model):

    crypto_type = models.CharField(max_length=30)
    crypto_network = models.CharField(max_length=100)
    crypto_address = models.CharField(max_length=100)

    def __str__(self):
        return f'{self.crypto_type} - {self.crypto_network}'

    class Meta:
        db_table = 'Client Wallet Detail'
        verbose_name_plural = 'Client Wallet Detail'

class UserWithdrawalAddress(models.Model):

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    crypto_type = models.ForeignKey(CryptoType, on_delete=models.CASCADE, related_name="user_wallet_type")
    withdrawal_address = models.CharField(max_length=255)
    binding_fee = models.ForeignKey(WalletBindingCharges, on_delete=models.CASCADE, related_name="wallet_fee")
    is_active = models.BooleanField(default=False)
    status = models.ForeignKey(TransactionStatus, on_delete=models.CASCADE, related_name="binding_status")
    trx_reference = models.CharField(max_length=255, blank=True, null=True)
    payment_proof = models.ImageField(upload_to="uploads/binding/", blank=True, null=True)

    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user} - {self.crypto_type} Withdrawal"

    class Meta:
        verbose_name_plural = "User Withdrawal Addresses"
        unique_together = ('user', 'crypto_type', 'withdrawal_address')

class Balance(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='balance')
    amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)

    @property
    def decimal_amount(self):
        return Decimal(str(self.amount))

    def __str__(self):
        return f"{self.user.username} - Balance: {self.amount}"

    class Meta:
        db_table = 'Balance'
        verbose_name_plural = 'Balance'

class WithdrawalLimit(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='limit')
    amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)

    def __str__(self):
        return f"{self.user.username} - Limit: {self.amount}"

    class Meta:
        verbose_name_plural = 'Withdrawal Limit'

class Withdrawal(models.Model):

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='withdrawals')
    amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    withdrawal_wallet = models.ForeignKey(UserWithdrawalAddress, on_delete=models.CASCADE, related_name="withdrawal_wallet")

    withdrawal_fee = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    withdrawal_fee_wallet = models.ForeignKey(to=CryptoWalletDetail, on_delete=models.CASCADE, blank=True, null=True, related_name='fee_wallet')

    trx_reference = models.CharField(max_length=255, blank=True)

    status = models.ForeignKey(TransactionStatus, on_delete=models.CASCADE, related_name="withdrawal_status", blank=True, null=True)
    payment_proof = models.ImageField(upload_to="uploads/withdraw/", blank=True, null=True)

    timestamp = models.DateTimeField(auto_now_add=True)

    @classmethod
    def total_withdrawed_amount(cls):
        return cls.objects.aggregate(total=Sum('amount'))['total'] or 0

    @classmethod
    def failed_transactions(cls):
        failed_trxs = TransactionStatus.objects.filter(transaction_status='Failed').first()
        return cls.objects.filter(status=failed_trxs).count() or 0

    def __str__(self):
        return f"{self.user.username} - {self.status} - {self.amount}"

    class Meta:
        verbose_name_plural = 'Withdrawals'

class CryptoDeposit(models.Model):

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='user_crypto')
    trx_reference = models.CharField(max_length=255, blank=True)
    user_wallet = models.ForeignKey(to="ClientWalletDetail", on_delete=models.CASCADE, blank=True, null=True, related_name='trx_details')
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    transaction_image = models.ImageField(upload_to='uploads/crypto/', null=True, blank=True)
    trx_status = models.ForeignKey(to="TransactionStatus", on_delete=models.SET_NULL, blank=True, null=True, default=get_pending_status, related_name='crypo_trx_status')
    timestamp = models.DateTimeField(auto_now_add=True)

    @classmethod
    def total_deposit_amount(cls):
        return cls.objects.aggregate(total=Sum('amount'))['total'] or 0

    def __str__(self):
        return f"{self.user.username} - Crypto Deposit - {self.amount}"

