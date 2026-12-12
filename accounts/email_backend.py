import json
from email.utils import parseaddr
from urllib.request import Request, urlopen

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.core.mail.backends.base import BaseEmailBackend


class BrevoEmailBackend(BaseEmailBackend):
    def send_messages(self, email_messages):
        sent = 0
        for message in email_messages or []:
            if not message.recipients():
                continue
            try:
                self.send_message(message)
            except (OSError, ImproperlyConfigured):
                if not self.fail_silently:
                    raise
            else:
                sent += 1
        return sent

    def send_message(self, message):
        if not settings.BREVO_API_KEY:
            raise ImproperlyConfigured('Thiếu BREVO_API_KEY.')
        sender_name, sender_email = parseaddr(message.from_email)
        sender = {'email': sender_email}
        if sender_name:
            sender['name'] = sender_name
        payload = {'sender': sender, 'subject': message.subject, 'textContent': message.body}
        for addresses, field in ((message.to, 'to'), (message.cc, 'cc'), (message.bcc, 'bcc')):
            if addresses:
                payload[field] = []
                for address in addresses:
                    name, email = parseaddr(address)
                    recipient = {'email': email}
                    if name:
                        recipient['name'] = name
                    payload[field].append(recipient)

        request = Request('https://api.brevo.com/v3/smtp/email', method='POST',
            data=json.dumps(payload).encode('utf-8'),
            headers={'Content-Type': 'application/json', 'api-key': settings.BREVO_API_KEY})
        with urlopen(request, timeout=settings.EMAIL_TIMEOUT) as response:
            if response.status != 201:
                raise OSError(f'Brevo trả HTTP {response.status}.')
