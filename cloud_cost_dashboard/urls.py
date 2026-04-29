"""URL Configuration for cloud_cost_dashboard."""

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from dashboard.auth_views import CustomLoginView, CustomLogoutView, UserRegistrationView
from dashboard.home_views import HomePageView

urlpatterns = [
    # Home page
    path('', HomePageView.as_view(), name='home'),
    
    # Authentication
    path('login/', CustomLoginView.as_view(), name='login'),
    path('logout/', CustomLogoutView.as_view(), name='logout'),
    path('register/', UserRegistrationView.as_view(), name='register'),
    
    # Admin
    path('admin/', admin.site.urls),
    
    # Dashboard and API
    path('api/', include('dashboard.urls')),
    path('', include('dashboard.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
