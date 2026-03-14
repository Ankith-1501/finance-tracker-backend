from fastapi import FastAPI
from . import models
from .database import engine
from .api import transactions, analytics, goals, loans, auth

# Create tables on startup
models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="FinFlow API")

# Register routers
app.include_router(auth.router)
app.include_router(transactions.router, prefix="/transactions")
app.include_router(analytics.router)
app.include_router(goals.router)
app.include_router(loans.router)


@app.get("/")
def read_root():
    return {"message": "Welcome to FinFlow API"}
