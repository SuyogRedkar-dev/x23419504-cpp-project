from django.urls import path
from . import views

urlpatterns = [
    path('login/',views.customer_login,name='customer_login'),
    path('logout/',views.customer_logout,name='customer_logout'),
    path('signup/',views.customer_signup,name='customer_signup'),
    path('home/',views.customer_home,name='customer_home'),
    path('view_menu/<str:restaurant_id>/', views.view_menu, name='view_menu'),
    path('create-checkout-session/', views.create_checkout_session, name='create_checkout_session'),
    path('payment-success/', views.payment_success, name='payment_success'),
    path('payment-cancel/', views.payment_cancel, name='payment_cancel'),
    path('all_orders/', views.all_orders, name='all_orders'),
    path('profile/', views.customer_profile, name='customer_profile'),
    # path('payment/', views.payment, name='payment'),
    # path('orders/',views.order_list,name='order_list'),
    # path('place_order/',views.place_order,name='place_order'),
    # path('order_status/',views.order_status,name='order_status'),
]
