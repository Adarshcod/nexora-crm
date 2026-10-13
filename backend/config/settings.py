from datetime import timedelta
from pathlib import Path

from decouple import Csv, config

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = config("SECRET_KEY")
DEBUG = config("DEBUG", default=False, cast=bool)
ALLOWED_HOSTS = config("ALLOWED_HOSTS", default="localhost", cast=Csv())

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "rest_framework_simplejwt.token_blacklist",
    "corsheaders",
    "django_filters",
    "django_celery_beat",
    "core",
    "accounts",
    "leads",
    "campaigns",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "core.middleware.RequestIDMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "core.middleware.AuditMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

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
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": config("DB_NAME", default="nexora_db"),
        "USER": config("DB_USER", default="nexora"),
        "PASSWORD": config("DB_PASSWORD", default=""),
        "HOST": config("DB_HOST", default="db"),
        "PORT": config("DB_PORT", default="5432"),
        "CONN_MAX_AGE": config("DB_CONN_MAX_AGE", default=60, cast=int),
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Kolkata"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"
PRIVATE_MEDIA_ROOT = BASE_DIR / "private_media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

AUTH_USER_MODEL = "accounts.User"

# --- REST Framework ---
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticated",
    ),
    "DEFAULT_THROTTLE_CLASSES": (
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ),
    "DEFAULT_THROTTLE_RATES": {
        "anon": "120/minute",
        "user": "600/minute",
    },
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 50,
}

# --- JWT ---
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=30),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "AUTH_HEADER_TYPES": ("Bearer",),
}

# --- CORS ---
CORS_ALLOW_ALL_ORIGINS = config("CORS_ALLOW_ALL", default=False, cast=bool)
CORS_ALLOWED_ORIGINS = config("CORS_ALLOWED_ORIGINS", default="", cast=Csv())

# --- Production security headers (active when DEBUG=False) ---
CSRF_TRUSTED_ORIGINS = config("CSRF_TRUSTED_ORIGINS", default="", cast=Csv())

if not DEBUG:
    SECURE_SSL_REDIRECT = config("SECURE_SSL_REDIRECT", default=False, cast=bool)
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
    SESSION_COOKIE_SECURE = config("SESSION_COOKIE_SECURE", default=False, cast=bool)
    CSRF_COOKIE_SECURE = config("CSRF_COOKIE_SECURE", default=False, cast=bool)
    SECURE_BROWSER_XSS_FILTER = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# --- Celery ---
CELERY_BROKER_URL = config("CELERY_BROKER_URL", default="redis://redis:6379/0")
CELERY_RESULT_BACKEND = config("CELERY_RESULT_BACKEND", default="redis://redis:6379/1")
CACHE_URL = config("CACHE_URL", default="redis://redis:6379/2")
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": CACHE_URL,
    }
}
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_TIMEZONE = "Asia/Kolkata"

# --- Celery Beat Schedule ---
CELERY_BEAT_SCHEDULER = "django_celery_beat.schedulers:DatabaseScheduler"
CELERY_BEAT_SCHEDULE = {
    "check-due-reminders": {
        "task": "leads.tasks.check_due_reminders",
        "schedule": 60.0,  # every 60 seconds
    },
    "dispatch-scheduled-whatsapp-campaigns": {
        "task": "campaigns.tasks.dispatch_scheduled_campaigns",
        "schedule": 60.0,
    },
    "dispatch-due-whatsapp-automations": {
        "task": "campaigns.tasks.dispatch_due_automation_runs",
        "schedule": 60.0,
    },
    "retry-website-event-alerts": {
        "task": "campaigns.tasks.retry_website_event_alerts",
        "schedule": 300.0,
    },
    "create-automatic-tenant-backups": {
        "task": "core.tasks.create_automatic_backups",
        "schedule": 86400.0,
    },
    "process-approved-account-deletions": {
        "task": "core.tasks.process_account_deletions",
        "schedule": 3600.0,
    },
    "cleanup-expired-tenant-archives": {
        "task": "core.tasks.cleanup_expired_tenant_archives",
        "schedule": 86400.0,
    },
    "suspend-expired-trials": {
        "task": "core.tasks.suspend_expired_trials",
        "schedule": 3600.0,
    },
}

# --- Web Push (VAPID) ---
VAPID_PUBLIC_KEY = config("VAPID_PUBLIC_KEY", default="")
VAPID_PRIVATE_KEY = config("VAPID_PRIVATE_KEY", default="")
VAPID_ADMIN_EMAIL = config("VAPID_ADMIN_EMAIL", default="admin@example.com")

# --- Meta WhatsApp Cloud API (used directly; no automation microservice) ---
META_ACCESS_TOKEN = config("META_ACCESS_TOKEN", default="")
META_APP_SECRET = config("META_APP_SECRET", default="")
META_APP_ID = config("META_APP_ID", default="")
META_WABA_ID = config("META_WABA_ID", default="")
META_PHONE_NUMBER_ID = config("META_PHONE_NUMBER_ID", default="")
META_GRAPH_API_VERSION = config("META_GRAPH_API_VERSION", default="v26.0")
META_WEBHOOK_VERIFY_TOKEN = config("META_WEBHOOK_VERIFY_TOKEN", default="")

# Signed, tenant-owned website lead events and optional operational alerts.
WEBSITE_EVENTS_SHARED_SECRET = config("WEBSITE_EVENTS_SHARED_SECRET", default="")
WEBSITE_EVENT_ALLOWED_HOSTS = config("WEBSITE_EVENT_ALLOWED_HOSTS", default="localhost", cast=Csv())
WEBSITE_ALERT_PHONE = config("WEBSITE_ALERT_PHONE", default="")
WEBSITE_ALERT_TEMPLATE = config("WEBSITE_ALERT_TEMPLATE", default="")
WEBSITE_ALERT_LANGUAGE = config("WEBSITE_ALERT_LANGUAGE", default="en_US")
WEBSITE_EVENTS_ADMIN_URL = config("WEBSITE_EVENTS_ADMIN_URL", default="")
ALLOW_LEGACY_ORGLESS_USERS = config(
    "ALLOW_LEGACY_ORGLESS_USERS", default=False, cast=bool
)

# --- Commercial SaaS services (disabled until configured) ---
APP_PUBLIC_URL = config("APP_PUBLIC_URL", default="")
API_PUBLIC_URL = config("API_PUBLIC_URL", default=APP_PUBLIC_URL)
FIELD_ENCRYPTION_KEY = config("FIELD_ENCRYPTION_KEY", default="")
STRIPE_SECRET_KEY = config("STRIPE_SECRET_KEY", default="")
STRIPE_WEBHOOK_SECRET = config("STRIPE_WEBHOOK_SECRET", default="")
RESEND_API_KEY = config("RESEND_API_KEY", default="")
TRANSACTIONAL_EMAIL_FROM = config("TRANSACTIONAL_EMAIL_FROM", default="")
TERMS_VERSION = config("TERMS_VERSION", default="")
PRIVACY_VERSION = config("PRIVACY_VERSION", default="")
SENTRY_DSN = config("SENTRY_DSN", default="")

if SENTRY_DSN:
    import sentry_sdk

    sentry_sdk.init(dsn=SENTRY_DSN, send_default_pii=False, traces_sample_rate=0.1)

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"json": {"format": '{"level":"%(levelname)s","time":"%(asctime)s","logger":"%(name)s","message":"%(message)s"}'}},
    "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "json"}},
    "root": {"handlers": ["console"], "level": "INFO"},
}

# --- Storage (local by default, S3/R2 for production) ---
USE_S3 = config("USE_S3", default=False, cast=bool)

if USE_S3:
    DEFAULT_FILE_STORAGE = "storages.backends.s3boto3.S3Boto3Storage"
    AWS_ACCESS_KEY_ID = config("AWS_ACCESS_KEY_ID")
    AWS_SECRET_ACCESS_KEY = config("AWS_SECRET_ACCESS_KEY")
    AWS_STORAGE_BUCKET_NAME = config("AWS_STORAGE_BUCKET_NAME")
    AWS_S3_REGION_NAME = config("AWS_S3_REGION_NAME", default="ap-south-1")
    AWS_S3_ENDPOINT_URL = config("AWS_S3_ENDPOINT_URL", default="")
    AWS_S3_CUSTOM_DOMAIN = config("AWS_S3_CUSTOM_DOMAIN", default="")
    AWS_DEFAULT_ACL = None
    AWS_S3_FILE_OVERWRITE = False
    AWS_QUERYSTRING_AUTH = True
    if AWS_S3_ENDPOINT_URL == "":
        AWS_S3_ENDPOINT_URL = None
    if AWS_S3_CUSTOM_DOMAIN == "":
        AWS_S3_CUSTOM_DOMAIN = None
