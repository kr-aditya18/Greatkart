"""
Django settings for greatkart project
"""

from pathlib import Path
import os
from decouple import config

BASE_DIR = Path(__file__).resolve().parent.parent


# =========================
# CORE SECURITY
# =========================

SECRET_KEY = config("SECRET_KEY", default="unsafe-secret-key")
DEBUG = config("DEBUG", default=True, cast=bool)
ALLOWED_HOSTS = ["*"]


# =========================
# APPLICATIONS
# =========================

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",

    "anymail",                 # ✅ REQUIRED FOR BREVO

    "category",
    "accounts",
    "store",
    "carts",
    "orders",
    "coupons",
    "staff",

    "admin_honeypot",
]


# =========================
# MIDDLEWARE
# =========================

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",

    "django_session_timeout.middleware.SessionTimeoutMiddleware",
]

SESSION_EXPIRE_SECONDS = 3600
SESSION_EXPIRE_AFTER_LAST_ACTIVITY = True
SESSION_TIMEOUT_REDIRECT = "accounts/login"


# =========================
# URLS & TEMPLATES
# =========================

ROOT_URLCONF = "greatkart.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",

                "category.context_processors.menu_links",
                "carts.context_processors.counter",
                "store.context_processors.wishlist",
                "greatkart.context_processors.site",
            ],
        },
    },
]

WSGI_APPLICATION = "greatkart.wsgi.application"


# =========================
# DATABASE
# =========================

if os.environ.get("DB_NAME"):
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.environ.get("DB_NAME"),
            "USER": os.environ.get("DB_USER"),
            "PASSWORD": os.environ.get("DB_PASSWORD"),
            "HOST": os.environ.get("DB_HOST"),
            "PORT": os.environ.get("DB_PORT"),
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }


# =========================
# AUTH
# =========================

AUTH_USER_MODEL = "accounts.Account"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]


# =========================
# INTERNATIONALIZATION
# =========================

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True


# =========================
# STATIC & MEDIA
# =========================

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "static"
STATICFILES_DIRS = [BASE_DIR / "greatkart" / "static"]

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"


# =========================
# MESSAGES
# =========================

from django.contrib.messages import constants as messages

MESSAGE_TAGS = {
    messages.ERROR: "danger",
}
# EMAIL_HOST = config('EMAIL_HOST')
# EMAIL_PORT = config('EMAIL_PORT', cast=int)
# EMAIL_HOST_USER = config('EMAIL_HOST_USER')
# EMAIL_HOST_PASSWORD = config('EMAIL_HOST_PASSWORD')
# EMAIL_USE_TLS = config('EMAIL_USE_TLS', cast=bool)
# =========================
# EMAIL — BREVO 
# =========================

BREVO_API_KEY = config("BREVO_API_KEY", default="")
# Gmail SMTP works on free PythonAnywhere. Set both to use it (uses a Gmail "app password", not your login password).
EMAIL_HOST_USER = config("EMAIL_HOST_USER", default="")
EMAIL_HOST_PASSWORD = config("EMAIL_HOST_PASSWORD", default="")

if EMAIL_HOST_USER and EMAIL_HOST_PASSWORD:
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    EMAIL_HOST = "smtp.gmail.com"
    EMAIL_PORT = 587
    EMAIL_USE_TLS = True
    EMAIL_TIMEOUT = 15
elif BREVO_API_KEY:
    EMAIL_BACKEND = "anymail.backends.brevo.EmailBackend"
else:
    # No email set up: emails are only printed in the server log, NOT sent.
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

ANYMAIL = {
    "BREVO_API_KEY": BREVO_API_KEY,
    "REQUESTS_TIMEOUT": (5, 15),  # never let a slow email service hang the register page
}

# Must be a sender you have verified in Brevo (Senders, Domains and Dedicated IPs).
DEFAULT_FROM_EMAIL = config("DEFAULT_FROM_EMAIL", default=EMAIL_HOST_USER or "vermaadiitya13678@gmail.com")



# =========================
# DEFAULTS
# =========================

DEFAULT_AUTO_FIELD = "django.db.models.AutoField"
SECURE_CROSS_ORIGIN_OPENER_POLICY = "same-origin-allow-popups"


# =========================
# STORE SETTINGS
# =========================

SITE_NAME = "GreatKart"
CURRENCY_SYMBOL = "\u20b9"
# PayPal does not take Indian rupees, so the PayPal charge is converted to US dollars.
INR_PER_USD = float(os.environ.get("INR_PER_USD", "88"))
RETURN_WINDOW_DAYS = int(os.environ.get("RETURN_WINDOW_DAYS", "7"))
FREE_DELIVERY_ABOVE = int(os.environ.get("FREE_DELIVERY_ABOVE", "15000"))

# Set REQUIRE_EMAIL_VERIFICATION=0 if your host cannot send email (accounts are then active at once).
REQUIRE_EMAIL_VERIFICATION = os.environ.get("REQUIRE_EMAIL_VERIFICATION", "1") != "0"
# Show the "demo store, no real money" bar and PayPal sandbox warning. Set DEMO_MODE=0 when going live.
DEMO_MODE = os.environ.get("DEMO_MODE", "1") != "0"
