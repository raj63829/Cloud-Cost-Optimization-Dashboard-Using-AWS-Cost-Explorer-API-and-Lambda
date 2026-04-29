"""Management command to seed mock data for development and testing."""

from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
import random
from dashboard.models import ServiceCost, CostAnomaly, CostOptimizationRecommendation, DailyCostSummary
from dashboard.services import AWSCostService, AnomalyDetector, CostOptimizer


class Command(BaseCommand):
    help = 'Seed the database with mock cost data for testing'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--days',
            type=int,
            default=30,
            help='Number of days of historical data to create'
        )
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Clear existing data before seeding'
        )
    
    def handle(self, *args, **options):
        days = options['days']
        clear = options['clear']
        
        if clear:
            self.stdout.write(self.style.WARNING('Clearing existing data...'))
            ServiceCost.objects.all().delete()
            DailyCostSummary.objects.all().delete()
            CostAnomaly.objects.all().delete()
            CostOptimizationRecommendation.objects.all().delete()
        
        self.stdout.write(self.style.SUCCESS('Starting data seeding...'))
        
        # Get mock data from AWS service
        aws_service = AWSCostService()
        services = ['EC2', 'S3', 'RDS', 'Lambda', 'DynamoDB', 'CloudFront', 'VPC', 'SNS', 'SQS']
        
        # Seed daily costs
        today = timezone.now().date()
        cost_count = 0
        
        self.stdout.write('Creating cost data...')
        for i in range(days, 0, -1):
            current_date = today - timedelta(days=i)
            daily_total = 0
            
            for service in services:
                base_cost = {
                    'EC2': 150,
                    'S3': 45,
                    'RDS': 120,
                    'Lambda': 25,
                    'DynamoDB': 80,
                    'CloudFront': 60,
                    'VPC': 35,
                    'SNS': 15,
                    'SQS': 10
                }
                
                # Add variance
                variance = random.uniform(0.7, 1.3)
                cost_amount = round(base_cost.get(service, 50) * variance, 2)
                daily_total += cost_amount
                
                ServiceCost.objects.create(
                    date=current_date,
                    service_name=service,
                    cost_amount=cost_amount
                )
                cost_count += 1
            
            # Create daily summary
            DailyCostSummary.objects.create(
                date=current_date,
                total_cost=daily_total
            )
        
        self.stdout.write(self.style.SUCCESS(f'Created {cost_count} cost records'))
        
        # Detect and create anomalies
        self.stdout.write('Detecting anomalies...')
        detector = AnomalyDetector()
        anomalies = detector.detect_anomalies(days=days)
        anomaly_count = detector.save_anomalies(anomalies)
        self.stdout.write(self.style.SUCCESS(f'Created {anomaly_count} anomalies'))
        
        # Create recommendations
        self.stdout.write('Creating optimization recommendations...')
        recommendations_data = [
            {
                'title': 'Right-size EC2 instances',
                'description': 'Reduce EC2 instance types for underutilized servers',
                'service_name': 'EC2',
                'estimated_monthly_savings': 1500.00,
                'implementation_difficulty': 'medium',
                'priority_score': 95
            },
            {
                'title': 'Enable S3 intelligent tiering',
                'description': 'Automatically move objects between S3 tiers',
                'service_name': 'S3',
                'estimated_monthly_savings': 300.00,
                'implementation_difficulty': 'low',
                'priority_score': 80
            },
            {
                'title': 'Consolidate RDS instances',
                'description': 'Merge small RDS instances into larger ones',
                'service_name': 'RDS',
                'estimated_monthly_savings': 800.00,
                'implementation_difficulty': 'high',
                'priority_score': 85
            },
            {
                'title': 'Add Lambda reserved capacity',
                'description': 'Purchase Lambda reserved concurrent executions',
                'service_name': 'Lambda',
                'estimated_monthly_savings': 200.00,
                'implementation_difficulty': 'low',
                'priority_score': 75
            },
            {
                'title': 'Optimize DynamoDB throughput',
                'description': 'Use on-demand billing for variable workloads',
                'service_name': 'DynamoDB',
                'estimated_monthly_savings': 600.00,
                'implementation_difficulty': 'medium',
                'priority_score': 88
            },
            {
                'title': 'Enable CloudFront caching',
                'description': 'Increase cache TTL to reduce origin requests',
                'service_name': 'CloudFront',
                'estimated_monthly_savings': 400.00,
                'implementation_difficulty': 'low',
                'priority_score': 82
            },
            {
                'title': 'Review VPC NAT Gateway usage',
                'description': 'Consider VPC endpoints to reduce NAT costs',
                'service_name': 'VPC',
                'estimated_monthly_savings': 250.00,
                'implementation_difficulty': 'medium',
                'priority_score': 70
            },
        ]
        
        for rec_data in recommendations_data:
            CostOptimizationRecommendation.objects.create(**rec_data)
        
        self.stdout.write(self.style.SUCCESS(f'Created {len(recommendations_data)} recommendations'))
        
        self.stdout.write(self.style.SUCCESS(f'\nData seeding completed successfully!'))
        self.stdout.write(f'Total service costs: ${sum(c.cost_amount for c in ServiceCost.objects.all()):.2f}')
        self.stdout.write(f'Total anomalies detected: {CostAnomaly.objects.count()}')
        self.stdout.write(f'Total optimization potential: ${sum(r.estimated_monthly_savings for r in CostOptimizationRecommendation.objects.all()):.2f}')
