from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from django.shortcuts import get_object_or_404
from django.db.models import Sum, Count, Q
from django.utils import timezone
from datetime import timedelta
from .models import Subscription, SubscriptionPayment, SubscriptionPlan, SubscriptionUsage
from .serializers import (
    SubscriptionSerializer, SubscriptionCreateSerializer, 
    SubscriptionPaymentSerializer, SubscriptionPlanSerializer,
    SubscriptionUsageSerializer
)
from payments.mpesa_utils import MPesaService
from payments.models import MPesaTransaction

class SubscriptionPlanListView(generics.ListAPIView):
    queryset = SubscriptionPlan.objects.filter(is_active=True)
    serializer_class = SubscriptionPlanSerializer
    permission_classes = [permissions.AllowAny]

class SubscriptionPlanDetailView(generics.RetrieveAPIView):
    queryset = SubscriptionPlan.objects.filter(is_active=True)
    serializer_class = SubscriptionPlanSerializer
    permission_classes = [permissions.AllowAny]

class MySubscriptionsView(generics.ListAPIView):
    serializer_class = SubscriptionSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return Subscription.objects.filter(user=self.request.user)

class SubscriptionCreateView(generics.CreateAPIView):
    serializer_class = SubscriptionCreateSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        subscription = serializer.save()
        
        # Get the payment record
        payment = SubscriptionPayment.objects.get(subscription=subscription)
        
        # Initiate MPesa STK Push
        try:
            mpesa_service = MPesaService()
            
            response = mpesa_service.stk_push(
                phone_number=payment.phone_number,
                amount=payment.amount,
                account_reference=f"SUB{subscription.id}",
                transaction_desc=f"Subscription - {subscription.get_subscription_type_display()}"
            )
            
            # Create MPesa transaction record
            MPesaTransaction.objects.create(
                transaction_type='subscription',
                merchant_request_id=response['MerchantRequestID'],
                checkout_request_id=response['CheckoutRequestID'],
                phone_number=payment.phone_number,
                amount=payment.amount,
                subscription_payment=payment
            )
            
            # Update payment status
            payment.status = 'processing'
            payment.save()
            
            return Response({
                'subscription': SubscriptionSerializer(subscription).data,
                'payment': SubscriptionPaymentSerializer(payment).data,
                'mpesa_response': response,
                'message': 'Payment request sent to your phone'
            }, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            payment.status = 'failed'
            payment.save()
            
            subscription.status = 'expired'
            subscription.save()
            
            return Response({
                'error': f'Payment initiation failed: {str(e)}'
            }, status=status.HTTP_400_BAD_REQUEST)

class SubscriptionDetailView(generics.RetrieveAPIView):
    serializer_class = SubscriptionSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return Subscription.objects.filter(user=self.request.user)

class SubscriptionCancelView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request, pk):
        subscription = get_object_or_404(
            Subscription, 
            pk=pk, 
            user=request.user
        )
        
        subscription.cancel()
        
        return Response({
            'message': 'Subscription cancelled successfully',
            'subscription': SubscriptionSerializer(subscription).data
        })

class SubscriptionRenewView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request, pk):
        subscription = get_object_or_404(
            Subscription, 
            pk=pk, 
            user=request.user
        )
        
        phone_number = request.data.get('phone_number')
        months = request.data.get('months', 1)
        
        if not phone_number:
            return Response({
                'error': 'Phone number is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Calculate renewal cost
        renewal_cost = subscription.price * months
        
        # Create payment record
        payment = SubscriptionPayment.objects.create(
            subscription=subscription,
            user=request.user,
            amount=renewal_cost,
            phone_number=phone_number,
            is_renewal=True
        )
        
        # Initiate MPesa STK Push
        try:
            mpesa_service = MPesaService()
            
            response = mpesa_service.stk_push(
                phone_number=phone_number,
                amount=renewal_cost,
                account_reference=f"RENEW{subscription.id}",
                transaction_desc=f"Subscription Renewal - {subscription.get_subscription_type_display()}"
            )
            
            # Create MPesa transaction record
            MPesaTransaction.objects.create(
                transaction_type='subscription',
                merchant_request_id=response['MerchantRequestID'],
                checkout_request_id=response['CheckoutRequestID'],
                phone_number=phone_number,
                amount=renewal_cost,
                subscription_payment=payment
            )
            
            # Update payment status
            payment.status = 'processing'
            payment.save()
            
            return Response({
                'payment': SubscriptionPaymentSerializer(payment).data,
                'mpesa_response': response,
                'message': 'Renewal payment request sent to your phone'
            })
            
        except Exception as e:
            payment.status = 'failed'
            payment.save()
            
            return Response({
                'error': f'Payment initiation failed: {str(e)}'
            }, status=status.HTTP_400_BAD_REQUEST)

class MySubscriptionPaymentsView(generics.ListAPIView):
    serializer_class = SubscriptionPaymentSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return SubscriptionPayment.objects.filter(user=self.request.user)

class SubscriptionPaymentDetailView(generics.RetrieveAPIView):
    serializer_class = SubscriptionPaymentSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return SubscriptionPayment.objects.filter(user=self.request.user)

class SubscriptionUsageView(generics.ListAPIView):
    serializer_class = SubscriptionUsageSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        user_subscriptions = Subscription.objects.filter(user=self.request.user)
        return SubscriptionUsage.objects.filter(subscription__in=user_subscriptions)

class SubscriptionAnalyticsView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        user = request.user
        
        if user.user_type == 'admin':
            # Admin can see all subscription analytics
            subscriptions = Subscription.objects.all()
            payments = SubscriptionPayment.objects.all()
        else:
            # Users can only see their own subscriptions
            subscriptions = Subscription.objects.filter(user=user)
            payments = SubscriptionPayment.objects.filter(user=user)
        
        # Calculate analytics
        total_subscriptions = subscriptions.count()
        active_subscriptions = subscriptions.filter(status='active').count()
        total_revenue = payments.filter(status='completed').aggregate(
            total=Sum('amount')
        )['total'] or 0
        
        # Subscription type breakdown
        editing_subs = subscriptions.filter(subscription_type='editing').count()
        storage_subs = subscriptions.filter(subscription_type='storage').count()
        
        # Monthly revenue (last 6 months)
        monthly_revenue = []
        now = timezone.now()
        
        for i in range(6):
            month_start = now.replace(day=1) - timedelta(days=30*i)
            month_end = (month_start + timedelta(days=32)).replace(day=1)
            
            month_revenue = payments.filter(
                payment_date__gte=month_start,
                payment_date__lt=month_end,
                status='completed'
            ).aggregate(total=Sum('amount'))['total'] or 0
            
            monthly_revenue.append({
                'month': month_start.strftime('%B %Y'),
                'revenue': float(month_revenue)
            })
        
        monthly_revenue.reverse()
        
        # Upcoming expirations (next 30 days)
        upcoming_expirations = 0
        if user.user_type == 'admin':
            upcoming_expirations = subscriptions.filter(
                status='active',
                end_date__lte=timezone.now() + timedelta(days=30)
            ).count()
        
        return Response({
            'total_subscriptions': total_subscriptions,
            'active_subscriptions': active_subscriptions,
            'total_revenue': float(total_revenue),
            'editing_subscriptions': editing_subs,
            'storage_subscriptions': storage_subs,
            'monthly_revenue': monthly_revenue,
            'upcoming_expirations': upcoming_expirations,
            'user_type': user.user_type
        })