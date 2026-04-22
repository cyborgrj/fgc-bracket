from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('tournament/create/', views.create_tournament, name='create_tournament'),
    path('tournament/<int:tournament_id>/', views.tournament_detail, name='tournament_detail'),
    path('match/<int:match_id>/result/', views.submit_result, name='submit_result'),
    path('tournament/<int:tournament_id>/delete/', views.delete_tournament, name='delete_tournament'),
]
