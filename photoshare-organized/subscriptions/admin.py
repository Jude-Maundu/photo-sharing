from django.contrib import admin
from django.utils.html import format_html
from django.utils import timezone
from .models import Subscription, SubscriptionPayment, SubscriptionPlan, SubscriptionUsage

@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ['user', 'subscription_type', 'status', 'price', 'start_date', 'end_date', 'days_remaining_display', 'auto_renew']
    list_filter = ['subscription_type', 'status', 'auto_renew', 'start_date']
    search_fields = ['user__username', 'user__email']
    date_hierarchy = 'start_date'
    
    def days_remaining_display(self, obj):
        if obj.is_active:
            days = obj.days_remaining
            color = 'green' if days > 7 else 'orange' if days > 0 else 'red'
            return format_html('<span style="color: {};">{} days</span>', color, days)
        return format_html('<span style="color: red;">Expired</span>')
    days_remaining_display.short_description = 'Days Remaining'

@admin.register(SubscriptionPayment)
class SubscriptionPaymentAdmin(admin.ModelAdmin):
    list_display = ['user', 'subscription_type', 'amount', 'status', 'payment_date', 'is_renewal']
    list_filter = ['status', 'is_renewal', 'payment_date', 'subscription__subscription_type']
    search_fields = ['user__username', 'transaction_id', 'phone_number']
    date_hierarchy = 'payment_date'
    
    def subscription_type(self, obj):
        return obj.subscription.get_subscription_type_display()
    subscription_type.short_description = 'Subscription Type'

@admin.register(SubscriptionPlan)
class SubscriptionPlanAdmin(admin.ModelAdmin):
    list_display = ['name', 'subscription_type', 'monthly_price', 'quarterly_price', 'annual_price', 'is_active']
    list_filter = ['subscription_type', 'is_active']
    search_fields = ['name', 'description']
    
    fieldsets = (
        ('Basic Info', {
            'fields': ('name', 'subscription_type', 'description', 'is_active')
        }),
        ('Pricing', {
            'fields': ('monthly_price', 'quarterly_price', 'annual_price')
        }),
        ('Features & Limits', {
            'fields': ('features', 'storage_limit_mb')
        }),
    )

@admin.register(SubscriptionUsage)
class SubscriptionUsageAdmin(admin.ModelAdmin):
    list_display = ['subscription', 'tracking_date', 'photos_edited', 'storage_used_mb']
    list_filter = ['tracking_date', 'subscription__subscription_type']
    search_fields = ['subscription__user__username']
    date_hierarchy = 'tracking_date'