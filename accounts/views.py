from django.shortcuts import render, redirect, get_object_or_404
from .forms import RegistrationForm, UserForm, UserProfileForm
from .models import Account, UserProfile
from orders.models import Order, OrderProduct
from django.contrib import messages, auth
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse

# Verification email
from django.contrib.sites.shortcuts import get_current_site
from django.template.loader import render_to_string
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import EmailMessage

from carts.views import _cart_id
from carts.models import Cart, CartItem
import logging
from django.http import Http404
from django.conf import settings
from django.db import transaction
from django.utils.http import url_has_allowed_host_and_scheme

logger = logging.getLogger(__name__)


def _unique_username(email):
    """Username is unique, so a@x.com and a@y.com must not collide."""
    base = (email.split('@')[0] or 'user')[:40]
    name, n = base, 1
    while Account.objects.filter(username=name).exists():
        n += 1
        name = f'{base}{n}'
    return name


def _safe_next(request):
    """Where to go after login: ?next= (or the form's hidden next), only on this site."""
    nxt = request.POST.get('next') or request.GET.get('next') or ''
    if not nxt:
        ref = request.META.get('HTTP_REFERER', '')
        try:
            from urllib.parse import urlparse, parse_qs
            nxt = (parse_qs(urlparse(ref).query).get('next') or [''])[0]
        except Exception:
            nxt = ''
    if nxt and url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return nxt
    return ''


def register(request):
    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            first_name = form.cleaned_data['first_name']
            last_name = form.cleaned_data['last_name']
            phone_number = form.cleaned_data['phone_number']
            email = form.cleaned_data['email']
            password = form.cleaned_data['password']
            need_verify = getattr(settings, 'REQUIRE_EMAIL_VERIFICATION', True)

            with transaction.atomic():
                user = Account.objects.create_user(first_name=first_name, last_name=last_name, email=email,
                                                   username=_unique_username(email), password=password)
                user.phone_number = phone_number
                if not need_verify:
                    user.is_active = True
                user.save()
                UserProfile.objects.create(user=user, profile_picture='default/default-user.png')

            if not need_verify:
                messages.success(request, 'Your account is ready. Please sign in.')
                return redirect('login')

            # USER ACTIVATION
            try:
                current_site = get_current_site(request)
                message = render_to_string('accounts/account_verification_email.html', {
                    'user': user,
                    'domain': current_site,
                    'protocol': 'https' if request.is_secure() else 'http',
                    'uid': urlsafe_base64_encode(force_bytes(user.pk)),
                    'token': default_token_generator.make_token(user),
                })
                EmailMessage('Please activate your account', message, to=[email]).send()
            except Exception:
                logger.exception('Could not send the verification email to %s', email)
                user.delete()  # lets the person try again with the same email
                messages.error(request, 'We could not send the verification email right now. Please try again in a few minutes.')
                return redirect('register')
            from urllib.parse import quote
            return redirect('/accounts/login/?command=verification&email=' + quote(email))
    else:
        form = RegistrationForm()
    return render(request, 'accounts/register.html', {'form': form})


def login(request):
    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')

        user = auth.authenticate(email=email, password=password)

        if user is not None:
            try:
                cart = Cart.objects.get(cart_id=_cart_id(request))
                is_cart_item_exists = CartItem.objects.filter(cart=cart).exists()
                if is_cart_item_exists:
                    cart_item = CartItem.objects.filter(cart=cart)

                    # Getting the product variations by cart id
                    product_variation = []
                    for item in cart_item:
                        variation = item.variations.all()
                        product_variation.append(list(variation))

                    # Get the cart items from the user to access his product variations
                    cart_item = CartItem.objects.filter(user=user)
                    ex_var_list = []
                    id = []
                    for item in cart_item:
                        existing_variation = item.variations.all()
                        ex_var_list.append(list(existing_variation))
                        id.append(item.id)

                    # product_variation = [1, 2, 3, 4, 6]
                    # ex_var_list = [4, 6, 3, 5]

                    for pr in product_variation:
                        if pr in ex_var_list:
                            index = ex_var_list.index(pr)
                            item_id = id[index]
                            item = CartItem.objects.get(id=item_id)
                            item.quantity += 1
                            item.user = user
                            item.save()
                        else:
                            cart_item = CartItem.objects.filter(cart=cart)
                            for item in cart_item:
                                item.user = user
                                item.save()
            except:
                pass
            auth.login(request, user)
            messages.success(request, 'You are now logged in.')
            return redirect(_safe_next(request) or 'dashboard')
        else:
            pending = Account.objects.filter(email__iexact=email, is_active=False).first()
            if pending is not None and pending.check_password(password):
                messages.error(request, 'Please verify your email first. Check your inbox for the activation link.')
            else:
                messages.error(request, 'Invalid login credentials')
            return redirect('login')
    return render(request, 'accounts/login.html', {'next': request.GET.get('next', '')})


@login_required(login_url = 'login')
def logout(request):
    auth.logout(request)
    messages.success(request, 'You are logged out.')
    return redirect('login')


def activate(request, uidb64, token):
    try:
        uid = urlsafe_base64_decode(uidb64).decode()
        user = Account._default_manager.get(pk=uid)
    except(TypeError, ValueError, OverflowError, Account.DoesNotExist):
        user = None

    if user is not None and default_token_generator.check_token(user, token):
        user.is_active = True
        user.save()
        messages.success(request, 'Congratulations! Your account is activated.')
        return redirect('login')
    else:
        messages.error(request, 'Invalid activation link')
        return redirect('register')


@login_required(login_url = 'login')
def dashboard(request):
    orders = Order.objects.order_by('-created_at').filter(user_id=request.user.id, is_ordered=True)
    orders_count = orders.count()

    userprofile, _ = UserProfile.objects.get_or_create(user=request.user, defaults={'profile_picture': 'default/default-user.png'})
    context = {
        'orders_count': orders_count,
        'userprofile': userprofile,
    }
    return render(request, 'accounts/dashboard.html', context)


def forgotPassword(request):
    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        user = Account.objects.filter(email__iexact=email).first() if email else None
        if user is not None:

            # Reset password email
            current_site = get_current_site(request)
            mail_subject = 'Reset Your Password'
            message = render_to_string('accounts/reset_password_email.html', {
                'user': user,
                'domain': current_site,
                    'protocol': 'https' if request.is_secure() else 'http',
                'uid': urlsafe_base64_encode(force_bytes(user.pk)),
                'token': default_token_generator.make_token(user),
            })
            to_email = email
            try:
                EmailMessage(mail_subject, message, to=[to_email]).send()
            except Exception:
                logger.exception('Could not send the reset email to %s', to_email)
                messages.error(request, 'We could not send the email right now. Please try again in a few minutes.')
                return redirect('forgotPassword')

            messages.success(request, 'Password reset email has been sent to your email address.')
            return redirect('login')
        else:
            messages.error(request, 'Account does not exist!')
            return redirect('forgotPassword')
    return render(request, 'accounts/forgotPassword.html')


def resetpassword_validate(request, uidb64, token):
    try:
        uid = urlsafe_base64_decode(uidb64).decode()
        user = Account._default_manager.get(pk=uid)
    except(TypeError, ValueError, OverflowError, Account.DoesNotExist):
        user = None

    if user is not None and default_token_generator.check_token(user, token):
        request.session['uid'] = uid
        messages.success(request, 'Please reset your password')
        return redirect('resetPassword')
    else:
        messages.error(request, 'This link has been expired!')
        return redirect('login')


def resetPassword(request):
    if request.method == 'POST':
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')
        if not password:
            messages.error(request, 'Please enter a new password.')
            return redirect('resetPassword')

        if password == confirm_password:
            uid = request.session.get('uid')
            user = Account.objects.filter(pk=uid).first() if uid else None
            if user is None:
                messages.error(request, 'This reset link has expired. Please ask for a new one.')
                return redirect('forgotPassword')
            user.set_password(password)
            user.save()
            messages.success(request, 'Password reset successful')
            return redirect('login')
        else:
            messages.error(request, 'Password do not match!')
            return redirect('resetPassword')
    else:
        return render(request, 'accounts/resetPassword.html')


@login_required(login_url='login')
def my_orders(request):
    orders = Order.objects.filter(user=request.user, is_ordered=True).order_by('-created_at')
    context = {
        'orders': orders,
    }
    return render(request, 'accounts/my_orders.html', context)


@login_required(login_url='login')
def edit_profile(request):
    userprofile, _ = UserProfile.objects.get_or_create(user=request.user, defaults={'profile_picture': 'default/default-user.png'})
    if request.method == 'POST':
        user_form = UserForm(request.POST, instance=request.user)
        profile_form = UserProfileForm(request.POST, request.FILES, instance=userprofile)
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, 'Your profile has been updated.')
            return redirect('edit_profile')
    else:
        user_form = UserForm(instance=request.user)
        profile_form = UserProfileForm(instance=userprofile)
    context = {
        'user_form': user_form,
        'profile_form': profile_form,
        'userprofile': userprofile,
    }
    return render(request, 'accounts/edit_profile.html', context)


@login_required(login_url='login')
def change_password(request):
    if request.method == 'POST':
        current_password = request.POST.get('current_password', '')
        new_password = request.POST.get('new_password', '')
        confirm_password = request.POST.get('confirm_password', '')

        user = Account.objects.get(username__exact=request.user.username)

        if new_password == confirm_password:
            success = user.check_password(current_password)
            if success:
                user.set_password(new_password)
                user.save()
                # auth.logout(request)
                messages.success(request, 'Password updated successfully.')
                return redirect('change_password')
            else:
                messages.error(request, 'Please enter valid current password')
                return redirect('change_password')
        else:
            messages.error(request, 'Password does not match!')
            return redirect('change_password')
    return render(request, 'accounts/change_password.html')


@login_required(login_url='login')
def order_detail(request, order_id):
    order = Order.objects.filter(order_number=order_id, user=request.user, is_ordered=True).first()
    if order is None:
        raise Http404('Order not found')
    order_detail = OrderProduct.objects.filter(order=order)
    subtotal = 0
    for i in order_detail:
        subtotal += i.product_price * i.quantity

    context = {
        'order_detail': order_detail,
        'order': order,
        'subtotal': subtotal,
    }
    return render(request, 'accounts/order_detail.html', context)