from fastapi import FastAPI,HTTPException,Query
from fastapi.responses import FileResponse,PlainTextResponse
from pydantic import BaseModel,Field
from pathlib import Path
import csv,io
from risk import model
ROOT=Path(__file__).resolve().parent
app=FastAPI(title='Dependency Risk Lab',version='1.0')
m=model()
class Scenario(BaseModel):
    facilities:list[str]=Field(max_length=12)
def stress(req):
    try:return m.stress(req.facilities)
    except ValueError as e:raise HTTPException(422,str(e))
@app.get('/')
def home():return FileResponse(ROOT/'index.html')
@app.get('/style.css')
def style():return FileResponse(ROOT/'style.css',media_type='text/css')
@app.get('/ui.js')
def js():return FileResponse(ROOT/'ui.js',media_type='text/javascript')
@app.get('/api/summary')
def summary():return m.summary()
@app.post('/api/stress')
def scenario(req:Scenario):return stress(req)
@app.post('/api/stress.csv')
def scenario_csv(req:Scenario):
    case=stress(req);out=io.StringIO();writer=csv.DictWriter(out,fieldnames=['supplier','spend','primary','secondary']);writer.writeheader();writer.writerows(case['vendors'])
    return PlainTextResponse(out.getvalue(),media_type='text/csv',headers={'Content-Disposition':'attachment; filename="scenario-exposure.csv"'})
@app.get('/api/simulate')
def sim(draws:int=Query(4000,ge=100,le=20000),seed:int=Query(91,ge=0,le=2**32),multiplier:float=Query(1,ge=0,le=3)):
    return m.simulate(draws,seed,multiplier)
@app.get('/api/suppliers/{supplier}')
def vendor(supplier:str):
    s=m.suppliers.get(supplier)
    if not s:raise HTTPException(404,'Unknown supplier')
    return dict(id=s.id,primary=s.primary,secondary=s.secondary,spend=m.spend[s.id],allocations=[dict(category=a.category,spend=a.spend) for a in m.allocations if a.supplier==supplier])
if __name__=='__main__':
    import uvicorn
    uvicorn.run(app,host='127.0.0.1',port=8013)
