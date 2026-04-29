"""Django Admin configuration for dashboard models."""

from django.contrib import admin
from .models import (
    ServiceCost,
    CostAnomaly,
    CostOptimizationRecommendation,
    DailyCostSummary,
    AWSCredential
)


@admin.register(ServiceCost)
class ServiceCostAdmin(admin.ModelAdmin):
    """Admin for ServiceCost model."""
    list_display = ('service_name', 'cost_amount', 'date', 'created_at')
    list_filter = ('service_name', 'date', 'created_at')
    search_fields = ('service_name',)
    ordering = ('-date',)
    date_hierarchy = 'date'
    readonly_fields = ('created_at', 'updated_at')


@admin.register(CostAnomaly)
class CostAnomalyAdmin(admin.ModelAdmin):
    """Admin for CostAnomaly model."""
    list_display = ('service_name', 'detected_cost', 'severity', 'date', 'is_acknowledged')
    list_filter = ('severity', 'is_acknowledged', 'date', 'created_at')
    search_fields = ('service_name',)
    ordering = ('-date', '-severity')
    date_hierarchy = 'date'
    readonly_fields = ('created_at', 'updated_at', 'deviation_percentage')
    
    fieldsets = (
        ('Anomaly Details', {
            'fields': ('service_name', 'detected_cost', 'average_cost', 'threshold')
        }),
        ('Analysis', {
            'fields': ('deviation_percentage', 'severity')
        }),
        ('Acknowledgment', {
            'fields': ('is_acknowledged', 'acknowledged_by')
        }),
        ('Metadata', {
            'fields': ('date', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(CostOptimizationRecommendation)
class CostOptimizationRecommendationAdmin(admin.ModelAdmin):
    """Admin for CostOptimizationRecommendation model."""
    list_display = (
        'recommendation_title',
        'service_name',
        'estimated_savings',
        'implementation_difficulty',
        'status',
        'priority_score'
    )
    list_filter = ('status', 'implementation_difficulty', 'service_name', 'created_at')
    search_fields = ('service_name', 'recommendation_title', 'description')
    ordering = ('-priority_score', '-estimated_savings')
    readonly_fields = ('created_at', 'updated_at')
    
    fieldsets = (
        ('Recommendation', {
            'fields': ('service_name', 'recommendation_title', 'description')
        }),
        ('Impact', {
            'fields': ('estimated_savings', 'priority_score')
        }),
        ('Implementation', {
            'fields': ('implementation_difficulty', 'status')
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(DailyCostSummary)
class DailyCostSummaryAdmin(admin.ModelAdmin):
    """Admin for DailyCostSummary model."""
    list_display = ('date', 'total_cost', 'service_count', 'anomaly_count')
    list_filter = ('date', 'created_at')
    ordering = ('-date',)
    date_hierarchy = 'date'
    readonly_fields = ('created_at', 'updated_at')


@admin.register(AWSCredential)
class AWSCredentialAdmin(admin.ModelAdmin):
    """Admin for AWSCredential model."""
    list_display = ('user', 'region', 'is_active', 'created_at')
    list_filter = ('region', 'is_active', 'created_at')
    search_fields = ('user__username',)
    ordering = ('-created_at',)
    readonly_fields = ('created_at', 'updated_at')
    
    fieldsets = (
        ('User', {
            'fields': ('user',)
        }),
        ('AWS Credentials', {
            'fields': ('access_key', 'secret_key', 'region'),
            'classes': ('wide',),
            'description': 'Store AWS credentials securely. Consider using AWS Secrets Manager in production.'
        }),
        ('Status', {
            'fields': ('is_active',)
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
