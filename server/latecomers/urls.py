from django.urls import path
from .views import api
from server.api import api

urlpatterns = [
    path("", api.urls),
]