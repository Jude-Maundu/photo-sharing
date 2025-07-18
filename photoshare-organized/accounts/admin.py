from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.html import format_html
from .models import User

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ['username', 'email', 'user_type', 'phone_number', 'is_active_user', 'storage_usage', 'subscription_status']
    list_filter = ['user_type', 'is_active_user', 'has_editing_subscription', 'has_storage_subscription']
    search_fields = ['username', 'email', 'phone_number']
    
    fieldsets = UserAdmin.fieldsets + (
        ('Additional Info', {
            'fields': ('user_type', 'phone_number', 'mpesa_phone', 'profile_picture', 'bio', 'mpesa_account')
        }),
        ('Subscriptions', {
            'fields': ('has_editing_subscription', 'editing_subscription_expires', 
                      'has_storage_subscription', 'storage_subscription_expires')
        }),
        ('Storage & Activity', {
            'fields': ('storage_used', 'last_login_date', 'is_active_user')
        }),
    )
    
    def storage_usage(self, obj):
        used_mb = obj.storage_used / (1024 * 1024)
        limit_mb = obj.storage_limit / (1024 * 1024)
        percentage = (obj.storage_used / obj.storage_limit) * 100 if obj.storage_limit > 0 else 0
        
        color = 'green' if percentage < 80 else 'orange' if percentage < 95 else 'red'
        
        return format_html(
            '<span style="color: {};">{:.1f}MB / {:.0f}MB ({:.1f}%)</span>',
            color, used_mb, limit_mb, percentage
        )
    storage_usage.short_description = 'Storage Usage'
    
    def subscription_status(self, obj):
        editing = '✓' if obj.can_edit_photos else '✗'
        storage = '✓' if obj.is_subscription_active('storage') else '✗'
        return format_html(
            'Edit: {} | Storage: {}',
            editing, storage
        )
    subscription_status.short_description = 'Subscriptions'