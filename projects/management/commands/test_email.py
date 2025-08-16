from django.core.management.base import BaseCommand
from django.core.mail import send_mail
from django.conf import settings


class Command(BaseCommand):
    help = 'Test email configuration by sending a test email'

    def add_arguments(self, parser):
        parser.add_argument(
            'recipient',
            type=str,
            help='Email address to send the test email to'
        )

    def handle(self, *args, **options):
        recipient = options['recipient']
        
        self.stdout.write(f"Testing email configuration...")
        self.stdout.write(f"Email Backend: {settings.EMAIL_BACKEND}")
        self.stdout.write(f"SMTP Host: {settings.EMAIL_HOST}")
        self.stdout.write(f"SMTP Port: {settings.EMAIL_PORT}")
        self.stdout.write(f"Use TLS: {settings.EMAIL_USE_TLS}")
        self.stdout.write(f"From Email: {settings.DEFAULT_FROM_EMAIL}")
        self.stdout.write(f"Recipient: {recipient}")
        
        try:
            send_mail(
                subject='🧪 Clarity Email Test',
                message='This is a test email from Clarity Project Management System.\n\nIf you received this email, your email configuration is working correctly!',
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[recipient],
                html_message='''
                <html>
                <body style="font-family: Arial, sans-serif; line-height: 1.6;">
                    <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                        <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 20px; text-align: center; border-radius: 10px 10px 0 0;">
                            <h1>🧪 Email Test Successful!</h1>
                        </div>
                        <div style="background: #f8f9fa; padding: 30px; border-radius: 0 0 10px 10px;">
                            <h2>Congratulations! 🎉</h2>
                            <p>Your Clarity Project Management System email configuration is working correctly.</p>
                            <p><strong>Configuration Details:</strong></p>
                            <ul>
                                <li>Email Backend: ''' + settings.EMAIL_BACKEND + '''</li>
                                <li>SMTP Host: ''' + settings.EMAIL_HOST + '''</li>
                                <li>SMTP Port: ''' + str(settings.EMAIL_PORT) + '''</li>
                                <li>Use TLS: ''' + str(settings.EMAIL_USE_TLS) + '''</li>
                            </ul>
                            <p>Your invitation emails will now be sent successfully!</p>
                        </div>
                    </div>
                </body>
                </html>
                ''',
                fail_silently=False,
            )
            
            self.stdout.write(
                self.style.SUCCESS(f'✅ Test email sent successfully to {recipient}!')
            )
            
            if settings.EMAIL_BACKEND == 'django.core.mail.backends.console.EmailBackend':
                self.stdout.write(
                    self.style.WARNING('📧 Note: Using console backend - check terminal output for email content')
                )
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'❌ Failed to send test email: {str(e)}')
            )
            self.stdout.write('Check your email configuration in settings.py or .env file')
