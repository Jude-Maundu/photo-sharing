from rest_framework import serializers
from .models import Subscription, SubscriptionPayment, SubscriptionPlan, SubscriptionUsage
from accounts.serializers import UserProfileSerializer

class SubscriptionSerializer(serializers.ModelSerializer):
    user = UserProfileSerializer(read_only=True)
    is_active = serializers.ReadOnlyField()
    days_remaining = serializers.ReadOnlyField()
    
    class Meta:
        model = Subscription
        fields = ['id', 'user', 'subscription_type', 'status', 'duration_months', 'price',
                 'start_date', 'end_date', 'auto_renew', 'is_active', 'days_remaining', 'created_at']
        read_only_fields = ['id', 'user', 'created_at']

class SubscriptionCreateSerializer(serializers.ModelSerializer):
    phone_number = serializers.CharField(max_length=15, write_only=True)
    
    class Meta:
        model = Subscription
        fields = ['subscription_type', 'duration_months', 'auto_renew', 'phone_number']
    
    def validate_subscription_type(self, value):
        user = self.context['request'].user
        if user.user_type != 'photographer':
            raise serializers.ValidationError("Only photographers can subscribe to plans")
        return value
    
    def validate_phone_number(self, value):
        # Validate Kenyan phone number format
        if not value.startswith('254') and not value.startswith('0'):
            raise serializers.ValidationError("Phone number must start with 254 or 0")
        
        # Convert to international format
        if value.startswith('0'):
            value = '254' + value[1:]
        
        if len(value) != 12:
            raise serializers.ValidationError("Invalid phone number format")
        
        return value
    
    def create(self, validated_data):
        phone_number = validated_data.pop('phone_number')
        user = self.context['request'].user
        
        # Check if user already has active subscription of this type
        existing_subscription = Subscription.objects.filter(
            user=user,
            subscription_type=validated_data['subscription_type'],
            status='active'
        ).first()
        
        if existing_subscription and existing_subscription.is_active:
            raise serializers.ValidationError("You already have an active subscription of this type")
        
        # Create subscription
        subscription = Subscription.objects.create(
            user=user,
            **validated_data
        )
        
        # Create payment record
        SubscriptionPayment.objects.create(
            subscription=subscription,
            user=user,
            amount=subscription.price,
            phone_number=phone_number
        )
        
        return subscription

class SubscriptionPaymentSerializer(serializers.ModelSerializer):
    subscription = SubscriptionSerializer(read_only=True)
    user = UserProfileSerializer(read_only=True)
    
    class Meta:
        model = SubscriptionPayment
        fields = ['id', 'subscription', 'user', 'amount', 'phone_number', 'status',
                 'transaction_id', 'mpesa_receipt_number', 'payment_date', 'completed_date',
                 'is_renewal']
        read_only_fields = ['id', 'subscription', 'user', 'payment_date', 'completed_date']

class SubscriptionPlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = SubscriptionPlan
        fields = ['id', 'name', 'subscription_type', 'description', 'monthly_price',
                 'quarterly_price', 'annual_price', 'features', 'storage_limit_mb', 'is_active']
        read_only_fields = ['id']
    
    def to_representation(self, instance):
        data = super().to_representation(instance)
        # Add calculated savings
        if instance.quarterly_price:
            data['quarterly_savings'] = float(instance.monthly_price * 3 - instance.quarterly_price)
        if instance.annual_price:
            data['annual_savings'] = float(instance.monthly_price * 12 - instance.annual_price)
        return data

class SubscriptionUsageSerializer(serializers.ModelSerializer):
    subscription = SubscriptionSerializer(read_only=True)
    
    class Meta:
        model = SubscriptionUsage
        fields = ['id', 'subscription', 'photos_edited', 'storage_used_mb', 'tracking_date']
        read_only_fields = ['id', 'subscription']