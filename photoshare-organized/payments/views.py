from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from django.shortcuts import get_object_or_404
from django.http import HttpResponse, Http404
from django.db.models import Sum, Count, Q
from django.utils import timezone
from datetime import datetime, timedelta
import json
from .models import PhotoPurchase, MPesaTransaction, PhotographerEarnings, PhotoDownload
from .serializers import (
    PhotoPurchaseSerializer, PhotoPurchaseCreateSerializer,
    MPesaTransactionSerializer, PhotographerEarningsSerializer
)
from .mpesa_utils import MPesaService, process_mpesa_callback
from photos.models import Photo

class PhotoPurchaseCreateView(generics.CreateAPIView):
    serializer_class = PhotoPurchaseCreateSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        purchase = serializer.save()
        
        # Initiate MPesa STK Push
        try:
            mpesa_service = MPesaService()
            
            response = mpesa_service.stk_push(
                phone_number=purchase.buyer_phone,
                amount=purchase.amount,
                account_reference=f"PHOTO{purchase.id}",
                transaction_desc=f"Photo purchase - {purchase.photo.title}"
            )
            
            # Create MPesa transaction record
            mpesa_transaction = MPesaTransaction.objects.create(
                transaction_type='purchase',
                merchant_request_id=response['MerchantRequestID'],
                checkout_request_id=response['CheckoutRequestID'],
                phone_number=purchase.buyer_phone,
                amount=purchase.amount,
                photo_purchase=purchase
            )
            
            # Update purchase status
            purchase.status = 'processing'
            purchase.save()
            
            return Response({
                'purchase': PhotoPurchaseSerializer(purchase).data,
                'mpesa_response': response,
                'message': 'Payment request sent to your phone'
            }, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            purchase.status = 'failed'
            purchase.save()
            
            return Response({
                'error': f'Payment initiation failed: {str(e)}'
            }, status=status.HTTP_400_BAD_REQUEST)

class MyPurchasesView(generics.ListAPIView):
    serializer_class = PhotoPurchaseSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return PhotoPurchase.objects.filter(buyer=self.request.user)

class PurchaseDetailView(generics.RetrieveAPIView):
    serializer_class = PhotoPurchaseSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return PhotoPurchase.objects.filter(buyer=self.request.user)

class PhotoDownloadView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request, pk):
        purchase = get_object_or_404(
            PhotoPurchase, 
            pk=pk, 
            buyer=request.user
        )
        
        if not purchase.can_download:
            return Response({
                'error': 'Download not available or expired'
            }, status=status.HTTP_403_FORBIDDEN)
        
        # Check if original image exists
        if not purchase.photo.original_image:
            return Response({
                'error': 'Original image not found'
            }, status=status.HTTP_404_NOT_FOUND)
        
        # Track download
        PhotoDownload.objects.create(
            purchase=purchase,
            ip_address=request.META.get('REMOTE_ADDR', ''),
            user_agent=request.META.get('HTTP_USER_AGENT', '')
        )
        
        # Increment download count
        purchase.increment_download()
        
        # Return file URL or redirect
        return Response({
            'download_url': purchase.photo.original_image.url,
            'downloads_remaining': purchase.download_limit - purchase.download_count
        })

class PhotographerEarningsView(generics.ListAPIView):
    serializer_class = PhotographerEarningsSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        if self.request.user.user_type != 'photographer':
            return PhotographerEarnings.objects.none()
        return PhotographerEarnings.objects.filter(photographer=self.request.user)

class PhotographerSalesView(generics.ListAPIView):
    serializer_class = PhotoPurchaseSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        if self.request.user.user_type != 'photographer':
            return PhotoPurchase.objects.none()
        return PhotoPurchase.objects.filter(photographer=self.request.user)

class MPesaCallbackView(APIView):
    permission_classes = []  # No authentication required for callback
    
    def post(self, request):
        try:
            callback_data = request.data
            success = process_mpesa_callback(callback_data)
            
            if success:
                return Response({'message': 'Callback processed successfully'})
            else:
                return Response({'error': 'Failed to process callback'}, 
                              status=status.HTTP_400_BAD_REQUEST)
                              
        except Exception as e:
            return Response({'error': str(e)}, 
                          status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class MPesaQueryView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request, checkout_request_id):
        try:
            transaction = get_object_or_404(
                MPesaTransaction, 
                checkout_request_id=checkout_request_id
            )
            
            # Only allow owner to query their transaction
            if (transaction.photo_purchase and 
                transaction.photo_purchase.buyer != request.user):
                return Response({'error': 'Not authorized'}, 
                              status=status.HTTP_403_FORBIDDEN)
            
            mpesa_service = MPesaService()
            result = mpesa_service.query_transaction(checkout_request_id)
            
            return Response({
                'transaction': MPesaTransactionSerializer(transaction).data,
                'mpesa_result': result
            })
            
        except Exception as e:
            return Response({'error': str(e)}, 
                          status=status.HTTP_400_BAD_REQUEST)

class PaymentAnalyticsView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        user = request.user
        
        # Admin can see all analytics
        if user.user_type == 'admin':
            purchases = PhotoPurchase.objects.filter(status='completed')
            earnings = PhotographerEarnings.objects.all()
        # Photographers can see their sales
        elif user.user_type == 'photographer':
            purchases = PhotoPurchase.objects.filter(
                photographer=user, 
                status='completed'
            )
            earnings = PhotographerEarnings.objects.filter(photographer=user)
        # Customers can see their purchases
        else:
            purchases = PhotoPurchase.objects.filter(
                buyer=user, 
                status='completed'
            )
            earnings = PhotographerEarnings.objects.none()
        
        # Calculate analytics
        total_sales = purchases.aggregate(total=Sum('amount'))['total'] or 0
        total_transactions = purchases.count()
        total_earnings = earnings.aggregate(total=Sum('amount'))['total'] or 0
        
        # Monthly breakdown
        now = timezone.now()
        monthly_sales = []
        for i in range(6):  # Last 6 months
            month_start = now.replace(day=1) - timedelta(days=30*i)
            month_end = (month_start + timedelta(days=32)).replace(day=1)
            
            month_total = purchases.filter(
                purchase_date__gte=month_start,
                purchase_date__lt=month_end
            ).aggregate(total=Sum('amount'))['total'] or 0
            
            monthly_sales.append({
                'month': month_start.strftime('%B %Y'),
                'sales': float(month_total)
            })
        
        monthly_sales.reverse()
        
        return Response({
            'total_sales': float(total_sales),
            'total_transactions': total_transactions,
            'total_earnings': float(total_earnings),
            'monthly_sales': monthly_sales,
            'user_type': user.user_type
        })