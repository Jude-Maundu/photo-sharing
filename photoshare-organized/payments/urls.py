from django.urls import path
from . import views

urlpatterns = [
    # Photo purchases
    path('purchase/', views.PhotoPurchaseCreateView.as_view(), name='photo-purchase'),
    path('purchases/', views.MyPurchasesView.as_view(), name='my-purchases'),
    path('purchases/<int:pk>/', views.PurchaseDetailView.as_view(), name='purchase-detail'),
    path('download/<int:pk>/', views.PhotoDownloadView.as_view(), name='photo-download'),
    
    # Photographer earnings
    path('earnings/', views.PhotographerEarningsView.as_view(), name='photographer-earnings'),
    path('sales/', views.PhotographerSalesView.as_view(), name='photographer-sales'),
    
    # MPesa callbacks
    path('mpesa/callback/', views.MPesaCallbackView.as_view(), name='mpesa-callback'),
    path('mpesa/query/<str:checkout_request_id>/', views.MPesaQueryView.as_view(), name='mpesa-query'),
    
    # Analytics
    path('analytics/', views.PaymentAnalyticsView.as_view(), name='payment-analytics'),
]