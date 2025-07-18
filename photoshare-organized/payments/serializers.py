from rest_framework import serializers
from .models import PhotoPurchase, MPesaTransaction, PhotographerEarnings, PhotoDownload
from photos.serializers import PhotoSerializer
from accounts.serializers import UserProfileSerializer

class PhotoPurchaseSerializer(serializers.ModelSerializer):
    buyer = UserProfileSerializer(read_only=True)
    photo = PhotoSerializer(read_only=True)
    photographer = UserProfileSerializer(read_only=True)
    can_download = serializers.ReadOnlyField()
    
    class Meta:
        model = PhotoPurchase
        fields = ['id', 'buyer', 'photo', 'photographer', 'amount', 'photographer_amount',
                 'platform_fee', 'status', 'purchase_date', 'completed_date', 'download_count',
                 'download_limit', 'download_expires', 'can_download']
        read_only_fields = ['id', 'buyer', 'photographer', 'photographer_amount', 'platform_fee',
                           'purchase_date', 'completed_date', 'download_count']

class PhotoPurchaseCreateSerializer(serializers.ModelSerializer):
    photo_id = serializers.IntegerField(write_only=True)
    buyer_phone = serializers.CharField(max_length=15, write_only=True)
    
    class Meta:
        model = PhotoPurchase
        fields = ['photo_id', 'buyer_phone']
    
    def validate_buyer_phone(self, value):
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
        from photos.models import Photo
        photo_id = validated_data.pop('photo_id')
        
        try:
            photo = Photo.objects.get(id=photo_id, status='available')
        except Photo.DoesNotExist:
            raise serializers.ValidationError("Photo not found or not available")
        
        # Check if user already purchased this photo
        buyer = self.context['request'].user
        if PhotoPurchase.objects.filter(buyer=buyer, photo=photo).exists():
            raise serializers.ValidationError("You have already purchased this photo")
        
        validated_data['buyer'] = buyer
        validated_data['photo'] = photo
        validated_data['photographer'] = photo.photographer
        validated_data['amount'] = photo.price
        
        return super().create(validated_data)

class MPesaTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = MPesaTransaction
        fields = ['id', 'transaction_type', 'merchant_request_id', 'checkout_request_id',
                 'phone_number', 'amount', 'status', 'result_desc', 'created_at']
        read_only_fields = ['id', 'created_at']

class PhotographerEarningsSerializer(serializers.ModelSerializer):
    purchase = PhotoPurchaseSerializer(read_only=True)
    
    class Meta:
        model = PhotographerEarnings
        fields = ['id', 'purchase', 'amount', 'status', 'payout_date', 'created_at']
        read_only_fields = ['id', 'created_at']

class PhotoDownloadSerializer(serializers.ModelSerializer):
    purchase = PhotoPurchaseSerializer(read_only=True)
    
    class Meta:
        model = PhotoDownload
        fields = ['id', 'purchase', 'downloaded_at', 'ip_address']
        read_only_fields = ['id', 'downloaded_at', 'ip_address']