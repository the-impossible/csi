# Django imports
from django.contrib import admin

# My app imports
from csi_trx.models import *

# Register your models here.
admin.site.register(TransactionType)
admin.site.register(TransactionStatus)
admin.site.register(CryptoWalletDetail)
admin.site.register(Balance)

admin.site.register(CryptoDeposit)

admin.site.register(ClientWalletDetail)
admin.site.register(WalletBindingCharges)
admin.site.register(CryptoType)
admin.site.register(UserWithdrawalAddress)
admin.site.register(WithdrawalLimit)
admin.site.register(Withdrawal)