
from django.contrib import admin
from django.urls import include,path
from .views import landing_page

urlpatterns = [
    path('admin/', admin.site.urls),
    path('restaurant/',include('restaurant.urls')),
    path('customer/',include('customer.urls')),
    path('', landing_page, name='landing'),
]
