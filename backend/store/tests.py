from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.test import override_settings
from rest_framework.test import APITestCase
from .models import Product,OrderItem

class SeedProductsCommandTests(TestCase):
    def test_catalog_only_seed_is_safe_and_repeatable(self):
        call_command('seed_products', catalog_only=True)
        call_command('seed_products', catalog_only=True)

        U=get_user_model()
        seller=U.objects.get(username='toyland-catalog')
        self.assertGreater(Product.objects.count(),0)
        self.assertFalse(seller.has_usable_password())
        self.assertFalse(seller.is_staff)
        self.assertFalse(seller.is_superuser)
        self.assertFalse(U.objects.filter(username__in=['Priya','Arjun']).exists())


class ToyLandAcceptanceTests(APITestCase):
    def setUp(self):
        U=get_user_model(); self.seller=U.objects.create_user('Priya',password='secret123',is_staff=True); U.objects.create_user('Arjun',password='secret123'); self.product=Product.objects.create(title='Building set',brand='PlayForge',category='Building Sets',pieces=120,price='25.00',seller=self.seller)
    def auth(self): self.client.force_authenticate(get_user_model().objects.get(username='Arjun'))
    def test_catalog_pagination_and_empty_outdoor_filter(self):
        self.auth(); response=self.client.get('/api/products/'); self.assertEqual(response.status_code,200); self.assertIn('total_pages',response.data); self.assertEqual(self.client.get('/api/products/?category=Outdoor%20Play').data['count'],0)
    def test_collector_requires_login_and_is_member_visible(self):
        self.product.is_collector=True; self.product.save(); self.assertEqual(self.client.get('/api/products/?is_collector=true').status_code,401); self.auth(); self.assertEqual(self.client.get('/api/products/?is_collector=true').data['count'],1)
    def test_cart_checkout_and_snapshot(self):
        self.auth(); self.client.post('/api/cart/add/',{'product_id':self.product.id,'quantity':2},format='json'); response=self.client.post('/api/orders/checkout/',{'gift_wrap':True,'payment_method':'COD'},format='json'); self.assertEqual(response.status_code,201); self.assertEqual(response.data['gift_wrap'],'WRAPPED'); self.assertEqual(self.client.get('/api/cart/').data['count'],0); self.assertEqual(OrderItem.objects.get().product_title,'Building set')
    def test_customer_cannot_edit_seller_product(self):
        self.auth(); response=self.client.patch(f'/api/seller/products/{self.product.id}/',{'title':'Changed'},format='json'); self.assertEqual(response.status_code,403)

    @override_settings(DEBUG=False)
    def test_auth_cookies_are_cross_site_secure_in_production(self):
        response=self.client.post('/api/users/login/',{'username':'Arjun','password':'secret123'},format='json')
        self.assertEqual(response.status_code,200)
        for name in ('access','refresh'):
            self.assertTrue(response.cookies[name]['secure'])
            self.assertEqual(response.cookies[name]['samesite'],'None')
