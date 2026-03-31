# My Django imports
from django.urls import path, include

app_name = 'adm'

# My App imports
from csi_admin.views import *

# URL patterns for the csi_landing app
urlpatterns = [
    path('manage_users', ManageUsersView.as_view(), name="manage_users"),
    path('manage_crypto_deposit', ManageCryptoDepositView.as_view(), name="manage_crypto_deposit"),
    path('manage_crypto_wallet', ManageCryptoWalletView.as_view(), name="manage_crypto_wallet"),
    path('manage_withdrawals', ManageWalletWithdrawalView.as_view(), name="manage_withdrawals"),
    path('manage_deposit', ManageWalletDepositView.as_view(), name="manage_deposit"),
]
