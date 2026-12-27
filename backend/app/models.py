from datetime import datetime
from sqlalchemy import String,Integer,Boolean,DateTime,ForeignKey,Text,JSON
from sqlalchemy.orm import Mapped,mapped_column
from .database import Base
class User(Base):
    __tablename__="users"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]=mapped_column(String(100))
    email:Mapped[str]=mapped_column(String(255),unique=True,index=True)
    password_hash:Mapped[str]=mapped_column(String(255))
    diet:Mapped[str]=mapped_column(String(20),default="any")
    allergens:Mapped[list]=mapped_column(JSON,default=list)
    budget_paise:Mapped[int]=mapped_column(Integer,default=50000)
    address:Mapped[str]=mapped_column(String(300),default="")
class Restaurant(Base):
    __tablename__="restaurants"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]=mapped_column(String(180),index=True)
    cuisine:Mapped[str]=mapped_column(String(80),index=True)
    city:Mapped[str]=mapped_column(String(80),index=True)
    address:Mapped[str]=mapped_column(String(300))
    rating:Mapped[int]=mapped_column(Integer,default=40)
    delivery_minutes:Mapped[int]=mapped_column(Integer,default=30)
    is_open:Mapped[bool]=mapped_column(Boolean,default=True)
    description:Mapped[str]=mapped_column(Text,default="")
class Dish(Base):
    __tablename__="dishes"
    id:Mapped[int]=mapped_column(primary_key=True)
    restaurant_id:Mapped[int]=mapped_column(ForeignKey("restaurants.id"),index=True)
    name:Mapped[str]=mapped_column(String(180),index=True)
    description:Mapped[str]=mapped_column(Text,default="")
    price_paise:Mapped[int]=mapped_column(Integer)
    diet:Mapped[str]=mapped_column(String(20),default="veg")
    allergens:Mapped[list]=mapped_column(JSON,default=list)
    spice_level:Mapped[int]=mapped_column(Integer,default=1)
    prep_minutes:Mapped[int]=mapped_column(Integer,default=15)
    jain_friendly:Mapped[bool]=mapped_column(Boolean,default=False)
    available:Mapped[bool]=mapped_column(Boolean,default=True)
class CartItem(Base):
    __tablename__="cart_items"
    id:Mapped[int]=mapped_column(primary_key=True)
    user_id:Mapped[int]=mapped_column(ForeignKey("users.id"),index=True)
    dish_id:Mapped[int]=mapped_column(ForeignKey("dishes.id"))
    quantity:Mapped[int]=mapped_column(Integer,default=1)
class Order(Base):
    __tablename__="orders"
    id:Mapped[int]=mapped_column(primary_key=True)
    user_id:Mapped[int]=mapped_column(ForeignKey("users.id"),index=True)
    status:Mapped[str]=mapped_column(String(30),default="PLACED")
    total_paise:Mapped[int]=mapped_column(Integer)
    eta_minutes:Mapped[int]=mapped_column(Integer)
    items_json:Mapped[list]=mapped_column(JSON)
    created_at:Mapped[datetime]=mapped_column(DateTime,default=datetime.utcnow)
class Confirmation(Base):
    __tablename__="confirmations"
    id:Mapped[int]=mapped_column(primary_key=True)
    token:Mapped[str]=mapped_column(String(90),unique=True,index=True)
    user_id:Mapped[int]=mapped_column(ForeignKey("users.id"),index=True)
    fingerprint:Mapped[str]=mapped_column(String(64))
    expires_at:Mapped[datetime]=mapped_column(DateTime)
    used:Mapped[bool]=mapped_column(Boolean,default=False)

class PendingSelection(Base):
    __tablename__ = "pending_selections"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        unique=True,
        index=True
    )
    options: Mapped[list] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow
    )