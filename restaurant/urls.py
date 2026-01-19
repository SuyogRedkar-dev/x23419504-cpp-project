from django.urls import path
from . import views

urlpatterns = [
    path('login/',views.restaurant_login,name='restaurant_login'),
    path('logout/',views.restaurant_logout,name='restaurant_logout'),
    path('signup/',views.restaurant_signup,name='restaurant_signup'),
    path('profile/',views.restaurant_profile,name='restaurant_profile'),
    path('menu/',views.restaurant_menu,name='restaurant_menu'),
    path('menu/addItem',views.restaurant_menuItem,name='restaurant_menuItem'),
    path('menu/editItem/<str:item_id>',views.edit_menu_item,name='edit_menuItem'),
    path('menu/deleteItem/<str:item_id>',views.delete_menu_item,name='delete_menuItem'),
    path('home/',views.restaurant_home,name='restaurant_home'),
    path('addoffer/',views.addoffer,name='addoffer'),
]
