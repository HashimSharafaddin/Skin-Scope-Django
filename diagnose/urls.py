from django.urls import path

from . import views

urlpatterns = [
    path('processImage', views.process_image),
    path('getUploadsHistoryList', views.get_uploads_history_list),
    path('deleteHistoryItem', views.delete_history_item),
    path('setReportRating', views.set_report_rating),
]
