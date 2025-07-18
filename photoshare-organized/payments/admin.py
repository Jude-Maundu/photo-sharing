from django.contrib import admin
from django.utils.html import format_html
from .models import PhotoPurchase, MPesaTransaction, PhotographerEarnings, PhotoDownload

@admin.register(PhotoPurchase)
class PhotoPurchaseAdmin(admin.ModelAdmin):
    list_display = ['buyer', 'photo', 'amount', 'status', 'purchase_date', 'download_status']
    list_filter = ['status', 'purchase_date', 'photographer']
    search_fields = ['buyer__username', 'photo__title', 'photographer__username']
    date_hierarchy = 'purchase_date'
    readonly_fields = ['photographer_amount', 'platform_fee', 'created_at', 'updated_at']
    
    def download_status(self, obj):
        if obj.status == 'completed':
            color = 'green' if obj.can_download else 'red'
            return format_html(
                '<span style="color: {};">{}/{} downloads</span>',
                color, obj.download_count, obj.download_limit
            )
        return '-'
    download_status.short_description = 'Downloads'

@admin.register(MPesaTransaction)
class MPesaTransactionAdmin(admin.ModelAdmin):
    list_display = ['transaction_type', 'phone_number', 'amount', 'status', 'created_at']
    list_filter = ['transaction_type', 'status', 'created_at']
    search_fields = ['phone_number', 'merchant_request_id', 'checkout_request_id']
    date_hierarchy = 'created_at'
    readonly_fields = ['created_at', 'updated_at']

@admin.register(PhotographerEarnings)
class PhotographerEarningsAdmin(admin.ModelAdmin):
    list_display = ['photographer', 'amount', 'status', 'payout_date', 'created_at']
    list_filter = ['status', 'payout_date', 'created_at']
    search_fields = ['photographer__username', 'purchase__photo__title']
    date_hierarchy = 'created_at'
    
    actions = ['mark_as_paid']
    
    def mark_as_paid(self, request, queryset):
        from django.utils import timezone
        queryset.update(status='paid', payout_date=timezone.now())
    mark_as_paid.short_description = 'Mark selected earnings as paid'

@admin.register(PhotoDownload)
class PhotoDownloadAdmin(admin.ModelAdmin):
    list_display = ['purchase', 'downloaded_at', 'ip_address']
    list_filter = ['downloaded_at']
    search_fields = ['purchase__buyer__username', 'purchase__photo__title']
    date_hierarchy = 'downloaded_at'
    readonly_fields = ['downloaded_at']