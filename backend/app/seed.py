import random,json
from pathlib import Path
from .database import Base,engine,SessionLocal
from .models import Restaurant,Dish
CUISINES=["North Indian","South Indian","Chinese","Italian","Mexican","Thai","Punjabi","Mughlai","Bengali","Street Food"]
DISHES=["Paneer Tikka","Masala Dosa","Veg Biryani","Chicken Biryani","Dal Makhani","Margherita Pizza","Hakka Noodles","Butter Chicken","Chole Bhature","Veg Momos","Idli Sambar","Rajma Chawal","Spring Rolls","Pasta Alfredo","Tandoori Chicken","Aloo Paratha","Schezwan Rice","Falafel Wrap","Thai Curry","Gulab Jamun"]
ALLERGENS=["peanuts","milk","gluten","soy","tree nuts","sesame","eggs","shellfish"]
CITIES=["Bengaluru","Mumbai","Delhi","Pune","Hyderabad","Kolkata","Chennai","Ranchi"]
def seed():
    random.seed(42);Base.metadata.create_all(bind=engine);db=SessionLocal()
    try:
        if db.query(Restaurant).count()>=120 and db.query(Dish).count()>=3000:print("Already seeded");return
        db.query(Dish).delete();db.query(Restaurant).delete();db.commit()
        for i in range(120):
            cu=CUISINES[i%len(CUISINES)];city=CITIES[i%len(CITIES)]
            r=Restaurant(name=f"{cu} Kitchen {i+1:03}",cuisine=cu,city=city,address=f"Sector {i+1}, {city}",rating=random.randint(35,49),delivery_minutes=random.randint(20,55),is_open=i%13!=0,description=f"Local {cu} restaurant serving fresh meals.")
            db.add(r);db.flush()
            for j in range(25):
                name=DISHES[(i*3+j)%len(DISHES)];veg="chicken" not in name.lower()
                db.add(Dish(restaurant_id=r.id,name=f"{name} {j+1}",description=f"Fresh {name.lower()} prepared in {cu} style.",price_paise=random.randrange(7000,45000,500),diet="veg" if veg else "nonveg",allergens=random.sample(ALLERGENS,k=random.randint(0,2)),spice_level=random.randint(0,3),prep_minutes=random.randint(8,30),jain_friendly=veg and j%3==0,available=j%29!=0))
        db.commit()
        data=Path(__file__).resolve().parents[1]/"data";data.mkdir(exist_ok=True)
        json.dump([{"id":r.id,"name":r.name,"cuisine":r.cuisine,"city":r.city,"rating":r.rating/10,"is_open":r.is_open} for r in db.query(Restaurant).all()],open(data/"restaurants.json","w"),indent=2)
        json.dump([{"id":d.id,"restaurant_id":d.restaurant_id,"name":d.name,"price":d.price_paise/100,"diet":d.diet,"allergens":d.allergens} for d in db.query(Dish).all()],open(data/"dishes.json","w"),indent=2)
        print("Generated synthetic dataset: 120 restaurants, 3000 dishes")
    finally:db.close()
if __name__=="__main__":seed()
