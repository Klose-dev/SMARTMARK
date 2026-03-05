# Generated migration file for accounts security models

from django.db import migrations, models
import django.db.models.deletion
from django.conf import settings


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='UserProfile',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('is_suspended', models.BooleanField(default=False, help_text='Account is locked/suspended')),
                ('suspension_reason', models.CharField(blank=True, help_text='Reason for suspension', max_length=255)),
                ('suspended_until', models.DateTimeField(blank=True, help_text='Temporary suspension until this time', null=True)),
                ('failed_login_attempts', models.IntegerField(default=0, help_text='Number of failed login attempts')),
                ('last_failed_login', models.DateTimeField(blank=True, null=True)),
                ('last_successful_login', models.DateTimeField(blank=True, null=True)),
                ('login_ip_whitelist', models.TextField(blank=True, help_text='Comma-separated list of allowed IPs')),
                ('require_ip_verification', models.BooleanField(default=False, help_text='Require login from whitelisted IPs only')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('user', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='security_profile', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'User Security Profile',
                'verbose_name_plural': 'User Security Profiles',
            },
        ),
        migrations.CreateModel(
            name='LoginAttempt',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('username', models.CharField(db_index=True, max_length=150)),
                ('ip_address', models.GenericIPAddressField(blank=True, null=True)),
                ('user_agent', models.TextField(blank=True)),
                ('status', models.CharField(
                    choices=[
                        ('success', 'Successful'),
                        ('failed', 'Failed - Invalid Credentials'),
                        ('suspended', 'Failed - Account Suspended'),
                        ('ip_blocked', 'Failed - IP Blocked'),
                        ('rate_limit', 'Failed - Rate Limited'),
                    ],
                    default='failed',
                    max_length=20
                )),
                ('error_message', models.CharField(blank=True, max_length=255)),
                ('timestamp', models.DateTimeField(auto_now_add=True, db_index=True)),
                ('user', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='login_attempts', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'Login Attempt',
                'verbose_name_plural': 'Login Attempts',
                'ordering': ['-timestamp'],
            },
        ),
        migrations.CreateModel(
            name='IPWhitelist',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('ip_address', models.GenericIPAddressField()),
                ('description', models.CharField(blank=True, help_text='e.g., Office, Home', max_length=255)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='ip_whitelists', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'IP Whitelist Entry',
                'verbose_name_plural': 'IP Whitelist Entries',
            },
        ),
        # Add indexes
        migrations.AddIndex(
            model_name='loginattempt',
            index=models.Index(fields=['username', '-timestamp'], name='accounts_lo_usernam_idx'),
        ),
        migrations.AddIndex(
            model_name='loginattempt',
            index=models.Index(fields=['user', '-timestamp'], name='accounts_lo_user_id_idx'),
        ),
        migrations.AddIndex(
            model_name='loginattempt',
            index=models.Index(fields=['ip_address', '-timestamp'], name='accounts_lo_ip_addr_idx'),
        ),
        migrations.AddIndex(
            model_name='loginattempt',
            index=models.Index(fields=['status', '-timestamp'], name='accounts_lo_status_idx'),
        ),
        # Add unique constraint for IPWhitelist
        migrations.AlterUniqueTogether(
            name='ipwhitelist',
            unique_together={('user', 'ip_address')},
        ),
    ]
