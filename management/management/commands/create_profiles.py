"""
Management command to create missing UserProfiles for existing users.
This fixes the issue where users created before signals were added don't have profiles.
"""
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from management.models import UserProfile


class Command(BaseCommand):
    help = 'Create UserProfile for users without a profile'

    def handle(self, *args, **options):
        users_without_profile = []
        
        for user in User.objects.all():
            try:
                # Try to access the profile
                _ = user.profile
            except UserProfile.DoesNotExist:
                # Profile doesn't exist, create it
                UserProfile.objects.create(user=user, role='student')
                users_without_profile.append(user.username)
                self.stdout.write(
                    self.style.SUCCESS(f'✓ Created profile for user: {user.username}')
                )
        
        if users_without_profile:
            self.stdout.write(
                self.style.SUCCESS(
                    f'\nSuccessfully created {len(users_without_profile)} profile(s)'
                )
            )
            self.stdout.write(
                self.style.WARNING(
                    'Note: All new profiles have default "student" role. '
                    'Update roles via admin panel if needed.'
                )
            )
        else:
            self.stdout.write(
                self.style.SUCCESS('All users already have profiles!')
            )
