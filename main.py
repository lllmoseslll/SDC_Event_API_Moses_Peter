from fastapi import FastAPI
from app.database import Base, engine
from app.routes import events, health


Base.metadata.create_all(bind=engine)

app = FastAPI(title="SDC Events API", version="1.0.0")

app.include_router(events.router)
app.include_router(health.router)
