from django.urls import path
from . import views

urlpatterns = [
    # Events
    path('events/', views.EventListCreateView.as_view(), name='event-list-create'),
    path('events/<int:pk>/', views.EventDetailView.as_view(), name='event-detail'),
    path('events/<int:pk>/photos/', views.EventPhotosView.as_view(), name='event-photos'),
    path('my-events/', views.MyEventsView.as_view(), name='my-events'),
    
    # Photos
    path('', views.PhotoListView.as_view(), name='photo-list'),
    path('upload/', views.PhotoUploadView.as_view(), name='photo-upload'),
    path('<int:pk>/', views.PhotoDetailView.as_view(), name='photo-detail'),
    path('<int:pk>/update/', views.PhotoUpdateView.as_view(), name='photo-update'),
    path('<int:pk>/delete/', views.PhotoDeleteView.as_view(), name='photo-delete'),
    path('<int:pk>/like/', views.PhotoLikeView.as_view(), name='photo-like'),
    path('<int:pk>/comments/', views.PhotoCommentView.as_view(), name='photo-comments'),
    path('my-photos/', views.MyPhotosView.as_view(), name='my-photos'),
    path('featured/', views.FeaturedPhotosView.as_view(), name='featured-photos'),
    
    # Search
    path('search/', views.PhotoSearchView.as_view(), name='photo-search'),
]