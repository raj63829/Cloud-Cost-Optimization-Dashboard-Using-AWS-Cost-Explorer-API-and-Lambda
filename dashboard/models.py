"""Database models for Cloud Cost Dashboard."""

from django.db import models
from django.contrib.auth.models import User
from datetime import datetime
from django.db import models

from django.db import models
from django.contrib.auth.models import User


class ServiceCost(models.Model):
    """Model to store service-wise cost data."""

    service_name = models.CharField(max_length=100, db_index=True)

    aws_region = models.CharField(
        max_length=50,
        blank=True,
        null=True
    )

    usage_quantity = models.FloatField(default=0)

    usage_unit = models.CharField(
        max_length=50,
        blank=True,
        null=True
    )

    cost_amount = models.FloatField()

    estimated_cost = models.FloatField(null=True, blank=True)

    date = models.DateField(db_index=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date', 'service_name']
        unique_together = ('service_name', 'date')
        verbose_name_plural = 'Service Costs'
        indexes = [
            models.Index(fields=['date', 'service_name']),
        ]

    def __str__(self):
        return f"{self.service_name} - ${self.cost_amount:.2f} ({self.date})"


class CostAnomaly(models.Model):
    SEVERITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    ]

    service_name = models.CharField(max_length=100, db_index=True)
    detected_cost = models.FloatField()
    average_cost = models.FloatField()
    threshold = models.FloatField()

    deviation_percentage = models.FloatField(editable=False)

    severity = models.CharField(
        max_length=20,
        choices=SEVERITY_CHOICES,
        default='medium'
    )
    date = models.DateField(db_index=True)
    is_acknowledged = models.BooleanField(default=False)
    acknowledged_by = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.SET_NULL
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if self.average_cost:
            self.deviation_percentage = (
                (self.detected_cost - self.average_cost)
                / self.average_cost
            ) * 100
        else:
            self.deviation_percentage = 0
        super().save(*args, **kwargs)



class CostOptimizationRecommendation(models.Model):
    """Model to store cost optimization recommendations."""
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('implemented', 'Implemented'),
        ('dismissed', 'Dismissed'),
    ]

    service_name = models.CharField(max_length=100, db_index=True)
    recommendation_title = models.CharField(max_length=200)
    description = models.TextField()
    estimated_savings = models.FloatField()
    implementation_difficulty = models.CharField(
        max_length=20,
        choices=[('easy', 'Easy'), ('medium', 'Medium'), ('hard', 'Hard')],
        default='medium'
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    priority_score = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-priority_score', '-estimated_savings']
        verbose_name_plural = 'Cost Optimization Recommendations'
        indexes = [
            models.Index(fields=['service_name', 'status']),
        ]

    def __str__(self):
        return f"{self.recommendation_title} - {self.service_name}"


class DailyCostSummary(models.Model):
    """Model to store daily cost summary for quick dashboard access."""
    
    date = models.DateField(unique=True, db_index=True)
    total_cost = models.FloatField()
    total_estimated_cost = models.FloatField(null=True, blank=True)
    service_count = models.IntegerField()
    anomaly_count = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date']
        verbose_name_plural = 'Daily Cost Summaries'

    def __str__(self):
        return f"Daily Summary - {self.date}: ${self.total_cost:.2f}"


class AWSCredential(models.Model):
    """Model to store encrypted AWS credentials."""
    
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    access_key = models.CharField(max_length=255)
    secret_key = models.CharField(max_length=255)
    region = models.CharField(max_length=50, default='us-east-1')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"AWS Credentials for {self.user.username}"

    class Meta:
        verbose_name_plural = 'AWS Credentials'
