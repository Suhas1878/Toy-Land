import csv
from decimal import Decimal
from datetime import timedelta
from django.conf import settings
from django.contrib.auth import authenticate,get_user_model,login as auth_login
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.db import transaction
from django.db.models import Sum,Count
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view,permission_classes
from rest_framework.permissions import AllowAny,IsAuthenticated
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from rest_framework_simplejwt.tokens import RefreshToken
from .models import *

class ProductPagination(PageNumberPagination):
    page_size=5; page_size_query_param='page_size'; max_page_size=50
def prod(p): return {'id':p.id,'title':p.title,'brand':p.brand,'description':p.description,'category':p.category,'age_group':p.age_group,'pieces':p.pieces,'price':str(p.price),'image_url':p.image_url,'rating':float(p.rating),'total_reviews':p.total_reviews,'availability':p.availability,'stock_quantity':p.stock_quantity,'is_collector':p.is_collector,'seller':p.seller.username}
def order_data(o): return {'id':o.id,'payment_method':o.payment_method,'payment_status':o.payment_status,'gift_wrap':o.gift_wrap,'address_snapshot':o.address_snapshot,'subtotal':str(o.subtotal),'discount':str(o.discount),'total':str(o.total),'status':o.status,'created_at':o.created_at.isoformat(),'items':[{'id':x.id,'product':x.product_id,'title':x.product_title,'brand':x.product_brand,'age_group':x.product_age_group,'image_url':x.product_image,'unit_price':str(x.unit_price),'quantity':x.quantity,'status':x.status,'pieces':x.product.pieces if x.product else 0} for x in o.items.all()]}
def staff_check(u): return u.is_authenticated and (u.is_staff or getattr(u,'user_type','')=='seller')

@api_view(['POST'])
def register(r):
    d=r.data; U=get_user_model()
    if U.objects.filter(username=d.get('username')).exists(): return Response({'detail':'Username is already in use.'},status=400)
    u=U.objects.create_user(username=d.get('username',''),password=d.get('password',''),email=d.get('email',''),first_name=d.get('first_name',''),last_name=d.get('last_name','')); return Response({'id':u.id,'username':u.username},status=201)
@api_view(['POST'])
def login(r):
    u=authenticate(username=r.data.get('username'),password=r.data.get('password'))
    if not u: return Response({'detail':'Invalid username or password.'},status=401)
    t=RefreshToken.for_user(u); a=str(t.access_token); ref=str(t); res=Response({'access':a,'refresh':ref,'user':{'id':u.id,'username':u.username,'first_name':u.first_name,'user_type':'seller' if u.is_staff else 'customer'}}); res.set_cookie('access',a,httponly=True,samesite='Lax' if settings.DEBUG else 'None',secure=not settings.DEBUG); res.set_cookie('refresh',ref,httponly=True,samesite='Lax' if settings.DEBUG else 'None',secure=not settings.DEBUG); return res
@api_view(['POST'])
def logout(r):
    res=Response(status=205); res.delete_cookie('access',samesite='Lax' if settings.DEBUG else 'None',secure=not settings.DEBUG); res.delete_cookie('refresh',samesite='Lax' if settings.DEBUG else 'None',secure=not settings.DEBUG); return res
@api_view(['POST'])
def refresh(r):
    try:
        t=RefreshToken(r.data.get('refresh') or r.COOKIES.get('refresh')); a=str(t.access_token); res=Response({'access':a}); res.set_cookie('access',a,httponly=True,samesite='Lax' if settings.DEBUG else 'None',secure=not settings.DEBUG); return res
    except Exception: return Response({'detail':'Invalid refresh token.'},status=401)
@api_view(['GET','PATCH'])
@permission_classes([IsAuthenticated])
def profile(r):
    u=r.user
    if r.method=='PATCH':
        for k in ['first_name','last_name','email']:
            if k in r.data: setattr(u,k,r.data[k])
        u.save()
    return Response({'id':u.id,'username':u.username,'email':u.email,'first_name':u.first_name,'last_name':u.last_name,'user_type':'seller' if u.is_staff else 'customer'})

@api_view(['GET'])
def products(r):
    qs=Product.objects.select_related('seller').all()
    if r.query_params.get('is_collector') in ('1','true','True'):
        if not r.user.is_authenticated: return Response({'detail':'Authentication credentials were not provided.'},status=401)
        qs=qs.filter(is_collector=True)
    elif not r.user.is_authenticated: qs=qs.filter(is_collector=False)
    for key in ['category','brand','age_group']:
        if r.query_params.get(key): qs=qs.filter(**{key+'__iexact':r.query_params[key]})
    if r.query_params.get('search'):
        from django.db.models import Q
        qs=qs.filter(Q(title__icontains=r.query_params['search'])|Q(brand__icontains=r.query_params['search']))
    if r.query_params.get('rating'): qs=qs.filter(rating__gte=r.query_params['rating'])
    if r.query_params.get('min_price'): qs=qs.filter(price__gte=r.query_params['min_price'])
    if r.query_params.get('max_price'): qs=qs.filter(price__lte=r.query_params['max_price'])
    ordering=r.query_params.get('ordering','id'); qs=qs.order_by({'price':'price','-price':'-price','title':'title','-title':'-title','rating':'rating','-rating':'-rating'}.get(ordering,ordering if ordering in ('id','-id') else 'id'))
    pag=ProductPagination(); page=pag.paginate_queryset(qs,r); data=[prod(x) for x in page]; total=pag.page.paginator.count
    return Response({'count':total,'total_pages':pag.page.paginator.num_pages,'next':pag.get_next_link(),'previous':pag.get_previous_link(),'results':data})
@api_view(['GET'])
def product(r,pk):
    p=get_object_or_404(Product,pk=pk)
    if p.is_collector and not r.user.is_authenticated: return Response({'detail':'Authentication credentials were not provided.'},status=401)
    return Response(prod(p))
@api_view(['GET'])
def similar(r,pk):
    p=get_object_or_404(Product,pk=pk); return Response([prod(x) for x in Product.objects.filter(category=p.category).exclude(pk=pk)[:4]])

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def cart(r):
    c,_=Cart.objects.get_or_create(user=r.user); return Response({'items':[{'id':x.id,'product':prod(x.product),'quantity':x.quantity} for x in c.items.select_related('product')],'count':c.items.count()})
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def cart_add(r):
    p=get_object_or_404(Product,pk=r.data.get('product_id')); q=int(r.data.get('quantity',1));
    if q<1: return Response({'detail':'Quantity must be positive.'},status=400)
    if p.is_collector is False and False: pass
    c,_=Cart.objects.get_or_create(user=r.user); item,created=CartItem.objects.get_or_create(cart=c,product=p,defaults={'quantity':q});
    if not created: item.quantity+=q; item.save()
    return Response({'id':item.id,'quantity':item.quantity},status=201)
@api_view(['PATCH','DELETE'])
@permission_classes([IsAuthenticated])
def cart_item(r,pk):
    c,_=Cart.objects.get_or_create(user=r.user); x=get_object_or_404(CartItem,pk=pk,cart=c)
    if r.method=='DELETE': x.delete(); return Response(status=204)
    q=int(r.data.get('quantity',0));
    if q<1: return Response({'detail':'Quantity must be positive.'},status=400)
    x.quantity=q; x.save(); return Response({'id':x.id,'quantity':x.quantity})

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def checkout(r):
    c,_=Cart.objects.get_or_create(user=r.user); rows=list(c.items.select_related('product','product__seller'))
    if not rows: return Response({'detail':'Your cart is empty.'},status=400)
    with transaction.atomic():
        unavailable=[x.product.title for x in rows if x.product.stock_quantity<x.quantity]
        if unavailable: return Response({'detail':f'Not enough stock for {unavailable[0]}.'},status=400)
        subtotal=sum((x.product.price*x.quantity for x in rows),Decimal('0.00'))
        payment_method=r.data.get('payment_method','COD'); o=Order.objects.create(user=r.user,payment_method=payment_method,payment_status='PAID' if payment_method=='CARD' else 'PENDING',gift_wrap='WRAPPED' if r.data.get('gift_wrap') in (True,'WRAPPED','true') else 'NONE',address_snapshot=r.data.get('address',{}),subtotal=subtotal,total=subtotal)
        for x in rows:
            p=x.product
            p.stock_quantity-=x.quantity; p.save(update_fields=['stock_quantity']); OrderItem.objects.create(order=o,product=p,seller=p.seller,product_title=p.title,product_brand=p.brand,product_age_group=p.age_group,product_image=p.image_url,unit_price=p.price,quantity=x.quantity)
        c.items.all().delete()
    return Response(order_data(o),status=201)
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def orders(r): return Response([order_data(o) for o in Order.objects.filter(user=r.user).prefetch_related('items').order_by('-created_at')])
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def order(r,pk): return Response(order_data(get_object_or_404(Order,pk=pk,user=r.user)))
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def cancel_order(r,pk):
    o=get_object_or_404(Order,pk=pk,user=r.user)
    if o.items.exclude(status='placed').exists(): return Response({'detail':'This order can no longer be cancelled.'},status=400)
    for x in o.items.all(): x.status='cancelled'; x.save()
    o.status='cancelled'; o.save(); return Response(order_data(o))

@api_view(['GET','POST'])
@permission_classes([IsAuthenticated])
def seller_products(r):
    if not staff_check(r.user): return Response({'detail':'Seller access required.'},status=403)
    if r.method=='POST':
        d=r.data; p=Product.objects.create(seller=r.user,title=d.get('title','New toy'),brand=d.get('brand','ToyLand'),description=d.get('description',''),category=d.get('category','Building Sets'),age_group=d.get('age_group','3+'),pieces=int(d.get('pieces',0)),price=d.get('price',0),image_url=d.get('image_url',''),is_collector=bool(d.get('is_collector',False)),stock_quantity=int(d.get('stock_quantity',10))); return Response(prod(p),status=201)
    qs=Product.objects.filter(seller=r.user).order_by('title'); q=r.query_params.get('search');
    if q:
        from django.db.models import Q
        qs=qs.filter(Q(title__icontains=q)|Q(brand__icontains=q)|Q(category__icontains=q))
    return Response({'count':qs.count(),'total_pages':1,'results':[prod(p) for p in qs]})
@api_view(['GET','PATCH','DELETE'])
@permission_classes([IsAuthenticated])
def seller_product(r,pk):
    if not staff_check(r.user): return Response({'detail':'Seller access required.'},status=403)
    p=get_object_or_404(Product,pk=pk,seller=r.user)
    if r.method=='DELETE': p.delete(); return Response(status=204)
    if r.method=='PATCH':
        for k in ['title','brand','description','category','age_group','pieces','price','image_url','is_collector','stock_quantity']:
            if k in r.data: setattr(p,k,r.data[k])
        p.save()
    return Response(prod(p))
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def seller_orders(r):
    if not staff_check(r.user): return Response({'detail':'Seller access required.'},status=403)
    return Response([{'id':x.id,'order_id':x.order_id,'customer':x.order.user.username,'customer_name':x.order.user.get_full_name() or x.order.user.username,'title':x.product_title,'brand':x.product_brand,'quantity':x.quantity,'status':x.status,'unit_price':str(x.unit_price),'line_total':str(x.unit_price*x.quantity),'created_at':x.order.created_at.isoformat(),'order_status':x.order.status,'payment_method':x.order.payment_method,'payment_status':x.order.payment_status,'gift_wrap':x.order.gift_wrap,'address':x.order.address_snapshot,'order_total':str(x.order.total)} for x in OrderItem.objects.filter(seller=r.user).select_related('order','order__user').order_by('-order__created_at')])
@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def update_order_item(r,pk):
    if not staff_check(r.user): return Response({'detail':'Seller access required.'},status=403)
    x=get_object_or_404(OrderItem,pk=pk,seller=r.user); new=r.data.get('status')
    if new not in ('shipped','delivered'): return Response({'detail':'Status must be shipped or delivered.'},status=400)
    x.status=new; x.save(); o=x.order
    if all(i.status=='delivered' for i in o.items.all()): o.status='delivered'; o.payment_status='PAID' if o.payment_method=='COD' else o.payment_status; o.save()
    elif any(i.status=='shipped' for i in o.items.all()): o.status='shipped'; o.save()
    Notification.objects.create(user=o.user,message=f'Order #{o.id} item {x.product_title} is {new}.')
    return Response({'id':x.id,'status':x.status,'order_status':o.status})
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def dashboard(r):
    if not staff_check(r.user): return Response({'detail':'Seller access required.'},status=403)
    items=OrderItem.objects.filter(seller=r.user); total=items.aggregate(v=Sum('unit_price'))['v'] or 0
    days=[]
    from django.utils import timezone
    for n in range(6,-1,-1):
        day=timezone.localdate()-timedelta(days=n); amount=sum((x.unit_price*x.quantity for x in items.filter(order__created_at__date=day)),Decimal('0'))
        days.append({'date':day.isoformat(),'sales':float(amount)})
    return Response({'total_sales':str(total),'total_orders':items.values('order_id').distinct().count(),'products_sold':items.aggregate(v=Sum('quantity'))['v'] or 0,'pending_shipments':items.filter(status__in=['placed','shipped']).count(),'sales_by_day':days,'top_products':list(items.values('product_title').annotate(sold=Sum('quantity')).order_by('-sold')[:5]),'status_counts':list(items.values('status').annotate(count=Count('id')))})
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def export_sales(r):
    if not staff_check(r.user): return Response({'detail':'Seller access required.'},status=403)
    res=HttpResponse(content_type='text/csv'); res['Content-Disposition']='attachment; filename="toyland-sales.csv"'; w=csv.writer(res); w.writerow(['order_id','title','quantity','unit_price','status']);
    for x in OrderItem.objects.filter(seller=r.user): w.writerow([x.order_id,x.product_title,x.quantity,x.unit_price,x.status])
    return res

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def wishlist(r): return Response([{'id':w.id,'product':prod(w.product)} for w in WishlistItem.objects.filter(user=r.user).select_related('product')])
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def wishlist_add(r):
    p=get_object_or_404(Product,pk=r.data.get('product_id')); w,_=WishlistItem.objects.get_or_create(user=r.user,product=p); return Response({'id':w.id,'product':prod(p)},status=201)
@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def wishlist_item(r,pk):
    w=get_object_or_404(WishlistItem,pk=pk,user=r.user); w.delete(); return Response(status=204)
@api_view(['GET','POST'])
def reviews(r,pk):
    p=get_object_or_404(Product,pk=pk)
    if r.method=='POST':
        if not r.user.is_authenticated: return Response({'detail':'Authentication required.'},status=401)
        if not OrderItem.objects.filter(order__user=r.user,product=p,status='delivered').exists(): return Response({'detail':'Reviews require a delivered purchase.'},status=403)
        v=int(r.data.get('rating',0));
        if v<1 or v>5: return Response({'detail':'Rating must be from 1 to 5.'},status=400)
        x=Review.objects.create(user=r.user,product=p,rating=v,text=r.data.get('text','')); return Response({'id':x.id,'rating':x.rating,'text':x.text},status=201)
    return Response([{'id':x.id,'username':x.user.username,'rating':x.rating,'text':x.text,'created_at':x.created_at.isoformat()} for x in p.reviews.select_related('user')])
@api_view(['GET','POST'])
@permission_classes([IsAuthenticated])
def addresses(r):
    if r.method=='POST':
        x=Address.objects.create(user=r.user,recipient=r.data.get('recipient',''),line1=r.data.get('line1',''),city=r.data.get('city',''),postal_code=r.data.get('postal_code',''),label=r.data.get('label','Home'),is_default=bool(r.data.get('is_default',False))); return Response({'id':x.id,'recipient':x.recipient,'line1':x.line1,'city':x.city,'postal_code':x.postal_code,'is_default':x.is_default},status=201)
    return Response([{'id':x.id,'recipient':x.recipient,'line1':x.line1,'city':x.city,'postal_code':x.postal_code,'is_default':x.is_default} for x in r.user.toy_addresses.all()])
@api_view(['PATCH','DELETE'])
@permission_classes([IsAuthenticated])
def address(r,pk):
    x=get_object_or_404(Address,pk=pk,user=r.user)
    if r.method=='DELETE': x.delete(); return Response(status=204)
    for k in ['recipient','line1','city','postal_code','label','is_default']:
        if k in r.data: setattr(x,k,r.data[k])
    x.save(); return Response({'id':x.id,'recipient':x.recipient,'line1':x.line1,'city':x.city,'postal_code':x.postal_code,'is_default':x.is_default})
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def notifications(r): return Response([{'id':x.id,'message':x.message,'is_read':x.is_read,'created_at':x.created_at.isoformat()} for x in r.user.toy_notifications.order_by('-created_at')])
@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def notification(r,pk):
    x=get_object_or_404(Notification,pk=pk,user=r.user); x.is_read=bool(r.data.get('is_read',True)); x.save(); return Response({'id':x.id,'is_read':x.is_read})
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def coupon_apply(r):
    c=Coupon.objects.filter(code__iexact=r.data.get('code',''),active=True).first()
    if not c or (c.expires_at and c.expires_at<=timezone.now()): return Response({'detail':'Coupon is invalid or expired.'},status=400)
    return Response({'code':c.code,'percent':c.percent,'amount':str(c.amount)})
