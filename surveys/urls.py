from django.urls import path
from . import views

urlpatterns = [
    # Public survey flow
    path('', views.landing, name='landing'),
    path('survey/<slug:slug>/', views.survey_form, name='survey_form'),
    path('survey/thankyou/', views.thankyou, name='thankyou'),

    # Admin dashboard
    path('dashboard/', views.dashboard, name='dashboard'),
    path('dashboard/<slug:slug>/', views.dashboard_event, name='dashboard_event'),
    path('dashboard/<slug:slug>/export/', views.export_csv, name='export_csv'),
]
