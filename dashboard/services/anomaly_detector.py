"""Anomaly Detection Service for identifying unusual cost patterns."""

import statistics
from datetime import datetime, timedelta
from django.db.models import Avg, StdDev, Max, Min
from dashboard.models import ServiceCost, CostAnomaly
import logging

logger = logging.getLogger(__name__)


class AnomalyDetector:
    """Detect cost anomalies using statistical methods."""
    
    def __init__(self, std_dev_multiplier=2.0, min_data_points=7):
        """
        Initialize anomaly detector.
        
        Args:
            std_dev_multiplier: Number of standard deviations for threshold (default: 2)
            min_data_points: Minimum data points needed for detection
        """
        self.std_dev_multiplier = std_dev_multiplier
        self.min_data_points = min_data_points
    
    def detect_anomalies(self, days=30, services=None):
        """
        Detect anomalies for all or specified services.
        
        Args:
            days: Number of days to analyze
            services: List of service names to check (None = all services)
            
        Returns:
            List of detected anomalies
        """
        anomalies = []
        start_date = datetime.now().date() - timedelta(days=days)
        
        # Get unique services
        if services is None:
            services = ServiceCost.objects.filter(
                date__gte=start_date
            ).values_list('service_name', flat=True).distinct()
        
        for service in services:
            service_anomalies = self.detect_service_anomaly(service, days)
            anomalies.extend(service_anomalies)
        
        return anomalies
    
    def detect_service_anomaly(self, service_name, days=30):
        """
        Detect anomalies for a specific service.
        
        Args:
            service_name: Name of the service
            days: Number of days to analyze
            
        Returns:
            List of anomalies for the service
        """
        start_date = datetime.now().date() - timedelta(days=days)
        
        # Get historical cost data
        cost_data = ServiceCost.objects.filter(
            service_name=service_name,
            date__gte=start_date
        ).order_by('-date').values('cost_amount', 'date')
        
        if len(cost_data) < self.min_data_points:
            return []
        
        costs = [float(c['cost_amount']) for c in cost_data]
        dates = [c['date'] for c in cost_data]
        
        # Calculate statistics
        try:
            avg_cost = statistics.mean(costs)
            std_dev = statistics.stdev(costs)
        except (statistics.StatisticsError, ValueError):
            return []
        
        threshold = avg_cost + (self.std_dev_multiplier * std_dev)
        
        # Detect anomalies
        anomalies = []
        for cost, date in zip(costs, dates):
            if cost > threshold:
                deviation_pct = ((cost - avg_cost) / avg_cost) * 100 if avg_cost > 0 else 0
                severity = self._calculate_severity(deviation_pct)
                
                anomalies.append({
                    'service_name': service_name,
                    'detected_cost': cost,
                    'average_cost': avg_cost,
                    'threshold': threshold,
                    'deviation_percentage': round(deviation_pct, 2),
                    'severity': severity,
                    'date': date
                })
        
        return anomalies
    
    def save_anomalies(self, anomaly_list):
        """
        Save detected anomalies to database.
        
        Args:
            anomaly_list: List of anomaly dictionaries
            
        Returns:
            Number of anomalies saved
        """
        saved_count = 0
        
        for anomaly in anomaly_list:
            # Check if anomaly already exists
            existing = CostAnomaly.objects.filter(
                service_name=anomaly['service_name'],
                date=anomaly['date'],
                detected_cost=anomaly['detected_cost']
            ).exists()
            
            if not existing:
                CostAnomaly.objects.create(**anomaly)
                saved_count += 1
                logger.info(f"Saved anomaly for {anomaly['service_name']} on {anomaly['date']}")
        
        return saved_count
    
    def _calculate_severity(self, deviation_percentage):
        """
        Calculate severity level based on deviation percentage.
        
        Args:
            deviation_percentage: Percentage deviation from average
            
        Returns:
            Severity level (low, medium, high, critical)
        """
        if deviation_percentage < 20:
            return 'low'
        elif deviation_percentage < 50:
            return 'medium'
        elif deviation_percentage < 100:
            return 'high'
        else:
            return 'critical'
    
    def get_anomaly_stats(self, days=30):
        """
        Get statistics about detected anomalies.
        
        Args:
            days: Number of days to analyze
            
        Returns:
            Dictionary with anomaly statistics
        """
        start_date = datetime.now().date() - timedelta(days=days)
        
        anomalies = CostAnomaly.objects.filter(
            date__gte=start_date
        )
        
        severity_counts = {
            'low': anomalies.filter(severity='low').count(),
            'medium': anomalies.filter(severity='medium').count(),
            'high': anomalies.filter(severity='high').count(),
            'critical': anomalies.filter(severity='critical').count(),
        }
        
        total_anomalies = anomalies.count()
        total_excess_cost = sum(
            a.detected_cost - a.average_cost for a in anomalies
        )
        
        return {
            'total_anomalies': total_anomalies,
            'severity_breakdown': severity_counts,
            'total_excess_cost': round(total_excess_cost, 2),
            'avg_excess_per_anomaly': round(
                total_excess_cost / total_anomalies if total_anomalies > 0 else 0,
                2
            )
        }
    
    def acknowledge_anomaly(self, anomaly_id, user):
        """
        Mark an anomaly as acknowledged.
        
        Args:
            anomaly_id: ID of the anomaly
            user: User who is acknowledging
            
        Returns:
            Updated anomaly
        """
        anomaly = CostAnomaly.objects.get(id=anomaly_id)
        anomaly.is_acknowledged = True
        anomaly.acknowledged_by = user
        anomaly.save()
        return anomaly
