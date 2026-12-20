from django.urls import path
from store import api
urlpatterns = [
 path('api/users/register/',api.register), path('api/users/login/',api.login), path('api/users/logout/',api.logout), path('api/users/token/refresh/',api.refresh), path('api/users/profile/',api.profile),
 path('api/products/',api.products), path('api/products/<int:pk>/',api.product), path('api/products/<int:pk>/similar/',api.similar),
 path('api/cart/',api.cart), path('api/cart/add/',api.cart_add), path('api/cart/items/<int:pk>/',api.cart_item),
 path('api/orders/checkout/',api.checkout), path('api/orders/',api.orders), path('api/orders/<int:pk>/',api.order), path('api/orders/<int:pk>/cancel/',api.cancel_order),
 path('api/seller/dashboard/',api.dashboard), path('api/seller/products/',api.seller_products), path('api/seller/products/<int:pk>/',api.seller_product), path('api/seller/orders/',api.seller_orders), path('api/seller/order-items/<int:pk>/status/',api.update_order_item), path('api/seller/sales/export/',api.export_sales),
 path('api/wishlist/',api.wishlist), path('api/wishlist/items/',api.wishlist_add), path('api/wishlist/items/<int:pk>/',api.wishlist_item), path('api/products/<int:pk>/reviews/',api.reviews), path('api/addresses/',api.addresses), path('api/addresses/<int:pk>/',api.address), path('api/notifications/',api.notifications), path('api/notifications/<int:pk>/',api.notification), path('api/coupons/apply/',api.coupon_apply),
]
