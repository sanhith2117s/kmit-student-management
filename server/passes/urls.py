from django.urls import path
from server.api import api

# force loading of route files
import passes.views
import latecomers.views

urlpatterns = [
    path("", api.urls),
]