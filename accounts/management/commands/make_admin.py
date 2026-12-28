from getpass import getpass

from django.core.management.base import BaseCommand, CommandError

from accounts.models import Account, UserProfile


class Command(BaseCommand):
    help = "Create or repair an admin account. You type the password yourself. Usage: manage.py make_admin you@example.com"

    def add_arguments(self, parser):
        parser.add_argument('email')
        parser.add_argument('--keep-password', action='store_true', help='Only fix the admin flags, keep the old password')

    def handle(self, *args, email, keep_password=False, **options):
        user = Account.objects.filter(email__iexact=email).first()
        password = None
        if not keep_password or user is None:
            password = getpass('New password (typing is hidden): ')
            if len(password) < 8 or password != getpass('Type it again: '):
                raise CommandError('Passwords did not match, or are shorter than 8 characters.')
        if user is None:
            base, n = email.split('@')[0][:40] or 'admin', 1
            name = base
            while Account.objects.filter(username=name).exists():
                n += 1
                name = f'{base}{n}'
            user = Account.objects.create_user(first_name='Admin', last_name='User', username=name, email=email, password=password)
            self.stdout.write('Created a new account.')
        elif password:
            user.set_password(password)
        user.is_active = user.is_staff = user.is_admin = user.is_superadmin = True
        user.save()
        UserProfile.objects.get_or_create(user=user, defaults={'profile_picture': 'default/default-user.png'})
        self.stdout.write(self.style.SUCCESS(f'{user.email} can now sign in at /securelogin/ and /staff/login/.'))
