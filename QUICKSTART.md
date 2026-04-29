# Cloud Cost Dashboard - Quick Start Guide

Get up and running with the Cloud Cost Optimization Dashboard in 5 minutes!

## 1. Initial Setup (2 minutes)

```bash
# Clone or download the project
cd cloud_cost_dashboard

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment template
cp .env.example .env

# Run migrations
python manage.py migrate

# Create admin account
python manage.py createsuperuser
```

## 2. Configure AWS (Optional but Recommended)

To connect to real AWS data:

1. Get AWS Access Key from [IAM Console](https://console.aws.amazon.com/iam/)
2. Edit `.env` and add:
   ```
   AWS_ACCESS_KEY_ID=your-access-key
   AWS_SECRET_ACCESS_KEY=your-secret-key
   AWS_REGION=us-east-1
   ```
3. Ensure your IAM user has `ce:GetCostAndUsage` permission

**Don't have AWS? No problem!** The app generates realistic mock data automatically.

## 3. Start the Server

```bash
python manage.py runserver
```

The dashboard is now available at: **http://localhost:8000**

## 4. Access the Dashboard

| URL | Purpose | Credentials |
|-----|---------|-------------|
| `http://localhost:8000/` | Home | Any user |
| `http://localhost:8000/login/` | Login | username/password |
| `http://localhost:8000/register/` | Register | Create new account |
| `http://localhost:8000/dashboard/` | Dashboard | Requires login |
| `http://localhost:8000/admin/` | Admin Panel | Superuser only |
| `http://localhost:8000/api/` | REST API | Requires login |

## 5. Sync Data (Optional)

To manually sync AWS costs and generate insights:

```bash
# Sync costs only
python manage.py sync_costs --days 30

# Sync + detect anomalies
python manage.py sync_costs --days 30 --detect-anomalies

# Sync + recommendations
python manage.py sync_costs --days 30 --generate-recommendations

# Do everything
python manage.py sync_costs --days 30 --all
```

## Common Tasks

### Create a new user
```bash
python manage.py createsuperuser
```

### Reset database
```bash
python manage.py flush
python manage.py migrate
```

### View API documentation
Visit: `http://localhost:8000/api/`

### Access admin panel
1. Go to `http://localhost:8000/admin/`
2. Login with superuser credentials
3. Manage costs, anomalies, and recommendations

### Check logs
```bash
tail -f logs/django.log
```

## Using the Dashboard

### 1. **Overview Tab**
   - View total monthly cost
   - See daily average spending
   - Check active anomalies count
   - Potential monthly savings
   - Cost trends and service breakdown

### 2. **Costs Tab**
   - View all service costs
   - Filter by service or date
   - Export cost data
   - Track cost history

### 3. **Anomalies Tab**
   - Review detected anomalies
   - Check severity levels
   - Acknowledge anomalies
   - View deviation percentage

### 4. **Recommendations Tab**
   - Browse optimization suggestions
   - See potential savings
   - Check implementation difficulty
   - Mark as implemented or dismissed

### 5. **Forecasts Tab**
   - View 30-day cost forecast
   - Plan budget
   - Monitor trends

## REST API Examples

### Get Dashboard Summary
```bash
curl http://localhost:8000/api/summary/ \
  -H "Cookie: sessionid=your-session-id"
```

### List Costs
```bash
curl http://localhost:8000/api/costs/ \
  -H "Cookie: sessionid=your-session-id"
```

### Get Service Costs
```bash
curl "http://localhost:8000/api/costs/by_service/?days=30" \
  -H "Cookie: sessionid=your-session-id"
```

### Detect Anomalies
```bash
curl -X POST http://localhost:8000/api/anomalies/detect_anomalies/ \
  -H "Content-Type: application/json" \
  -H "Cookie: sessionid=your-session-id" \
  -d '{"days": 30}'
```

### Generate Recommendations
```bash
curl -X POST http://localhost:8000/api/recommendations/generate_recommendations/ \
  -H "Content-Type: application/json" \
  -H "Cookie: sessionid=your-session-id" \
  -d '{"days": 30}'
```

## Troubleshooting

### Port 8000 already in use?
```bash
python manage.py runserver 8001
```

### Database errors?
```bash
python manage.py migrate --run-syncdb
```

### Static files not loading?
```bash
python manage.py collectstatic --noinput
```

### Permission denied?
Make sure files have correct permissions:
```bash
chmod -R 755 .
```

### Can't find logs?
Create logs directory:
```bash
mkdir -p logs
```

## Next Steps

1. **Add your AWS credentials** - Connect to real AWS data
2. **Customize thresholds** - Edit detection sensitivity in `/dashboard/services/anomaly_detector.py`
3. **Configure email alerts** - Set up email notifications in `.env`
4. **Deploy to production** - Use Heroku, AWS, or Docker
5. **Set up caching** - Enable Redis for better performance
6. **Monitor performance** - Add Sentry for error tracking

## Project Structure Overview

```
Key Files:
├── manage.py                          # Django management
├── requirements.txt                   # Dependencies
├── .env                              # Environment variables (create from .env.example)
├── cloud_cost_dashboard/
│   ├── settings.py                   # Django settings
│   └── urls.py                       # URL routing
├── dashboard/
│   ├── models.py                     # Data models
│   ├── views.py                      # API views
│   ├── services/
│   │   ├── aws_cost_service.py      # AWS integration
│   │   ├── anomaly_detector.py      # Anomaly detection
│   │   └── optimizer.py             # Recommendations
│   └── management/commands/
│       └── sync_costs.py             # Data sync command
├── templates/dashboard/
│   ├── index.html                    # Main dashboard
│   ├── login.html                    # Login page
│   └── register.html                 # Registration page
└── README.md                         # Full documentation
```

## Support & Help

- **Documentation**: See `README.md`
- **Issues**: Check GitHub issues or create a new one
- **Questions**: Email support@cloudcostdashboard.com
- **Community**: Join our Discord server

## Ready to Deploy?

Once you're comfortable with the local setup:

### Deploy to Heroku (Free option)
```bash
heroku login
heroku create your-app-name
heroku config:set SECRET_KEY=your-secret-key
git push heroku main
heroku open
```

### Deploy to AWS
1. Use AWS Elastic Beanstalk
2. Use AWS Lambda with API Gateway
3. Use EC2 with nginx

### Deploy with Docker
```bash
docker build -t cloud-cost-dashboard .
docker run -p 8000:8000 cloud-cost-dashboard
```

## License

MIT License - See LICENSE file

## Contributing

We welcome contributions! Please:
1. Fork the repository
2. Create a feature branch
3. Submit a pull request

---

**Happy optimizing! 🚀**

For questions or issues, visit: https://github.com/yourusername/cloud-cost-dashboard
