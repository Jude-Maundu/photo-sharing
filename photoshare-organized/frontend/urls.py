from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('login/', views.index, name='login'),
    path('register/', views.index, name='register'),
    path('dashboard/', views.index, name='dashboard'),
    path('photos/', views.index, name='photos'),
    path('events/', views.index, name='events'),
    path('subscriptions/', views.index, name='subscriptions'),
    path('profile/', views.index, name='profile'),
    path('admin-panel/', views.index, name='admin-panel'),
]