from rest_framework import serializers
from .models import Event, Photo, PhotoLike, PhotoComment
from accounts.serializers import UserProfileSerializer

class EventSerializer(serializers.ModelSerializer):
    photographer = UserProfileSerializer(read_only=True)
    photo_count = serializers.ReadOnlyField()
    total_revenue = serializers.ReadOnlyField()
    
    class Meta:
        model = Event
        fields = ['id', 'name', 'description', 'photographer', 'location', 'event_date', 
                 'is_public', 'cover_photo', 'photo_count', 'total_revenue', 'created_at']
        read_only_fields = ['id', 'photographer', 'created_at']

class EventCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Event
        fields = ['name', 'description', 'location', 'event_date', 'is_public', 'cover_photo']
    
    def create(self, validated_data):
        validated_data['photographer'] = self.context['request'].user
        return super().create(validated_data)

class PhotoSerializer(serializers.ModelSerializer):
    event = EventSerializer(read_only=True)
    photographer = UserProfileSerializer(read_only=True)
    purchase_count = serializers.ReadOnlyField()
    is_old = serializers.ReadOnlyField()
    like_count = serializers.SerializerMethodField()
    comment_count = serializers.SerializerMethodField()
    is_liked = serializers.SerializerMethodField()
    
    class Meta:
        model = Photo
        fields = ['id', 'event', 'photographer', 'title', 'description', 'watermarked_image', 
                 'thumbnail', 'file_size', 'width', 'height', 'camera_make', 'camera_model',
                 'iso', 'aperture', 'shutter_speed', 'focal_length', 'price', 'status',
                 'is_featured', 'purchase_count', 'is_old', 'like_count', 'comment_count',
                 'is_liked', 'created_at']
        read_only_fields = ['id', 'event', 'photographer', 'file_size', 'width', 'height', 'created_at']
    
    def get_like_count(self, obj):
        return obj.likes.count()
    
    def get_comment_count(self, obj):
        return obj.comments.count()
    
    def get_is_liked(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.likes.filter(user=request.user).exists()
        return False

class PhotoUploadSerializer(serializers.ModelSerializer):
    event_id = serializers.IntegerField(write_only=True)
    
    class Meta:
        model = Photo
        fields = ['event_id', 'title', 'description', 'original_image', 'price']
    
    def create(self, validated_data):
        event_id = validated_data.pop('event_id')
        event = Event.objects.get(id=event_id, photographer=self.context['request'].user)
        
        validated_data['event'] = event
        validated_data['photographer'] = self.context['request'].user
        validated_data['status'] = 'processing'
        
        return super().create(validated_data)

class PhotoUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Photo
        fields = ['title', 'description', 'price', 'status', 'is_featured']

class PhotoLikeSerializer(serializers.ModelSerializer):
    user = UserProfileSerializer(read_only=True)
    
    class Meta:
        model = PhotoLike
        fields = ['id', 'user', 'created_at']
        read_only_fields = ['id', 'user', 'created_at']

class PhotoCommentSerializer(serializers.ModelSerializer):
    user = UserProfileSerializer(read_only=True)
    
    class Meta:
        model = PhotoComment
        fields = ['id', 'user', 'comment', 'created_at']
        read_only_fields = ['id', 'user', 'created_at']

class PhotoCommentCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = PhotoComment
        fields = ['comment']
    
    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        validated_data['photo'] = self.context['photo']
        return super().create(validated_data)