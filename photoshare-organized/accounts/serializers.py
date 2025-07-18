from rest_framework import serializers
from django.contrib.auth import authenticate
from .models import User

class UserRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    password_confirm = serializers.CharField(write_only=True)
    
    class Meta:
        model = User
        fields = ['username', 'email', 'password', 'password_confirm', 'user_type', 
                 'phone_number', 'mpesa_phone', 'bio', 'mpesa_account']
        
    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError("Passwords don't match")
        return attrs
    
    def create(self, validated_data):
        validated_data.pop('password_confirm')
        password = validated_data.pop('password')
        user = User.objects.create_user(**validated_data)
        user.set_password(password)
        user.save()
        return user

class UserLoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField()
    
    def validate(self, attrs):
        username = attrs.get('username')
        password = attrs.get('password')
        
        if username and password:
            user = authenticate(username=username, password=password)
            if not user:
                raise serializers.ValidationError('Invalid credentials')
            if not user.is_active:
                raise serializers.ValidationError('User account is disabled')
            attrs['user'] = user
        else:
            raise serializers.ValidationError('Must provide username and password')
        return attrs

class UserProfileSerializer(serializers.ModelSerializer):
    storage_usage = serializers.SerializerMethodField()
    storage_limit = serializers.SerializerMethodField()
    can_edit_photos = serializers.ReadOnlyField()
    can_upload_more = serializers.ReadOnlyField()
    
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'user_type', 'phone_number', 'mpesa_phone',
                 'profile_picture', 'bio', 'mpesa_account', 'storage_usage', 'storage_limit',
                 'can_edit_photos', 'can_upload_more', 'has_editing_subscription',
                 'has_storage_subscription', 'editing_subscription_expires',
                 'storage_subscription_expires', 'created_at']
        read_only_fields = ['id', 'user_type', 'created_at']
    
    def get_storage_usage(self, obj):
        return obj.storage_used / (1024 * 1024)  # Convert to MB
    
    def get_storage_limit(self, obj):
        return obj.storage_limit / (1024 * 1024)  # Convert to MB

class UserUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['email', 'phone_number', 'mpesa_phone', 'profile_picture', 'bio', 'mpesa_account']
    
    def validate_email(self, value):
        user = self.instance
        if User.objects.exclude(pk=user.pk).filter(email=value).exists():
            raise serializers.ValidationError("Email already in use")
        return value