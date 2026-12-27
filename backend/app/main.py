from fastapi import FastAPI,Depends,HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel,Field
from sqlalchemy.orm import Session
from sqlalchemy import select
from .database import Base,engine,get_db
from .models import *
from .auth import *
from . import commerce as c
from .agent import chat
from .config import settings
Base.metadata.create_all(bind=engine)
app=FastAPI(title="Twiggy Genie Commerce API",version="1.0.0")
app.add_middleware(CORSMiddleware,allow_origins=[settings.frontend_origin,"http://localhost:5173"],allow_credentials=True,allow_methods=["*"],allow_headers=["*"])
class Register(BaseModel):
    name:str=Field(min_length=2);email:str;password:str=Field(min_length=8);diet:str="any";allergens:list[str]=[];budget:float=500;address:str=""
class Login(BaseModel):email:str;password:str
class Search(BaseModel):
    query:str="";cuisine:str|None=None;veg_only:bool=False;max_price:float|None=None;min_rating:float|None=None;city:str|None=None
class Add(BaseModel):dish_id:int;quantity:int=Field(default=1,ge=1,le=20)
class Chat(BaseModel):message:str
@app.get("/health")
def health():return {"status":"ok"}
@app.post("/api/auth/register")
def register(x:Register,db:Session=Depends(get_db)):
    if x.diet not in ("any","veg","nonveg","jain"):raise HTTPException(400,"Invalid diet")
    if x.budget<=0:raise HTTPException(400,"Budget must be positive")
    if db.scalar(select(User).where(User.email==x.email.lower())):raise HTTPException(409,"Email already registered")
    u=User(name=x.name,email=x.email.lower(),password_hash=hash_password(x.password),diet=x.diet,allergens=[a.lower() for a in x.allergens],budget_paise=int(x.budget*100),address=x.address)
    db.add(u);db.commit();db.refresh(u);return {"access_token":make_token(u.id),"user":{"id":u.id,"name":u.name,"email":u.email}}
@app.post("/api/auth/login")
def login(x:Login,db:Session=Depends(get_db)):
    u=db.scalar(select(User).where(User.email==x.email.lower()))
    if not u or not verify_password(x.password,u.password_hash):raise HTTPException(401,"Invalid credentials")
    return {"access_token":make_token(u.id),"user":{"id":u.id,"name":u.name,"email":u.email}}
@app.get("/api/profile")
def profile(u:User=Depends(current_user)):return {"id":u.id,"name":u.name,"email":u.email,"diet":u.diet,"allergens":u.allergens,"budget":u.budget_paise/100,"address":u.address}
@app.post("/api/restaurants/search")
def restaurants(x:Search,db:Session=Depends(get_db),u:User=Depends(current_user)):return {"restaurants":c.search(db,u,**x.model_dump())}
@app.get("/api/restaurants/{rid}/menu")
def menu(rid:int,db:Session=Depends(get_db),u:User=Depends(current_user)):return c.menu(db,u,rid)
@app.post("/api/cart/items")
def add(x:Add,db:Session=Depends(get_db),u:User=Depends(current_user)):return c.add(db,u,x.dish_id,x.quantity)
@app.get("/api/cart")
def cart(db:Session=Depends(get_db),u:User=Depends(current_user)):return c.cart_data(db,u)
@app.delete("/api/cart/items/{iid}")
def remove(iid:int,db:Session=Depends(get_db),u:User=Depends(current_user)):
    x=db.scalar(select(CartItem).where(CartItem.id==iid,CartItem.user_id==u.id))
    if not x:raise HTTPException(404,"Cart item not found")
    db.delete(x);db.commit();return c.cart_data(db,u)
@app.post("/api/orders/preview")
def preview(db:Session=Depends(get_db),u:User=Depends(current_user)):return c.preview(db,u)
@app.post("/api/orders")
def place(confirmation_id:str,db:Session=Depends(get_db),u:User=Depends(current_user)):return c.place(db,u,confirmation_id)
@app.get("/api/orders/{oid}")
def track(oid:int,db:Session=Depends(get_db),u:User=Depends(current_user)):return c.track(db,u,oid)
@app.post("/api/orders/{oid}/cancel")
def cancel(oid:int,db:Session=Depends(get_db),u:User=Depends(current_user)):return c.cancel(db,u,oid)
@app.post("/api/chat")
def chat_route(x:Chat,db:Session=Depends(get_db),u:User=Depends(current_user)):return chat(db,u,x.message)
