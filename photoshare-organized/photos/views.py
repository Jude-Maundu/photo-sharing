from rest_framework import generics, permissions, status, filters
from rest_framework.response import Response
from rest_framework.views import APIView
from django.db.models import Q
from django.shortcuts import get_object_or_404
from .models import Event, Photo, PhotoLike, PhotoComment
from .serializers import (
    EventSerializer, EventCreateSerializer, PhotoSerializer,
    PhotoUploadSerializer, PhotoUpdateSerializer, PhotoLikeSerializer,
    PhotoCommentSerializer, PhotoCommentCreateSerializer
)

class EventListCreateView(generics.ListCreateAPIView):
    queryset = Event.objects.filter(is_public=True)
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name', 'description', 'location']
    ordering_fields = ['event_date', 'created_at']
    ordering = ['-event_date']
    
    def get_serializer_class(self):
        if self.request.method == 'POST':
            return EventCreateSerializer
        return EventSerializer
    
    def perform_create(self, serializer):
        if self.request.user.user_type != 'photographer':
            raise permissions.PermissionDenied("Only photographers can create events")
        serializer.save(photographer=self.request.user)

class EventDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Event.objects.all()
    serializer_class = EventSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        queryset = Event.objects.all()
        if self.request.method in ['PUT', 'PATCH', 'DELETE']:
            return queryset.filter(photographer=self.request.user)
        return queryset.filter(is_public=True)

class EventPhotosView(generics.ListAPIView):
    serializer_class = PhotoSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        event_id = self.kwargs['pk']
        return Photo.objects.filter(event_id=event_id, status='available')

class MyEventsView(generics.ListAPIView):
    serializer_class = EventSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return Event.objects.filter(photographer=self.request.user)

class PhotoListView(generics.ListAPIView):
    queryset = Photo.objects.filter(status='available')
    serializer_class = PhotoSerializer
    permission_classes = [permissions.AllowAny]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['title', 'description', 'event__name']
    ordering_fields = ['created_at', 'price']
    ordering = ['-created_at']

class PhotoUploadView(generics.CreateAPIView):
    serializer_class = PhotoUploadSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def perform_create(self, serializer):
        if self.request.user.user_type != 'photographer':
            raise permissions.PermissionDenied("Only photographers can upload photos")
        
        # Check storage limit
        if not self.request.user.can_upload_more:
            raise permissions.PermissionDenied("Storage limit exceeded. Please upgrade your storage plan.")
        
        serializer.save()

class PhotoDetailView(generics.RetrieveAPIView):
    queryset = Photo.objects.filter(status='available')
    serializer_class = PhotoSerializer
    permission_classes = [permissions.AllowAny]

class PhotoUpdateView(generics.UpdateAPIView):
    serializer_class = PhotoUpdateSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return Photo.objects.filter(photographer=self.request.user)

class PhotoDeleteView(generics.DestroyAPIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return Photo.objects.filter(photographer=self.request.user)

class PhotoLikeView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request, pk):
        photo = get_object_or_404(Photo, pk=pk, status='available')
        like, created = PhotoLike.objects.get_or_create(photo=photo, user=request.user)
        
        if created:
            return Response({'message': 'Photo liked'}, status=status.HTTP_201_CREATED)
        else:
            like.delete()
            return Response({'message': 'Photo unliked'}, status=status.HTTP_200_OK)

class PhotoCommentView(generics.ListCreateAPIView):
    serializer_class = PhotoCommentSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        photo_id = self.kwargs['pk']
        return PhotoComment.objects.filter(photo_id=photo_id)
    
    def get_serializer_class(self):
        if self.request.method == 'POST':
            return PhotoCommentCreateSerializer
        return PhotoCommentSerializer
    
    def perform_create(self, serializer):
        photo = get_object_or_404(Photo, pk=self.kwargs['pk'], status='available')
        serializer.save(user=self.request.user, photo=photo)

class MyPhotosView(generics.ListAPIView):
    serializer_class = PhotoSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return Photo.objects.filter(photographer=self.request.user)

class FeaturedPhotosView(generics.ListAPIView):
    queryset = Photo.objects.filter(status='available', is_featured=True)
    serializer_class = PhotoSerializer
    permission_classes = [permissions.AllowAny]

class PhotoSearchView(generics.ListAPIView):
    serializer_class = PhotoSerializer
    permission_classes = [permissions.AllowAny]
    
    def get_queryset(self):
        query = self.request.query_params.get('q', '')
        min_price = self.request.query_params.get('min_price')
        max_price = self.request.query_params.get('max_price')
        photographer = self.request.query_params.get('photographer')
        event = self.request.query_params.get('event')
        
        queryset = Photo.objects.filter(status='available')
        
        if query:
            queryset = queryset.filter(
                Q(title__icontains=query) |
                Q(description__icontains=query) |
                Q(event__name__icontains=query) |
                Q(photographer__username__icontains=query)
            )
        
        if min_price:
            queryset = queryset.filter(price__gte=min_price)
        
        if max_price:
            queryset = queryset.filter(price__lte=max_price)
        
        if photographer:
            queryset = queryset.filter(photographer__username=photographer)
        
        if event:
            queryset = queryset.filter(event__id=event)
        
        return queryset