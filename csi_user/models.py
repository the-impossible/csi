from django.db import models
from django.conf import settings
from phonenumber_field.modelfields import PhoneNumberField
from datetime import date

# Create your models here.

class TransactionPin(models.Model):

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='trx_pin')
    pin = models.CharField(max_length=256, blank=True, null=True)

    def __str__(self):
        return f"{self.user}"

    class Meta:
        db_table = 'Transaction Pin'
        verbose_name_plural = 'Transaction Pin'

class AccountManagerInfo(models.Model):
    first_name = models.CharField(max_length=50, blank=True, null=True)
    last_name = models.CharField(max_length=50, blank=True, null=True)
    phone = models.CharField(max_length=50, blank=True, null=True)
    email = models.CharField(max_length=100, db_index=True, unique=True, verbose_name='email address', blank=True, null=True)
    pic = models.ImageField(default='img/user.png', null=True, blank=True, upload_to='uploads/profile/')

    def __str__(self):
        return f"{self.first_name} {self.last_name}"

    class Meta:
        db_table = 'Account Manager Info'
        verbose_name_plural = 'Account Manager Info'
