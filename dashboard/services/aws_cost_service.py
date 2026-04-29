"""AWS Cost Explorer Service for fetching and processing cost data."""

import boto3
from datetime import datetime, timedelta
from django.conf import settings
from django.core.cache import cache
import json
import logging

logger = logging.getLogger(__name__)


class AWSCostService:
    """Service to interact with AWS Cost Explorer API."""
    
    def __init__(self, access_key=None, secret_key=None, region=None):
        """Initialize AWS Cost Explorer client."""
        self.access_key = access_key or settings.AWS_ACCESS_KEY_ID
        self.secret_key = secret_key or settings.AWS_SECRET_ACCESS_KEY
        self.region = region or settings.AWS_REGION
        self.client = None
        
        if self.access_key and self.secret_key:
            self._initialize_client()
    
    def _initialize_client(self):
        """Initialize boto3 Cost Explorer client."""
        try:
            self.client = boto3.client(
                'ce',
                region_name=self.region,
                aws_access_key_id=self.access_key,
                aws_secret_access_key=self.secret_key
            )
        except Exception as e:
            logger.error(f"Failed to initialize AWS CE client: {str(e)}")
            self.client = None
    
    def get_daily_costs(self, days=30):
        """
        Fetch daily costs for the last N days grouped by service.
        
        Args:
            days: Number of days to fetch data for
            
        Returns:
            dict with service names as keys and costs as values
        """
        if not self.client:
            return self._get_mock_daily_costs(days)
        
        cache_key = f'daily_costs_{days}'
        cached_data = cache.get(cache_key)
        if cached_data:
            return cached_data
        
        try:
            end_date = datetime.now().date()
            start_date = end_date - timedelta(days=days)
            
            response = self.client.get_cost_and_usage(
                TimePeriod={
                    'Start': start_date.strftime('%Y-%m-%d'),
                    'End': end_date.strftime('%Y-%m-%d')
                },
                Granularity='DAILY',
                Metrics=['UnblendedCost'],
                GroupBy=[{'Type': 'DIMENSION', 'Key': 'SERVICE'}]
            )
            
            costs = self._parse_cost_response(response)
            cache.set(cache_key, costs, 3600)  # Cache for 1 hour
            return costs
            
        except Exception as e:
            logger.error(f"Error fetching daily costs: {str(e)}")
            return self._get_mock_daily_costs(days)
    
    def get_service_costs(self, days=30):
        """
        Fetch aggregated costs by service.
        
        Args:
            days: Number of days to aggregate
            
        Returns:
            dict with service names and their total costs
        """
        if not self.client:
            return self._get_mock_service_costs()
        
        cache_key = f'service_costs_{days}'
        cached_data = cache.get(cache_key)
        if cached_data:
            return cached_data
        
        try:
            end_date = datetime.now().date()
            start_date = end_date - timedelta(days=days)
            
            response = self.client.get_cost_and_usage(
                TimePeriod={
                    'Start': start_date.strftime('%Y-%m-%d'),
                    'End': end_date.strftime('%Y-%m-%d')
                },
                Granularity='MONTHLY',
                Metrics=['UnblendedCost', 'UsageQuantity'],
                GroupBy=[{'Type': 'DIMENSION', 'Key': 'SERVICE'}]
            )
            
            costs = self._parse_service_costs(response)
            cache.set(cache_key, costs, 3600)
            return costs
            
        except Exception as e:
            logger.error(f"Error fetching service costs: {str(e)}")
            return self._get_mock_service_costs()
    
    def get_cost_forecast(self, days=30):
        """
        Fetch cost forecast for upcoming days.
        
        Args:
            days: Number of days to forecast
            
        Returns:
            dict with forecast data
        """
        if not self.client:
            return self._get_mock_forecast(days)
        
        try:
            today = datetime.now().date()
            
            response = self.client.get_cost_forecast(
                TimePeriod={
                    'Start': today.strftime('%Y-%m-%d'),
                    'End': (today + timedelta(days=days)).strftime('%Y-%m-%d')
                },
                Metric='UNBLENDED_COST',
                Granularity='DAILY'
            )
            
            return self._parse_forecast_response(response)
            
        except Exception as e:
            logger.error(f"Error fetching cost forecast: {str(e)}")
            return self._get_mock_forecast(days)
    
    def _parse_cost_response(self, response):
        """Parse AWS Cost Explorer response."""
        costs_by_date = {}
        
        for result in response.get('ResultsByTime', []):
            date = result['TimePeriod']['Start']
            
            for group in result.get('Groups', []):
                service = group['Keys'][0]
                cost = float(group['Metrics']['UnblendedCost']['Amount'])
                
                if date not in costs_by_date:
                    costs_by_date[date] = {}
                costs_by_date[date][service] = cost
        
        return costs_by_date
    
    def _parse_service_costs(self, response):
        """Parse service costs from AWS response."""
        service_costs = {}
        
        for result in response.get('ResultsByTime', []):
            for group in result.get('Groups', []):
                service = group['Keys'][0]
                cost = float(group['Metrics']['UnblendedCost']['Amount'])
                
                if service not in service_costs:
                    service_costs[service] = 0
                service_costs[service] += cost
        
        return service_costs
    
    def _parse_forecast_response(self, response):
        """Parse forecast response."""
        forecast_data = {}
        
        for item in response.get('ForecastResultsByTime', []):
            date = item['TimePeriod']['Start']
            mean_value = float(item['MeanValue'])
            forecast_data[date] = mean_value
        
        return forecast_data
    
    # Mock data methods for when AWS credentials are not available
    
    def _get_mock_daily_costs(self, days=30):
        """Generate mock daily cost data."""
        costs_by_date = {}
        services = ['EC2', 'S3', 'RDS', 'Lambda', 'DynamoDB', 'CloudFront', 'VPC']
        
        for i in range(days):
            date = (datetime.now() - timedelta(days=i)).strftime('%Y-%m-%d')
            costs_by_date[date] = {}
            
            for service in services:
                base_cost = {
                    'EC2': 150,
                    'S3': 45,
                    'RDS': 120,
                    'Lambda': 25,
                    'DynamoDB': 80,
                    'CloudFront': 60,
                    'VPC': 35
                }
                # Add some variance
                import random
                variance = random.uniform(0.8, 1.2)
                costs_by_date[date][service] = round(base_cost.get(service, 50) * variance, 2)
        
        return costs_by_date
    
    def _get_mock_service_costs(self):
        """Generate mock service cost data."""
        return {
            'EC2': 4500.00,
            'S3': 1350.00,
            'RDS': 3600.00,
            'Lambda': 750.00,
            'DynamoDB': 2400.00,
            'CloudFront': 1800.00,
            'VPC': 1050.00,
            'SNS': 450.00,
            'SQS': 300.00,
            'Kinesis': 600.00,
        }
    
    def _get_mock_forecast(self, days=30):
        """Generate mock forecast data."""
        forecast = {}
        base_daily_cost = 16000
        
        for i in range(days):
            date = (datetime.now() + timedelta(days=i)).strftime('%Y-%m-%d')
            import random
            variance = random.uniform(0.95, 1.05)
            forecast[date] = str(round(base_daily_cost * variance, 2))
        
        return forecast
