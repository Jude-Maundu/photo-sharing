from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from datetime import timedelta
from .models import User

@shared_task
def send_welcome_email(user_id):
    """Send welcome email to new users"""
    try:
        user = User.objects.get(id=user_id)
        
        subject = 'Welcome to PhotoShare!'
        message = f"""
        Hi {user.username},
        
        Welcome to PhotoShare - the premier platform for event photographers!
        
        {'As a photographer, you can now:' if user.user_type == 'photographer' else 'As a customer, you can now:'}
        {'- Create events and upload photos' if user.user_type == 'photographer' else '- Browse and purchase photos from events'}
        {'- Manage your photo collections' if user.user_type == 'photographer' else '- Download purchased photos'}
        {'- Subscribe to editing and storage features' if user.user_type == 'photographer' else '- Like and comment on photos'}
        
        Get started today!
        
        Best regards,
        PhotoShare Team
        """
        
        send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL,
            [user.email],
            fail_silently=False,
        )
        
        return f"Welcome email sent to {user.email}"
        
    except User.DoesNotExist:
        return f"User with ID {user_id} not found"
    except Exception as e:
        return f"Error sending welcome email: {str(e)}"

@shared_task
def cleanup_inactive_users():
    """Mark users as inactive if they haven't logged in for a long time"""
    inactive_count = 0
    
    # Get users who haven't logged in for more than INACTIVE_USER_DAYS
    inactive_threshold = timezone.now() - timedelta(days=settings.INACTIVE_USER_DAYS)
    
    inactive_users = User.objects.filter(
        last_login_date__lt=inactive_threshold,
        is_active_user=True
    )
    
    for user in inactive_users:
        user.is_active_user = False
        user.save()
        inactive_count += 1
        
        # Send notification email
        send_inactive_user_notification.delay(user.id)
    
    return f"Marked {inactive_count} users as inactive"

@shared_task
def send_inactive_user_notification(user_id):
    """Send notification email to inactive users"""
    try:
        user = User.objects.get(id=user_id)
        
        subject = 'Your PhotoShare Account - Inactive Status'
        message = f"""
        Hi {user.username},
        
        We notice you haven't logged into your PhotoShare account for a while.
        Your account has been marked as inactive.
        
        To reactivate your account, simply log in at any time.
        
        If you don't plan to use PhotoShare anymore, your account and data will be automatically deleted after extended inactivity.
        
        Best regards,
        PhotoShare Team
        """
        
        send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL,
            [user.email],
            fail_silently=False,
        )
        
        return f"Inactive user notification sent to {user.email}"
        
    except User.DoesNotExist:
        return f"User with ID {user_id} not found"
    except Exception as e:
        return f"Error sending inactive user notification: {str(e)}"

@shared_task
def send_subscription_expiry_reminder(user_id, subscription_type):
    """Send subscription expiry reminder"""
    try:
        user = User.objects.get(id=user_id)
        
        subject = f'Your {subscription_type.title()} Subscription is Expiring Soon'
        message = f"""
        Hi {user.username},
        
        Your {subscription_type} subscription is expiring soon.
        
        To continue enjoying premium features, please renew your subscription.
        
        Log in to your account to renew: [Your Website URL]
        
        Best regards,
        PhotoShare Team
        """
        
        send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL,
            [user.email],
            fail_silently=False,
        )
        
        return f"Subscription expiry reminder sent to {user.email}"
        
    except User.DoesNotExist:
        return f"User with ID {user_id} not found"
    except Exception as e:
        return f"Error sending subscription expiry reminder: {str(e)}"