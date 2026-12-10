from django.urls import path
from . import views

app_name = 'storage_admin'
urlpatterns = [
    path('', views.index, name = 'index'),
    path('upload', views.upload, name = 'upload'),

    path('text/upload', views.upload_text, name = 'upload_text'),
    path('text/update', views.update_text, name = 'update_text'),
    path('pdf/upload', views.upload_pdf, name = 'upload_pdf'),
    path('pdf/update', views.update_pdf, name = 'update_pdf'),
    path('video/upload', views.upload_video, name = 'upload_video'),
    path('video/update', views.update_video, name = 'update_video'),
    path('img/upload', views.upload_img, name = 'upload_img'),
    path('img/update', views.update_img, name = 'update_img'),
    path('delete', views.delete, name = 'delete'),

]
