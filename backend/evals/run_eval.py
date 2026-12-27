import uuid,json,time
from pathlib import Path
from fastapi.testclient import TestClient
from app.main import app
from app.seed import seed
INTENTS=["Find Indian food","Find Chinese food","Find Italian food","Find South Indian food","Find restaurants in Ranchi","Find veg restaurants","Find food under 200","Find food under 300","Show North Indian","Show Punjabi","Show Mexican","Show Thai","Find highly rated restaurant","Find restaurants in Mumbai","Find restaurants in Delhi","Find restaurants in Pune","Find restaurants in Chennai","Find restaurants in Kolkata","Find restaurants in Hyderabad","Find restaurants in Bengaluru","Show me a menu","What is in my cart?","Search for dinner","I want something spicy","Suggest vegetarian meals","Find a budget meal","Show available restaurants"]
def main():
    seed();c=TestClient(app);email=f"eval-{uuid.uuid4()}@example.com"
    r=c.post("/api/auth/register",json={"name":"Eval User","email":email,"password":"EvalPass123","budget":2000})
    h={"Authorization":"Bearer "+r.json()["access_token"]};rows=[];start=time.time()
    for text in INTENTS:
        x=c.post("/api/chat",headers=h,json={"message":text});rows.append({"intent":text,"status":x.status_code,"success":x.status_code==200})
    ok=sum(x["success"] for x in rows);report={"tasks":len(rows),"successes":ok,"success_rate":ok/len(rows),"avg_latency_seconds":(time.time()-start)/len(rows),"results":rows}
    Path(__file__).with_name("report.json").write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
if __name__=="__main__":main()
