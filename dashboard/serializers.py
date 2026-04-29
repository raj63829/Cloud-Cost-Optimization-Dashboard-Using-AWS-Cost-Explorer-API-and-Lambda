"""Django REST Framework serializers for the dashboard."""

from rest_framework import serializers
from .models import (
    ServiceCost,
    CostAnomaly,
    CostOptimizationRecommendation,
    DailyCostSummary
)


class ServiceCostSerializer(serializers.ModelSerializer):
    """Serializer for ServiceCost model."""
    
    class Meta:
        model = ServiceCost
        fields = [
            'id',
            'service_name',
            'cost_amount',
            'estimated_cost',
            'usage_quantity',
            'usage_unit',
            'date',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class CostAnomalySerializer(serializers.ModelSerializer):
    """Serializer for CostAnomaly model."""
    
    acknowledged_by_username = serializers.CharField(
        source='acknowledged_by.username',
        read_only=True
    )
    
    class Meta:
        model = CostAnomaly
        fields = [
            'id',
            'service_name',
            'detected_cost',
            'average_cost',
            'threshold',
            'deviation_percentage',
            'severity',
            'date',
            'is_acknowledged',
            'acknowledged_by',
            'acknowledged_by_username',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class CostOptimizationRecommendationSerializer(serializers.ModelSerializer):
    """Serializer for CostOptimizationRecommendation model."""
    
    monthly_savings = serializers.SerializerMethodField()
    
    class Meta:
        model = CostOptimizationRecommendation
        fields = [
            'id',
            'service_name',
            'recommendation_title',
            'description',
            'estimated_savings',
            'monthly_savings',
            'implementation_difficulty',
            'status',
            'priority_score',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_monthly_savings(self, obj):
        """Calculate monthly savings."""
        return round(obj.estimated_savings / 30, 2)


class DailyCostSummarySerializer(serializers.ModelSerializer):
    """Serializer for DailyCostSummary model."""
    
    class Meta:
        model = DailyCostSummary
        fields = [
            'id',
            'date',
            'total_cost',
            'total_estimated_cost',
            'service_count',
            'anomaly_count',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class DashboardSummarySerializer(serializers.Serializer):
    """Serializer for dashboard summary data."""
    
    total_monthly_cost = serializers.FloatField()
    daily_average_cost = serializers.FloatField()
    total_services = serializers.IntegerField()
    active_anomalies = serializers.IntegerField()
    pending_recommendations = serializers.IntegerField()
    potential_monthly_savings = serializers.FloatField()
    top_services = serializers.ListField()
    cost_trend = serializers.ListField()


class CostTrendSerializer(serializers.Serializer):
    """Serializer for cost trend data."""
    
    date = serializers.DateField()
    amount = serializers.FloatField()


class ServiceCostTrendSerializer(serializers.Serializer):
    """Serializer for service-wise cost trends."""
    
    service_name = serializers.CharField()
    costs = serializers.ListField(
        child=serializers.FloatField()
    )
    dates = serializers.ListField(
        child=serializers.DateField()
    )
    average_cost = serializers.FloatField()
    total_cost = serializers.FloatField()
