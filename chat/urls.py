from django.urls import path , include
from . import views 
from django.contrib.auth import views as auth_views
urlpatterns = [
     path('chat/', views.chat_redirect, name='chat_redirect'),
     path('chat/<str:room_name>/', views.chat_room, name='chat'),
     path('password_reset/', auth_views.PasswordResetView.as_view(), name='password_reset'),
     path('password_reset_done/', auth_views.PasswordResetDoneView.as_view(), name='password_reset_done'),
     path('reset/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(), name='password_reset_confirm'),
     path('reset/done/', auth_views.PasswordResetCompleteView.as_view(), name='password_reset_complete'),
     path('groups/', views.group_list, name='group_list'),
     path('groups/create/', views.create_group, name='create_group'),
     path('groups/<int:group_id>/', views.group_chat, name='group_chat'),
     path('groups/<int:group_id>/send/', views.send_group_message, name='send_group_message'),
     path('groups/<int:group_id>/join/', views.join_group, name='join_group'),
]