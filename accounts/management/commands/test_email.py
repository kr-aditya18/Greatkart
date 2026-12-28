from django.conf import settings
from django.core.mail import send_mail
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Send one test email and print the exact reason if it fails. Usage: manage.py test_email you@example.com"

    def add_arguments(self, parser):
        parser.add_argument('to')

    def handle(self, *args, to, **options):
        backend = settings.EMAIL_BACKEND.rsplit('.', 2)[-2]
        self.stdout.write(f'Backend: {backend}   From: {settings.DEFAULT_FROM_EMAIL}')
        if 'console' in settings.EMAIL_BACKEND:
            self.stdout.write(self.style.WARNING('No email service is set up (no BREVO_API_KEY and no Gmail details), so emails only print in the log and are NOT sent.'))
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
