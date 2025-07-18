from celery import shared_task
from django.conf import settings
from django.utils import timezone
from datetime import timedelta
from .models import Photo
import os

@shared_task
def process_uploaded_photo(photo_id):
    """Process uploaded photo - create thumbnails, watermarks, etc."""
    try:
        photo = Photo.objects.get(id=photo_id)
        
        # Create thumbnail
        if not photo.thumbnail:
            photo.create_thumbnail()
        
        # Create watermarked version
        if not photo.watermarked_image:
            photo.create_watermarked_version()
        
        # Update status to available
        photo.status = 'available'
        photo.save()
        
        return f"Photo {photo_id} processed successfully"
        
    except Photo.DoesNotExist:
        return f"Photo with ID {photo_id} not found"
    except Exception as e:
        return f"Error processing photo {photo_id}: {str(e)}"

@shared_task
def cleanup_old_photos():
    """Delete photos older than retention period"""
    deleted_count = 0
    
    # Get photos older than retention period
    retention_date = timezone.now() - timedelta(days=settings.PHOTO_RETENTION_DAYS)
    old_photos = Photo.objects.filter(created_at__lt=retention_date)
    
    for photo in old_photos:
        try:
            # Delete files
            if photo.original_image:
                photo.original_image.delete(save=False)
            if photo.watermarked_image:
                photo.watermarked_image.delete(save=False)
            if photo.thumbnail:
                photo.thumbnail.delete(save=False)
            
            # Delete photo record
            photo.delete()
            deleted_count += 1
            
        except Exception as e:
            # Log error but continue with other photos
            print(f"Error deleting photo {photo.id}: {str(e)}")
    
    return f"Deleted {deleted_count} old photos"

@shared_task
def update_photographer_storage_usage(photographer_id):
    """Update photographer's storage usage"""
    try:
        from accounts.models import User
        photographer = User.objects.get(id=photographer_id)
        photographer.update_storage_usage()
        return f"Updated storage usage for photographer {photographer.username}"
        
    except User.DoesNotExist:
        return f"Photographer with ID {photographer_id} not found"
    except Exception as e:
        return f"Error updating storage usage: {str(e)}"

@shared_task
def generate_photo_analytics():
    """Generate photo analytics and insights"""
    try:
        from django.db.models import Count, Sum, Avg
        
        # Calculate various metrics
        total_photos = Photo.objects.count()
        available_photos = Photo.objects.filter(status='available').count()
        
        # Most popular photographers
        popular_photographers = Photo.objects.values('photographer__username').annotate(
            photo_count=Count('id')
        ).order_by('-photo_count')[:10]
        
        # Average photo price
        avg_price = Photo.objects.filter(status='available').aggregate(
            avg_price=Avg('price')
        )['avg_price'] or 0
        
        # Monthly upload trends
        monthly_uploads = []
        for i in range(12):
            month_start = timezone.now().replace(day=1) - timedelta(days=30*i)
            month_end = (month_start + timedelta(days=32)).replace(day=1)
            
            uploads = Photo.objects.filter(
                created_at__gte=month_start,
                created_at__lt=month_end
            ).count()
            
            monthly_uploads.append({
                'month': month_start.strftime('%B %Y'),
                'uploads': uploads
            })
        
        # Store analytics in cache or database
        analytics_data = {
            'total_photos': total_photos,
            'available_photos': available_photos,
            'popular_photographers': list(popular_photographers),
            'average_price': float(avg_price),
            'monthly_uploads': monthly_uploads,
            'generated_at': timezone.now().isoformat()
        }
        
        # You can store this in Redis or a dedicated analytics table
        # For now, we'll just return the data
        return f"Generated analytics: {analytics_data}"
        
    except Exception as e:
        return f"Error generating photo analytics: {str(e)}"