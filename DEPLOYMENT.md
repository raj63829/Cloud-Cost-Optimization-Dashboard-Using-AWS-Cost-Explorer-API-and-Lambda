# Cloud Cost Dashboard - Deployment Guide

Complete guide to deploy the Cloud Cost Optimization Dashboard to production.

## Table of Contents
1. [Docker Deployment](#docker-deployment)
2. [Heroku Deployment](#heroku-deployment)
3. [AWS Deployment](#aws-deployment)
4. [DigitalOcean Deployment](#digitalocean-deployment)
5. [Production Checklist](#production-checklist)

---

## Docker Deployment

### Option 1: Docker Compose (Recommended for Development)

```bash
# Clone repository
git clone <repo-url>
cd cloud_cost_dashboard

# Copy environment file
cp .env.example .env

# Edit .env with your settings
vim .env

# Start all services
docker-compose up -d

# Run migrations
docker-compose exec web python manage.py migrate

# Create superuser
docker-compose exec web python manage.py createsuperuser

# Access the application
open http://localhost:8000
```

**Services started:**
- Django app on http://localhost:8000
- PostgreSQL database on localhost:5432
- Redis cache on localhost:6379

**Stop services:**
```bash
docker-compose down
```

**View logs:**
```bash
docker-compose logs -f web
```

### Option 2: Docker Image Only

```bash
# Build image
docker build -t cloud-cost-dashboard .

# Run container with PostgreSQL
docker run -d \
  --name cloud_cost_app \
  -p 8000:8000 \
  -e DEBUG=False \
  -e SECRET_KEY=your-secret-key \
  -e DATABASE_URL=postgresql://user:pass@db:5432/cloud_cost \
  cloud-cost-dashboard

# Access
open http://localhost:8000
```

### Option 3: Docker with External Database

```bash
# Run PostgreSQL separately
docker run -d \
  --name postgres_db \
  -e POSTGRES_PASSWORD=postgres \
  -e POSTGRES_DB=cloud_cost_db \
  -p 5432:5432 \
  postgres:15-alpine

# Run Django app
docker run -d \
  --name cloud_cost_app \
  --link postgres_db:db \
  -p 8000:8000 \
  -e DATABASE_URL=postgresql://postgres:postgres@db:5432/cloud_cost_db \
  cloud-cost-dashboard

# Access
open http://localhost:8000
```

---

## Heroku Deployment

### Prerequisites
- Heroku account
- Heroku CLI installed
- Git repository initialized

### Step-by-Step

1. **Login to Heroku**
```bash
heroku login
```

2. **Create Heroku app**
```bash
heroku create your-app-name
```

3. **Add PostgreSQL addon**
```bash
heroku addons:create heroku-postgresql:hobby-dev
```

4. **Set environment variables**
```bash
heroku config:set SECRET_KEY=your-long-random-secret-key
heroku config:set DEBUG=False
heroku config:set ALLOWED_HOSTS=your-app-name.herokuapp.com
```

5. **Optional: Add AWS credentials**
```bash
heroku config:set AWS_ACCESS_KEY_ID=your-key
heroku config:set AWS_SECRET_ACCESS_KEY=your-secret
heroku config:set AWS_REGION=us-east-1
```

6. **Create Procfile**
```bash
# Save as Procfile
web: gunicorn cloud_cost_dashboard.wsgi --log-file -
release: python manage.py migrate
```

7. **Push to Heroku**
```bash
git push heroku main
```

8. **Run migrations and create superuser**
```bash
heroku run python manage.py migrate
heroku run python manage.py createsuperuser
```

9. **Open application**
```bash
heroku open
```

10. **View logs**
```bash
heroku logs -t
```

### Heroku Tips
- Use `heroku config` to view environment variables
- Use `heroku config:set KEY=VALUE` to update variables
- Use `heroku restart` to restart the app
- Use `heroku run command` to run one-off commands
- Monitor with `heroku metrics`

---

## AWS Deployment

### Option 1: Elastic Beanstalk (Recommended)

1. **Install EB CLI**
```bash
pip install awsebcli
```

2. **Initialize Elastic Beanstalk**
```bash
eb init -p python-3.11 cloud-cost-dashboard
```

3. **Create environment**
```bash
eb create cloud-cost-prod
```

4. **Set environment variables**
```bash
eb setenv \
  SECRET_KEY=your-secret-key \
  DEBUG=False \
  ALLOWED_HOSTS=your-domain.com \
  DATABASE_ENGINE=django.db.backends.postgresql \
  DATABASE_URL=postgresql://user:pass@rds-endpoint:5432/cloud_cost
```

5. **Add RDS database**
```bash
eb create-environment --db.engine postgresql --db.instance-class db.t3.micro
```

6. **Deploy**
```bash
eb deploy
```

7. **View logs**
```bash
eb logs
```

8. **SSH into instance**
```bash
eb ssh
```

### Option 2: EC2 + RDS

1. **Launch EC2 instance** (Ubuntu 20.04)

2. **Install dependencies**
```bash
sudo apt update
sudo apt install python3-pip python3-venv postgresql-client nginx supervisor -y

# Clone repository
git clone <repo-url>
cd cloud_cost_dashboard
```

3. **Setup virtual environment**
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

4. **Create RDS database** (via AWS Console)
- Engine: PostgreSQL
- DB Instance: db.t3.micro (free tier)
- Save endpoint and credentials

5. **Configure environment**
```bash
cp .env.example .env
# Edit .env with RDS endpoint and AWS credentials
```

6. **Run migrations**
```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py collectstatic
```

7. **Configure Supervisor** (`/etc/supervisor/conf.d/django.conf`)
```ini
[program:django]
directory=/home/ubuntu/cloud_cost_dashboard
command=/home/ubuntu/cloud_cost_dashboard/venv/bin/gunicorn cloud_cost_dashboard.wsgi:application --bind 0.0.0.0:8000
autostart=true
autorestart=true
stderr_logfile=/var/log/django/err.log
stdout_logfile=/var/log/django/out.log
```

8. **Configure Nginx** (`/etc/nginx/sites-available/default`)
```nginx
server {
    listen 80;
    server_name your-domain.com;
    
    location /static/ {
        alias /home/ubuntu/cloud_cost_dashboard/staticfiles/;
    }
    
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

9. **Start services**
```bash
sudo supervisorctl reread
sudo supervisorctl update
sudo supervisorctl start django
sudo systemctl restart nginx
```

### Option 3: AWS Lambda + API Gateway

```bash
# Install serverless framework
npm install -g serverless

# Setup serverless project
serverless create --template aws-python

# Deploy
serverless deploy
```

---

## DigitalOcean Deployment

### Using App Platform (Easiest)

1. **Connect GitHub repository** to DigitalOcean

2. **Create new app**:
   - Select repository
   - Choose Python runtime
   - Add environment variables

3. **Add PostgreSQL database**:
   - Add as component in app

4. **Set environment variables**:
```
SECRET_KEY: your-secret-key
DEBUG: false
DATABASE_URL: (auto-populated)
```

5. **Deploy**
   - DigitalOcean will detect Procfile and deploy

### Using Droplet (More Control)

1. **Create Droplet**:
   - Image: Ubuntu 20.04
   - Size: $5-10/month

2. **SSH and setup**:
```bash
ssh root@droplet_ip
apt update && apt upgrade -y

# Install dependencies
apt install python3-pip python3-venv postgresql postgresql-contrib nginx -y

# Clone and setup
git clone <repo-url>
cd cloud_cost_dashboard
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

3. **Configure database**:
```bash
sudo -u postgres psql
CREATE DATABASE cloud_cost_db;
CREATE USER cloud_user WITH PASSWORD 'strong_password';
GRANT ALL PRIVILEGES ON DATABASE cloud_cost_db TO cloud_user;
```

4. **Setup environment**:
```bash
cp .env.example .env
# Edit .env with database credentials
```

5. **Run migrations and collect static**:
```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py collectstatic --noinput
```

6. **Configure Gunicorn** (systemd service):
```bash
sudo tee /etc/systemd/system/django.service << EOF
[Unit]
Description=Django Cloud Cost Dashboard
After=network.target

[Service]
Type=notify
User=www-data
Group=www-data
WorkingDirectory=/path/to/cloud_cost_dashboard
ExecStart=/path/to/cloud_cost_dashboard/venv/bin/gunicorn cloud_cost_dashboard.wsgi:application --bind 127.0.0.1:8000
Restart=on-failure
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl start django
sudo systemctl enable django
```

7. **Configure Nginx**:
```bash
sudo tee /etc/nginx/sites-available/default << EOF
server {
    listen 80;
    server_name your-domain.com;

    location /static/ {
        alias /path/to/staticfiles/;
    }

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
    }
}
EOF

sudo nginx -t
sudo systemctl restart nginx
```

8. **Setup SSL** (Let's Encrypt):
```bash
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d your-domain.com
```

---

## Production Checklist

### Security
- [ ] Change `SECRET_KEY` to a long random string
- [ ] Set `DEBUG = False` in production
- [ ] Update `ALLOWED_HOSTS` with your domain
- [ ] Enable HTTPS/SSL certificate
- [ ] Use strong database passwords
- [ ] Encrypt AWS credentials
- [ ] Enable CSRF protection
- [ ] Set secure cookie flags:
  - [ ] `SESSION_COOKIE_SECURE = True`
  - [ ] `CSRF_COOKIE_SECURE = True`
  - [ ] `SECURE_SSL_REDIRECT = True`
- [ ] Enable HSTS: `SECURE_HSTS_SECONDS = 31536000`
- [ ] Configure Content Security Policy
- [ ] Set up rate limiting
- [ ] Enable CORS properly (don't use `*`)

### Database
- [ ] Use PostgreSQL (not SQLite)
- [ ] Set up regular backups
- [ ] Enable encryption at rest
- [ ] Use strong passwords
- [ ] Monitor database size
- [ ] Set up read replicas for HA

### Performance
- [ ] Enable Redis caching
- [ ] Use CDN for static files
- [ ] Configure gzip compression
- [ ] Enable browser caching
- [ ] Monitor page load times
- [ ] Set up database indexing
- [ ] Use load balancer for HA

### Monitoring
- [ ] Set up error tracking (Sentry)
- [ ] Configure logging aggregation (CloudWatch, ELK)
- [ ] Set up uptime monitoring
- [ ] Monitor CPU and memory usage
- [ ] Monitor database performance
- [ ] Set up alerts for anomalies
- [ ] Monitor AWS cost anomalies

### Deployment
- [ ] Test on staging before production
- [ ] Run migrations on production
- [ ] Collect static files
- [ ] Create superuser account
- [ ] Test admin access
- [ ] Verify all endpoints
- [ ] Check email notifications (if configured)
- [ ] Test backup/restore process

### Automation
- [ ] Set up CI/CD pipeline (GitHub Actions, GitLab CI)
- [ ] Automate database backups
- [ ] Schedule regular cost sync (`sync_costs` command)
- [ ] Schedule anomaly detection
- [ ] Generate recommendations weekly
- [ ] Clean up old logs monthly

### Maintenance
- [ ] Update Django regularly
- [ ] Update dependencies quarterly
- [ ] Monitor AWS for service deprecations
- [ ] Review and rotate AWS credentials
- [ ] Monitor disk space
- [ ] Review logs for errors
- [ ] Test disaster recovery

---

## Troubleshooting

### Common Issues

**"No module named 'django'"**
```bash
pip install -r requirements.txt
```

**Database connection error**
```bash
# Check DATABASE_URL in .env
# Verify database is running
# Check network connectivity to database
```

**Static files not loading**
```bash
python manage.py collectstatic --clear --noinput
```

**Permission denied errors**
```bash
# Check file permissions
sudo chown -R www-data:www-data /path/to/app
sudo chmod -R 755 /path/to/app
```

**Out of memory**
```bash
# Increase swap or upgrade instance
# Monitor memory usage: free -h
# Restart services: supervisorctl restart django
```

**Slow queries**
```bash
# Enable query logging
# Use Django Debug Toolbar in development
# Add database indexes
# Monitor slow query log
```

---

## Scaling Considerations

### Horizontal Scaling
- Use load balancer (ELB, ALB, nginx)
- Run multiple Django instances
- Use managed database (RDS)
- Use Redis for session storage
- Use S3 for static files/media

### Vertical Scaling
- Increase instance size (CPU/RAM)
- Upgrade database instance
- Add more Redis nodes
- Optimize code and queries

### Caching Strategy
- Cache frequently accessed data
- Use Redis for session storage
- Implement cache invalidation
- Monitor cache hit ratio

### Database Optimization
- Add indexes to frequently queried fields
- Partition large tables
- Use connection pooling
- Monitor slow queries
- Use read replicas

---

## Support & Resources

- [Django Deployment Guide](https://docs.djangoproject.com/en/4.2/howto/deployment/)
- [Django REST Framework](https://www.django-rest-framework.org/)
- [Docker Documentation](https://docs.docker.com/)
- [Heroku Documentation](https://devcenter.heroku.com/)
- [AWS Documentation](https://aws.amazon.com/documentation/)

---

**Last Updated**: January 2025
**Version**: 1.0.0
