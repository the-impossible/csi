from django.conf import settings
from django.core.exceptions import ValidationError
from csi_user.models import *

def global_context(request):

    context = {}

    context['support_details'] = AccountManagerInfo.objects.all().first()

    return context
