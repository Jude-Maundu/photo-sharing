from django.urls import path
from . import views

urlpatterns = [
    # Subscription plans
    path('plans/', views.SubscriptionPlanListView.as_view(), name='subscription-plans'),
    path('plans/<int:pk>/', views.SubscriptionPlanDetailView.as_view(), name='subscription-plan-detail'),
    
    # User subscriptions
    path('', views.MySubscriptionsView.as_view(), name='my-subscriptions'),
    path('subscribe/', views.SubscriptionCreateView.as_view(), name='subscribe'),
    path('<int:pk>/', views.SubscriptionDetailView.as_view(), name='subscription-detail'),
    path('<int:pk>/cancel/', views.SubscriptionCancelView.as_view(), name='subscription-cancel'),
    path('<int:pk>/renew/', views.SubscriptionRenewView.as_view(), name='subscription-renew'),
    
    # Subscription payments
    path('payments/', views.MySubscriptionPaymentsView.as_view(), name='my-subscription-payments'),
    path('payments/<int:pk>/', views.SubscriptionPaymentDetailView.as_view(), name='subscription-payment-detail'),
    
    # Usage tracking
    path('usage/', views.SubscriptionUsageView.as_view(), name='subscription-usage'),
    
    # Analytics
    path('analytics/', views.SubscriptionAnalyticsView.as_view(), name='subscription-analytics'),
]