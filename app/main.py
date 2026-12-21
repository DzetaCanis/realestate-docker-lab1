import os
from typing import List, Optional
from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, Column, Integer, String, Float, Boolean
from sqlalchemy.orm import declarative_base, sessionmaker, Session

DB_USER = os.getenv("POSTGRES_USER", "realtor_admin")
DB_PASS = os.getenv("POSTGRES_PASSWORD", "RealtorPass2026")
DB_HOST = os.getenv("DB_HOST", "db")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("POSTGRES_DB", "real_estate_db")

DATABASE_URL = f"postgresql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class PropertyDB(Base):
    __tablename__ = "properties"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(120), nullable=False)
    # apartment, house, commercial
    property_type = Column(String(50), nullable=False)
    deal_type = Column(String(20), nullable=False)      # sale, rent
    address = Column(String(200), nullable=False)
    area_sqm = Column(Float, nullable=False)
    price_usd = Column(Float, nullable=False)
    is_available = Column(Boolean, default=True)


Base.metadata.create_all(bind=engine)


class PropertyCreate(BaseModel):
    title: str = Field(..., example="2-кімнатна квартира в центрі")
    property_type: str = Field(..., example="apartment")
    deal_type: str = Field(..., example="sale")
    address: str = Field(..., example="вул. Сумська, 45")
    area_sqm: float = Field(..., gt=0, example=64.5)
    price_usd: float = Field(..., gt=0, example=58000.0)
    is_available: bool = True


class PropertyResponse(PropertyCreate):
    id: int

    class Config:
        from_attributes = True


app = FastAPI(
    title="Real Estate Agency API",
    description="Клієнт-серверний додаток для обліку об'єктів нерухомості",
    version="1.0.0"
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.get("/health", tags=["System"])
def health_check():
    return {"status": "healthy", "service": "real-estate-api"}


@app.post("/properties", response_model=PropertyResponse, status_code=201, tags=["Properties"])
def create_property(item: PropertyCreate, db: Session = Depends(get_db)):
    db_item = PropertyDB(**item.model_dump())
    db.add(db_item)
    db.commit()
    db.refresh(db_item)
    return db_item


@app.get("/properties", response_model=List[PropertyResponse], tags=["Properties"])
def list_properties(
    deal_type: Optional[str] = None,
    max_price: Optional[float] = None,
    db: Session = Depends(get_db)
):
    query = db.query(PropertyDB)
    if deal_type:
        query = query.filter(PropertyDB.deal_type == deal_type)
    if max_price is not None:
        query = query.filter(PropertyDB.price_usd <= max_price)
    return query.all()


@app.patch("/properties/{property_id}/status", response_model=PropertyResponse, tags=["Properties"])
def update_availability(property_id: int, is_available: bool, db: Session = Depends(get_db)):
    db_item = db.query(PropertyDB).filter(PropertyDB.id == property_id).first()
    if not db_item:
        raise HTTPException(
            status_code=404, detail="Об'єкт нерухомості не знайдено")
    db_item.is_available = is_available
    db.commit()
    db.refresh(db_item)
    return db_item


@app.delete("/properties/{property_id}", tags=["Properties"])
def delete_property(property_id: int, db: Session = Depends(get_db)):
    db_item = db.query(PropertyDB).filter(PropertyDB.id == property_id).first()
    if not db_item:
        raise HTTPException(
            status_code=404, detail="Об'єкт нерухомості не знайдено")
    db.delete(db_item)
    db.commit()
    return {"message": f"Об'єкт ID={property_id} успішно видалено"}
