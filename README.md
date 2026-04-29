# Cloud Cost Optimization Dashboard

A comprehensive Django-based application for monitoring, analyzing, and optimizing AWS cloud costs using the AWS Cost Explorer API.

## Features

### Cost Monitoring
- Real-time AWS cost tracking across all services
- Daily and monthly cost aggregation
- Service-wise cost breakdown
- Historical cost analysis with trends
- Cost forecasting for future months

### Anomaly Detection
- Automatic detection of unusual spending patterns
- Statistical analysis using standard deviation
- Severity-based alerts (Low, Medium, High, Critical)
- Customizable detection thresholds
- Anomaly acknowledgment tracking

### Cost Optimization
- AI-powered cost optimization recommendations
- Service-specific optimization strategies
- Estimated savings calculation
- Implementation difficulty assessment
- Priority scoring system
- Track implementation status

### Advanced Features
- Role-based access control
- Comprehensive audit logging
- Security headers implementation
- Data encryption support
- REST API endpoints
- Interactive dashboard with charts
- Mobile-responsive design

## Technology Stack

| Layer | Technology |
|-------|-----------|
| **Frontend** | HTML5, Bootstrap 5, Chart.js |
| **Backend** | Django 4.2, Django REST Framework |
| **Database** | SQLite (dev), PostgreSQL (production) |
| **Cloud** | AWS Cost Explorer API, AWS Lambda |
| **Caching** | Redis (optional) |
| **Task Queue** | Celery (optional) |

## Project Structure

```
cloud_cost_dashboard/
├── cloud_cost_dashboard/     # Main Django app
│   ├── settings.py          # Django settings
│   ├── urls.py              # URL routing
│   ├── wsgi.py              # WSGI configuration
│   └── __init__.py
├── dashboard/                # Dashboard app
│   ├── models.py            # Data models
│   ├── views.py             # View logic
│   ├── serializers.py       # DRF serializers
│   ├── urls.py              # App URLs
│   ├── auth_views.py        # Authentication views
│   ├── admin.py             # Admin configuration
│   ├── apps.py              # App configuration
│   ├── middleware.py        # Custom middleware
│   └── services/            # Business logic
│       ├── aws_cost_service.py      # AWS API integration
│       ├── anomaly_detector.py      # Anomaly detection
│       └── optimizer.py             # Recommendations engine
├── templates/                # HTML templates
│   └── dashboard/
│       ├── index.html       # Main dashboard
│       ├── login.html       # Login page
│       └── register.html    # Registration page
├── manage.py                # Django management
├── requirements.txt         # Python dependencies
├── .env.example            # Environment variables template
└── README.md               # This file
```

## Installation

### Prerequisites
- Python 3.8+
- pip
- virtualenv (recommended)
- AWS Account (for real data)

### Setup Steps

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd cloud_cost_dashboard
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment**
   ```bash
   cp .env.example .env
   # Edit .env and add your AWS credentials (optional)
   ```

5. **Run migrations**
   ```bash
   python manage.py migrate
   ```

6. **Create superuser**
   ```bash
   python manage.py createsuperuser
   ```

7. **Run development server**
   ```bash
   python manage.py runserver
   ```

8. **Access the application**
   - Dashboard: `http://localhost:8000/dashboard/`
   - Admin: `http://localhost:8000/admin/`
   - API: `http://localhost:8000/api/`

## Configuration

### AWS Credentials
1. Get your AWS Access Key and Secret Key from AWS IAM Console
2. Add them to `.env`:
   ```
   AWS_ACCESS_KEY_ID=your-key
   AWS_SECRET_ACCESS_KEY=your-secret
   AWS_REGION=us-east-1
   ```

### Database (PostgreSQL)
For production, use PostgreSQL:
1. Install PostgreSQL
2. Create database: `createdb cloud_cost_db`
3. Update `.env`:
   ```
   DATABASE_URL=postgresql://user:password@localhost:5432/cloud_cost_db
   ```

### Redis Caching (Optional)
1. Install Redis: `brew install redis` (macOS) or `apt-get install redis-server` (Linux)
2. Update `settings.py` to enable Redis caching

## Usage

### Dashboard Overview
- **Overview Tab**: View KPIs, cost trends, and service breakdown
- **Costs Tab**: Detailed cost breakdown by service and date
- **Anomalies Tab**: View and acknowledge detected cost anomalies
- **Recommendations Tab**: View cost optimization suggestions
- **Forecasts Tab**: 30-day cost forecast

### API Endpoints

#### Costs
- `GET /api/costs/` - List all costs
- `GET /api/costs/by_service/` - Costs aggregated by service
- `GET /api/costs/daily_trend/` - Daily cost trend
- `GET /api/costs/service_trend/` - Service-specific trend
- `POST /api/costs/refresh_costs/` - Refresh from AWS

#### Anomalies
- `GET /api/anomalies/` - List anomalies
- `POST /api/anomalies/detect_anomalies/` - Run detection
- `POST /api/anomalies/{id}/acknowledge/` - Acknowledge anomaly
- `GET /api/anomalies/statistics/` - Anomaly statistics

#### Recommendations
- `GET /api/recommendations/` - List recommendations
- `GET /api/recommendations/summary/` - Recommendations summary
- `POST /api/recommendations/generate_recommendations/` - Generate new recommendations
- `POST /api/recommendations/{id}/implement/` - Mark as implemented
- `POST /api/recommendations/{id}/dismiss/` - Dismiss recommendation

#### Dashboard
- `GET /api/summary/` - Dashboard summary data

### Admin Panel
1. Login to `http://localhost:8000/admin/`
2. Manage:
   - Service Costs
   - Cost Anomalies
   - Optimization Recommendations
   - Daily Cost Summaries
   - AWS Credentials

## Security Features

### Implemented
- CSRF protection on all forms
- SQL injection prevention (ORM)
- XSS protection
- Secure password hashing
- HTTPS headers (in production)
- Request logging and audit trails
- Role-based access control
- Secure session management

### Recommendations
1. Use HTTPS in production
2. Set `SECURE_SSL_REDIRECT=True` in production
3. Use strong `SECRET_KEY`
4. Store AWS credentials in AWS Secrets Manager
5. Enable MFA for AWS accounts
6. Regularly rotate AWS access keys
7. Use least privilege IAM policies
8. Enable CloudTrail for audit logging

## Customization

### Adding New Metrics
1. Update `ServiceCost` model in `models.py`
2. Create migration: `python manage.py makemigrations`
3. Update serializer in `serializers.py`
4. Update API views in `views.py`

### Customizing Anomaly Detection
Edit `/dashboard/services/anomaly_detector.py`:
- Adjust `std_dev_multiplier` for detection sensitivity
- Modify severity calculation in `_calculate_severity()`
- Add custom detection algorithms

### Customizing Recommendations
Edit `/dashboard/services/optimizer.py`:
- Add new service recommendations in `RECOMMENDATIONS` dict
- Adjust `high_cost_threshold` values
- Modify priority scoring logic

## Deployment

### Heroku
1. Install Heroku CLI
2. Create Procfile:
   ```
   web: gunicorn cloud_cost_dashboard.wsgi
   ```
3. Deploy:
   ```bash
   heroku create
   heroku config:set SECRET_KEY=your-secret-key
   git push heroku main
   ```

### AWS Elastic Beanstalk
1. Install EB CLI
2. Initialize: `eb init`
3. Deploy: `eb create cloud-cost-dashboard`

### Docker
```dockerfile
FROM python:3.11
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["gunicorn", "cloud_cost_dashboard.wsgi"]
```

## Troubleshooting

### No data showing in dashboard
1. Check AWS credentials in `.env`
2. Verify IAM user has `ce:GetCostAndUsage` permission
3. Wait 24 hours for initial AWS cost data
4. Run `python manage.py shell` and manually trigger data refresh

### Database errors
1. Run migrations: `python manage.py migrate`
2. Check database connection
3. Verify PostgreSQL is running (if using production DB)

### API 401 errors
1. Ensure user is authenticated
2. Check CSRF token in requests
3. Verify JWT token (if using token auth)

## Performance Optimization

### Caching
- API responses cached for 1 hour
- Dashboard summary cached for 5 minutes
- Configure Redis for better performance

### Database
- Add database indexes on frequently queried fields
- Use PostgreSQL in production (faster than SQLite)
- Regular database backups

### Frontend
- Lazy load charts using Chart.js
- Implement pagination for large datasets
- Use CDN for static assets

## Contributing

1. Fork the repository
2. Create feature branch: `git checkout -b feature/your-feature`
3. Commit changes: `git commit -am 'Add feature'`
4. Push to branch: `git push origin feature/your-feature`
5. Submit pull request

## License

This project is licensed under the MIT License - see LICENSE file for details.

## Support

For issues, questions, or suggestions:
1. Check existing GitHub issues
2. Create a new issue with detailed description
3. Include error logs and steps to reproduce
4. Join our community Discord for discussions

## Roadmap

- [ ] Multi-cloud support (Azure, GCP)
- [ ] Machine learning-based forecasting
- [ ] Email alerts for anomalies
- [ ] Budget threshold notifications
- [ ] Slack/Teams integration
- [ ] Mobile app
- [ ] Advanced filtering and grouping
- [ ] Custom report generation
- [ ] RI/Savings Plans recommendations
- [ ] Cost allocation tags analysis

## Acknowledgments

- AWS Cost Explorer API documentation
- Django REST Framework community
- Bootstrap community
- Chart.js for charting library

## Contact

For questions or feedback, reach out to:
- Email: support@cloudcostdashboard.com
- Twitter: [@cloudcostdash](https://twitter.com/cloudcostdash)
- GitHub: [issues](https://github.com/yourusername/cloud-cost-dashboard/issues)

---

**Last Updated**: January 2025
**Version**: 1.0.0
