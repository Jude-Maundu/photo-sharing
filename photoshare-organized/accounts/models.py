from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone
from datetime import timedelta

class User(AbstractUser):
    USER_TYPES = [
        ('customer', 'Customer'),
        ('photographer', 'Photographer'),
        ('admin', 'Admin'),
    ]
    
    user_type = models.CharField(max_length=20, choices=USER_TYPES, default='customer')
    phone_number = models.CharField(max_length=15, blank=True)
    mpesa_phone = models.CharField(max_length=12, blank=True, help_text="MPesa phone number for payments")
    profile_picture = models.ImageField(upload_to='profiles/', blank=True, null=True)
    bio = models.TextField(blank=True, max_length=500)
    
    # Subscription tracking
    has_editing_subscription = models.BooleanField(default=False)
    has_storage_subscription = models.BooleanField(default=False)
    editing_subscription_expires = models.DateTimeField(null=True, blank=True)
    storage_subscription_expires = models.DateTimeField(null=True, blank=True)
    
    # Storage usage tracking
    storage_used = models.BigIntegerField(default=0, help_text="Storage used in bytes")
    
    # Activity tracking
    last_login_date = models.DateTimeField(null=True, blank=True)
    is_active_user = models.BooleanField(default=True)
    
    # MPesa account for photographers
    mpesa_account = models.CharField(max_length=20, blank=True, help_text="MPesa account to receive payments")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'users'
        
    def __str__(self):
        return f"{self.username} ({self.get_user_type_display()})"
    
    @property
    def storage_limit(self):
        """Get storage limit in bytes"""
        if self.has_storage_subscription:
            return 5000 * 1024 * 1024  # 5GB
        return 100 * 1024 * 1024  # 100MB
    
    @property
    def can_edit_photos(self):
        """Check if user can edit photos"""
        if self.user_type != 'photographer':
            return False
        if not self.has_editing_subscription:
            return False
        if self.editing_subscription_expires and self.editing_subscription_expires < timezone.now():
            return False
        return True
    
    @property
    def can_upload_more(self):
        """Check if user can upload more photos"""
        return self.storage_used < self.storage_limit
    
    def is_subscription_active(self, subscription_type):
        """Check if a subscription is active"""
        if subscription_type == 'editing':
            return (self.has_editing_subscription and 
                   self.editing_subscription_expires and 
                   self.editing_subscription_expires > timezone.now())
        elif subscription_type == 'storage':
            return (self.has_storage_subscription and 
                   self.storage_subscription_expires and 
                   self.storage_subscription_expires > timezone.now())
        return False
    
    def extend_subscription(self, subscription_type, months=1):
        """Extend subscription by specified months"""
        from dateutil.relativedelta import relativedelta
        
        if subscription_type == 'editing':
            if self.editing_subscription_expires and self.editing_subscription_expires > timezone.now():
                self.editing_subscription_expires += relativedelta(months=months)
            else:
                self.editing_subscription_expires = timezone.now() + relativedelta(months=months)
            self.has_editing_subscription = True
            
        elif subscription_type == 'storage':
            if self.storage_subscription_expires and self.storage_subscription_expires > timezone.now():
                self.storage_subscription_expires += relativedelta(months=months)
            else:
                self.storage_subscription_expires = timezone.now() + relativedelta(months=months)
            self.has_storage_subscription = True
            
        self.save()
    
    def update_storage_usage(self):
        """Update storage usage based on uploaded photos"""
        from photos.models import Photo
        total_size = Photo.objects.filter(photographer=self).aggregate(
            total=models.Sum('file_size')
        )['total'] or 0
        self.storage_used = total_size
        self.save()
    
    def mark_inactive_if_old(self):
        """Mark user as inactive if they haven't logged in for a while"""
        from django.conf import settings
        if self.last_login_date:
            inactive_threshold = timezone.now() - timedelta(days=settings.INACTIVE_USER_DAYS)
            if self.last_login_date < inactive_threshold:
                self.is_active_user = False
                self.save()
                return True
        return False