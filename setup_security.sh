#!/bin/bash

# SMARTMARK Security Quick Setup Script
# This script helps you set up and test the security features

set -e

echo "================================"
echo "SMARTMARK Security Setup Script"
echo "================================"
echo ""

cd "$(dirname "$0")"

# Check if Django project exists
if [ ! -f "manage.py" ]; then
    echo "❌ Error: manage.py not found. Are you in the project root?"
    exit 1
fi

echo "✓ Project root detected"
echo ""

# Function to run Django commands
run_django_command() {
    echo "Running: python manage.py $@"
    python manage.py "$@"
    echo ""
}

# Step 1: Migrations
echo "📦 Step 1: Applying Migrations"
echo "------"
run_django_command migrate accounts

# Step 2: Create superuser if needed
echo "👤 Step 2: Superuser Setup"
echo "------"
echo "Checking for existing superuser..."

if python manage.py shell << 'EOF'
from django.contrib.auth.models import User
if User.objects.filter(is_superuser=True).exists():
    print("✓ Superuser already exists")
    exit(0)
else:
    print("⚠ No superuser found - you'll need to create one")
    exit(1)
EOF
then
    echo ""
else
    echo "Run: python manage.py createsuperuser"
    echo ""
fi

# Step 3: Collect static files
echo "🎨 Step 3: Collecting Static Files"
echo "------"
run_django_command collectstatic --noinput

# Step 4: Create test data (optional)
echo "🧪 Step 4: Security Feature Summary"
echo "------"
cat << 'EOF'

✅ Security Features Installed:
   1. Login attempt tracking (max 5 failed attempts)
   2. Account suspension after 5 failed attempts
   3. Rate limiting (10 attempts per IP in 15 minutes)
   4. SQL injection protection
   5. XSS protection
   6. Security headers
   7. CSRF protection
   8. Session security

📊 Admin Interfaces Available:
   • User Security Profiles: /admin/accounts/userprofile/
   • Login Attempts Log: /admin/accounts/loginattempt/
   • IP Whitelist: /admin/accounts/ipwhitelist/

🧪 Quick Test Steps:
   1. Start server: python manage.py runserver
   2. Go to: http://localhost:8000/login/
   3. Try wrong password 5 times to test suspension
   4. Check suspensions: login as admin → /admin/accounts/userprofile/

📝 Configuration:
   Edit settings.py to adjust:
   • LOGIN_ATTEMPT_LIMIT (default: 5)
   • LOGIN_SUSPENSION_DURATION_HOURS (default: 1)
   • LOGIN_RATE_LIMIT_ATTEMPTS (default: 10)
   • LOGIN_RATE_LIMIT_WINDOW_MINUTES (default: 15)

📖 Documentation:
   • SECURITY_IMPLEMENTATION.md - Full technical details
   • SECURITY_SUMMARY.md - Quick reference guide

EOF

echo ""
echo "================================"
echo "✅ Setup Complete!"
echo "================================"
echo ""
echo "Next steps:"
echo "1. python manage.py runserver"
echo "2. Visit http://localhost:8000/login/"
echo "3. Admin panel: http://localhost:8000/admin/"
echo ""
