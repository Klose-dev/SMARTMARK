# Security Implementation Guide

## Overview
This document describes the comprehensive security features implemented in the SMARTMARK Attendance System, including login controls, account suspension, SQL injection protection, and XSS protection.

## Table of Contents
1. [Failed Login Attempt Tracking](#failed-login-attempt-tracking)
2. [Account Suspension](#account-suspension)
3. [SQL Injection Protection](#sql-injection-protection)
4. [XSS Protection](#xss-protection)
5. [Security Headers](#security-headers)
6. [Admin Management](#admin-management)
7. [Configuration](#configuration)

---

## Failed Login Attempt Tracking

### Features
- **Login Attempt Logging**: Every login attempt (successful or failed) is logged with:
  - Username
  - IP Address
  - User Agent
  - Timestamp
  - Success/Failure status
  - Error message

- **Rate Limiting**: 
  - Maximum 10 failed attempts per IP per 15 minutes
  - Rate limit is tracked per IP address + username combination

- **Failed Attempt Tracking**:
  - Each user account tracks failed login attempts
  - Counter is reset on successful login
  - Failed attempts are timestamp-tracked

### Login Attempt Model
```python
LoginAttempt(
    username='user',
    user=User object,
    ip_address='192.168.1.1',
    user_agent='Mozilla/5.0...',
    status='failed|success|suspended|ip_blocked|rate_limit',
    error_message='Custom error message',
    timestamp=datetime
)
```

---

## Account Suspension

### Suspension Triggers
1. **Automatic Suspension**: Account automatically suspends after **5 failed login attempts**
   - Suspension duration: 1 hour (configurable in settings)
   - Suspension reason: "Account suspended due to 5 failed login attempts"

2. **Manual Suspension**: Admin can manually suspend accounts from Django admin

### Suspension Details
- **UserProfile Model** stores:
  - `is_suspended`: Boolean flag
  - `suspension_reason`: Text describing reason
  - `suspended_until`: DateTime for temporary suspensions
  - `failed_login_attempts`: Counter of failed attempts

- **Auto-Clear**: If `suspended_until` time passes, account automatically unsuspends

### Admin Actions
Available actions in Django admin:
- 🔓 **Unlock selected accounts**: Immediately unlock suspended accounts
- ↺ **Reset failed attempts**: Clear failed attempt counter
- 🔒 **Suspend selected accounts**: Manually suspend accounts

### User Experience
During suspension, user sees:
```
Account suspended: Account suspended due to 5 failed login attempts. 
Try again after 2026-03-05 10:30 UTC
```

---

## SQL Injection Protection

### Implementation Strategy
Django ORM provides protection by default through:
- **Parameterized Queries**: All queries use Django ORM
- **Input Validation**: Middleware checks for SQL patterns
- **Request Filtering**: Middleware rejects suspicious requests

### Middleware Layer
File: `attendance_system/security_middleware.py`

**SQLInjectionProtectionMiddleware** detects:
- UNION-SELECT patterns
- OR 1=1 injection
- DROP TABLE/DELETE statements
- EXEC/SCRIPT calls
- Comment-based attacks
- Stacked queries

### Detection Patterns
```python
SQL_INJECTION_PATTERNS = [
    r"(\bunion\b.*\bselect\b)",      # UNION SELECT
    r"(\bor\b\s+1\s*=\s*1)",          # OR 1=1
    r"(\bdrop\b\s+\btable\b)",        # DROP TABLE
    r"(\bdelete\b\s+\bfrom\b)",       # DELETE FROM
    r"(\binsert\b\s+\binto\b)",       # INSERT INTO
    r"(\bupdate\b\s+\bset\b)",        # UPDATE SET
    r"(\bexec\b\s*\()",               # EXEC()
    r"(--\s*$)",                       # SQL comments
    r"(;\s*drop)",                     # Stacked queries
]
```

### Best Practices
1. ✅ Always use Django ORM for queries
2. ✅ Use `parameterized queries` with placeholders
3. ✅ Validate and sanitize all user input
4. ✅ Use prepared statements in raw SQL
5. ✅ Implement principle of least privilege for DB user

### Example Safe Query
```python
# ✅ SAFE - Using Django ORM
user = User.objects.filter(username=username, is_active=True).first()

# ✅ SAFE - Using parameterized query
from django.db import connection
cursor = connection.cursor()
cursor.execute(
    "SELECT * FROM auth_user WHERE username = %s",
    [username]
)

# ❌ UNSAFE - String concatenation (NEVER DO THIS)
cursor.execute(f"SELECT * FROM auth_user WHERE username = '{username}'")
```

---

## XSS (Cross-Site Scripting) Protection

### Implementation Strategy
1. **Django Template Auto-Escaping**: Enabled by default
2. **Middleware Detection**: Blocks dangerous patterns
3. **CSP Headers**: Content Security Policy
4. **Input Validation**: Frontend & backend

### Django Template Escaping
All template variables are automatically escaped:
```django
{# This is safe - variables are auto-escaped #}
{{ user_input }}          {# &lt;script&gt; becomes &amp;lt;script&amp;gt; #}
{{ variable|safe }}       {# Marks content as safe (use with caution) #}
{{ variable|escape }}     {# Explicit escaping #}
```

### XSS Protection Middleware
Detects dangerous patterns:
```python
DANGEROUS_PATTERNS = [
    r'<script[^>]*>.*?</script>',    # Script tags
    r'javascript:',                   # JavaScript protocol
    r'on\w+\s*=',                     # Event handlers (onclick=, onerror=)
    r'<iframe[^>]*>',                 # IFrame injection
    r'<object[^>]*>',                 # Object tags
    r'<embed[^>]*>',                  # Embed tags
]
```

### Content Security Policy (CSP)
Strict CSP header prevents inline scripts:
```
Content-Security-Policy: default-src 'self'; 
                        script-src 'self' cdn.jsdelivr.net; 
                        style-src 'self' 'unsafe-inline' cdn.jsdelivr.net;
                        img-src 'self' data: https:;
```

### Best Practices in Templates
```django
{# ✅ SAFE - Auto-escaped #}
{{ user.name }}

{# ✅ SAFE - Use filters #}
{{ user.bio|truncatewords:20 }}

{# ✅ SAFE - Explicitly safe only when needed #}
{{ post_body|safe }}      {# Only if content is trusted! #}

{# ❌ UNSAFE - Never use safe with untrusted data #}
{{ user_input|safe }}     {# DANGEROUS if user_input not sanitized #}
```

### Best Practices in Python
```python
# ✅ SAFE - Django automatically handles HTML escaping
from django.utils.html import escape
safe_text = escape(user_input)

# ✅ SAFE - Use format_html for building HTML
from django.utils.html import format_html
html = format_html(
    '<div>{}</div>',
    user_input  # Auto-escaped
)

# ✅ SAFE - Use Django forms
from django import forms
class CommentForm(forms.Form):
    text = forms.CharField(widget=forms.Textarea)
    # Form automatically escapes on render
```

---

## Security Headers

### Implemented Headers

| Header | Purpose | Value |
|--------|---------|-------|
| `X-Content-Type-Options` | MIME sniffing prevention | `nosniff` |
| `X-Frame-Options` | Clickjacking prevention | `DENY` |
| `X-XSS-Protection` | Legacy XSS protection | `1; mode=block` |
| `Content-Security-Policy` | Strict script/resource policy | (see CSP section) |
| `Referrer-Policy` | Referrer information control | `strict-origin-when-cross-origin` |
| `Permissions-Policy` | Feature/permission control | (see below) |

### Permissions Policy
Disables dangerous browser features:
- Geolocation
- Microphone
- Camera
- Payment API
- USB
- Magnetometer
- Gyroscope

---

## Admin Management

### Django Admin Interface

#### User Security Profiles
Path: `/admin/accounts/userprofile/`

**List Display**:
- User (linked)
- Status (Active/Suspended)
- Failed Attempts (with color coding)
- Last Failed Login
- Last Successful Login

**Actions Available**:
- 🔓 Unlock selected accounts
- ↺ Reset failed attempts
- 🔒 Suspend selected accounts

#### Login Attempts Log
Path: `/admin/accounts/loginattempt/`

**Features**:
- Read-only display (cannot edit/add)
- Filterable by status, timestamp, user
- Searchable by username, IP, error message
- Color-coded status badges
- Date hierarchy for browsing

#### IP Whitelist Management
Path: `/admin/accounts/ipwhitelist/`

**Features**:
- Add allowed IPs for users
- Descriptions for each IP
- Unique constraint on user+IP
- Created timestamp tracking

---

## Configuration

### Settings.py Security Variables

```python
# Login Attempt Settings
LOGIN_ATTEMPT_LIMIT = 5                      # Failed attempts before suspension
LOGIN_ATTEMPT_TIMEOUT_MINUTES = 30           # Time window for counting
LOGIN_SUSPENSION_DURATION_HOURS = 1          # Suspension duration
LOGIN_RATE_LIMIT_ATTEMPTS = 10               # Rate limit per IP
LOGIN_RATE_LIMIT_WINDOW_MINUTES = 15         # Rate limit window

# Session Security
SESSION_COOKIE_AGE_AUTHENTICATED = 3600      # 1 hour
SESSION_EXPIRE_AT_BROWSER_CLOSE = True       # Expire on close
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SECURE = not DEBUG
SESSION_COOKIE_SAMESITE = 'Lax'
```

### Environment Variables (.env)
```bash
# Database security
DB_USER=secure_user
DB_PASSWORD=strong_password

# Session security
SESSION_COOKIE_SECURE=True
CSRF_COOKIE_SECURE=True
```

---

## Deployment Checklist

### Pre-Deployment
- [ ] Run migrations: `python manage.py migrate`
- [ ] Create superuser: `python manage.py createsuperuser`
- [ ] Collect static files: `python manage.py collectstatic`
- [ ] Run tests: `python manage.py test`

### Production Settings
```python
# settings.py
DEBUG = False
ALLOWED_HOSTS = ['yourdomain.com', 'www.yourdomain.com']

# HTTPS/SSL
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

# HSTS
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
```

### Security Headers Verification
Test with: https://securityheaders.com/
Expected: **A+ Rating**

---

## Monitoring & Logging

### Log Files
- `logs/attendance_system.log`: General application logs
- `logs/errors.log`: Error-level logs

### Important Audit Events
```python
# Logged automatically:
- Successful login (INFO)
- Failed login attempts (WARNING)
- Account suspension (WARNING)
- Account unlock (INFO)
- Rate limit exceeded (WARNING)
```

### Reviewing Login Attempts
```python
# Django shell
from accounts.models import LoginAttempt

# Failed attempts in last hour
LoginAttempt.objects.filter(
    status='failed',
    timestamp__gte=timezone.now()-timedelta(hours=1)
)

# Suspended accounts
from accounts.models import UserProfile
UserProfile.objects.filter(is_suspended=True)

# Top IP addresses accessing login
LoginAttempt.objects.values('ip_address').annotate(
    count=Count('id')
).order_by('-count')[:10]
```

---

## Troubleshooting

### Issue: Account Locked
**Solution**: Use Django admin to unlock:
1. Go to `/admin/accounts/userprofile/`
2. Find user
3. Click "Unlock selected accounts" action

### Issue: Admin Can't Login
**Solution**: Use Django shell to unlock:
```python
from django.contrib.auth.models import User
user = User.objects.get(username='admin')
user.security_profile.unlock_account()
```

### Issue: Migration Errors
**Solution**: Check migration dependencies:
```bash
python manage.py showmigrations accounts
python manage.py migrate accounts
```

---

## Security References
- [OWASP Top 10](https://owasp.org/www-project-top-ten/)
- [Django Security](https://docs.djangoproject.com/en/stable/topics/security/)
- [CWE-89: SQL Injection](https://cwe.mitre.org/data/definitions/89.html)
- [CWE-79: XSS](https://cwe.mitre.org/data/definitions/79.html)

---

## Version History
- **v1.0** (2026-03-05): Initial implementation
  - Login attempt tracking
  - Account suspension after 5 failed attempts
  - SQL injection protection
  - XSS protection
  - Security headers
  - Admin interface
