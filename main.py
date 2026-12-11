from contextlib import asynccontextmanager
from mcp_server import mcp

@asynccontextmanager
async def lifespan(app):
    async with mcp.session_manager.run():
        yield
from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from sqlalchemy import create_engine, Column, Integer, String, Text
from sqlalchemy.orm import declarative_base, sessionmaker
from pathlib import Path

app = FastAPI(title="PrepPilot", lifespan=lifespan)
Path("templates").mkdir(exist_ok=True)
Path("static").mkdir(exist_ok=True)

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

engine = create_engine(
    "sqlite:///preppilot.db",
    connect_args={"check_same_thread": False}
)
Session = sessionmaker(bind=engine)
Base = declarative_base()

class Order(Base):
    __tablename__ = "orders"
    id = Column(Integer, primary_key=True)
    customer = Column(String(100), nullable=False)
    item = Column(String(200), nullable=False)
    quantity = Column(Integer, default=1)
    due_date = Column(String(30), default="")
    notes = Column(Text, default="")
    status = Column(String(30), default="Pending")

Base.metadata.create_all(engine)

@app.get("/", response_class=HTMLResponse)
def dashboard(request: Request):
    db = Session()
    orders = db.query(Order).order_by(Order.id.desc()).all()
    total = len(orders)
    pending = db.query(Order).filter(Order.status == "Pending").count()
    completed = db.query(Order).filter(Order.status == "Completed").count()
    result = templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "orders": orders,
            "total": total,
            "pending": pending,
            "completed": completed
        }
    )
    db.close()
    return result

@app.post("/orders")
def create_order(
    customer: str = Form(...),
    item: str = Form(...),
    quantity: int = Form(1),
    due_date: str = Form(""),
    notes: str = Form("")
):
    db = Session()
    order = Order(
        customer=customer,
        item=item,
        quantity=quantity,
        due_date=due_date,
        notes=notes
    )
    db.add(order)
    db.commit()
    db.close()
    return RedirectResponse("/", status_code=303)

@app.post("/orders/{order_id}/status")
def update_status(order_id: int, status: str = Form(...)):
    if status not in ["Pending", "Preparing", "Completed"]:
        return RedirectResponse("/", status_code=303)
    db = Session()
    order = db.query(Order).filter(Order.id == order_id).first()
    if order:
        order.status = status
        db.commit()
    db.close()
    return RedirectResponse("/", status_code=303)

@app.post("/orders/{order_id}/delete")
def delete_order(order_id: int):
    db = Session()
    order = db.query(Order).filter(Order.id == order_id).first()
    if order:
        db.delete(order)
        db.commit()
    db.close()
    return RedirectResponse("/", status_code=303)
@app.post("/orders/{order_id}/edit")
def edit_order(
    order_id: int,
    customer: str = Form(...),
    item: str = Form(...),
    quantity: int = Form(...),
    due_date: str = Form(""),
    notes: str = Form("")
):
    db = Session()
    order = db.query(Order).filter(Order.id == order_id).first()

    if order and quantity > 0:
        order.customer = customer
        order.item = item
        order.quantity = quantity
        order.due_date = due_date
        order.notes = notes
        db.commit()

    db.close()
    return RedirectResponse("/", status_code=303)
mcp_app = mcp.streamable_http_app(
    host="0.0.0.0",
    stateless_http=True,
    json_response=True
)

app.mount("/", mcp_app)