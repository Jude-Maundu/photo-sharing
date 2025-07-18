# PhotoShare - Event Photography Platform

## Project Overview
A comprehensive photo and video sharing platform for event photographers built with Django backend and responsive frontend. The platform allows photographers to upload event photos, customers to purchase them via MPesa, and includes subscription-based features.

## Key Features
- **User Management**: Customer, Photographer, and Admin roles
- **Photo Management**: Upload, watermarking, thumbnails, and secure downloads
- **Event Organization**: Create and manage photography events
- **Payment Integration**: MPesa STK Push for secure transactions
- **Subscription System**: Monthly subscriptions for editing tools and extra storage
- **Mobile-First Design**: Responsive web interface optimized for mobile devices
- **Automated Tasks**: Photo cleanup, user management, and analytics

## Technical Architecture

### Backend (Django)
- **Django 4.2+** with REST API
- **PostgreSQL/SQLite** database
- **Celery** for background tasks
- **Redis** for caching and task queue
- **MPesa API** integration for payments
- **Pillow** for image processing
- **Email** notifications

### Frontend
- **Responsive HTML/CSS/JS** with Tailwind CSS
- **Mobile-first** design approach
- **Progressive Web App** features
- **Real-time** notifications and updates

### Apps Structure
- `accounts/` - User management and authentication
- `photos/` - Photo and event management
- `payments/` - MPesa integration and photo purchases
- `subscriptions/` - Subscription plans and payments
- `frontend/` - Web interface templates

## Configuration

### Environment Variables
- `SECRET_KEY` - Django secret key
- `DEBUG` - Development mode
- `DATABASE_URL` - Database connection
- `REDIS_URL` - Redis connection
- `EMAIL_*` - Email configuration
- `MPESA_*` - MPesa API credentials
- `ADMIN_EMAIL` - Admin user email

### Subscription Pricing
- **Editing Features**: KES 250/month
- **Extra Storage**: KES 1000/month
- **Platform Commission**: 10% on photo sales
- **Storage Limits**: 100MB (free), 5GB (premium)

### Auto-Deletion Rules
- **Photos**: Deleted after 6 months
- **Inactive Users**: Marked inactive after 3 months

## User Roles & Permissions

### Customer
- Browse and search photos
- Purchase photos via MPesa
- Download purchased photos
- Like and comment on photos
- View purchase history

### Photographer
- Create and manage events
- Upload and organize photos
- Set photo prices
- View sales analytics
- Subscribe to premium features
- Receive payments (90% of sale price)

### Admin
- Manage all users and content
- View platform analytics
- Configure system settings
- Handle disputes and support
- Receive platform commission (10%)

## API Endpoints

### Authentication
- `POST /api/auth/register/` - User registration
- `POST /api/auth/login/` - User login
- `POST /api/auth/logout/` - User logout
- `GET /api/auth/profile/` - User profile

### Photos & Events
- `GET /api/photos/` - List photos
- `POST /api/photos/upload/` - Upload photo
- `GET /api/photos/events/` - List events
- `POST /api/photos/events/` - Create event

### Payments
- `POST /api/payments/purchase/` - Purchase photo
- `GET /api/payments/purchases/` - Purchase history
- `GET /api/payments/download/{id}/` - Download photo

### Subscriptions
- `GET /api/subscriptions/plans/` - List subscription plans
- `POST /api/subscriptions/subscribe/` - Subscribe to plan
- `GET /api/subscriptions/` - User subscriptions

## Development Setup

1. Install dependencies (Django, Pillow, etc.)
2. Set up environment variables
3. Run migrations: `python manage.py migrate`
4. Create superuser: `python manage.py createsuperuser`
5. Start server: `python run.py`

## Deployment Considerations

- Use PostgreSQL for production
- Configure Redis for task queue
- Set up Celery workers for background tasks
- Configure email service (Gmail/SendGrid)
- Set up MPesa sandbox/production credentials
- Configure file storage (AWS S3/local)
- Set up proper logging and monitoring

## Recent Changes
- Created comprehensive Django project structure
- Implemented user authentication with custom User model
- Built photo upload and management system
- Integrated MPesa payment processing
- Created subscription management system
- Developed responsive frontend interface
- Set up background task processing with Celery
- Implemented auto-deletion and cleanup tasks

## Next Steps
- Test MPesa integration with sandbox
- Implement photo editing features
- Add real-time notifications
- Optimize image processing
- Add analytics dashboard
- Deploy to production server

## User Preferences
- Mobile-first responsive design
- Kenyan market focus with MPesa integration
- Professional photography workflow
- Automated business processes
- Secure payment handling