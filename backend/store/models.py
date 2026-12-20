from django.conf import settings
from django.db import models

class Product(models.Model):
    title=models.CharField(max_length=180); brand=models.CharField(max_length=100); description=models.TextField(blank=True); category=models.CharField(max_length=80); age_group=models.CharField(max_length=30,default='3+'); pieces=models.PositiveIntegerField(default=0); price=models.DecimalField(max_digits=9,decimal_places=2); image_url=models.URLField(blank=True); rating=models.DecimalField(max_digits=3,decimal_places=1,default=4.5); total_reviews=models.PositiveIntegerField(default=0); is_collector=models.BooleanField(default=False); stock_quantity=models.PositiveIntegerField(default=20); seller=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE,related_name='products'); created_at=models.DateTimeField(auto_now_add=True)
    @property
    def availability(self): return self.stock_quantity>0
    def __str__(self): return self.title
class Cart(models.Model):
    user=models.OneToOneField(settings.AUTH_USER_MODEL,on_delete=models.CASCADE,related_name='toy_cart'); updated_at=models.DateTimeField(auto_now=True)
class CartItem(models.Model):
    cart=models.ForeignKey(Cart,on_delete=models.CASCADE,related_name='items'); product=models.ForeignKey(Product,on_delete=models.CASCADE); quantity=models.PositiveIntegerField(default=1)
    class Meta: unique_together=[('cart','product')]
class Order(models.Model):
    user=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE,related_name='toy_orders'); payment_method=models.CharField(max_length=20,default='COD'); payment_status=models.CharField(max_length=20,default='PENDING'); gift_wrap=models.CharField(max_length=12,default='NONE'); address_snapshot=models.JSONField(default=dict); subtotal=models.DecimalField(max_digits=10,decimal_places=2); discount=models.DecimalField(max_digits=10,decimal_places=2,default=0); total=models.DecimalField(max_digits=10,decimal_places=2); status=models.CharField(max_length=20,default='placed'); created_at=models.DateTimeField(auto_now_add=True)
class OrderItem(models.Model):
    order=models.ForeignKey(Order,on_delete=models.CASCADE,related_name='items'); product=models.ForeignKey(Product,null=True,on_delete=models.SET_NULL); seller=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE,related_name='toy_sales'); product_title=models.CharField(max_length=180); product_brand=models.CharField(max_length=100); product_age_group=models.CharField(max_length=30); product_image=models.URLField(blank=True); unit_price=models.DecimalField(max_digits=9,decimal_places=2); quantity=models.PositiveIntegerField(); status=models.CharField(max_length=20,default='placed')
class WishlistItem(models.Model):
    user=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE); product=models.ForeignKey(Product,on_delete=models.CASCADE)
    class Meta: unique_together=[('user','product')]
class Review(models.Model):
    user=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE); product=models.ForeignKey(Product,on_delete=models.CASCADE,related_name='reviews'); rating=models.PositiveSmallIntegerField(); text=models.TextField(); created_at=models.DateTimeField(auto_now_add=True)
class Address(models.Model):
    user=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE,related_name='toy_addresses'); label=models.CharField(max_length=50,default='Home'); recipient=models.CharField(max_length=100); line1=models.CharField(max_length=200); city=models.CharField(max_length=100); postal_code=models.CharField(max_length=20); is_default=models.BooleanField(default=False)
class Notification(models.Model):
    user=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE,related_name='toy_notifications'); message=models.CharField(max_length=240); is_read=models.BooleanField(default=False); created_at=models.DateTimeField(auto_now_add=True)
class Coupon(models.Model):
    code=models.CharField(max_length=30,unique=True); percent=models.PositiveSmallIntegerField(default=0); amount=models.DecimalField(max_digits=8,decimal_places=2,default=0); expires_at=models.DateTimeField(null=True,blank=True); active=models.BooleanField(default=True)
