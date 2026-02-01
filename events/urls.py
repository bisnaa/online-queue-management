from django.urls import path
from . import views

urlpatterns = [
    path('', views.landing, name='landing'),
    path('register/', views.register_event, name='register_event'),
    path('detail/<int:event_id>/', views.event_detail, name='event_detail'),
    path('join/<int:event_id>/', views.join_event, name='join_event'),
    path('join/', views.join_event_choice, name='user_join_choice'),
    path('cancel/<int:participant_id>/', views.cancel_token, name='cancel_token'),
    path('events/<int:event_id>/edit/', views.edit_event, name='edit_event'),

]

urlpatterns += [
    path('login/', views. admin_login, name='login'),
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('accept/<int:participant_id>/', views.accept_token, name='accept_token'),
]

urlpatterns += [
    path('login/admin/', views.admin_login, name='admin_login'),
    path('login/user/', views.user_login, name='user_login'),
]
