"""URL Configuration for dashboard app."""

from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import (
    DashboardIndexView,
    ServiceCostViewSet,
    CostAnomalyViewSet,
    CostOptimizationRecommendationViewSet,
    DashboardSummaryView,
    export_costs,
    export_anomalies,
    export_recommendations,
    export_report,
)

from .admin_views import (
    admin_dashboard,
    admin_users,
    admin_toggle_user,
    admin_toggle_staff,
    admin_credentials,
    admin_delete_credential,
    admin_costs,
    admin_anomalies,
    admin_resolve_anomaly,
    admin_recommendations,
    admin_implement_recommendation,
    admin_audit_logs,
    admin_settings,
    admin_api_statistics,
    admin_api_cost_trend,
)

# -------------------------
# API ROUTER
# -------------------------
router = DefaultRouter()
router.register(r'costs', ServiceCostViewSet, basename='costs')
router.register(r'anomalies', CostAnomalyViewSet, basename='anomalies')
router.register(r'recommendations', CostOptimizationRecommendationViewSet, basename='recommendations')

# -------------------------
# URL PATTERNS
# -------------------------
urlpatterns = [

    # -------------------------
    # API ENDPOINTS
    # -------------------------
    path('api/', include(router.urls)),
    path('api/summary/', DashboardSummaryView.as_view(), name='api_summary'),

    # -------------------------
    # EXPORT ENDPOINTS
    # -------------------------
    path('export/costs/', export_costs, name='export_costs'),
    path('export/anomalies/', export_anomalies, name='export_anomalies'),
    path('export/recommendations/', export_recommendations, name='export_recommendations'),
    path('export/report/', export_report, name='export_report'),

    # -------------------------
    # MAIN DASHBOARD
    # -------------------------
    path('dashboard/', DashboardIndexView.as_view(), name='dashboard'),

    # -------------------------
    # CUSTOM ADMIN / CONSOLE
    # -------------------------
    path('console/', admin_dashboard, name='admin_dashboard'),

    path('console/users/', admin_users, name='admin_users'),
    path('console/users/<int:user_id>/toggle/', admin_toggle_user, name='admin_toggle_user'),
    path('console/users/<int:user_id>/staff/', admin_toggle_staff, name='admin_toggle_staff'),

    path('console/credentials/', admin_credentials, name='admin_credentials'),
    path(
        'console/credentials/<int:credential_id>/delete/',
        admin_delete_credential,
        name='admin_delete_credential'
    ),

    path('console/costs/', admin_costs, name='admin_costs'),

    path('console/anomalies/', admin_anomalies, name='admin_anomalies'),
    path(
        'console/anomalies/<int:anomaly_id>/resolve/',
        admin_resolve_anomaly,
        name='admin_resolve_anomaly'
    ),

    path('console/recommendations/', admin_recommendations, name='admin_recommendations'),
    path(
        'console/recommendations/<int:recommendation_id>/implement/',
        admin_implement_recommendation,
        name='admin_implement_recommendation'
    ),

    path('console/audit-logs/', admin_audit_logs, name='admin_audit_logs'),
    path('console/settings/', admin_settings, name='admin_settings'),

    # -------------------------
    # CONSOLE API
    # -------------------------
    path('console/api/statistics/', admin_api_statistics, name='admin_api_statistics'),
    path('console/api/cost-trend/', admin_api_cost_trend, name='admin_api_cost_trend'),
]
