import re
from datetime import datetime, timedelta
from sqlalchemy import select
from . import commerce as c
from .config import settings
from fastapi import HTTPException
from .models import PendingSelection, Dish

def call(db,u,name,a):
    funcs={"search_restaurants":lambda:c.search(db,u,**a),"get_menu":lambda:c.menu(db,u,int(a["restaurant_id"])),"add_to_cart":lambda:c.add(db,u,int(a["dish_id"]),int(a.get("quantity",1))),"view_cart":lambda:c.cart_data(db,u),"preview_order":lambda:c.preview(db,u),"place_order":lambda:c.place(db,u,a["confirmation_id"]),"track_order":lambda:c.track(db,u,int(a["order_id"])),"cancel_order":lambda:c.cancel(db,u,int(a["order_id"]))}
    if name not in funcs:raise ValueError("Unknown tool")
    return funcs[name]()

def chat(db,u,msg):
    # Safe deterministic fallback. Backend still enforces all business rules.
    s=msg.lower()
    trace=[]

    if s.startswith("confirm "):
        r=call(db,u,"place_order",{"confirmation_id":msg.split(maxsplit=1)[1].strip()})
        trace.append({"tool":"place_order","result":r})
        return {"reply":f"Order #{r['order_id']} placed. Status: {r['status']}.","tool_calls":trace}

    if any(k in s for k in ["preview","checkout","review order"]):
        r=call(db,u,"preview_order",{})
        trace.append({"tool":"preview_order","result":r})
        return {"reply":f"Preview total ₹{r['total']}, ETA {r['eta_minutes']} min. Reply exactly: confirm {r['confirmation_id']} to place it.","tool_calls":trace}

    selection_match = re.fullmatch(r"(?:option\s*)?(\d+)", s.strip())

    if selection_match:
        pending = db.scalar(
            select(PendingSelection).where(
                PendingSelection.user_id == u.id
            )
        )

        if not pending:
            return {
                "reply": "There is no active dish selection. Please search for a dish first.",
                "tool_calls": trace
            }

        if datetime.utcnow() - pending.created_at > timedelta(minutes=10):
            db.delete(pending)
            db.commit()

            return {
                "reply": "Your selection has expired. Please search for the dish again.",
                "tool_calls": trace
            }

        choice = int(selection_match.group(1))
        options = pending.options

        if choice < 1 or choice > len(options):
            return {
                "reply": f"Please choose a valid option between 1 and {len(options)}.",
                "tool_calls": trace
            }

        dish = options[choice - 1]
        dish_record = db.get(Dish, dish["dish_id"])

        if not dish_record:
            db.delete(pending)
            db.commit()

            return {
                "reply": "This dish is no longer available. Please search again.",
                "tool_calls": trace
            }

        try:
            r = call(db, u, "add_to_cart", {
                "dish_id": dish["dish_id"],
                "quantity": 1
            })

        except HTTPException as e:
            return {
                "reply": str(e.detail),
                "tool_calls": trace
            }

        trace.append({
            "tool": "add_to_cart",
            "result": r
        })

        db.delete(pending)
        db.commit()

        return {
            "reply": f"{dish['dish_name']} from {dish['restaurant']} added to your cart successfully.",
            "tool_calls": trace
        }

    if "add" in s and ("to cart" in s or "to my cart" in s or "in cart" in s or "in my cart" in s):
        dish_name = re.sub(
            r"^\s*(please\s+)?add\s+",
            "",
            msg,
            flags=re.I
        )

        dish_name = re.sub(
            r"\s+(to|into)\s+(my\s+)?cart\s*$",
            "",
            dish_name,
            flags=re.I
        ).strip()

        if not dish_name:
            return {
                "reply": "Please tell me the dish name.",
                "tool_calls": trace
            }

        matches = c.find_dishes(db, u, dish_name)

        trace.append({
            "tool": "find_dishes",
            "result": matches
        })

        if not matches:
            return {
                "reply": f"No available matching dish found for '{dish_name}'.",
                "tool_calls": trace
            }

        if len(matches) > 1:
            options = "\n".join(
                f"{i+1}. {x['dish_name']} - {x['restaurant']} - ₹{x['price']}"
                for i, x in enumerate(matches[:10])
            )

            pending = db.scalar(
                select(PendingSelection).where(
                    PendingSelection.user_id == u.id
                )
            )

            if pending:
                pending.options = matches[:10]
                pending.created_at = datetime.utcnow()
            else:
                pending = PendingSelection(
                    user_id=u.id,
                    options=matches[:10]
                )
                db.add(pending)

            db.commit()

            return {
                "reply": "I found multiple matching dishes. Please choose one:\n" + options,
                "tool_calls": trace
            }
        dish = matches[0]

        r = call(db, u, "add_to_cart", {
            "dish_id": dish["dish_id"],
            "quantity": 1
        })

        trace.append({
            "tool": "add_to_cart",
            "result": r
        })

        return {
            "reply": f"{dish['dish_name']} added to your cart successfully.",
            "tool_calls": trace
        }

    if "cart" in s:
        r=call(db,u,"view_cart",{})
        trace.append({"tool":"view_cart","result":r})
        return {"reply":f"Cart has {len(r['items'])} items. Total ₹{r['total']}.","tool_calls":trace}

    cuisine = next(
        (x for x in ["north indian", "south indian", "indian", "chinese",
             "italian", "mexican", "thai", "punjabi", "bengali"] if x in s),
        None
    )

    cities = [
        "ranchi", "jamshedpur", "delhi", "mumbai", "pune",
        "kolkata", "patna", "bangalore", "hyderabad", "chennai"
    ]

    city = next((x.title() for x in cities if x in s), None)

    veg_only = any(x in s for x in ["vegetarian", "veg", "pure veg"])

    m = re.search(r"(?:under|below|within)\s*₹?\s*(\d+)", s)

    r = call(db, u, "search_restaurants", {
        "query": cuisine or "",
        "cuisine": cuisine,
        "city": city,
        "veg_only": veg_only,
        "max_price": float(m.group(1)) if m else None
    })

    
    trace.append({"tool":"search_restaurants","result":r[:8]})

    if r:
        lines = []

        for x in r[:5]:
            dishes = ", ".join(
                f"{d['name']} (₹{d['price']})"
                for d in x["sample_dishes"]
            )

            lines.append(
                f"- {x['name']} ({x['cuisine']}), "
                f"{x['rating']}★, ETA {x['delivery_minutes']} min\n"
                f"  Dishes: {dishes}"
            )

        reply = "Matching restaurants and dishes:\n" + "\n".join(lines)

    else:
        reply = "No match found. Try another cuisine or budget."

    return {"reply":reply,"tool_calls":trace}
