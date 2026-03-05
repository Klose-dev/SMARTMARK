from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from accounts.models import UserProfile

class Command(BaseCommand):
    help = 'Create missing UserProfile (security_profile) records for existing users'

    def handle(self, *args, **options):
        users = User.objects.all()
        created = 0
        for u in users:
            if not hasattr(u, 'security_profile'):
                UserProfile.objects.create(user=u)
                created += 1
                self.stdout.write(self.style.SUCCESS(f'Created security profile for {u.username}'))
        self.stdout.write(self.style.NOTICE(f'Total created: {created}'))
