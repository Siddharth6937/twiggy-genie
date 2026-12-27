import os
from mcp.server.fastmcp import FastMCP
from jose import jwt,JWTError
from app.database import SessionLocal
from app.models import User
from app.config import settings
from app.agent import call
mcp=FastMCP("Twiggy Genie",stateless_http=True)
def run(token,name,args):
    try:uid=int(jwt.decode(token,settings.jwt_secret,algorithms=["HS256"])["sub"])
    except (JWTError,ValueError,KeyError):raise ValueError("Invalid bearer token")
    db=SessionLocal()
    try:
        u=db.get(User,uid)
        if not u:raise ValueError("User not found")
        return call(db,u,name,args)
    finally:db.close()
@mcp.tool()
def search_restaurants(bearer_token:str,query:str="",cuisine:str="",veg_only:bool=False,max_price:float=0,min_rating:float=0,city:str="")->dict:
    """Search open restaurants with user preference and price filters."""
    return run(bearer_token,"search_restaurants",{"query":query,"cuisine":cuisine or None,"veg_only":veg_only,"max_price":max_price or None,"min_rating":min_rating or None,"city":city or None})
@mcp.tool()
def get_menu(bearer_token:str,restaurant_id:int)->dict:
    """Get available menu filtered for the user's profile."""
    return run(bearer_token,"get_menu",{"restaurant_id":restaurant_id})
@mcp.tool()
def add_to_cart(bearer_token:str,dish_id:int,quantity:int=1)->dict:
    """Add dish after server-side diet and allergen validation."""
    return run(bearer_token,"add_to_cart",{"dish_id":dish_id,"quantity":quantity})
@mcp.tool()
def view_cart(bearer_token:str)->dict:
    """View authenticated user's cart."""
    return run(bearer_token,"view_cart",{})
@mcp.tool()
def preview_order(bearer_token:str)->dict:
    """Preview amount and ETA; does not place order."""
    return run(bearer_token,"preview_order",{})
@mcp.tool()
def place_order(bearer_token:str,confirmation_id:str)->dict:
    """Place order with valid, unexpired preview confirmation."""
    return run(bearer_token,"place_order",{"confirmation_id":confirmation_id})
@mcp.tool()
def track_order(bearer_token:str,order_id:int)->dict:
    """Track the authenticated user's order."""
    return run(bearer_token,"track_order",{"order_id":order_id})
@mcp.tool()
def cancel_order(bearer_token:str,order_id:int)->dict:
    """Cancel an eligible order belonging to the authenticated user."""
    return run(bearer_token,"cancel_order",{"order_id":order_id})
if __name__=="__main__":
    mcp.settings.host="0.0.0.0";mcp.settings.port=int(os.getenv("MCP_PORT","8001"));mcp.run(transport="streamable-http")
