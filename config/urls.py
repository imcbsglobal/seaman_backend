"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/", include("apps.accounts.urls")),
    path("api/masters/", include("apps.masters.urls")),
    path("api/transactions/", include("apps.transactions.urls")),
]

# Company logos are public assets. Keep the route scoped to logos only.
logo_media_path = f"{settings.MEDIA_URL.strip('/')}/logos/"
logo_media_kwargs = {"document_root": settings.MEDIA_ROOT / "logos"}
urlpatterns += [
    re_path(rf"^{logo_media_path}(?P<path>.*)$", serve, logo_media_kwargs),
    re_path(rf"^api/{logo_media_path}(?P<path>.*)$", serve, logo_media_kwargs),
]
