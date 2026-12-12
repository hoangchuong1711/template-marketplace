import logging

from django.conf import settings
from django.contrib.auth import login
from django.contrib.auth.views import LoginView
from django.core.cache import cache
from django.core.mail import send_mail
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods
from analytics.models import AuditLog
from .forms import RegisterForm, LoginForm

logger = logging.getLogger(__name__)


def send_welcome_email(email):
    try:
        send_mail(
            subject='Chào mừng bạn đến với FolioMarket',
            message='Chào mừng bạn đến với FolioMarket! Tài khoản của bạn đã được tạo thành công.',
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[email],
        )
    except Exception as error:
        # Email is optional; a delivery failure must not undo a created account.
        logger.warning('Không gửi được email chào mừng: %s', type(error).__name__)


class EmailLoginView(LoginView):
    template_name = 'accounts/login.html'
    authentication_form = LoginForm

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Đăng nhập'
        return context

    def post(self, request, *args, **kwargs):
        key = 'login:' + request.META.get('REMOTE_ADDR', '')
        count = cache.get(key, 0)
        if count >= 10:
            return HttpResponse('Bạn đã thử quá nhiều lần. Vui lòng thử lại sau 5 phút.', status=429)
        cache.set(key, count + 1, 300)
        return super().post(request, *args, **kwargs)

    def form_valid(self, form):
        cache.delete('login:' + self.request.META.get('REMOTE_ADDR', ''))
        response = super().form_valid(form)
        AuditLog.objects.create(actor=self.request.user, action='Đăng nhập', outcome='Thành công')
        return response

    def form_invalid(self, form):
        AuditLog.objects.create(action='Đăng nhập', outcome='Thất bại')
        return super().form_invalid(form)


@require_http_methods(['GET', 'POST'])
def register(request):
    form = RegisterForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            user = form.save()
            login(request, user)
            transaction.on_commit(lambda: send_welcome_email(user.email))
        return redirect('library')
    return render(request, 'accounts/register.html', {'form': form, 'title': 'Tạo tài khoản'})
