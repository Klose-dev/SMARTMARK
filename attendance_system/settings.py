"""
Django Settings for Face Recognition Attendance System
attendance_system/settings.py
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Try to import jazzmin settings, make it optional for migrations
try:
    from .jazzmin import JAZZMIN_SETTINGS
except ImportError:
    JAZZMIN_SETTINGS = {}

# Load environment variables
load_dotenv()

# Build paths inside the project
BASE_DIR = Path(__file__).resolve().parent.parent

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = os.getenv('SECRET_KEY', 'django-insecure-change-this-in-production-12345678900987654321')

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = os.getenv('DEBUG', 'True') == 'True'

ALLOWED_HOSTS = os.getenv('ALLOWED_HOSTS', 'localhost,127.0.0.1').split(',')


# Application definition

INSTALLED_APPS = [
    'jazzmin',
    
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    
    # Third-party apps
    'crispy_forms',
    'crispy_bootstrap5',
    
    # Local apps
    'accounts',
    'landing',
    'employees',
    'attendance',
    'face_recognition_app',
    'reports',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    
    # Custom Security Middleware
    'attendance_system.security_middleware.SecurityHeadersMiddleware',
    'attendance_system.security_middleware.SQLInjectionProtectionMiddleware',
    'attendance_system.security_middleware.XSSProtectionMiddleware',
]

ROOT_URLCONF = 'attendance_system.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'django.template.context_processors.media',
            ],
        },
    },
]

WSGI_APPLICATION = 'attendance_system.wsgi.application'


# Database
# https://docs.djangoproject.com/en/4.2/ref/settings/#databases

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.getenv('DB_NAME', 'attendance_db'),
        'USER': os.getenv('DB_USER', 'postgres'),
        'PASSWORD': os.getenv('DB_PASSWORD', 'your_password'),
        'HOST': os.getenv('DB_HOST', 'localhost'),
        'PORT': os.getenv('DB_PORT', '5432'),
        'OPTIONS': {
            'connect_timeout': 10,
        },
    }
}


# Password validation
# https://docs.djangoproject.com/en/4.2/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
        'OPTIONS': {
            'min_length': 8,
        }
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Internationalization
# https://docs.djangoproject.com/en/4.2/topics/i18n/

LANGUAGE_CODE = 'en-us'

TIME_ZONE = 'Africa/Douala'  # Cameroon timezone

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/4.2/howto/static-files/

STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_DIRS = [
    BASE_DIR / 'static',
]

# Media files (User uploads)
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# Ensure media directories exist
MEDIA_SUBDIRS = [
    'profiles',
    'face_images',
    'attendance_logs',
]

for subdir in MEDIA_SUBDIRS:
    os.makedirs(MEDIA_ROOT / subdir, exist_ok=True)


# Default primary key field type
# https://docs.djangoproject.com/en/4.2/ref/settings/#default-auto-field

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


# Crispy Forms Configuration
CRISPY_ALLOWED_TEMPLATE_PACKS = "bootstrap5"
CRISPY_TEMPLATE_PACK = "bootstrap5"


# Authentication Configuration
LOGIN_URL = 'login'
LOGIN_REDIRECT_URL = 'dashboard'
LOGOUT_REDIRECT_URL = 'landing:index'


# Session Configuration
SESSION_COOKIE_AGE = 1800  # 30 minutes
SESSION_SAVE_EVERY_REQUEST = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SECURE = not DEBUG  # Use secure cookies in production
SESSION_ENGINE = 'django.contrib.sessions.backends.db'


# Security Settings (for production)
if not DEBUG:
    SECURE_SSL_REDIRECT = True
    SECURE_HSTS_SECONDS = 31536000  # 1 year
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
    SECURE_BROWSER_XSS_FILTER = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    X_FRAME_OPTIONS = 'DENY'
    CSRF_COOKIE_SECURE = True
    SESSION_COOKIE_SECURE = True


# Email Configuration (for notifications)
EMAIL_BACKEND = os.getenv('EMAIL_BACKEND', 'django.core.mail.backends.console.EmailBackend')
EMAIL_HOST = os.getenv('EMAIL_HOST', 'smtp.gmail.com')
EMAIL_PORT = int(os.getenv('EMAIL_PORT', '587'))
EMAIL_USE_TLS = os.getenv('EMAIL_USE_TLS', 'True') == 'True'
EMAIL_HOST_USER = os.getenv('EMAIL_HOST_USER', '')
EMAIL_HOST_PASSWORD = os.getenv('EMAIL_HOST_PASSWORD', '')
DEFAULT_FROM_EMAIL = os.getenv('DEFAULT_FROM_EMAIL', 'noreply@attendance.com')


# Logging Configuration
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
            'style': '{',
        },
        'simple': {
            'format': '{levelname} {message}',
            'style': '{',
        },
    },
    'filters': {
        'require_debug_true': {
            '()': 'django.utils.log.RequireDebugTrue',
        },
    },
    'handlers': {
        'console': {
            'level': 'INFO',
            'filters': ['require_debug_true'],
            'class': 'logging.StreamHandler',
            'formatter': 'simple'
        },
        'file': {
            'level': 'INFO',
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': BASE_DIR / 'logs' / 'attendance_system.log',
            'maxBytes': 1024 * 1024 * 5,  # 5 MB
            'backupCount': 5,
            'formatter': 'verbose',
        },
        'error_file': {
            'level': 'ERROR',
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': BASE_DIR / 'logs' / 'errors.log',
            'maxBytes': 1024 * 1024 * 5,  # 5 MB
            'backupCount': 5,
            'formatter': 'verbose',
        },
    },
    'loggers': {
        'django': {
            'handlers': ['console', 'file'],
            'level': 'INFO',
            'propagate': False,
        },
        'django.request': {
            'handlers': ['error_file'],
            'level': 'ERROR',
            'propagate': False,
        },
        'attendance': {
            'handlers': ['console', 'file'],
            'level': 'INFO',
            'propagate': False,
        },
        'face_recognition': {
            'handlers': ['console', 'file'],
            'level': 'INFO',
            'propagate': False,
        },
    },
}

# Create logs directory if it doesn't exist
os.makedirs(BASE_DIR / 'logs', exist_ok=True)


# Face Recognition Settings
FACE_RECOGNITION_THRESHOLD = float(os.getenv('FACE_RECOGNITION_THRESHOLD', '0.6'))
FACE_CONFIDENCE_THRESHOLD = float(os.getenv('FACE_CONFIDENCE_THRESHOLD', '0.7'))
MAX_FACE_IMAGES = int(os.getenv('MAX_FACE_IMAGES', '10'))
MIN_FACE_IMAGES = int(os.getenv('MIN_FACE_IMAGES', '5'))

# Face image quality settings
MIN_FACE_SIZE = 80  # Minimum face size in pixels
MIN_IMAGE_BRIGHTNESS = 50  # Minimum average brightness
MAX_IMAGE_BRIGHTNESS = 200  # Maximum average brightness
MIN_IMAGE_SHARPNESS = 100  # Minimum Laplacian variance for blur detection


# Attendance Settings
DEFAULT_CHECK_IN_START = os.getenv('CHECK_IN_START', '07:00')
DEFAULT_CHECK_IN_END = os.getenv('CHECK_IN_END', '10:00')
DEFAULT_CHECK_OUT_START = os.getenv('CHECK_OUT_START', '16:00')
DEFAULT_CHECK_OUT_END = os.getenv('CHECK_OUT_END', '20:00')

ATTENDANCE_MARKING_INTERVAL_HOURS = int(os.getenv('ATTENDANCE_INTERVAL_HOURS', '24'))
MIN_CHECKIN_CHECKOUT_GAP_HOURS = int(os.getenv('MIN_CHECKIN_CHECKOUT_GAP', '6'))

# Late arrival grace period in minutes
LATE_ARRIVAL_GRACE_PERIOD = int(os.getenv('LATE_GRACE_PERIOD', '15'))


# File Upload Settings
DATA_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024  # 10 MB
FILE_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024  # 10 MB

ALLOWED_IMAGE_EXTENSIONS = ['jpg', 'jpeg', 'png']
MAX_IMAGE_SIZE = 5 * 1024 * 1024  # 5 MB


# Pagination Settings
ITEMS_PER_PAGE = 20
LOGS_PER_PAGE = 50
REPORTS_PER_PAGE = 50


# Cache Configuration (optional - requires Redis)
# Uncomment if you want to use caching
# CACHES = {
#     'default': {
#         'BACKEND': 'django.core.cache.backends.redis.RedisCache',
#         'LOCATION': os.getenv('REDIS_URL', 'redis://127.0.0.1:6379/1'),
#         'OPTIONS': {
#             'CLIENT_CLASS': 'django_redis.client.DefaultClient',
#         },
#         'KEY_PREFIX': 'attendance',
#         'TIMEOUT': 300,  # 5 minutes
#     }
# }


# Celery Configuration (optional - for scheduled tasks)
# Uncomment if you want to use Celery
# CELERY_BROKER_URL = os.getenv('CELERY_BROKER_URL', 'redis://localhost:6379/0')
# CELERY_RESULT_BACKEND = os.getenv('CELERY_RESULT_BACKEND', 'redis://localhost:6379/0')
# CELERY_ACCEPT_CONTENT = ['json']
# CELERY_TASK_SERIALIZER = 'json'
# CELERY_RESULT_SERIALIZER = 'json'
# CELERY_TIMEZONE = TIME_ZONE
# CELERY_BEAT_SCHEDULE = {
#     'mark-absent-daily': {
#         'task': 'attendance.tasks.mark_absent_employees',
#         'schedule': crontab(hour=23, minute=59),  # Run at 11:59 PM daily
#     },
# }


# REST Framework Configuration (if needed for API)
REST_FRAMEWORK = {
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.SessionAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    'DEFAULT_RENDERER_CLASSES': [
        'rest_framework.renderers.JSONRenderer',
        'rest_framework.renderers.BrowsableAPIRenderer',
    ],
}


# Messages Framework
from django.contrib.messages import constants as messages

MESSAGE_TAGS = {
    messages.DEBUG: 'debug',
    messages.INFO: 'info',
    messages.SUCCESS: 'success',
    messages.WARNING: 'warning',
    messages.ERROR: 'danger',
}


# Data Retention Settings
ATTENDANCE_LOG_RETENTION_DAYS = 180  # 6 months
AUDIT_LOG_RETENTION_DAYS = 365  # 1 year


# System Information
SYSTEM_NAME = 'Face Recognition Attendance System'
SYSTEM_VERSION = '1.0.0'
SYSTEM_DESCRIPTION = 'Automated attendance tracking using facial recognition technology'


# Performance Settings
DATA_UPLOAD_MAX_NUMBER_FIELDS = 10000

# Database connection pooling (optional - requires django-db-connection-pool)
# DATABASES['default']['OPTIONS']['MAX_CONNS'] = 20
# DATABASES['default']['OPTIONS']['MIN_CONNS'] = 5


# Admin Site Configuration
ADMIN_SITE_HEADER = 'Attendance System Administration'
ADMIN_SITE_TITLE = 'Attendance System'
ADMIN_INDEX_TITLE = 'Welcome to Attendance System'


# Custom User Model (if you want to extend later)
# AUTH_USER_MODEL = 'accounts.CustomUser'


# CSRF Configuration
CSRF_FAILURE_VIEW = 'django.views.csrf.csrf_failure'
CSRF_COOKIE_HTTPONLY = False  # Allow JavaScript to read CSRF token


# ==================== SECURITY SETTINGS ====================

# Login Attempt Settings
LOGIN_ATTEMPT_LIMIT = 5  # Number of failed attempts before suspension
LOGIN_ATTEMPT_TIMEOUT_MINUTES = 30  # Time window for counting attempts
LOGIN_SUSPENSION_DURATION_HOURS = 1  # How long account is suspended
LOGIN_RATE_LIMIT_ATTEMPTS = 10  # Rate limit attempts per IP
LOGIN_RATE_LIMIT_WINDOW_MINUTES = 15  # Rate limit time window

# Security Headers
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'

# HSTS (only in production)
if not DEBUG:
    SECURE_HSTS_SECONDS = 31536000  # 1 year
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True

# SQL Injection & XSS Protection
SANITIZE_USER_INPUT = True
BLOCK_SUSPICIOUS_PATTERNS = True

# Session Security
SESSION_COOKIE_AGE_AUTHENTICATED = 3600  # 1 hour for authenticated sessions
SESSION_EXPIRE_AT_BROWSER_CLOSE = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SECURE = not DEBUG  # Use secure cookies in production
SESSION_COOKIE_SAMESITE = 'Lax'  # CSRF protection


# Internationalization Options
LANGUAGES = [
    ('en', 'English'),
    ('fr', 'French'),  # For Cameroon
]

LOCALE_PATHS = [
    BASE_DIR / 'locale',
]


# Development Settings Override
if DEBUG:
    # Allow all origins in development
    CORS_ALLOW_ALL_ORIGINS = True
    
    # Disable template caching in development
    for template_config in TEMPLATES:
        template_config['OPTIONS']['debug'] = True
    
    # Use console email backend in development
    EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'


# Testing Settings
if 'test' in os.sys.argv:
    DATABASES['default'] = {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': ':memory:',
    }
JAZZMIN_SETTINGS=JAZZMIN_SETTINGS

print(f"✓ Django settings loaded successfully")
print(f"✓ DEBUG mode: {DEBUG}")
print(f"✓ Database: {DATABASES['default']['NAME']}")
print(f"✓ Timezone: {TIME_ZONE}")