from celery import shared_task
from django.utils import timezone
from datetime import timedelta
from .models import Subscription, SubscriptionPayment
from accounts.tasks import send_subscription_expiry_reminder

@shared_task
def check_subscription_expiry():
    """Check for subscriptions expiring soon and send reminders"""
    reminder_count = 0
    
    # Check for subscriptions expiring in 7 days
    expiry_date = timezone.now() + timedelta(days=7)
    
    expiring_subscriptions = Subscription.objects.filter(
        status='active',
        end_date__lte=expiry_date,
        end_date__gt=timezone.now()
    )
    
    for subscription in expiring_subscriptions:
        # Check if we haven't sent a reminder recently
        last_reminder = SubscriptionPayment.objects.filter(
            subscription=subscription,
            created_at__gte=timezone.now() - timedelta(days=7)
        ).exists()
        
        if not last_reminder:
            send_subscription_expiry_reminder.delay(
                subscription.user.id,
                subscription.subscription_type
            )
            reminder_count += 1
    
    return f"Sent {reminder_count} subscription expiry reminders"

@shared_task
def expire_old_subscriptions():
    """Mark expired subscriptions as expired"""
    expired_count = 0
    
    # Get subscriptions that have expired
    expired_subscriptions = Subscription.objects.filter(
        status='active',
        end_date__lt=timezone.now()
    )
    
    for subscription in expired_subscriptions:
        subscription.status = 'expired'
        subscription.save()
        
        # Update user subscription status
        user = subscription.user
        if subscription.subscription_type == 'editing':
            user.has_editing_subscription = False
            user.editing_subscription_expires = None
        elif subscription.subscription_type == 'storage':
            user.has_storage_subscription = False
            user.storage_subscription_expires = None
        
        user.save()
        expired_count += 1
    
    return f"Expired {expired_count} subscriptions"

@shared_task
def process_auto_renewals():
    """Process automatic subscription renewals"""
    renewed_count = 0
    
    # Get subscriptions that should auto-renew (expiring in 1 day)
    renewal_date = timezone.now() + timedelta(days=1)
    
    auto_renew_subscriptions = Subscription.objects.filter(
        status='active',
        auto_renew=True,
        end_date__lte=renewal_date,
        end_date__gt=timezone.now()
    )
    
    for subscription in auto_renew_subscriptions:
        try:
            # Check if user has a default payment method
            # For now, we'll just log the attempt
            # In a real implementation, you'd charge the user's saved payment method
            
            # Create a payment record for the renewal
            renewal_payment = SubscriptionPayment.objects.create(
                subscription=subscription,
                user=subscription.user,
                amount=subscription.price,
                phone_number=subscription.user.mpesa_phone or '',
                is_renewal=True,
                status='pending'
            )
            
            # You would initiate the payment here
            # For now, we'll just mark it as requiring manual payment
            
            renewed_count += 1
            
        except Exception as e:
            # Log error but continue with other subscriptions
            print(f"Error processing auto-renewal for subscription {subscription.id}: {str(e)}")
    
    return f"Processed {renewed_count} auto-renewal attempts"

@shared_task
def generate_subscription_analytics():
    """Generate subscription analytics"""
    try:
        from django.db.models import Count, Sum, Avg
        
        # Calculate subscription metrics
        total_subscriptions = Subscription.objects.count()
        active_subscriptions = Subscription.objects.filter(status='active').count()
        
        # Revenue metrics
        total_revenue = SubscriptionPayment.objects.filter(
            status='completed'
        ).aggregate(total=Sum('amount'))['total'] or 0
        
        # Subscription type breakdown
        editing_subs = Subscription.objects.filter(
            subscription_type='editing',
            status='active'
        ).count()
        
        storage_subs = Subscription.objects.filter(
            subscription_type='storage',
            status='active'
        ).count()
        
        # Monthly revenue trend
        monthly_revenue = []
        for i in range(12):
            month_start = timezone.now().replace(day=1) - timedelta(days=30*i)
            month_end = (month_start + timedelta(days=32)).replace(day=1)
            
            revenue = SubscriptionPayment.objects.filter(
                payment_date__gte=month_start,
                payment_date__lt=month_end,
                status='completed'
            ).aggregate(total=Sum('amount'))['total'] or 0
            
            monthly_revenue.append({
                'month': month_start.strftime('%B %Y'),
                'revenue': float(revenue)
            })
        
        # Churn analysis
        churned_this_month = Subscription.objects.filter(
            status='expired',
            end_date__gte=timezone.now().replace(day=1)
        ).count()
        
        analytics_data = {
            'total_subscriptions': total_subscriptions,
            'active_subscriptions': active_subscriptions,
            'total_revenue': float(total_revenue),
            'editing_subscriptions': editing_subs,
            'storage_subscriptions': storage_subs,
            'monthly_revenue': monthly_revenue,
            'churned_this_month': churned_this_month,
            'generated_at': timezone.now().isoformat()
        }
        
        return f"Generated subscription analytics: {analytics_data}"
        
    except Exception as e:
        return f"Error generating subscription analytics: {str(e)}"