from django.core.management.base import BaseCommand
from django.core.management.utils import get_random_secret_key


class Command(BaseCommand):
    help = 'Generate a new Django secret key for production use'

    def handle(self, *args, **options):
        secret_key = get_random_secret_key()
        
        self.stdout.write(
            self.style.SUCCESS('🔑 New Django Secret Key Generated:')
        )
        self.stdout.write('')
        self.stdout.write(f'SECRET_KEY={secret_key}')
        self.stdout.write('')
        self.stdout.write(
            self.style.WARNING('⚠️  IMPORTANT SECURITY NOTES:')
        )
        self.stdout.write('• Copy this key to your .env file')
        self.stdout.write('• Never share this key publicly')
        self.stdout.write('• Use a different key for each environment (dev/staging/prod)')
        self.stdout.write('• Store securely in production environment variables')
        self.stdout.write('')
        self.stdout.write(
            self.style.SUCCESS('✅ Add this line to your .env file:')
        )
        self.stdout.write(f'SECRET_KEY={secret_key}')
