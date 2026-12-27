import hashlib,json,secrets
from datetime import datetime,timedelta
from sqlalchemy import select,or_
from fastapi import HTTPException
from .models import *
def rupees(p): return round(p/100,2)
def cart_data(db,u):
    rows=db.scalars(select(CartItem).where(CartItem.user_id==u.id)).all(); items=[]; total=0
    for x in rows:
        d=db.get(Dish,x.dish_id); r=db.get(Restaurant,d.restaurant_id); line=d.price_paise*x.quantity; total+=line
        items.append({"cart_item_id":x.id,"dish_id":d.id,"dish":d.name,"restaurant":r.name,"quantity":x.quantity,"unit_price":rupees(d.price_paise),"line_total":rupees(line),"allergens":d.allergens})
    return {"items":items,"total":rupees(total),"total_paise":total}
def fingerprint(c): return hashlib.sha256(json.dumps([(x["dish_id"],x["quantity"]) for x in c["items"]]).encode()).hexdigest()
def check_dish(u,d):
    if not d.available: raise HTTPException(400,"Dish unavailable")
    if u.diet=="veg" and d.diet!="veg": raise HTTPException(400,"Diet guardrail: vegetarian profile")
    if u.diet=="jain" and not d.jain_friendly: raise HTTPException(400,"Diet guardrail: not Jain-friendly")
    bad=set(x.lower() for x in (u.allergens or [])) & set(x.lower() for x in (d.allergens or []))
    if bad: raise HTTPException(400,"Allergen guardrail: contains "+", ".join(sorted(bad)))

def find_dishes(db, u, dish_name):
    q = (
        select(Dish)
        .where(
            Dish.name.ilike(f"%{dish_name}%"),
            Dish.available == True
        )
    )

    dishes = db.scalars(q).all()

    if u.budget_paise:
        dishes = [d for d in dishes if d.price_paise <= u.budget_paise]

    results = []

    for d in dishes:
        try:
            check_dish(u, d)
        except HTTPException:
            continue

        r = db.get(Restaurant, d.restaurant_id)

        if not r or not r.is_open:
            continue

        results.append({
            "dish_id": d.id,
            "dish_name": d.name,
            "restaurant": r.name,
            "price": rupees(d.price_paise)
        })
        
        if len(results) == 10:
            break

    return results

def search(db,u,query="",cuisine=None,veg_only=False,max_price=None,min_rating=None,city=None):
    q=select(Restaurant).where(Restaurant.is_open==True)
    if query: q=q.where(or_(Restaurant.name.ilike(f"%{query}%"),Restaurant.cuisine.ilike(f"%{query}%"),Restaurant.description.ilike(f"%{query}%")))
    if cuisine:q=q.where(Restaurant.cuisine.ilike(f"%{cuisine}%"))
    if city:q=q.where(Restaurant.city.ilike(f"%{city}%"))
    out=[]
    for r in db.scalars(q.limit(120)).all():
        ds=db.scalars(select(Dish).where(Dish.restaurant_id==r.id,Dish.available==True)).all()
        ds=[d for d in ds if not(set(x.lower() for x in (u.allergens or [])) & set(x.lower() for x in (d.allergens or [])))]
        if u.diet=="veg" or veg_only: ds=[d for d in ds if d.diet=="veg"]
        if u.diet=="jain": ds=[d for d in ds if d.jain_friendly]
        if max_price is not None:
            ds = [d for d in ds if d.price_paise < int(max_price * 100)]
        if min_rating is not None and r.rating<int(min_rating*10): continue
        if ds: out.append({"id":r.id,"name":r.name,"cuisine":r.cuisine,"city":r.city,"rating":r.rating/10,"delivery_minutes":r.delivery_minutes,"sample_dishes":[{"id":d.id,"name":d.name,"price":rupees(d.price_paise)} for d in ds[:3]]})
    return out
def menu(db,u,rid):
    r=db.get(Restaurant,rid)
    if not r: raise HTTPException(404,"Restaurant not found")
    ds=db.scalars(select(Dish).where(Dish.restaurant_id==rid,Dish.available==True)).all()
    out=[]
    for d in ds:
        try: check_dish(u,d)
        except HTTPException: continue
        out.append({"id":d.id,"name":d.name,"description":d.description,"price":rupees(d.price_paise),"diet":d.diet,"allergens":d.allergens,"spice_level":d.spice_level,"prep_minutes":d.prep_minutes,"jain_friendly":d.jain_friendly})
    return {"restaurant":r.name,"is_open":r.is_open,"dishes":out}
def add(db,u,did,qty=1):
    d=db.get(Dish,did)
    if not d: raise HTTPException(404,"Dish not found")
    check_dish(u,d); r=db.get(Restaurant,d.restaurant_id)
    if not r.is_open: raise HTTPException(400,"Closed restaurants cannot take orders")
    rows=db.scalars(select(CartItem).where(CartItem.user_id==u.id)).all()
    if rows and db.get(Dish,rows[0].dish_id).restaurant_id!=d.restaurant_id: raise HTTPException(400,"One restaurant per cart")
    item=next((x for x in rows if x.dish_id==did),None)
    if item:item.quantity+=qty
    else:db.add(CartItem(user_id=u.id,dish_id=did,quantity=qty))
    db.commit(); return cart_data(db,u)
def preview(db,u):
    c=cart_data(db,u)
    if not c["items"]:raise HTTPException(400,"Cart is empty")
    if c["total_paise"]>u.budget_paise:raise HTTPException(400,f"Budget exceeded: ₹{c['total']} > ₹{rupees(u.budget_paise)}")
    r=db.get(Restaurant,db.get(Dish,c["items"][0]["dish_id"]).restaurant_id)
    if not r.is_open:raise HTTPException(400,"Restaurant is closed")
    eta=r.delivery_minutes+max(db.get(Dish,x["dish_id"]).prep_minutes for x in c["items"])
    token=secrets.token_urlsafe(24)
    db.add(Confirmation(token=token,user_id=u.id,fingerprint=fingerprint(c),expires_at=datetime.utcnow()+timedelta(minutes=5)))
    db.commit()
    return {"confirmation_id":token,"items":c["items"],"total":c["total"],"eta_minutes":eta,"message":"Show preview and wait for explicit user confirmation."}
def place(db,u,token):
    x=db.scalar(select(Confirmation).where(Confirmation.token==token,Confirmation.user_id==u.id))
    if not x or x.used or x.expires_at<datetime.utcnow():raise HTTPException(400,"Invalid, expired or used confirmation")
    c=cart_data(db,u)
    if not c["items"] or fingerprint(c)!=x.fingerprint:raise HTTPException(409,"Cart changed; preview again")
    if c["total_paise"]>u.budget_paise:raise HTTPException(400,"Budget exceeded")
    r=db.get(Restaurant,db.get(Dish,c["items"][0]["dish_id"]).restaurant_id)
    if not r.is_open:raise HTTPException(400,"Restaurant closed")
    eta=r.delivery_minutes+max(db.get(Dish,z["dish_id"]).prep_minutes for z in c["items"])
    o=Order(user_id=u.id,total_paise=c["total_paise"],eta_minutes=eta,items_json=c["items"],status="PLACED")
    db.add(o);x.used=True;db.query(CartItem).filter(CartItem.user_id==u.id).delete();db.commit();db.refresh(o)
    return {"order_id":o.id,"status":o.status,"total":rupees(o.total_paise),"eta_minutes":eta}
def track(db,u,oid):
    o=db.scalar(select(Order).where(Order.id==oid,Order.user_id==u.id))
    if not o:raise HTTPException(404,"Order not found")
    return {"order_id":o.id,"status":o.status,"eta_minutes":o.eta_minutes,"total":rupees(o.total_paise),"items":o.items_json}
def cancel(db,u,oid):
    o=db.scalar(select(Order).where(Order.id==oid,Order.user_id==u.id))
    if not o:raise HTTPException(404,"Order not found")
    if o.status not in ("PLACED","ACCEPTED"):raise HTTPException(400,"Order cannot be cancelled now")
    o.status="CANCELLED";db.commit();return {"order_id":o.id,"status":o.status}
