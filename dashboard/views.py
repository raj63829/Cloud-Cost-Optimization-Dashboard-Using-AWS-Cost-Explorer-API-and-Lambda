"""Views for the Cloud Cost Dashboard."""

from django.shortcuts import render
from django.views.generic import TemplateView
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from django.db.models import Sum, Avg, Count
from django.utils import timezone
from datetime import timedelta

from .models import (
    ServiceCost,
    CostAnomaly,
    CostOptimizationRecommendation,
    DailyCostSummary
)
from .serializers import (
    ServiceCostSerializer,
    CostAnomalySerializer,
    CostOptimizationRecommendationSerializer,
    DailyCostSummarySerializer,
    DashboardSummarySerializer
)
from .services import AWSCostService, AnomalyDetector, CostOptimizer


class DashboardIndexView(TemplateView):
    """Main dashboard index view."""
    template_name = 'dashboard/index.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Get recent costs
        today = timezone.now().date()
        last_30_days = today - timedelta(days=30)
        last_7_days = today - timedelta(days=7)
        
        # Service costs breakdown
        recent_costs = ServiceCost.objects.filter(
            date__gte=last_30_days
        ).values('service_name').annotate(
            total_cost=Sum('cost_amount'),
            avg_daily=Avg('cost_amount'),
            count=Count('id')
        ).order_by('-total_cost')
        
        # Daily costs trend
        daily_costs = ServiceCost.objects.filter(
            date__gte=last_30_days
        ).values('date').annotate(
            total_cost=Sum('cost_amount')
        ).order_by('date')
        
        # Monthly totals
        total_cost_30d = sum(c['total_cost'] for c in daily_costs)
        total_cost_7d = ServiceCost.objects.filter(
            date__gte=last_7_days
        ).aggregate(Sum('cost_amount'))['cost_amount__sum'] or 0
        
        # Daily average
        daily_average = total_cost_30d / 30 if daily_costs else 0
        
        # Get anomalies
        recent_anomalies = CostAnomaly.objects.filter(
            date__gte=last_30_days,
            is_acknowledged=False
        ).order_by('-date')[:10]
        
        anomaly_count = recent_anomalies.count()
        pending_anomalies = CostAnomaly.objects.filter(
            date__gte=last_30_days,
            is_acknowledged=False
        ).count()
        
        # Get recommendations
        recommendations = CostOptimizationRecommendation.objects.filter(
            status='pending'
        ).order_by('-priority_score')[:5]
        
        # Calculate savings potential
        total_savings = sum(r.estimated_savings for r in recommendations)
        
        # Get latest cost update
        latest_cost = ServiceCost.objects.order_by('-date').first()
        last_updated = latest_cost.date if latest_cost else None
        
        # Prepare chart data
        dates = [str(c['date']) for c in daily_costs]
        costs = [float(c['total_cost']) for c in daily_costs]
        
        context.update({
            'recent_costs': recent_costs,
            'recent_anomalies': recent_anomalies,
            'recommendations': recommendations,
            'total_cost_30d': round(total_cost_30d, 2),
            'total_cost_7d': round(total_cost_7d, 2),
            'daily_average': round(daily_average, 2),
            'anomaly_count': anomaly_count,
            'pending_anomalies': pending_anomalies,
            'total_savings': round(total_savings, 2),
            'services_count': recent_costs.count(),
            'last_updated': last_updated,
            'chart_dates': dates,
            'chart_costs': costs,
        })
        
        return context


class ServiceCostViewSet(viewsets.ModelViewSet):
    """ViewSet for ServiceCost model."""
    
    queryset = ServiceCost.objects.all()
    serializer_class = ServiceCostSerializer
    permission_classes = [IsAuthenticated]
    filter_fields = ['service_name', 'date']
    search_fields = ['service_name']
    ordering_fields = ['date', 'cost_amount']
    ordering = ['-date']
    
    @action(detail=False, methods=['get'])
    def by_service(self, request):
        """Get aggregated costs by service."""
        days = int(request.query_params.get('days', 30))
        start_date = timezone.now().date() - timedelta(days=days)
        
        costs = ServiceCost.objects.filter(
            date__gte=start_date
        ).values('service_name').annotate(
            total_cost=Sum('cost_amount'),
            avg_cost=Avg('cost_amount'),
            count=Count('id')
        ).order_by('-total_cost')
        
        return Response({
            'period_days': days,
            'services': list(costs)
        })
    
    @action(detail=False, methods=['get'])
    def daily_trend(self, request):
        """Get daily cost trend."""
        days = int(request.query_params.get('days', 30))
        start_date = timezone.now().date() - timedelta(days=days)
        
        daily_costs = ServiceCost.objects.filter(
            date__gte=start_date
        ).values('date').annotate(
            total_cost=Sum('cost_amount')
        ).order_by('date')
        
        return Response({
            'dates': [item['date'] for item in daily_costs],
            'costs': [float(item['total_cost']) for item in daily_costs]
        })
    
    @action(detail=False, methods=['get'])
    def service_trend(self, request):
        """Get service-wise cost trend."""
        service_name = request.query_params.get('service')
        days = int(request.query_params.get('days', 30))
        
        if not service_name:
            return Response({
                'error': 'service parameter is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        start_date = timezone.now().date() - timedelta(days=days)
        
        costs = ServiceCost.objects.filter(
            service_name=service_name,
            date__gte=start_date
        ).order_by('date')
        
        dates = [cost.date for cost in costs]
        amounts = [cost.cost_amount for cost in costs]
        
        return Response({
            'service': service_name,
            'dates': dates,
            'costs': amounts,
            'total_cost': sum(amounts),
            'average_cost': sum(amounts) / len(amounts) if amounts else 0
        })
    
    @action(detail=False, methods=['post'])
    def refresh_costs(self, request):
        """Refresh costs from AWS Cost Explorer."""
        days = int(request.data.get('days', 30))
        
        try:
            aws_service = AWSCostService()
            service_costs = aws_service.get_service_costs(days=days)
            
            # Store costs in database
            today = timezone.now().date()
            created_count = 0
            
            for service_name, cost_amount in service_costs.items():
                cost, created = ServiceCost.objects.update_or_create(
                    service_name=service_name,
                    date=today,
                    defaults={'cost_amount': cost_amount}
                )
                if created:
                    created_count += 1
            
            return Response({
                'status': 'success',
                'created': created_count,
                'total_services': len(service_costs)
            })
        except Exception as e:
            return Response({
                'status': 'error',
                'message': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class CostAnomalyViewSet(viewsets.ModelViewSet):
    """ViewSet for CostAnomaly model."""
    
    queryset = CostAnomaly.objects.all()
    serializer_class = CostAnomalySerializer
    permission_classes = [IsAuthenticated]
    filter_fields = ['service_name', 'severity', 'is_acknowledged']
    search_fields = ['service_name']
    ordering_fields = ['date', 'severity']
    ordering = ['-date']
    
    @action(detail=True, methods=['post'])
    def acknowledge(self, request, pk=None):
        """Mark anomaly as acknowledged."""
        anomaly = self.get_object()
        anomaly.is_acknowledged = True
        anomaly.acknowledged_by = request.user
        anomaly.save()
        
        return Response({
            'status': 'acknowledged',
            'anomaly': CostAnomalySerializer(anomaly).data
        })
    
    @action(detail=False, methods=['get'])
    def statistics(self, request):
        """Get anomaly statistics."""
        days = int(request.query_params.get('days', 30))
        start_date = timezone.now().date() - timedelta(days=days)
        
        anomalies = CostAnomaly.objects.filter(date__gte=start_date)
        
        severity_counts = {
            'low': anomalies.filter(severity='low').count(),
            'medium': anomalies.filter(severity='medium').count(),
            'high': anomalies.filter(severity='high').count(),
            'critical': anomalies.filter(severity='critical').count(),
        }
        
        total_excess = sum(
            a.detected_cost - a.average_cost for a in anomalies
        )
        
        return Response({
            'period_days': days,
            'total_anomalies': anomalies.count(),
            'severity_breakdown': severity_counts,
            'total_excess_cost': round(total_excess, 2),
            'acknowledged': anomalies.filter(is_acknowledged=True).count(),
            'pending': anomalies.filter(is_acknowledged=False).count(),
        })
    
    @action(detail=False, methods=['post'])
    def detect_anomalies(self, request):
        """Run anomaly detection."""
        days = int(request.data.get('days', 30))
        
        try:
            detector = AnomalyDetector()
            anomalies = detector.detect_anomalies(days=days)
            saved_count = detector.save_anomalies(anomalies)
            
            return Response({
                'status': 'success',
                'detected': len(anomalies),
                'saved': saved_count
            })
        except Exception as e:
            return Response({
                'status': 'error',
                'message': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class CostOptimizationRecommendationViewSet(viewsets.ModelViewSet):
    """ViewSet for CostOptimizationRecommendation model."""
    
    queryset = CostOptimizationRecommendation.objects.all()
    serializer_class = CostOptimizationRecommendationSerializer
    permission_classes = [IsAuthenticated]
    filter_fields = ['service_name', 'status']
    search_fields = ['service_name', 'recommendation_title']
    ordering_fields = ['priority_score', 'estimated_savings']
    ordering = ['-priority_score']
    
    @action(detail=True, methods=['post'])
    def implement(self, request, pk=None):
        """Mark recommendation as implemented."""
        recommendation = self.get_object()
        recommendation.status = 'implemented'
        recommendation.save()
        
        return Response({
            'status': 'implemented',
            'recommendation': CostOptimizationRecommendationSerializer(
                recommendation
            ).data
        })
    
    @action(detail=True, methods=['post'])
    def dismiss(self, request, pk=None):
        """Mark recommendation as dismissed."""
        recommendation = self.get_object()
        recommendation.status = 'dismissed'
        recommendation.save()
        
        return Response({
            'status': 'dismissed',
            'recommendation': CostOptimizationRecommendationSerializer(
                recommendation
            ).data
        })
    
    @action(detail=False, methods=['get'])
    def summary(self, request):
        """Get recommendations summary."""
        recommendations = CostOptimizationRecommendation.objects.filter(
            status='pending'
        )
        
        total_savings = recommendations.aggregate(
            Sum('estimated_savings')
        )['estimated_savings__sum'] or 0
        
        by_difficulty = {
            'easy': recommendations.filter(
                implementation_difficulty='easy'
            ).count(),
            'medium': recommendations.filter(
                implementation_difficulty='medium'
            ).count(),
            'hard': recommendations.filter(
                implementation_difficulty='hard'
            ).count(),
        }
        
        return Response({
            'total_recommendations': recommendations.count(),
            'total_potential_savings': round(float(total_savings), 2),
            'monthly_savings': round(float(total_savings) / 30, 2),
            'by_difficulty': by_difficulty,
            'quick_wins': by_difficulty['easy'],
        })
    
    @action(detail=False, methods=['post'])
    def generate_recommendations(self, request):
        """Generate new recommendations based on current data."""
        days = int(request.data.get('days', 30))
        
        try:
            optimizer = CostOptimizer()
            recommendations = optimizer.generate_recommendations(days=days)
            saved_count = optimizer.save_recommendations(recommendations)
            
            return Response({
                'status': 'success',
                'generated': len(recommendations),
                'saved': saved_count
            })
        except Exception as e:
            return Response({
                'status': 'error',
                'message': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class DashboardSummaryView(APIView):
    """API view for dashboard summary."""
    
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get dashboard summary data."""
        days = int(request.query_params.get('days', 30))
        start_date = timezone.now().date() - timedelta(days=days)
        
        # Calculate totals
        monthly_costs = ServiceCost.objects.filter(
            date__gte=start_date
        ).aggregate(total=Sum('cost_amount'))['total'] or 0
        
        daily_average = monthly_costs / days if days > 0 else 0
        
        # Get service counts
        service_count = ServiceCost.objects.filter(
            date__gte=start_date
        ).values('service_name').distinct().count()
        
        # Get anomalies
        active_anomalies = CostAnomaly.objects.filter(
            date__gte=start_date,
            is_acknowledged=False
        ).count()
        
        # Get recommendations
        pending_recommendations = CostOptimizationRecommendation.objects.filter(
            status='pending'
        ).count()
        
        potential_savings = CostOptimizationRecommendation.objects.filter(
            status='pending'
        ).aggregate(total=Sum('estimated_savings'))['total'] or 0
        
        # Get top services
        top_services = list(ServiceCost.objects.filter(
            date__gte=start_date
        ).values('service_name').annotate(
            total=Sum('cost_amount')
        ).order_by('-total')[:5])
        
        # Get cost trend
        cost_trend = list(ServiceCost.objects.filter(
            date__gte=start_date
        ).values('date').annotate(
            total=Sum('cost_amount')
        ).order_by('date'))
        
        summary_data = {
            'total_monthly_cost': round(float(monthly_costs), 2),
            'daily_average_cost': round(float(daily_average), 2),
            'total_services': service_count,
            'active_anomalies': active_anomalies,
            'pending_recommendations': pending_recommendations,
            'potential_monthly_savings': round(float(potential_savings), 2),
            'top_services': top_services,
            'cost_trend': cost_trend,
        }
        
        serializer = DashboardSummarySerializer(summary_data)
        return Response(serializer.data)


# Export Views
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from dashboard.services.export_service import DataExportService


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def export_costs(request):
    """Export costs in specified format."""
    format_type = request.query_params.get('format', 'csv')
    start_date = request.query_params.get('start_date')
    end_date = request.query_params.get('end_date')
    service_name = request.query_params.get('service')
    
    if format_type == 'json':
        return DataExportService.export_costs_json(start_date, end_date, service_name)
    else:
        return DataExportService.export_costs_csv(start_date, end_date, service_name)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def export_anomalies(request):
    """Export anomalies in CSV format."""
    start_date = request.query_params.get('start_date')
    end_date = request.query_params.get('end_date')
    severity = request.query_params.get('severity')
    
    return DataExportService.export_anomalies_csv(start_date, end_date, severity)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def export_recommendations(request):
    """Export recommendations in CSV format."""
    return DataExportService.export_recommendations_csv()


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def export_report(request):
    """Export comprehensive report in JSON format."""
    days = int(request.query_params.get('days', 30))
    return DataExportService.export_summary_report(days)
