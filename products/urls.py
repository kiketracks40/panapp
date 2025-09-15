from django.urls import path
from . import views

app_name = 'products'

urlpatterns = [
    path('', views.catalog, name='catalog'),
    path('cart/', views.cart, name='cart'),
    path('checkout/', views.checkout, name='checkout'),
    path('order-success/<int:order_id>/', views.order_success, name='order_success'),
    path('my-orders/', views.my_orders, name='my_orders'),                    # NUEVA
    path('order/<int:order_id>/', views.order_detail, name='order_detail'),  # NUEVA

    # URLs de admin
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),     # NUEVA
    path('admin-orders/', views.admin_orders, name='admin_orders'),             # NUEVA
    path('update-order/<int:order_id>/', views.update_order_status, name='update_order_status'),  # NUEVA
    
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),
]
