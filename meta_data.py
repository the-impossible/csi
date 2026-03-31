import os
import django

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'csi.settings')
django.setup()

from csi_subscription.models import BillingCycle, Feature, SubscriptionStatus
from csi_user.models import *
from csi_auth.models import *
from csi_trx.models import *

# Create Transaction Type
trx_types = ['Credit', 'Debit']
[TransactionType.objects.get_or_create(transaction_type=trx_type) for trx_type in trx_types]

# Create Transaction status
trx_status = ['Pending', 'Completed', 'Failed']
[TransactionStatus.objects.get_or_create(transaction_status=status) for status in trx_status]

# Create Transaction Method
trx_method = ['Bank Transfer', 'Cheque Deposit', 'Crypto Deposit', 'Internal Transfer', 'Other']
[TransactionMethod.objects.get_or_create(method=method) for method in trx_method]

# Create Transaction Type
binding_charges = [
    {
        'amount': '50',
        'crypto_type': CryptoType.objects.get_or_create(crypto_type='ETH', crypto_network='ERC20')[0],
    },
    {
        'amount': '20',
        'crypto_type': CryptoType.objects.get_or_create(crypto_type='USDT', crypto_network='TRC20')[0],
    },
    {
        'amount': '100',
        'crypto_type': CryptoType.objects.get_or_create(crypto_type='BTC', crypto_network='BTC')[0],
    },
]

[WalletBindingCharges.objects.get_or_create(**cyp_type) for cyp_type in binding_charges]

# Account Manager
manager_details = [
    {
        'first_name': 'Michael',
        'last_name': 'Wood',
        'phone': '+1 (936) 222-7333',
        'email': 'info@csisafetybillfold.com',
    },
]

[AccountManagerInfo.objects.get_or_create(**detail) for detail in manager_details]

# Crypto wallet details
wallet_details = [
    {
        'crypto_type': 'XRP',
        'crypto_network': 'XRP',
        'crypto_address': 'rGYjuBaZsz7e4vnCKYfeCt4PVhCNGMmdzg',
    },
    {
        'crypto_type': 'SOLANA',
        'crypto_network': 'SOL',
        'crypto_address': '8mFXkdHiM8HkAknvUnBEtfPb9sP8oebrb9PSzdMUudjf',
    },
    {
        'crypto_type': 'BTC',
        'crypto_network': 'BTC',
        'crypto_address': 'bc1q3nmfe0r0gvu0hx59sn4d2uhvrgyuhdzhuyvvfr',
    },
]

[CryptoWalletDetail.objects.get_or_create(**detail) for detail in wallet_details]

# Client wallet details
wallet_details = [
    {
        'crypto_type': 'ETH',
        'crypto_network': 'Ethereum (ERC20)',
        'crypto_address': '0x6c676fceb862d29b5c31807031acaebb3a8bb80a',
    },
    {
        'crypto_type': 'BNB',
        'crypto_network': 'BSC',
        'crypto_address': '0x6c676fceb862d29b5c31807031acaebb3a8bb80a',
    },
    {
        'crypto_type': 'BTC',
        'crypto_network': 'BTC',
        'crypto_address': 'bc1qz7dkzcqj9sa4ddg4g75dm2zsr5ljee3ssn2x2k',
    },
]

[ClientWalletDetail.objects.get_or_create(**detail) for detail in wallet_details]

# Create Subscription status
sub_status = ['Pending', 'Active', 'Expired', 'Failed']
[SubscriptionStatus.objects.get_or_create(subscription_status=status) for status in sub_status]

billing_cycles = [
    {
        'cycle_title': '7 Working Days',
        'duration_days': 7,
    },
    {
        'cycle_title': '14 Working Days',
        'duration_days': 14,
    },
]

[BillingCycle.objects.get_or_create(**cycle) for cycle in billing_cycles]

features = [
    "Secure Wallet Address Generation",
    "Recovered Asset Monitoring Dashboard",
    "Institutional-Grade Asset Storage",
    "Verified Withdrawal Processing",
    "Advanced Transaction Tracking",
    "Secure Receiving Address Linking",
    "Fraud Protection Protocols",
    "Encrypted Data Protection",
    "Dedicated Support Assistance",
]

[Feature.objects.get_or_create(feature_title=feature) for feature in features]
