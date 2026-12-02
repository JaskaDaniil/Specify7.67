from django.urls import path

from . import views

urlpatterns = [
    path('trees/', views.trees),
    path('datasets/', views.datasets),
    path('search/', views.search),
    path('preview/', views.preview),
    path('import/', views.import_view),
]
