# PhotoShare - Event Photography Platform

A comprehensive photo and video sharing platform for event photographers built with Django and mobile-first design.

## Features

### For Photographers
- Upload and organize event photos
- Automatic watermarking and thumbnail generation
- Set custom pricing for photos
- Track sales and earnings
- Subscribe to editing tools (KES 250/month)
- Expand storage capacity (KES 1000/month)
- Receive 90% of photo sale revenue

### For Customers
- Browse and search event photos
- Secure MPesa payments
- Instant photo downloads
- Like and comment on photos
- Purchase history tracking

### For Admins
- Comprehensive user management
- Sales and subscription analytics
- Platform commission tracking (10%)
- System configuration and monitoring

## Technology Stack

- **Backend**: Django 5.2 with REST API
- **Database**: SQLite (development), PostgreSQL (production)
- **Task Queue**: Celery with Redis
- **Payments**: MPesa STK Push integration
- **Frontend**: Responsive HTML/CSS/JavaScript
- **Image Processing**: Pillow (PIL)
- **Authentication**: Token-based authentication

## Installation

1. Clone the repository:
```bash
git clone https://github.com/yourusername/photoshare.git
cd photoshare
```

2. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Set up environment variables:
```bash
cp .env.example .env
# Edit .env with your configuration
```

5. Run migrations:
```bash
python manage.py migrate
```

6. Create a superuser:
```bash
python manage.py createsuperuser
```

7. Start the development server:
```bash
python start_server.py
```

## Configuration

### Environment Variables

Create a `.env` file with the following variables:

```env
# Django
SECRET_KEY=your-secret-key-here
DEBUG=True

# Database
DATABASE_URL=sqlite:///./db.sqlite3

# Redis
REDIS_URL=redis://localhost:6379

# Email
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password
DEFAULT_FROM_EMAIL=noreply@photoshare.com

# MPesa
MPESA_CONSUMER_KEY=your-consumer-key
MPESA_CONSUMER_SECRET=your-consumer-secret
MPESA_SHORTCODE=your-shortcode
MPESA_PASSKEY=your-passkey
MPESA_ENVIRONMENT=sandbox
MPESA_CALLBACK_URL=https://your-domain.com/api/payments/mpesa/callback/

# Admin
ADMIN_EMAIL=admin@photoshare.com
```

### MPesa Setup

1. Register for MPesa Daraja API at https://developer.safaricom.co.ke/
2. Create a new app and get your consumer key and secret
3. Set up your shortcode and passkey
4. Configure your callback URL
5. Update the `.env` file with your credentials

## Usage

### Admin Panel

Access the admin panel at `/admin/` with your superuser credentials to:
- Manage users and roles
- Monitor photo uploads and sales
- View analytics and reports
- Configure system settings

### API Endpoints

The platform provides RESTful API endpoints:

- `POST /api/auth/register/` - User registration
- `POST /api/auth/login/` - User login
- `GET /api/photos/` - List photos
- `POST /api/photos/upload/` - Upload photo
- `POST /api/payments/purchase/` - Purchase photo
- `GET /api/subscriptions/plans/` - List subscription plans

### Background Tasks

The system uses Celery for background processing:
- Photo watermarking and thumbnail generation
- Automatic cleanup of old photos (6 months)
- User inactivity management (3 months)
- Email notifications
- Analytics generation

To run Celery worker:
```bash
celery -A photoshare worker --loglevel=info
```

## Deployment

### Production Checklist

1. Set `DEBUG=False` in production
2. Configure PostgreSQL database
3. Set up Redis for caching and tasks
4. Configure email service (Gmail/SendGrid)
5. Set up MPesa production credentials
6. Configure file storage (AWS S3 recommended)
7. Set up SSL/TLS certificates
8. Configure proper logging
9. Set up monitoring and backups

### Docker Deployment

```bash
# Build and run with Docker
docker-compose up --build
```

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Contributing

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add some amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## Support

For support, email support@photoshare.com or create an issue in the GitHub repository.

## Changelog

### Version 1.0.0 (2024-01-01)
- Initial release
- User management system
- Photo upload and management
- MPesa payment integration
- Subscription system
- Mobile-first responsive design
- Background task processing
- Admin panel and analytics