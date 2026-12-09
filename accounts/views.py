from django.contrib.auth import login
from django.contrib.auth.views import LoginView
from django.core.cache import cache
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods
from analytics.models import AuditLog
from .forms import RegisterForm, LoginForm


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
        user = form.save()
        login(request, user)
        return redirect('library')
    return render(request, 'accounts/register.html', {'form': form, 'title': 'Tạo tài khoản'})
