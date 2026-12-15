"""
URL configuration for liszteditor project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.1/topics/http/urls/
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
from django.contrib import admin
from django.urls import path, include
from django.views.generic.base import RedirectView
from debug_toolbar.toolbar import debug_toolbar_urls

urlpatterns = [
    path('', RedirectView.as_view(pattern_name='edwoca:index'), name='home'),
    path('admin/', admin.site.urls),
    path('edwoca/', include('edwoca.urls')),
    path('dmad/', include('dmad_on_django.urls')),
    path('dmont/', include('dmont.urls')),
    path('dmrism/', include('dmrism.urls')),
    path(r'bib/', include('bib.urls',namespace='bib'))
] + debug_toolbar_urls()
