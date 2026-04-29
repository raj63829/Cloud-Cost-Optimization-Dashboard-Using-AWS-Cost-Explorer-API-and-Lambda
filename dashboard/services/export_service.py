"""Service for exporting dashboard data to various formats."""

import csv
import json
from io import StringIO, BytesIO
from datetime import datetime
from django.http import HttpResponse
from django.db.models import Sum, Avg, Count
from django.utils import timezone
from datetime import timedelta

from dashboard.models import ServiceCost, CostAnomaly, CostOptimizationRecommendation


class DataExportService:
    """Service for exporting dashboard data."""
    
    @staticmethod
    def export_costs_csv(start_date=None, end_date=None, service_name=None):
        """Export costs to CSV format."""
        queryset = ServiceCost.objects.all()
        
        if start_date:
            queryset = queryset.filter(date__gte=start_date)
        if end_date:
            queryset = queryset.filter(date__lte=end_date)
        if service_name:
            queryset = queryset.filter(service_name=service_name)
        
        queryset = queryset.order_by('-date')
        
        output = StringIO()
        writer = csv.writer(output)
        writer.writerow(['Date', 'Service', 'Cost', 'Currency'])
        
        for cost in queryset:
            writer.writerow([
                cost.date,
                cost.service_name,
                f'${cost.cost_amount:.2f}',
                'USD'
            ])
        
        response = HttpResponse(output.getvalue(), content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename=costs_export.csv'
        return response
    
    @staticmethod
    def export_costs_json(start_date=None, end_date=None, service_name=None):
        """Export costs to JSON format."""
        queryset = ServiceCost.objects.all()
        
        if start_date:
            queryset = queryset.filter(date__gte=start_date)
        if end_date:
            queryset = queryset.filter(date__lte=end_date)
        if service_name:
            queryset = queryset.filter(service_name=service_name)
        
        queryset = queryset.order_by('-date')
        
        data = []
        for cost in queryset:
            data.append({
                'date': str(cost.date),
                'service': cost.service_name,
                'cost': float(cost.cost_amount),
                'currency': 'USD'
            })
        
        response = HttpResponse(
            json.dumps(data, indent=2),
            content_type='application/json'
        )
        response['Content-Disposition'] = 'attachment; filename=costs_export.json'
        return response
    
    @staticmethod
    def export_summary_report(days=30):
        """Export comprehensive summary report."""
        today = timezone.now().date()
        start_date = today - timedelta(days=days)
        
        # Costs summary
        costs = ServiceCost.objects.filter(date__gte=start_date)
        total_cost = costs.aggregate(Sum('cost_amount'))['cost_amount__sum'] or 0
        daily_avg = total_cost / days if days > 0 else 0
        
        service_costs = costs.values('service_name').annotate(
            total=Sum('cost_amount'),
            avg=Avg('cost_amount'),
            count=Count('id')
        ).order_by('-total')
        
        # Anomalies summary
        anomalies = CostAnomaly.objects.filter(date__gte=start_date)
        severity_counts = {
            'critical': anomalies.filter(severity='critical').count(),
            'high': anomalies.filter(severity='high').count(),
            'medium': anomalies.filter(severity='medium').count(),
            'low': anomalies.filter(severity='low').count(),
        }
        
        # Recommendations summary
        recommendations = CostOptimizationRecommendation.objects.all()
        total_savings = recommendations.aggregate(
            Sum('estimated_monthly_savings')
        )['estimated_monthly_savings__sum'] or 0
        
        implemented = recommendations.filter(is_implemented=True).count()
        pending = recommendations.filter(is_implemented=False).count()
        
        # Build report
        report_data = {
            'generated_at': datetime.now().isoformat(),
            'period_days': days,
            'costs': {
                'total_cost': round(total_cost, 2),
                'daily_average': round(daily_avg, 2),
                'by_service': [
                    {
                        'service': item['service_name'],
                        'total': round(item['total'], 2),
                        'average': round(item['avg'], 2),
                        'count': item['count']
                    }
                    for item in service_costs
                ]
            },
            'anomalies': {
                'total': anomalies.count(),
                'by_severity': severity_counts,
                'acknowledged': anomalies.filter(is_acknowledged=True).count(),
                'pending': anomalies.filter(is_acknowledged=False).count(),
                'total_excess': round(
                    sum(a.detected_cost - a.average_cost for a in anomalies),
                    2
                )
            },
            'recommendations': {
                'total': recommendations.count(),
                'implemented': implemented,
                'pending': pending,
                'total_potential_savings': round(total_savings, 2),
                'monthly_potential_savings': round(total_savings, 2)
            }
        }
        
        response = HttpResponse(
            json.dumps(report_data, indent=2),
            content_type='application/json'
        )
        filename = f"cost_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        response['Content-Disposition'] = f'attachment; filename={filename}'
        return response
    
    @staticmethod
    def export_anomalies_csv(start_date=None, end_date=None, severity=None):
        """Export anomalies to CSV."""
        queryset = CostAnomaly.objects.all()
        
        if start_date:
            queryset = queryset.filter(date__gte=start_date)
        if end_date:
            queryset = queryset.filter(date__lte=end_date)
        if severity:
            queryset = queryset.filter(severity=severity)
        
        queryset = queryset.order_by('-date')
        
        output = StringIO()
        writer = csv.writer(output)
        writer.writerow([
            'Date', 'Service', 'Severity', 'Detected Cost',
            'Average Cost', 'Excess Cost', 'Description', 'Acknowledged'
        ])
        
        for anomaly in queryset:
            writer.writerow([
                anomaly.date,
                anomaly.service_name,
                anomaly.severity.upper(),
                f'${anomaly.detected_cost:.2f}',
                f'${anomaly.average_cost:.2f}',
                f'${anomaly.detected_cost - anomaly.average_cost:.2f}',
                anomaly.description,
                'Yes' if anomaly.is_acknowledged else 'No'
            ])
        
        response = HttpResponse(output.getvalue(), content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename=anomalies_export.csv'
        return response
    
    @staticmethod
    def export_recommendations_csv():
        """Export recommendations to CSV."""
        recommendations = CostOptimizationRecommendation.objects.all().order_by(
            '-priority_score'
        )
        
        output = StringIO()
        writer = csv.writer(output)
        writer.writerow([
            'Title', 'Service', 'Difficulty', 'Monthly Savings',
            'Priority Score', 'Status', 'Implementation Details'
        ])
        
        for rec in recommendations:
            writer.writerow([
                rec.title,
                rec.service_name,
                rec.implementation_difficulty.upper(),
                f'${rec.estimated_monthly_savings:.2f}',
                rec.priority_score,
                'Implemented' if rec.is_implemented else 'Pending',
                rec.description
            ])
        
        response = HttpResponse(output.getvalue(), content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename=recommendations_export.csv'
        return response
