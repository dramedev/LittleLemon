from django.urls import path
from . import views

urlpatterns = [

    path('categories/', views.categories),

    path('menu-items/', views.menu_items),
    path('menu-items/<int:pk>/', views.single_menu_item),

    path('groups/manager/users/', views.managers),

    path('groups/delivery-crew/users/', views.delivery_crew),

    path('cart/menu-items/', views.cart_menu_items),

    path('orders/', views.orders),
]