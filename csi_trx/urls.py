# My Django imports
from django.urls import path, include

app_name = 'trx'

# My App imports
from csi_trx.views import *

# URL patterns for the csi_users app
urlpatterns = [
    path('wallet_binding_deposit', WalletBindingDepositView.as_view(), name="wallet_binding_deposit"),
    path('complete_wallet_binding_deposit', WalletBindingCompleteDepositView.as_view(), name="complete_wallet_binding_deposit"),

    path('wallet_withdrawal', WalletWithdrawalView.as_view(), name="wallet_withdrawal"),
    path('confirm_wallet_withdrawal', ConfirmWalletWithdrawView.as_view(), name="confirm_wallet_withdrawal"),

    path('wallet_deposit', CryptoDepositView.as_view(), name="wallet_deposit"),
    path('complete_crypto_deposit', CompleteCryptoDepositView.as_view(), name="complete_crypto_deposit"),

    path('deposit_history', DepositHistoryPage.as_view(), name="deposit_history"),
    path('withdrawal_history', WithdrawalHistoryPage.as_view(), name="withdrawal_history"),
]