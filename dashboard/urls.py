# dashboard/urls.py

from django.urls import path
from . import views

urlpatterns = [
    path('', views.public_home_view, name='public_home'),
    path('my_profile/', views.my_profile_view, name='my_profile'),
    path('status/', views.check_status_view, name='check_status'),
    path('success/<str:friendly_id>/', views.submission_success_view, name='submission_success'),
    path('register/', views.register_view, name='register'),
    path('public_login/', views.public_login_view, name='public_login'),
    path('public_logout/', views.public_logout_view, name='public_logout'),
    path('ticket/<int:ticket_id>/upvote/', views.toggle_upvote_view, name='toggle_upvote'),
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('tickets/', views.tickets_view, name='tickets'),
    path('tickets/<int:ticket_id>/', views.ticket_detail_view, name='ticket_detail'),
    path('tickets/delete/<int:ticket_id>/', views.delete_ticket_view, name='delete_ticket'),
    path('mapview/', views.mapview_view, name='mapview'),
    path('analytics/', views.analytics_view, name='analytics'),
    path('usermanagement/', views.usermanagement_view, name='usermanagement'),
    path('usermanagement/add/', views.add_user_view, name='add_user'),  # Add this line
    path('usermanagement/toggle_active/<int:user_id>/', views.toggle_user_active_view, name='toggle_user_active'),
    path('usermanagement/edit/<int:user_id>/', views.edit_user_view, name='edit_user'),
    path('usermanagement/delete/<int:user_id>/', views.delete_user_view, name='delete_user'),

    # Authentication URLs
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

]