from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('tournament/create/', views.create_tournament, name='create_tournament'),
    path('tournament/<int:tournament_id>/', views.tournament_detail, name='tournament_detail'),
    path('match/<int:match_id>/result/', views.submit_result, name='submit_result'),
    path('tournament/<int:tournament_id>/overlay/', views.tournament_overlay, name='tournament_overlay'),
    path('tournament/<int:tournament_id>/set-stream-match/<int:match_id>/', views.set_stream_match, name='set_stream_match'),
    path('tournament/<int:tournament_id>/stream-data/', views.stream_data, name='stream_data'),
    path('tournament/<int:tournament_id>/toggle-stream-invert/', views.toggle_stream_invert, name='toggle_stream_invert'),
    path('tournament/<int:tournament_id>/update-score/<int:match_id>/', views.update_live_score, name='update_live_score'),
    path('tournament/<int:tournament_id>/delete/', views.delete_tournament, name='delete_tournament'),
]
