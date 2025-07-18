import requests
import base64
from datetime import datetime
from django.conf import settings
from .models import MPesaTransaction
import json

class MPesaService:
    def __init__(self):
        self.consumer_key = settings.MPESA_CONSUMER_KEY
        self.consumer_secret = settings.MPESA_CONSUMER_SECRET
        self.shortcode = settings.MPESA_SHORTCODE
        self.passkey = settings.MPESA_PASSKEY
        self.environment = settings.MPESA_ENVIRONMENT
        
        if self.environment == 'sandbox':
            self.base_url = 'https://sandbox.safaricom.co.ke'
        else:
            self.base_url = 'https://api.safaricom.co.ke'
    
    def get_access_token(self):
        """Get access token from MPesa API"""
        url = f"{self.base_url}/oauth/v1/generate?grant_type=client_credentials"
        
        # Encode credentials
        credentials = f"{self.consumer_key}:{self.consumer_secret}"
        encoded_credentials = base64.b64encode(credentials.encode()).decode()
        
        headers = {
            'Authorization': f'Basic {encoded_credentials}',
            'Content-Type': 'application/json'
        }
        
        response = requests.get(url, headers=headers)
        
        if response.status_code == 200:
            return response.json()['access_token']
        else:
            raise Exception(f"Failed to get access token: {response.text}")
    
    def generate_password(self):
        """Generate password for STK push"""
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        data_to_encode = f"{self.shortcode}{self.passkey}{timestamp}"
        encoded_password = base64.b64encode(data_to_encode.encode()).decode()
        return encoded_password, timestamp
    
    def stk_push(self, phone_number, amount, account_reference, transaction_desc):
        """Initiate STK push"""
        access_token = self.get_access_token()
        password, timestamp = self.generate_password()
        
        # Format phone number
        if phone_number.startswith('0'):
            phone_number = '254' + phone_number[1:]
        elif phone_number.startswith('+254'):
            phone_number = phone_number[1:]
        
        url = f"{self.base_url}/mpesa/stkpush/v1/processrequest"
        
        headers = {
            'Authorization': f'Bearer {access_token}',
            'Content-Type': 'application/json'
        }
        
        payload = {
            "BusinessShortCode": self.shortcode,
            "Password": password,
            "Timestamp": timestamp,
            "TransactionType": "CustomerPayBillOnline",
            "Amount": int(amount),
            "PartyA": phone_number,
            "PartyB": self.shortcode,
            "PhoneNumber": phone_number,
            "CallBackURL": settings.MPESA_CALLBACK_URL,
            "AccountReference": account_reference,
            "TransactionDesc": transaction_desc
        }
        
        response = requests.post(url, json=payload, headers=headers)
        
        if response.status_code == 200:
            return response.json()
        else:
            raise Exception(f"STK Push failed: {response.text}")
    
    def query_transaction(self, checkout_request_id):
        """Query transaction status"""
        access_token = self.get_access_token()
        password, timestamp = self.generate_password()
        
        url = f"{self.base_url}/mpesa/stkpushquery/v1/query"
        
        headers = {
            'Authorization': f'Bearer {access_token}',
            'Content-Type': 'application/json'
        }
        
        payload = {
            "BusinessShortCode": self.shortcode,
            "Password": password,
            "Timestamp": timestamp,
            "CheckoutRequestID": checkout_request_id
        }
        
        response = requests.post(url, json=payload, headers=headers)
        
        if response.status_code == 200:
            return response.json()
        else:
            raise Exception(f"Query failed: {response.text}")

def process_mpesa_callback(callback_data):
    """Process MPesa callback data"""
    try:
        # Extract callback data
        stk_callback = callback_data.get('Body', {}).get('stkCallback', {})
        
        merchant_request_id = stk_callback.get('MerchantRequestID')
        checkout_request_id = stk_callback.get('CheckoutRequestID')
        result_code = stk_callback.get('ResultCode')
        result_desc = stk_callback.get('ResultDesc')
        
        # Find the transaction
        try:
            transaction = MPesaTransaction.objects.get(
                checkout_request_id=checkout_request_id
            )
        except MPesaTransaction.DoesNotExist:
            return False
        
        # Update transaction status
        transaction.result_code = str(result_code)
        transaction.result_desc = result_desc
        
        if result_code == 0:  # Success
            transaction.status = 'success'
            
            # Extract callback metadata
            callback_metadata = stk_callback.get('CallbackMetadata', {})
            items = callback_metadata.get('Item', [])
            
            for item in items:
                if item.get('Name') == 'MpesaReceiptNumber':
                    transaction.mpesa_receipt_number = item.get('Value', '')
                elif item.get('Name') == 'TransactionDate':
                    transaction.transaction_date = datetime.fromtimestamp(
                        int(item.get('Value', 0))
                    )
            
            # Update related purchase or subscription
            if transaction.photo_purchase:
                transaction.photo_purchase.status = 'completed'
                transaction.photo_purchase.mpesa_transaction_id = transaction.mpesa_receipt_number
                transaction.photo_purchase.save()
                
                # Create photographer earnings
                from .models import PhotographerEarnings
                PhotographerEarnings.objects.create(
                    photographer=transaction.photo_purchase.photographer,
                    purchase=transaction.photo_purchase,
                    amount=transaction.photo_purchase.photographer_amount
                )
            
            elif transaction.subscription_payment:
                transaction.subscription_payment.status = 'completed'
                transaction.subscription_payment.transaction_id = transaction.mpesa_receipt_number
                transaction.subscription_payment.save()
                
                # Extend user subscription
                subscription = transaction.subscription_payment.subscription
                subscription.user.extend_subscription(
                    subscription.subscription_type,
                    subscription.duration_months
                )
        
        else:  # Failed
            transaction.status = 'failed'
            
            # Update related purchase or subscription
            if transaction.photo_purchase:
                transaction.photo_purchase.status = 'failed'
                transaction.photo_purchase.save()
            
            elif transaction.subscription_payment:
                transaction.subscription_payment.status = 'failed'
                transaction.subscription_payment.save()
        
        transaction.save()
        return True
        
    except Exception as e:
        # Log error
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Error processing MPesa callback: {str(e)}")
        return False