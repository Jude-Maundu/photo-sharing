from django.db import models
from django.conf import settings
from django.utils import timezone
from decimal import Decimal

class Subscription(models.Model):
    SUBSCRIPTION_TYPES = [
        ('editing', 'Editing Features'),
        ('storage', 'Extra Storage'),
    ]
    
    SUBSCRIPTION_STATUSES = [
        ('active', 'Active'),
        ('expired', 'Expired'),
        ('cancelled', 'Cancelled'),
    ]
    
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='subscriptions')
    subscription_type = models.CharField(max_length=20, choices=SUBSCRIPTION_TYPES)
    status = models.CharField(max_length=20, choices=SUBSCRIPTION_STATUSES, default='active')
    
    # Duration and pricing
    duration_months = models.IntegerField(default=1)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    
    # Dates
    start_date = models.DateTimeField(default=timezone.now)
    end_date = models.DateTimeField()
    
    # Auto-renewal
    auto_renew = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        
    def __str__(self):
        return f"{self.user.username} - {self.get_subscription_type_display()}"
    
    def save(self, *args, **kwargs):
        if not self.end_date:
            from dateutil.relativedelta import relativedelta
            self.end_date = self.start_date + relativedelta(months=self.duration_months)
        
        # Set default price based on subscription type
        if not self.price:
            if self.subscription_type == 'editing':
                self.price = Decimal(str(settings.EDITING_FEATURE_PRICE))
            elif self.subscription_type == 'storage':
                self.price = Decimal(str(settings.STORAGE_FEATURE_PRICE))
        
        super().save(*args, **kwargs)
    
    @property
    def is_active(self):
        return self.status == 'active' and self.end_date > timezone.now()
    
    @property
    def days_remaining(self):
        if self.is_active:
            return (self.end_date - timezone.now()).days
        return 0
    
    def cancel(self):
        self.status = 'cancelled'
        self.auto_renew = False
        self.save()
    
    def renew(self, months=1):
        if self.is_active:
            # Extend current subscription
            from dateutil.relativedelta import relativedelta
            self.end_date += relativedelta(months=months)
        else:
            # Create new subscription period
            self.start_date = timezone.now()
            self.end_date = timezone.now() + relativedelta(months=months)
            self.status = 'active'
        
        self.save()
        
        # Update user subscription status
        if self.subscription_type == 'editing':
            self.user.has_editing_subscription = True
            self.user.editing_subscription_expires = self.end_date
        elif self.subscription_type == 'storage':
            self.user.has_storage_subscription = True
            self.user.storage_subscription_expires = self.end_date
        
        self.user.save()

class SubscriptionPayment(models.Model):
    PAYMENT_STATUSES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded'),
    ]
    
    subscription = models.ForeignKey(Subscription, on_delete=models.CASCADE, related_name='payments')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    phone_number = models.CharField(max_length=15)
    
    status = models.CharField(max_length=20, choices=PAYMENT_STATUSES, default='pending')
    
    # Transaction details
    transaction_id = models.CharField(max_length=100, blank=True)
    mpesa_receipt_number = models.CharField(max_length=100, blank=True)
    
    payment_date = models.DateTimeField(auto_now_add=True)
    completed_date = models.DateTimeField(null=True, blank=True)
    
    # Renewal tracking
    is_renewal = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        
    def __str__(self):
        return f"{self.user.username} - {self.subscription.get_subscription_type_display()} - KES {self.amount}"
    
    def save(self, *args, **kwargs):
        if self.status == 'completed' and not self.completed_date:
            self.completed_date = timezone.now()
        
        super().save(*args, **kwargs)

class SubscriptionPlan(models.Model):
    """Predefined subscription plans"""
    name = models.CharField(max_length=100)
    subscription_type = models.CharField(max_length=20, choices=Subscription.SUBSCRIPTION_TYPES)
    description = models.TextField()
    
    # Pricing
    monthly_price = models.DecimalField(max_digits=10, decimal_places=2)
    quarterly_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    annual_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    
    # Features
    features = models.JSONField(default=list)
    
    # Limits
    storage_limit_mb = models.IntegerField(null=True, blank=True)
    
    is_active = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['monthly_price']
        
    def __str__(self):
        return f"{self.name} - {self.get_subscription_type_display()}"
    
    def get_price_for_duration(self, months):
        """Get price for specific duration"""
        if months == 1:
            return self.monthly_price
        elif months == 3 and self.quarterly_price:
            return self.quarterly_price
        elif months == 12 and self.annual_price:
            return self.annual_price
        else:
            return self.monthly_price * months

class SubscriptionUsage(models.Model):
    """Track subscription usage for analytics"""
    subscription = models.ForeignKey(Subscription, on_delete=models.CASCADE, related_name='usage')
    
    # Usage metrics
    photos_edited = models.IntegerField(default=0)
    storage_used_mb = models.IntegerField(default=0)
    
    # Tracking period
    tracking_date = models.DateField(default=timezone.now)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-tracking_date']
        unique_together = ['subscription', 'tracking_date']
        
    def __str__(self):
        return f"{self.subscription} - {self.tracking_date}"