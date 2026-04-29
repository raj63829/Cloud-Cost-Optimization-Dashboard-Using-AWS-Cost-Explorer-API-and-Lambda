"""Django management command to sync AWS costs and detect anomalies."""

from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from dashboard.services import AWSCostService, AnomalyDetector, CostOptimizer
from dashboard.models import ServiceCost, DailyCostSummary
from django.db.models import Sum
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    """Management command to synchronize AWS costs and generate insights."""
    
    help = 'Sync AWS costs, detect anomalies, and generate recommendations'
    
    def add_arguments(self, parser):
        """Add command line arguments."""
        parser.add_argument(
            '--days',
            type=int,
            default=30,
            help='Number of days to sync (default: 30)'
        )
        parser.add_argument(
            '--detect-anomalies',
            action='store_true',
            help='Run anomaly detection after sync'
        )
        parser.add_argument(
            '--generate-recommendations',
            action='store_true',
            help='Generate recommendations after sync'
        )
        parser.add_argument(
            '--all',
            action='store_true',
            help='Run sync, detect anomalies, and generate recommendations'
        )
    
    def handle(self, *args, **options):
        """Execute the command."""
        days = options['days']
        detect_anomalies = options['detect_anomalies'] or options['all']
        generate_recommendations = options['generate_recommendations'] or options['all']
        
        self.stdout.write(
            self.style.SUCCESS(f'Starting Cloud Cost Sync (last {days} days)...')
        )
        
        try:
            # Step 1: Sync costs
            self.sync_costs(days)
            
            # Step 2: Generate daily summaries
            self.generate_daily_summaries(days)
            
            # Step 3: Detect anomalies
            if detect_anomalies:
                self.detect_anomalies(days)
            
            # Step 4: Generate recommendations
            if generate_recommendations:
                self.generate_recommendations(days)
            
            self.stdout.write(
                self.style.SUCCESS('Cloud Cost Sync completed successfully!')
            )
            
        except Exception as e:
            logger.exception('Error during cost sync')
            self.stdout.write(
                self.style.ERROR(f'Error: {str(e)}')
            )
    
    def sync_costs(self, days):
        """Sync costs from AWS Cost Explorer."""
        self.stdout.write(f'Syncing costs for last {days} days...')
        
        try:
            aws_service = AWSCostService()
            service_costs = aws_service.get_service_costs(days=days)
            
            today = timezone.now().date()
            created_count = 0
            updated_count = 0
            
            for service_name, cost_amount in service_costs.items():
                cost, created = ServiceCost.objects.update_or_create(
                    service_name=service_name,
                    date=today,
                    defaults={'cost_amount': cost_amount}
                )
                
                if created:
                    created_count += 1
                else:
                    updated_count += 1
            
            self.stdout.write(
                self.style.SUCCESS(
                    f'Synced {len(service_costs)} services: '
                    f'{created_count} created, {updated_count} updated'
                )
            )
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Error syncing costs: {str(e)}')
            )
            raise
    
    def generate_daily_summaries(self, days):
        """Generate daily cost summaries."""
        self.stdout.write('Generating daily cost summaries...')
        
        try:
            start_date = timezone.now().date() - timedelta(days=days)
            dates = set(
                ServiceCost.objects.filter(
                    date__gte=start_date
                ).values_list('date', flat=True)
            )
            
            created_count = 0
            
            for date in dates:
                daily_costs = ServiceCost.objects.filter(date=date)
                
                total_cost = daily_costs.aggregate(
                    Sum('cost_amount')
                )['cost_amount__sum'] or 0
                
                service_count = daily_costs.count()
                
                summary, created = DailyCostSummary.objects.update_or_create(
                    date=date,
                    defaults={
                        'total_cost': total_cost,
                        'service_count': service_count,
                    }
                )
                
                if created:
                    created_count += 1
            
            self.stdout.write(
                self.style.SUCCESS(
                    f'Generated {created_count} daily summaries'
                )
            )
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Error generating summaries: {str(e)}')
            )
            raise
    
    def detect_anomalies(self, days):
        """Detect cost anomalies."""
        self.stdout.write('Detecting cost anomalies...')
        
        try:
            detector = AnomalyDetector()
            anomalies = detector.detect_anomalies(days=days)
            saved_count = detector.save_anomalies(anomalies)
            
            self.stdout.write(
                self.style.SUCCESS(
                    f'Detected {len(anomalies)} anomalies, saved {saved_count}'
                )
            )
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Error detecting anomalies: {str(e)}')
            )
            raise
    
    def generate_recommendations(self, days):
        """Generate cost optimization recommendations."""
        self.stdout.write('Generating cost optimization recommendations...')
        
        try:
            optimizer = CostOptimizer()
            recommendations = optimizer.generate_recommendations(days=days)
            saved_count = optimizer.save_recommendations(recommendations)
            
            self.stdout.write(
                self.style.SUCCESS(
                    f'Generated {len(recommendations)} recommendations, '
                    f'saved {saved_count}'
                )
            )
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(
                    f'Error generating recommendations: {str(e)}'
                )
            )
            raise
