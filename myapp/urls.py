from django.urls import path
from django.contrib.auth import views as auth_views
from . import views 

urlpatterns = [
    path('',views.home,name='home'),
    path('home/',views.home,name='home_page'),
    path('menu/',views.menu,name='menu'),
    path('about/',views.about,name='about'),
    path('book/',views.book,name='book'),
    path('register/', views.register, name='register'),
    path('login/',views.login,name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('cart/',views.cart,name='cart'),
    path('add-to-cart/<int:product_id>/', views.add_to_cart, name='add_to_cart'),
    path('increase/<int:item_id>/',views.increase_quantity, name='increase_quantity'),
    path('decrease/<int:item_id>/',views.decrease_quantity, name='decrease_quantity'),
    path('remove/<int:item_id>/',views.remove_from_cart, name='remove_from_cart'),
    path('checkout/', views.checkout, name='checkout'),
    path('order-success/<int:order_id>/',views.order_success,name='order_success'),

]