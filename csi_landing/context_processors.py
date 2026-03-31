from django.conf import settings
from django.core.exceptions import ValidationError
from csi_landing.models import *
from csi_user.models import AccountManagerInfo, TransactionPin

def global_context(request):
    context = {}

    context['app_name'] = settings.APP_NAME
    try:
        context['tPin'] = TransactionPin.objects.filter(user=request.user).exists()
    except ValidationError:
        pass

    company = AccountManagerInfo.objects.all().first()
    context['company_email'] = company.email
    context['company_phone'] = company.phone

    return context
