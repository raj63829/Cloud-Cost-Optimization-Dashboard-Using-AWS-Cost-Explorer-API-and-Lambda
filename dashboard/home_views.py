"""Home page views."""

from django.shortcuts import render
from django.views.generic import TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from django.db.models import Sum, Count
from django.utils import timezone
from datetime import timedelta

from .models import ServiceCost, CostAnomaly, CostOptimizationRecommendation


class HomePageView(TemplateView):
    """Public home page view."""
    template_name = 'dashboard/home.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # If user is authenticated, show them dashboard stats
        if self.request.user.is_authenticated:
            today = timezone.now().date()
            last_30_days = today - timedelta(days=30)
            
            # Get stats
            costs = ServiceCost.objects.filter(date__gte=last_30_days)
            context['total_costs'] = costs.aggregate(Sum('cost_amount'))['cost_amount__sum'] or 0
            context['anomaly_count'] = CostAnomaly.objects.filter(
                date__gte=last_30_days,
                is_acknowledged=False
            ).count()
            context['recommendation_count'] = CostOptimizationRecommendation.objects.exclude(
    status='implemented'
).count()

            context['services_count'] = costs.values('service_name').distinct().count()
        
        return context
