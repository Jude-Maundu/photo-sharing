from django.db import models
from django.conf import settings
from django.utils import timezone
from datetime import timedelta
import os
from PIL import Image
from io import BytesIO
from django.core.files.uploadedfile import InMemoryUploadedFile

class Event(models.Model):
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    photographer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='events')
    location = models.CharField(max_length=200, blank=True)
    event_date = models.DateTimeField()
    is_public = models.BooleanField(default=True)
    cover_photo = models.ImageField(upload_to='events/covers/', blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-event_date']
        
    def __str__(self):
        return f"{self.name} - {self.photographer.username}"
    
    @property
    def photo_count(self):
        return self.photos.count()
    
    @property
    def total_revenue(self):
        from payments.models import PhotoPurchase
        return PhotoPurchase.objects.filter(
            photo__event=self,
            status='completed'
        ).aggregate(total=models.Sum('amount'))['total'] or 0

class Photo(models.Model):
    PHOTO_STATUSES = [
        ('processing', 'Processing'),
        ('available', 'Available'),
        ('sold', 'Sold'),
        ('archived', 'Archived'),
    ]
    
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='photos')
    photographer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='photos')
    title = models.CharField(max_length=200, blank=True)
    description = models.TextField(blank=True)
    
    # File fields
    original_image = models.ImageField(upload_to='photos/original/')
    watermarked_image = models.ImageField(upload_to='photos/watermarked/', blank=True)
    thumbnail = models.ImageField(upload_to='photos/thumbnails/', blank=True)
    
    # Metadata
    file_size = models.BigIntegerField(default=0)
    width = models.IntegerField(default=0)
    height = models.IntegerField(default=0)
    camera_make = models.CharField(max_length=100, blank=True)
    camera_model = models.CharField(max_length=100, blank=True)
    iso = models.IntegerField(null=True, blank=True)
    aperture = models.CharField(max_length=10, blank=True)
    shutter_speed = models.CharField(max_length=20, blank=True)
    focal_length = models.CharField(max_length=20, blank=True)
    
    # Pricing and status
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    status = models.CharField(max_length=20, choices=PHOTO_STATUSES, default='processing')
    is_featured = models.BooleanField(default=False)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        
    def __str__(self):
        return f"{self.title or f'Photo {self.id}'} - {self.event.name}"
    
    def save(self, *args, **kwargs):
        if self.original_image:
            # Get file size
            self.file_size = self.original_image.size
            
            # Extract image dimensions
            img = Image.open(self.original_image)
            self.width, self.height = img.size
            
            # Create thumbnail
            if not self.thumbnail:
                self.create_thumbnail()
                
            # Create watermarked version
            if not self.watermarked_image and self.status == 'available':
                self.create_watermarked_version()
        
        super().save(*args, **kwargs)
        
        # Update photographer's storage usage
        if self.photographer:
            self.photographer.update_storage_usage()
    
    def create_thumbnail(self):
        """Create a thumbnail version of the photo"""
        if not self.original_image:
            return
            
        img = Image.open(self.original_image)
        img.thumbnail((300, 300), Image.Resampling.LANCZOS)
        
        # Save thumbnail
        thumb_io = BytesIO()
        img.save(thumb_io, format='JPEG', quality=85)
        thumb_io.seek(0)
        
        filename = f"thumb_{os.path.basename(self.original_image.name)}"
        self.thumbnail.save(
            filename,
            InMemoryUploadedFile(
                thumb_io, None, filename, 'image/jpeg',
                thumb_io.tell(), None
            ),
            save=False
        )
    
    def create_watermarked_version(self):
        """Create a watermarked version of the photo"""
        if not self.original_image:
            return
            
        img = Image.open(self.original_image)
        
        # Add watermark (simple text overlay)
        from PIL import ImageDraw, ImageFont
        
        # Create a transparent overlay
        overlay = Image.new('RGBA', img.size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)
        
        # Add watermark text
        watermark_text = "PHOTOSHARE - PREVIEW"
        
        try:
            # Try to use a font
            font = ImageFont.truetype("arial.ttf", 40)
        except:
            # Fallback to default font
            font = ImageFont.load_default()
        
        # Calculate text position (center)
        bbox = draw.textbbox((0, 0), watermark_text, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        
        x = (img.width - text_width) // 2
        y = (img.height - text_height) // 2
        
        # Draw watermark
        draw.text((x, y), watermark_text, font=font, fill=(255, 255, 255, 128))
        
        # Composite the watermark onto the original image
        watermarked = Image.alpha_composite(img.convert('RGBA'), overlay)
        watermarked = watermarked.convert('RGB')
        
        # Save watermarked version
        watermark_io = BytesIO()
        watermarked.save(watermark_io, format='JPEG', quality=85)
        watermark_io.seek(0)
        
        filename = f"watermarked_{os.path.basename(self.original_image.name)}"
        self.watermarked_image.save(
            filename,
            InMemoryUploadedFile(
                watermark_io, None, filename, 'image/jpeg',
                watermark_io.tell(), None
            ),
            save=False
        )
    
    def delete(self, *args, **kwargs):
        # Delete associated files
        if self.original_image:
            self.original_image.delete(save=False)
        if self.watermarked_image:
            self.watermarked_image.delete(save=False)
        if self.thumbnail:
            self.thumbnail.delete(save=False)
            
        super().delete(*args, **kwargs)
        
        # Update photographer's storage usage
        if self.photographer:
            self.photographer.update_storage_usage()
    
    @property
    def is_old(self):
        """Check if photo is older than retention period"""
        retention_period = timezone.now() - timedelta(days=settings.PHOTO_RETENTION_DAYS)
        return self.created_at < retention_period
    
    @property
    def purchase_count(self):
        """Get number of times this photo has been purchased"""
        from payments.models import PhotoPurchase
        return PhotoPurchase.objects.filter(photo=self, status='completed').count()

class PhotoLike(models.Model):
    photo = models.ForeignKey(Photo, on_delete=models.CASCADE, related_name='likes')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['photo', 'user']
        
    def __str__(self):
        return f"{self.user.username} likes {self.photo.title}"

class PhotoComment(models.Model):
    photo = models.ForeignKey(Photo, on_delete=models.CASCADE, related_name='comments')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    comment = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        
    def __str__(self):
        return f"{self.user.username} commented on {self.photo.title}"