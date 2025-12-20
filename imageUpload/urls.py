from django.urls import path

from . import views

urlpatterns = [

    # path('upload_detect', views.upload_detect),
    path('processImage', views.process_image),
    path('getUploadsHistoryList', views.get_uploads_history_list),
    path('deleteHistoryItem', views.delete_history_item),

]
