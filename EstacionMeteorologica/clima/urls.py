from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('api/ultima/', views.api_ultima_lectura, name='api_ultima'),
    path('api/historico/', views.api_historico, name='api_historico'),
]