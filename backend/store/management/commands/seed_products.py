from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from store.models import Product,Order,OrderItem
from decimal import Decimal
from datetime import timedelta
from django.utils import timezone

def rupee_price(p):
    premium={
        'Precision Robotics Lab':1999,'Optics Pro Microscope Studio':1999,
        'Junior Chemistry Discovery Kit':1799,'Solar System Planetarium Projector':1599,
        'Advanced Engineering Crane Kit':1999,'Rally RC Car Design Workshop':1899,
        'Build-Your-Own Weather Station':1899,'Animation & Art Studio Pro':1799,
    }
    if p.title in premium: return Decimal(premium[p.title])
    if p.is_collector: return Decimal(1799+(p.id%3)*100)
    if p.category=='Building Sets': return Decimal(1499+(p.id%5)*100)
    if p.category=='Board Games & Puzzles': return Decimal(899 if p.id%5==0 else 1099+(p.id%5)*100)
    if p.category=='Soft Toys': return Decimal(799 if p.id%3==0 else 1099+(p.id%6)*100)
    if p.category=='Outdoor Play': return Decimal(1599+(p.id%4)*100)
    return Decimal(1299+(p.id%5)*100)

class Command(BaseCommand):
    help='Create repeatable ToyLand demo data'
    def add_arguments(self,p):
        options=p.add_mutually_exclusive_group()
        options.add_argument('--with-orders',action='store_true')
        options.add_argument('--catalog-only',action='store_true',help='Seed products without demo login accounts')
    def handle(self,*args,**opts):
        U=get_user_model()
        if opts['catalog_only']:
            seller,_=U.objects.get_or_create(username='toyland-catalog',defaults={'first_name':'ToyLand'})
            seller.set_unusable_password()
            seller.is_staff=False
            seller.is_superuser=False
            seller.save(update_fields=['password','is_staff','is_superuser'])
            customer=None
        else:
            seller,_=U.objects.get_or_create(username='Priya',defaults={'first_name':'Priya','email':'priya@toyland.local','is_staff':True}); seller.set_password('secret123'); seller.save()
            customer,_=U.objects.get_or_create(username='Arjun',defaults={'first_name':'Arjun','email':'arjun@toyland.local'}); customer.set_password('secret123'); customer.save()
        cats=['Action Figures','Board Games & Puzzles','Building Sets','Soft Toys']; brands=['PlayForge','WonderWorks','Little Orbit','BrightBox','ToyLand Studio']; created=[]
        names={
            'Action Figures':['Rocket Ranger Figure','Dino Discovery Figure','Star Pilot Action Figure','Jungle Rescue Ranger','Robot Guardian Figure','Ocean Defender Hero','Space Explorer Figure','Trailblazer Ranger','Fire Rescue Hero','Pirate Cove Captain','Arctic Expedition Figure','Mini Monster Hero'],
            'Board Games & Puzzles':['Woodland Memory Match','Rainbow Road Race','Little Architect Puzzle','Ocean Quest Jigsaw','Magnetic Travel Chess','Dino Match Cards','Moonlight Maze Game','Garden Friends Bingo','Shape Safari Puzzle','Storytime Dominoes','Great Train Puzzle','Treasure Trail Game'],
            'Building Sets':['Safari Camper Build','Castle Crafters Set','Moon Base Explorer Set','Forest Friends Blocks','Harbor Town Bricks','Rainbow Bridge Builder','Tiny Town Workshop','Dinosaur Valley Set','Cloud Castle Creator','Rocket Launch Pad Set','Garden Cottage Build','Ocean Rescue Station'],
            'Soft Toys':['Honeydrop Bunny Plush','Sleepy Star Bear','Little Sprout Fox','Cloud Puff Lamb','Sunny Day Puppy','Moonbeam Kitten','Mossy Meadow Turtle','Cozy Dino Plush','Puddle Duck Plush','Button Nose Panda','Storytime Owl','Pebble the Penguin'],
        }
        collector_names=['Galaxy Explorer Collector Set','Vintage Robot Collector','Royal Castle Collector Edition','Space Ranger Collector Box','Classic Train Collector Set','Dragon Kingdom Collector']
        image_urls={
            'Rocket Ranger Figure':'/images/rocket-ranger.svg',
            'Dino Discovery Figure':'/images/dino-discovery.svg',
        }
        for i in range(54):
            cat=cats[(i//12)%4]; collector=i<6
            if collector:
                title=collector_names[i]
            elif cat=='Action Figures':
                title=names[cat][i-6 if i<12 else i-42]
            else:
                title=names[cat][i%12]
            legacy_title=f'{cat.split()[0]} Toy {i+1:02d}'
            p=Product.objects.filter(title=legacy_title,seller=seller).first()
            if p:
                p.title=title; p.image_url=image_urls.get(title,''); p.save(update_fields=['title','image_url'])
            else:
                p,_=Product.objects.get_or_create(title=title,defaults={'brand':brands[i%5],'description':f'A delightful {cat.lower()} toy made for imaginative play.','category':cat,'age_group':['3+','5+','8+','12+'][i%4],'pieces':96+i*11 if cat=='Building Sets' else 0,'price':Decimal(12+i*2+((i*7)%9)),'rating':Decimal('4.6'),'total_reviews':i%41,'is_collector':collector,'stock_quantity':30,'seller':seller,'image_url':image_urls.get(title,'')})
            if title in image_urls and p.image_url!=image_urls[title]:
                p.image_url=image_urls[title]; p.save(update_fields=['image_url'])
            price=rupee_price(p)
            if p.price!=price: p.price=price; p.save(update_fields=['price'])
            created.append(p)
        extras=[
            ('Volcano Dino Rescue Figure','Action Figures',0,'5+'),('Moonbase Commander Figure','Action Figures',0,'8+'),('Robot Safari Explorer','Action Figures',0,'5+'),
            ('Orchard Counting Game','Board Games & Puzzles',0,'3+'),('Space Station Puzzle','Board Games & Puzzles',0,'5+'),('Forest Trail Dominoes','Board Games & Puzzles',0,'3+'),
            ('Sky Garden Greenhouse','Building Sets',184,'8+'),('Coral Cove Submarine','Building Sets',132,'5+'),('Mountain Fire Station','Building Sets',216,'8+'),
            ('Clementine Cat Plush','Soft Toys',0,'3+'),('Juniper Hedgehog Plush','Soft Toys',0,'3+'),('Maple Leaf Fox Plush','Soft Toys',0,'3+'),
        ]
        for n,(title,category,pieces,age_group) in enumerate(extras):
            p,_=Product.objects.get_or_create(title=title,defaults={'brand':brands[n%len(brands)],'description':f'Meet {title}, a new favorite made for thoughtful play and little adventures.','category':category,'age_group':age_group,'pieces':pieces,'price':Decimal(24+n*3),'rating':Decimal('4.7'),'total_reviews':0,'is_collector':False,'stock_quantity':24,'seller':seller,'image_url':''})
            p.price=rupee_price(p); p.save(update_fields=['price'])
            created.append(p)
        professional_toys=[
            ('Precision Robotics Lab','🤖','A premium programmable robotics workshop with modular parts, sensors, and guided engineering challenges.','129.00',386,'12+'),
            ('Optics Pro Microscope Studio','🔬','A serious first microscope studio with adjustable optics, prepared slides, specimen tools, and a field journal.','149.00',0,'12+'),
            ('Junior Chemistry Discovery Kit','🧪','A lab-style experiment kit with reusable equipment, safety goggles, and clear step-by-step science activities.','89.00',0,'12+'),
            ('Solar System Planetarium Projector','🪐','A detailed astronomy set with a rotating planetarium model, projection dome, and illustrated space guide.','79.00',0,'8+'),
            ('Advanced Engineering Crane Kit','🏗️','A substantial mechanical construction set featuring gears, pulley systems, and a working tabletop crane.','119.00',642,'12+'),
            ('Rally RC Car Design Workshop','🏎️','Build, tune, and race a durable remote-control rally car with interchangeable wheels and performance parts.','99.00',0,'8+'),
            ('Build-Your-Own Weather Station','🌦️','A hands-on meteorology station for tracking rainfall, wind, temperature, and changing weather patterns.','109.00',0,'12+'),
            ('Animation & Art Studio Pro','🎨','A complete creative studio with a light pad, animation tools, color media, and a guided project portfolio.','89.00',0,'8+'),
        ]
        for n,(title,icon,description,price,pieces,age_group) in enumerate(professional_toys):
            p,_=Product.objects.get_or_create(title=title,defaults={'brand':'ToyLand Discovery','description':description,'category':'Outdoor Play','age_group':age_group,'pieces':pieces,'price':Decimal(price),'rating':Decimal('4.8'),'total_reviews':0,'is_collector':False,'stock_quantity':18,'seller':seller,'image_url':''})
            if p.category!='Outdoor Play':
                p.category='Outdoor Play'; p.save(update_fields=['category'])
            p.price=rupee_price(p); p.save(update_fields=['price'])
            created.append(p)
        if opts['with_orders'] and not Order.objects.exists():
            for day in range(6):
                p=created[day+10]; o=Order.objects.create(user=customer,payment_method='COD',payment_status='PAID' if day%2 else 'PENDING',gift_wrap='WRAPPED' if day%2 else 'NONE',address_snapshot={'recipient':'Arjun','line1':'12 Toy Street','city':'Bengaluru','postal_code':'560001'},subtotal=p.price,total=p.price,status='placed',created_at=timezone.now()-timedelta(days=day)); OrderItem.objects.create(order=o,product=p,seller=seller,product_title=p.title,product_brand=p.brand,product_age_group=p.age_group,product_image=p.image_url,unit_price=p.price,quantity=1)
        if opts['catalog_only']:
            self.stdout.write(self.style.SUCCESS(f'Seeded {len(created)} catalog products.'))
        else:
            self.stdout.write(self.style.SUCCESS(f'Seeded {len(created)} products, Priya and Arjun (password: secret123).'))
