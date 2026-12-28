from unittest import mock

from django.core import mail
from django.test import TestCase
from django.urls import reverse

from accounts.models import Account, UserProfile

REG = {'first_name': 'Asha', 'last_name': 'Rao', 'phone_number': '9999999999', 'email': 'asha@example.com',
       'password': 'pass12345', 'confirm_password': 'pass12345'}


def active_user(email='u@example.com', password='pass12345', username=None):
    u = Account.objects.create_user(first_name='U', last_name='V', username=username or email.split('@')[0], email=email, password=password)
    u.is_active = True
    u.save()
    return u


class RegisterTests(TestCase):
    def test_register_sends_email_and_user_waits_for_activation(self):
        r = self.client.post(reverse('register'), REG)
        self.assertEqual(r.status_code, 302)
        self.assertIn('command=verification', r['Location'])
        u = Account.objects.get(email='asha@example.com')
        self.assertFalse(u.is_active)
        self.assertTrue(UserProfile.objects.filter(user=u).exists())
        self.assertEqual(len(mail.outbox), 1)

    def test_same_name_different_domain_does_not_crash(self):
        self.client.post(reverse('register'), REG)
        r = self.client.post(reverse('register'), dict(REG, email='asha@other.com'))
        self.assertEqual(r.status_code, 302)
        self.assertEqual(Account.objects.count(), 2)

    def test_email_failure_shows_message_and_allows_retry(self):
        with mock.patch('accounts.views.EmailMessage.send', side_effect=RuntimeError('boom')):
            r = self.client.post(reverse('register'), REG, follow=True)
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'could not send the verification email')
        self.assertFalse(Account.objects.filter(email='asha@example.com').exists())
        self.assertEqual(self.client.post(reverse('register'), REG).status_code, 302)

    def test_verification_can_be_switched_off(self):
        with self.settings(REQUIRE_EMAIL_VERIFICATION=False):
            self.client.post(reverse('register'), REG)
        self.assertTrue(Account.objects.get(email='asha@example.com').is_active)
        self.assertTrue(self.client.login(email='asha@example.com', password='pass12345'))

    def test_password_mismatch_shows_form_again(self):
        r = self.client.post(reverse('register'), dict(REG, confirm_password='nope'))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'Password does not match')


class LoginTests(TestCase):
    def setUp(self):
        self.user = active_user()

    def login(self, **extra):
        return self.client.post(reverse('login'), {'email': 'u@example.com', 'password': 'pass12345'}, **extra)

    def test_login_goes_to_dashboard(self):
        r = self.login()
        self.assertRedirects(r, reverse('dashboard'), fetch_redirect_response=False)

    def test_referer_with_unrelated_query_does_not_crash(self):
        r = self.login(HTTP_REFERER='http://testserver/accounts/login/?command=verification&email=a%40b.co')
        self.assertRedirects(r, reverse('dashboard'), fetch_redirect_response=False)

    def test_next_from_referer_and_form(self):
        r = self.login(HTTP_REFERER='http://testserver/accounts/login/?next=/cart/checkout/')
        self.assertEqual(r['Location'], '/cart/checkout/')
        self.client.logout()
        r = self.client.post(reverse('login'), {'email': 'u@example.com', 'password': 'pass12345', 'next': '/store/wishlist/'})
        self.assertEqual(r['Location'], '/store/wishlist/')

    def test_next_to_other_site_is_ignored(self):
        r = self.client.post(reverse('login'), {'email': 'u@example.com', 'password': 'pass12345', 'next': 'https://evil.example/'})
        self.assertRedirects(r, reverse('dashboard'), fetch_redirect_response=False)

    def test_wrong_password_and_missing_fields(self):
        r = self.client.post(reverse('login'), {'email': 'u@example.com', 'password': 'bad'}, follow=True)
        self.assertContains(r, 'Invalid login credentials')
        self.assertEqual(self.client.post(reverse('login'), {}).status_code, 302)

    def test_unverified_user_gets_clear_message(self):
        u = Account.objects.create_user(first_name='N', last_name='V', username='n', email='n@example.com', password='pass12345')
        r = self.client.post(reverse('login'), {'email': 'n@example.com', 'password': 'pass12345'}, follow=True)
        self.assertContains(r, 'verify your email first')

    def test_dashboard_works_without_profile_row(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse('dashboard')).status_code, 200)
        self.assertEqual(self.client.get(reverse('edit_profile')).status_code, 200)

    def test_login_required_pages_redirect_to_login(self):
        for name in ['dashboard', 'my_orders', 'edit_profile', 'change_password']:
            r = self.client.get(reverse(name))
            self.assertEqual(r.status_code, 302, name)
            self.assertIn(reverse('login'), r['Location'])


class PasswordTests(TestCase):
    def test_forgot_password_unknown_and_known_email(self):
        active_user()
        r = self.client.post(reverse('forgotPassword'), {'email': 'nobody@example.com'}, follow=True)
        self.assertContains(r, 'Account does not exist')
        self.client.post(reverse('forgotPassword'), {'email': 'u@example.com'})
        self.assertEqual(len(mail.outbox), 1)

    def test_reset_without_session_does_not_crash(self):
        r = self.client.post(reverse('resetPassword'), {'password': 'x12345678', 'confirm_password': 'x12345678'})
        self.assertEqual(r.status_code, 302)

    def test_change_password(self):
        u = active_user()
        self.client.force_login(u)
        self.client.post(reverse('change_password'), {'current_password': 'pass12345', 'new_password': 'new12345', 'confirm_password': 'new12345'})
        u.refresh_from_db()
        self.assertTrue(u.check_password('new12345'))


class OrderDetailAccessTests(TestCase):
    def test_other_users_order_is_404(self):
        from category.models import Category
        from staff.tests import make_order
        from store.tests import make_product
        owner, other = active_user('o@example.com'), active_user('x@example.com')
        product = make_product('Tee', 999, Category.objects.create(category_name='T', slug='t'))
        order, _ = make_order(owner, product)
        self.client.force_login(other)
        self.assertEqual(self.client.get(reverse('order_detail', args=[order.order_number])).status_code, 404)
        self.client.force_login(owner)
        self.assertEqual(self.client.get(reverse('order_detail', args=[order.order_number])).status_code, 200)


class EmailSetupTests(TestCase):
    def test_test_email_command_sends(self):
        from django.core.management import call_command
        call_command('test_email', 'me@example.com', stdout=mock.MagicMock())
        self.assertEqual(len(mail.outbox), 1)

    def test_test_email_command_reports_failure(self):
        from django.core.management import call_command
        from django.core.management.base import CommandError
        with mock.patch('accounts.management.commands.test_email.send_mail', side_effect=RuntimeError('401 Unauthorized')):
            with self.assertRaises(CommandError) as cm:
                call_command('test_email', 'me@example.com', stdout=mock.MagicMock())
        self.assertIn('API key', str(cm.exception))

    def test_activation_link_uses_http_scheme_of_request(self):
        self.client.post(reverse('register'), REG)
        self.assertIn('http://testserver/accounts/activate/', mail.outbox[0].body)


class AdminAccessTests(TestCase):
    def test_make_admin_then_sign_in_to_django_admin_and_staff_console(self):
        from django.core.management import call_command
        with mock.patch('accounts.management.commands.make_admin.getpass', return_value='Secret12345'):
            call_command('make_admin', 'boss@example.com', stdout=mock.MagicMock())
        r = self.client.post('/securelogin/login/?next=/securelogin/', {'username': 'boss@example.com', 'password': 'Secret12345'})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(self.client.get('/securelogin/').status_code, 200)
        self.client.logout()
        r = self.client.post(reverse('staff_login'), {'email': 'boss@example.com', 'password': 'Secret12345'})
        self.assertEqual(r.status_code, 302)

    def test_make_admin_repairs_flags_and_keeps_password(self):
        from django.core.management import call_command
        u = Account.objects.create_user(first_name='A', last_name='B', username='old', email='old@example.com', password='Keep12345')
        call_command('make_admin', 'old@example.com', '--keep-password', stdout=mock.MagicMock())
        u.refresh_from_db()
        self.assertTrue(u.is_active and u.is_staff and u.is_admin and u.is_superadmin)
        self.assertTrue(u.check_password('Keep12345'))

    def test_gmail_settings_pick_smtp_backend(self):
        import importlib, os
        from greatkart import settings as st
        with mock.patch.dict(os.environ, {'EMAIL_HOST_USER': 'me@gmail.com', 'EMAIL_HOST_PASSWORD': 'apppass'}):
            importlib.reload(st)
            self.assertIn('smtp', st.EMAIL_BACKEND)
            self.assertEqual(st.DEFAULT_FROM_EMAIL, 'me@gmail.com')
        importlib.reload(st)
