# 📧 Production Email Setup Guide

This guide will help you set up Gmail SMTP for sending invitation emails in production.

## 🔧 **Setup Steps**

### **1. Gmail Account Setup**

#### **Option A: Gmail App Password (Recommended)**
1. Go to your [Google Account settings](https://myaccount.google.com/)
2. Click on "Security" in the left sidebar
3. Enable **2-Factor Authentication** (required for app passwords)
4. Under "2-Step Verification", click on "App passwords"
5. Generate a new app password for "Mail"
6. Copy the 16-character password (remove spaces)

#### **Option B: OAuth2 (More Secure, Advanced)**
- For high-volume production use
- Requires Google Cloud Console setup
- More complex but more secure

### **2. Environment Configuration**

#### **Create `.env` file:**
```bash
# Copy the example file
cp .env.example .env
```

#### **Update `.env` with your Gmail credentials:**
```env
# Email Configuration
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend

# Gmail SMTP Settings
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your-actual-email@gmail.com
EMAIL_HOST_PASSWORD=your-16-char-app-password

# Email Display Settings
DEFAULT_FROM_EMAIL=Clarity Project Management <your-email@gmail.com>

# Production Site URL
SITE_URL=https://your-domain.com
```

### **3. Test Email Configuration**

#### **Test in Development:**
```python
# In Django shell
python manage.py shell

from django.core.mail import send_mail
from django.conf import settings

# Test email sending
send_mail(
    'Test Email',
    'This is a test email from Clarity.',
    settings.DEFAULT_FROM_EMAIL,
    ['test-recipient@example.com'],
    fail_silently=False,
)
```

### **4. Security Best Practices**

#### **Environment Variables:**
- ✅ Never commit `.env` file to version control
- ✅ Use different credentials for dev/staging/production
- ✅ Rotate app passwords regularly
- ✅ Monitor email sending limits

#### **Add to `.gitignore`:**
```
.env
.env.local
.env.production
```

### **5. Gmail Limits & Considerations**

#### **Gmail SMTP Limits:**
- **Daily limit**: 500 emails per day for Gmail accounts
- **Rate limit**: 100 emails per hour
- **For higher volume**: Consider Gmail Workspace or dedicated email service

#### **Alternative Services for High Volume:**
- **SendGrid**: Up to 100 emails/day free
- **Mailgun**: 5,000 emails/month free
- **Amazon SES**: Pay-per-use, very affordable
- **Postmark**: Transactional email specialist

### **6. Production Deployment**

#### **Environment Variables on Server:**
```bash
# On your production server
export EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
export EMAIL_HOST_USER=your-email@gmail.com
export EMAIL_HOST_PASSWORD=your-app-password
export DEFAULT_FROM_EMAIL="Clarity <noreply@yourdomain.com>"
export SITE_URL=https://yourdomain.com
```

#### **Or use `.env` file:**
```bash
# Upload .env file to server (secure location)
# Make sure it's not accessible via web
chmod 600 .env
```

### **7. Monitoring & Troubleshooting**

#### **Common Issues:**
1. **"Username and Password not accepted"**
   - Check if 2FA is enabled
   - Verify app password is correct
   - Try "Less secure app access" (not recommended)

2. **"SMTPException: STARTTLS extension not supported"**
   - Verify EMAIL_USE_TLS=True
   - Check firewall/proxy settings

3. **Rate limiting**
   - Implement email queue for high volume
   - Consider using Celery for async email sending

#### **Debug Email Sending:**
```python
# Add to views.py for debugging
import logging
logger = logging.getLogger(__name__)

def send_invitation_email(invitation):
    try:
        # ... existing code ...
        logger.info(f"Email sent successfully to {invitation.email}")
        return True
    except Exception as e:
        logger.error(f"Email sending failed: {str(e)}")
        return False
```

### **8. Advanced Configuration**

#### **Email Queue (Recommended for Production):**
```python
# Install Celery for async email sending
pip install celery redis

# Create email task
@shared_task
def send_invitation_email_async(invitation_id):
    invitation = ProjectInvitation.objects.get(id=invitation_id)
    return send_invitation_email(invitation)
```

## 🚀 **Quick Start for Production**

1. **Get Gmail App Password**
2. **Create `.env` file with credentials**
3. **Test with Django shell**
4. **Deploy with environment variables**
5. **Monitor email logs**

## 📞 **Support**

If you encounter issues:
1. Check Django logs for email errors
2. Verify Gmail account settings
3. Test with simple send_mail() first
4. Consider using dedicated email service for high volume

---

**Security Note**: Never commit email credentials to version control. Always use environment variables or secure secret management in production.
