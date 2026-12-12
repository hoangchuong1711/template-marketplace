from django.test import TestCase, Client
from django.contrib.auth.models import Group
from django.core.cache import cache
from django.core.mail import send_mail
from django.test import SimpleTestCase, override_settings
import json
from urllib.error import HTTPError
from unittest.mock import patch
from .models import User


@override_settings(EMAIL_BACKEND='accounts.email_backend.BrevoEmailBackend', BREVO_API_KEY='test-key',
                   DEFAULT_FROM_EMAIL='FolioMarket <sender@example.test>')
class BrevoEmailTests(SimpleTestCase):
    def test_send_mail_submits_utf8_message_to_brevo(self):
        with patch('accounts.email_backend.urlopen') as post:
            post.return_value.__enter__.return_value.status = 201
            sent = send_mail('Chào mừng', 'Nội dung', None, ['buyer@example.test'])
        request = post.call_args.args[0]
        self.assertEqual(request.full_url, 'https://api.brevo.com/v3/smtp/email')
        self.assertEqual(request.get_method(), 'POST')
        self.assertEqual(request.get_header('Api-key'), 'test-key')
        self.assertEqual(json.loads(request.data), {
            'sender': {'name': 'FolioMarket', 'email': 'sender@example.test'},
            'subject': 'Chào mừng', 'textContent': 'Nội dung', 'to': [{'email': 'buyer@example.test'}],
        })
        self.assertEqual(sent, 1)

    def test_api_error_does_not_count_as_sent(self):
        error = HTTPError('https://api.brevo.com/v3/smtp/email', 403, 'Forbidden', {}, None)
        with patch('accounts.email_backend.urlopen', side_effect=error):
            self.assertEqual(send_mail('Test', 'Body', None, ['buyer@example.test'], fail_silently=True), 0)
            with self.assertRaises(HTTPError):
                send_mail('Test', 'Body', None, ['buyer@example.test'])


class AccountTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_registration_hashes_password_and_ignores_privileges(self):
        with patch('accounts.views.send_mail') as send_mail:
            with self.captureOnCommitCallbacks(execute=True):
                response = self.client.post('/accounts/register/', {'email': 'new@example.test', 'password1': 'Long-demo-pass-2026',
                    'password2': 'Long-demo-pass-2026', 'is_staff': 'true', 'groups': 'Tác giả'})
        self.assertEqual(response.status_code, 302)
        user = User.objects.get(email='new@example.test')
        self.assertTrue(user.check_password('Long-demo-pass-2026'))
        self.assertFalse(user.is_staff)
        self.assertFalse(user.groups.exists())
        self.assertEqual(send_mail.call_args.kwargs['recipient_list'], ['new@example.test'])

    def test_welcome_email_failure_does_not_cancel_registration(self):
        with patch('accounts.views.send_mail', side_effect=OSError('SMTP unavailable')):
            with self.captureOnCommitCallbacks(execute=True):
                response = self.client.post('/accounts/register/', {'email': 'new@example.test', 'password1': 'Long-demo-pass-2026',
                    'password2': 'Long-demo-pass-2026'})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(User.objects.filter(email='new@example.test').exists())
        self.assertIn('_auth_user_id', self.client.session)

    def test_duplicate_email_case_insensitive(self):
        User.objects.create_user(username='one', email='one@example.test', password='demo-password')
        response = self.client.post('/accounts/register/', {'email': 'ONE@example.test', 'password1': 'Long-demo-pass-2026', 'password2': 'Long-demo-pass-2026'})
        self.assertContains(response, 'Email này đã được sử dụng')
        self.assertEqual(User.objects.count(), 1)

    def test_login_logout_and_external_redirect(self):
        User.objects.create_user(username='one@example.test', email='one@example.test', password='Long-demo-pass-2026')
        response = self.client.post('/accounts/login/?next=https://evil.example/', {'username': 'ONE@example.test', 'password': 'Long-demo-pass-2026'})
        self.assertRedirects(response, '/library/', fetch_redirect_response=False)
        self.assertEqual(self.client.get('/accounts/logout/').status_code, 405)
        self.assertEqual(self.client.post('/accounts/logout/').status_code, 302)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_login_throttle(self):
        for _ in range(10):
            self.client.post('/accounts/login/', {'username': 'no@example.test', 'password': 'wrong'})
        self.assertEqual(self.client.post('/accounts/login/', {}).status_code, 429)

    def test_csrf_required(self):
        client = Client(enforce_csrf_checks=True)
        self.assertEqual(client.post('/accounts/register/', {}).status_code, 403)

    def test_email_login_is_independent_of_internal_username(self):
        User.objects.create_user(username='internal-name', email='separate@example.test', password='Long-demo-pass-2026')
        response = self.client.post('/accounts/login/', {'username': 'separate@example.test', 'password': 'Long-demo-pass-2026'})
        self.assertRedirects(response, '/library/', fetch_redirect_response=False)

    def test_role_endpoints(self):
        user = User.objects.create_user(username='buyer', email='buyer@example.test')
        self.client.force_login(user)
        for url in ['/author/products/', '/author/sales/', '/affiliate/', '/admin/dashboard/', '/admin/dashboard/data/']:
            self.assertEqual(self.client.get(url).status_code, 403, url)
