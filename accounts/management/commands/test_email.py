from django.conf import settings
from django.core.mail import send_mail
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Send one test email and print the exact reason if it fails. Usage: manage.py test_email you@example.com"

    def add_arguments(self, parser):
        parser.add_argument('to')

    def handle(self, *args, to, **options):
        backend = settings.EMAIL_BACKEND.rsplit('.', 2)[-2]
        self.stdout.write(f'Backend: {backend}   From: {settings.DEFAULT_FROM_EMAIL}   Key set: {bool(getattr(settings, "BREVO_API_KEY", ""))}')
        if not getattr(settings, 'BREVO_API_KEY', ''):
            self.stdout.write(self.style.WARNING('BREVO_API_KEY is empty, so emails only print here and are not sent.'))
        try:
            send_mail('GreatKart test email', 'If you can read this, email works.', settings.DEFAULT_FROM_EMAIL, [to], fail_silently=False)
        except Exception as exc:
            hint = ''
            text = str(exc).lower()
            if '401' in text or 'unauthorized' in text or 'key' in text:
                hint = 'Hint: the Brevo API key looks wrong. Make a new v3 API key in Brevo.'
            elif 'sender' in text or '400' in text:
                hint = f'Hint: Brevo may not know the sender {settings.DEFAULT_FROM_EMAIL}. Verify it in Brevo under Senders.'
            elif 'proxy' in text or 'connection' in text or 'resolve' in text or 'timed out' in text or '403' in text:
                hint = 'Hint: this server cannot reach api.brevo.com (free PythonAnywhere blocks most sites). Set REQUIRE_EMAIL_VERIFICATION=0 or upgrade the plan.'
            raise CommandError(f'Email failed: {exc!r}\n{hint}')
        self.stdout.write(self.style.SUCCESS(f'Sent. Check the inbox of {to}.'))
