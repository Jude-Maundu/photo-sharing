#!/usr/bin/env python
"""
Simple Django server starter for Replit
"""
import os
import sys
import django
from django.core.management import execute_from_command_line

if __name__ == '__main__':
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'photoshare.settings')
    
    # Setup Django
    django.setup()
    
    # Run migrations if needed
    from django.core.management.commands.migrate import Command as MigrateCommand
    from django.db import connection
    
    # Check if we need to run migrations
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='django_migrations';")
            if not cursor.fetchone():
                print("Running initial migrations...")
                execute_from_command_line(['manage.py', 'migrate'])
    except:
        print("Running migrations...")
        execute_from_command_line(['manage.py', 'migrate'])
    
    # Create admin user if needed
    from django.contrib.auth import get_user_model
    from django.conf import settings
    
    User = get_user_model()
    if not User.objects.filter(username='admin').exists():
        print("Creating admin user...")
        admin_user = User.objects.create_superuser(
            username='admin',
            email=settings.ADMIN_EMAIL,
            password='admin123',
            user_type='admin'
        )
        print(f"Admin user created: {admin_user.email}")
    
    # Create subscription plans if needed
    from subscriptions.models import SubscriptionPlan
    
    if not SubscriptionPlan.objects.exists():
        print("Creating subscription plans...")
        
        SubscriptionPlan.objects.create(
            name='Photo Editing Pro',
            subscription_type='editing',
            description='Access to advanced photo editing tools and filters',
            monthly_price=250,
            quarterly_price=700,
            annual_price=2500,
            features=[
                'Advanced photo editing tools',
                'Professional filters',
                'Batch processing',
                'Color correction',
                'HDR processing'
            ]
        )
        
        SubscriptionPlan.objects.create(
            name='Extra Storage',
            subscription_type='storage',
            description='Expand your storage capacity to 5GB',
            monthly_price=1000,
            quarterly_price=2800,
            annual_price=10000,
            features=[
                '5GB storage capacity',
                'Unlimited photo uploads',
                'Backup and sync',
                'Priority support'
            ],
            storage_limit_mb=5000
        )
        
        print("Subscription plans created.")
    
    print("Starting PhotoShare server...")
    print("Access the application at the provided URL")
    print("Admin panel: /admin/ (username: admin, password: admin123)")
    
    # Start development server
    execute_from_command_line(['manage.py', 'runserver', '0.0.0.0:8000'])