from django.contrib import admin
from django.utils.html import format_html
from .models import Event, Photo, PhotoLike, PhotoComment

@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ['name', 'photographer', 'event_date', 'photo_count', 'total_revenue', 'is_public']
    list_filter = ['is_public', 'event_date', 'photographer']
    search_fields = ['name', 'photographer__username', 'location']
    date_hierarchy = 'event_date'
    
    def photo_count(self, obj):
        return obj.photo_count
    photo_count.short_description = 'Photos'
    
    def total_revenue(self, obj):
        return f"KES {obj.total_revenue}"
    total_revenue.short_description = 'Revenue'

@admin.register(Photo)
class PhotoAdmin(admin.ModelAdmin):
    list_display = ['title', 'event', 'photographer', 'status', 'price', 'file_size_mb', 'dimensions', 'created_at']
    list_filter = ['status', 'is_featured', 'event', 'photographer']
    search_fields = ['title', 'event__name', 'photographer__username']
    date_hierarchy = 'created_at'
    readonly_fields = ['file_size', 'width', 'height', 'thumbnail_preview']
    
    fieldsets = (
        ('Basic Info', {
            'fields': ('event', 'photographer', 'title', 'description', 'status', 'is_featured')
        }),
        ('Files', {
            'fields': ('original_image', 'watermarked_image', 'thumbnail', 'thumbnail_preview')
        }),
        ('Metadata', {
            'fields': ('file_size', 'width', 'height', 'camera_make', 'camera_model', 
                      'iso', 'aperture', 'shutter_speed', 'focal_length')
        }),
        ('Pricing', {
            'fields': ('price',)
        }),
    )
    
    def file_size_mb(self, obj):
        return f"{obj.file_size / (1024*1024):.1f}MB"
    file_size_mb.short_description = 'File Size'
    
    def dimensions(self, obj):
        return f"{obj.width}x{obj.height}"
    dimensions.short_description = 'Dimensions'
    
    def thumbnail_preview(self, obj):
        if obj.thumbnail:
            return format_html('<img src="{}" style="max-width: 200px; max-height: 200px;" />', obj.thumbnail.url)
        return "No thumbnail"
    thumbnail_preview.short_description = 'Thumbnail'

@admin.register(PhotoLike)
class PhotoLikeAdmin(admin.ModelAdmin):
    list_display = ['photo', 'user', 'created_at']
    list_filter = ['created_at']
    search_fields = ['photo__title', 'user__username']

@admin.register(PhotoComment)
class PhotoCommentAdmin(admin.ModelAdmin):
    list_display = ['photo', 'user', 'comment_preview', 'created_at']
    list_filter = ['created_at']
    search_fields = ['photo__title', 'user__username', 'comment']
    
    def comment_preview(self, obj):
        return obj.comment[:50] + "..." if len(obj.comment) > 50 else obj.comment
    comment_preview.short_description = 'Comment'