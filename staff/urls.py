from django.urls import path

from . import views

urlpatterns = [
    path('login/', views.staff_login, name='staff_login'),
    path('logout/', views.staff_logout, name='staff_logout'),
    path('', views.dashboard, name='staff_dashboard'),
    path('products/', views.products, name='staff_products'),
    path('products/add/', views.product_edit, name='staff_product_add'),
    path('products/<int:pk>/edit/', views.product_edit, name='staff_product_edit'),
    path('products/<int:pk>/delete/', views.product_delete, name='staff_product_delete'),
    path('orders/', views.orders, name='staff_orders'),
    path('orders/<str:order_number>/advance/', views.order_advance, name='staff_order_advance'),
    path('returns/', views.returns, name='staff_returns'),
    path('returns/<int:pk>/', views.return_action, name='staff_return_action'),
    path('reviews/', views.reviews, name='staff_reviews'),
    path('reviews/<int:pk>/toggle/', views.review_toggle, name='staff_review_toggle'),
    path('reviews/<int:pk>/delete/', views.review_delete, name='staff_review_delete'),
]
