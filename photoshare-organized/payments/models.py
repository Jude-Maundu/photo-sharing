from django.db import models
from django.conf import settings
from django.utils import timezone
from decimal import Decimal

class PhotoPurchase(models.Model):
    PURCHASE_STATUSES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded'),
    ]
    
    buyer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='purchases')
    photo = models.ForeignKey('photos.Photo', on_delete=models.CASCADE, related_name='purchases')
    photographer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='sales')
    
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    photographer_amount = models.DecimalField(max_digits=10, decimal_places=2)
    platform_fee = models.DecimalField(max_digits=10, decimal_places=2)
    
    status = models.CharField(max_length=20, choices=PURCHASE_STATUSES, default='pending')
    
    # MPesa transaction details
    mpesa_transaction_id = models.CharField(max_length=100, blank=True)
    mpesa_receipt_number = models.CharField(max_length=100, blank=True)
    buyer_phone = models.CharField(max_length=15)
    
    # Purchase details
    purchase_date = models.DateTimeField(auto_now_add=True)
    completed_date = models.DateTimeField(null=True, blank=True)
    
    # Download tracking
    download_count = models.IntegerField(default=0)
    download_limit = models.IntegerField(default=5)
    download_expires = models.DateTimeField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        unique_together = ['buyer', 'photo']
        
    def __str__(self):
        return f"{self.buyer.username} - {self.photo.title} - KES {self.amount}"
    
    def save(self, *args, **kwargs):
        if not self.photographer_amount:
            platform_commission = Decimal(str(settings.PLATFORM_COMMISSION))
            self.platform_fee = self.amount * platform_commission
            self.photographer_amount = self.amount - self.platform_fee
        
        if self.status == 'completed' and not self.completed_date:
            self.completed_date = timezone.now()
            # Set download expiry (30 days)
            from datetime import timedelta
            self.download_expires = timezone.now() + timedelta(days=30)
        
        super().save(*args, **kwargs)
    
    @property
    def can_download(self):
        if self.status != 'completed':
            return False
        if self.download_expires and timezone.now() > self.download_expires:
            return False
        if self.download_count >= self.download_limit:
            return False
        return True
    
    def increment_download(self):
        self.download_count += 1
        self.save()

class MPesaTransaction(models.Model):
    TRANSACTION_TYPES = [
        ('purchase', 'Photo Purchase'),
        ('subscription', 'Subscription Payment'),
    ]
    
    TRANSACTION_STATUSES = [
        ('pending', 'Pending'),
        ('success', 'Success'),
        ('failed', 'Failed'),
        ('timeout', 'Timeout'),
    ]
    
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPES)
    merchant_request_id = models.CharField(max_length=100, unique=True)
    checkout_request_id = models.CharField(max_length=100, unique=True)
    
    phone_number = models.CharField(max_length=15)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    
    # Response data
    mpesa_receipt_number = models.CharField(max_length=100, blank=True)
    transaction_date = models.DateTimeField(null=True, blank=True)
    
    status = models.CharField(max_length=20, choices=TRANSACTION_STATUSES, default='pending')
    result_code = models.CharField(max_length=10, blank=True)
    result_desc = models.TextField(blank=True)
    
    # Relations
    photo_purchase = models.ForeignKey(PhotoPurchase, on_delete=models.CASCADE, null=True, blank=True)
    subscription_payment = models.ForeignKey('subscriptions.SubscriptionPayment', on_delete=models.CASCADE, null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        
    def __str__(self):
        return f"{self.transaction_type} - {self.phone_number} - KES {self.amount}"

class PhotographerEarnings(models.Model):
    photographer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='earnings')
    purchase = models.OneToOneField(PhotoPurchase, on_delete=models.CASCADE, related_name='earnings')
    
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=[
        ('pending', 'Pending'),
        ('paid', 'Paid'),
        ('disputed', 'Disputed'),
    ], default='pending')
    
    # Payout details
    payout_date = models.DateTimeField(null=True, blank=True)
    payout_transaction_id = models.CharField(max_length=100, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        
    def __str__(self):
        return f"{self.photographer.username} - KES {self.amount}"

class PhotoDownload(models.Model):
    purchase = models.ForeignKey(PhotoPurchase, on_delete=models.CASCADE, related_name='downloads')
    downloaded_at = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField()
    user_agent = models.TextField(blank=True)
    
    class Meta:
        ordering = ['-downloaded_at']
        
    def __str__(self):
        return f"{self.purchase.buyer.username} downloaded {self.purchase.photo.title}"