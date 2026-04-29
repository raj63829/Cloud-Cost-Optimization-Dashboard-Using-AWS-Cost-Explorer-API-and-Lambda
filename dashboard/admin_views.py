"""Admin panel views for Cloud Cost Dashboard."""

import json
import logging
from datetime import datetime
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.contrib import messages
from django.views.decorators.http import require_http_methods
from django.http import JsonResponse
from django.db.models import Q, Sum, Count
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django.db.models import Sum
from .models import (
    ServiceCost, CostAnomaly, CostOptimizationRecommendation,
    DailyCostSummary, AWSCredential
)

logger = logging.getLogger(__name__)


def is_admin_user(user):
    """Check if user is admin."""
    return user.is_staff or user.is_superuser


@login_required
@user_passes_test(is_admin_user)
def admin_dashboard(request):
    from django.db.models import Sum
    from datetime import timedelta
    from django.utils import timezone

    today = timezone.now().date()
    last_30_days = today - timedelta(days=30)

    total_users = User.objects.count()

    total_costs = ServiceCost.objects.aggregate(
        total=Sum('cost_amount')
    )['total'] or 0

    total_services = ServiceCost.objects.values(
        'service_name'
    ).distinct().count()

    total_anomalies = CostAnomaly.objects.filter(
        is_acknowledged=False
    ).count()

    total_recommendations = CostOptimizationRecommendation.objects.filter(
        status='pending'
    ).count()

    recent_anomalies = CostAnomaly.objects.order_by('-date')[:5]
    recent_recommendations = CostOptimizationRecommendation.objects.order_by(
        '-priority_score'
    )[:5]

    cost_trend = (
        ServiceCost.objects
        .filter(date__gte=last_30_days)
        .values('date')
        .annotate(total=Sum('cost_amount'))
        .order_by('date')
    )

    cost_trend_json = [
        {'date': str(c['date']), 'total': float(c['total'])}
        for c in cost_trend
    ]

    context = {
        'total_users': total_users,
        'total_costs': round(total_costs, 2),
        'total_services': total_services,
        'total_anomalies': total_anomalies,
        'total_recommendations': total_recommendations,
        'recent_anomalies': recent_anomalies,
        'recent_recommendations': recent_recommendations,
        'cost_trend_json': cost_trend_json,
    }

    return render(request, 'dashboard/admin_dashboard.html', context)



@login_required
@user_passes_test(is_admin_user)
def admin_users(request):
    """Manage users."""
    users = User.objects.all().order_by('-date_joined')
    
    # Filtering
    if request.GET.get('q'):
        query = request.GET.get('q')
        users = users.filter(
            Q(username__icontains=query) |
            Q(email__icontains=query) |
            Q(first_name__icontains=query)
        )
    
    # Pagination
    page = request.GET.get('page', 1)
    from django.core.paginator import Paginator
    paginator = Paginator(users, 20)
    try:
        users_page = paginator.page(page)
    except:
        users_page = paginator.page(1)
    
    context = {'users': users_page}
    return render(request, 'dashboard/admin_users.html', context)


@login_required
@user_passes_test(is_admin_user)
@require_http_methods(['POST'])
def admin_toggle_user(request, user_id):
    """Toggle user active status."""
    user = get_object_or_404(User, id=user_id)
    user.is_active = not user.is_active
    user.save()
    
    status_text = 'activated' if user.is_active else 'deactivated'
    messages.success(request, f'User {user.username} has been {status_text}.')
    logger.info(f"Admin {request.user.username} {status_text} user {user.username}")
    
    return redirect('admin_users')


@login_required
@user_passes_test(is_admin_user)
@require_http_methods(['POST'])
def admin_toggle_staff(request, user_id):
    """Toggle user staff status."""
    user = get_object_or_404(User, id=user_id)
    user.is_staff = not user.is_staff
    user.save()
    
    status_text = 'promoted to' if user.is_staff else 'removed from'
    messages.success(request, f'User {user.username} has been {status_text} admin.')
    logger.info(f"Admin {request.user.username} changed staff status for {user.username}")
    
    return redirect('admin_users')


@login_required
@user_passes_test(is_admin_user)
def admin_credentials(request):
    """Manage AWS credentials."""

    if request.method == "POST":
        access_key = request.POST.get("access_key")
        secret_key = request.POST.get("secret_key")
        region = request.POST.get("region")

        if not access_key or not secret_key or not region:
            messages.error(request, "All fields are required.")
            return redirect("admin_credentials")

        # One credential per user (OneToOneField)
        AWSCredential.objects.update_or_create(
            user=request.user,
            defaults={
                "access_key": access_key,
                "secret_key": secret_key,
                "region": region,
                "is_active": True,
            }
        )

        messages.success(request, "AWS credentials added successfully.")
        return redirect("admin_credentials")

    credentials = AWSCredential.objects.all().order_by("-created_at")

    context = {
        "credentials": credentials
    }
    return render(request, "dashboard/admin_credentials.html", context)



@login_required
@user_passes_test(is_admin_user)
@require_http_methods(['POST'])
def admin_delete_credential(request, credential_id):
    """Delete AWS credential."""
    credential = get_object_or_404(AWSCredential, id=credential_id)
    account_id = credential.aws_account_id
    credential.delete()
    
    messages.success(request, f'AWS credentials for account {account_id} have been deleted.')
    logger.info(f"Admin {request.user.username} deleted AWS credentials for {account_id}")
    
    return redirect('admin_credentials')


@login_required
@user_passes_test(is_admin_user)
def admin_costs(request):
    """Manage and view costs."""
    costs = ServiceCost.objects.all().order_by('-date')
    
    # Filtering
    if request.GET.get('service'):
        costs = costs.filter(service_name=request.GET.get('service'))
    
    if request.GET.get('date_from'):
        from datetime import datetime
        date_from = datetime.strptime(request.GET.get('date_from'), '%Y-%m-%d').date()
        costs = costs.filter(date__gte=date_from)
    
    if request.GET.get('date_to'):
        from datetime import datetime
        date_to = datetime.strptime(request.GET.get('date_to'), '%Y-%m-%d').date()
        costs = costs.filter(date__lte=date_to)
    
    # Pagination
    page = request.GET.get('page', 1)
    from django.core.paginator import Paginator
    paginator = Paginator(costs, 50)
    try:
        costs_page = paginator.page(page)
    except:
        costs_page = paginator.page(1)
    
    # Get unique services
    services = ServiceCost.objects.values_list('service_name', flat=True).distinct()
    
    context = {
        'costs': costs_page,
        'services': services,
        'selected_service': request.GET.get('service', ''),
    }
    return render(request, 'dashboard/admin_costs.html', context)

@login_required
@user_passes_test(is_admin_user)
def admin_anomalies(request):
    """Manage cost anomalies."""

    anomalies = CostAnomaly.objects.all().order_by('-date')

    resolved_param = request.GET.get('resolved')

    if resolved_param == 'true':
        anomalies = anomalies.filter(is_acknowledged=True)
    else:
        # DEFAULT: show unresolved only
        anomalies = anomalies.filter(is_acknowledged=False)

    if request.GET.get('severity'):
        anomalies = anomalies.filter(severity=request.GET.get('severity'))

    from django.core.paginator import Paginator
    paginator = Paginator(anomalies, 30)
    page = request.GET.get('page', 1)

    try:
        anomalies_page = paginator.page(page)
    except:
        anomalies_page = paginator.page(1)

    context = {
        'anomalies': anomalies_page,
        'severity_choices': CostAnomaly.SEVERITY_CHOICES,
    }
    return render(request, 'dashboard/admin_anomalies.html', context)



@login_required
@user_passes_test(is_admin_user)
@require_http_methods(['POST'])
def admin_resolve_anomaly(request, anomaly_id):
    anomaly = get_object_or_404(CostAnomaly, id=anomaly_id)

    if anomaly.is_acknowledged:
        messages.info(request, "Anomaly already resolved.")
        return redirect('admin_anomalies')

    anomaly.is_acknowledged = True
    anomaly.acknowledged_by = request.user
    anomaly.save()

    messages.success(
        request,
        f"Anomaly for {anomaly.service_name} has been resolved."
    )

    return redirect('admin_anomalies')



@login_required
@user_passes_test(is_admin_user)
def admin_recommendations(request):
    """Manage cost optimization recommendations."""
    recommendations = CostOptimizationRecommendation.objects.all().order_by(
        '-created_at'
    )
    
    # Filtering
    if request.GET.get('implemented'):
        implemented = request.GET.get('implemented') == 'true'
        recommendations = recommendations.filter(implemented=implemented)
    
    if request.GET.get('category'):
        recommendations = recommendations.filter(
            category=request.GET.get('category')
        )
    
    # Pagination
    page = request.GET.get('page', 1)
    from django.core.paginator import Paginator
    paginator = Paginator(recommendations, 30)
    try:
        recommendations_page = paginator.page(page)
    except:
        recommendations_page = paginator.page(1)
    
    context = {
        'recommendations': recommendations_page,
        'statuses': CostOptimizationRecommendation.STATUS_CHOICES,
    }
    return render(request, 'dashboard/admin_recommendations.html', context)


@login_required
@user_passes_test(is_admin_user)
@require_http_methods(['POST'])
def admin_implement_recommendation(request, recommendation_id):
    """Mark recommendation as implemented."""
    recommendation = get_object_or_404(
        CostOptimizationRecommendation, 
        id=recommendation_id
    )
    recommendation.implemented = True
    recommendation.implementation_date = datetime.now()
    recommendation.save()
    
    messages.success(request, f'Recommendation for {recommendation.service_name} marked as implemented.')
    logger.info(f"Admin {request.user.username} implemented recommendation {recommendation.id}")
    
    return redirect('admin_recommendations')


@login_required
@user_passes_test(is_admin_user)
def admin_audit_logs(request):
    """View system audit logs."""
    # Read logs from file
    import os
    log_file = os.path.join(os.path.dirname(__file__), '..', 'logs', 'django.log')
    
    logs = []
    if os.path.exists(log_file):
        try:
            with open(log_file, 'r') as f:
                # Get last 1000 lines
                lines = f.readlines()[-1000:]
                logs = ''.join(lines)
        except Exception as e:
            logger.error(f"Error reading log file: {str(e)}")
            logs = f"Error reading logs: {str(e)}"
    else:
        logs = "Log file not found"
    
    context = {'logs': logs}
    return render(request, 'dashboard/admin_audit_logs.html', context)


@login_required
@user_passes_test(is_admin_user)
def admin_settings(request):
    """Manage system settings."""
    if request.method == 'POST':
        # Handle settings update
        from django.core.cache import cache
        
        settings_data = {
            'anomaly_threshold': request.POST.get('anomaly_threshold', 0.2),
            'recommendation_priority': request.POST.get('recommendation_priority', 'high'),
            'sync_frequency': request.POST.get('sync_frequency', 3600),
        }
        
        cache.set('system_settings', settings_data, None)
        messages.success(request, 'Settings updated successfully.')
        logger.info(f"Admin {request.user.username} updated system settings")
    
    from django.core.cache import cache
    settings_data = cache.get('system_settings', {
        'anomaly_threshold': 0.2,
        'recommendation_priority': 'high',
        'sync_frequency': 3600,
    })
    
    context = {'settings': settings_data}
    return render(request, 'dashboard/admin_settings.html', context)


# API Endpoints for Admin
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def admin_api_statistics(request):
    """Get admin statistics API."""
    if not (request.user.is_staff or request.user.is_superuser):
        return Response(
            {'error': 'Permission denied'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    stats = {
        'total_users': User.objects.count(),
        'total_costs': float(ServiceCost.objects.aggregate(Sum('cost'))['cost__sum'] or 0),
        'total_anomalies': CostAnomaly.objects.filter(resolved=False).count(),
        'total_recommendations': CostOptimizationRecommendation.objects.filter(
            implemented=False
        ).count(),
        'active_users': User.objects.filter(is_active=True).count(),
    }
    
    return Response(stats)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def admin_api_cost_trend(request):
    """Get cost trend data API."""
    if not (request.user.is_staff or request.user.is_superuser):
        return Response(
            {'error': 'Permission denied'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    days = request.query_params.get('days', 30)
    try:
        days = int(days)
    except:
        days = 30
    
    daily_costs = DailyCostSummary.objects.order_by('date')[:days]
    data = [
        {
            'date': cost.date.strftime('%Y-%m-%d'),
            'total': float(cost.total_cost),
            'services': cost.service_count
        }
        for cost in daily_costs
    ]
    
    return Response(data)
