from sqlalchemy import create_engine, Column, String, Float, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import os

DB_FILE = "orderbook.db"
SQLALCHEMY_DATABASE_URL = f"sqlite:///{DB_FILE}"

engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Orders Table
class OrderDB(Base):
    __tablename__ = "orders"

    order_id = Column(String, primary_key=True, index=True)
    symbol = Column(String, index=True)
    order_type = Column(String)
    side = Column(String)
    quantity = Column(Float)
    price = Column(Float)
    timestamp = Column(DateTime)

# Executions Table
class ExecutionDB(Base):
    __tablename__ = "executions"

    trade_id = Column(String, primary_key=True, index=True)
    timestamp = Column(DateTime)
    symbol = Column(String, index=True)
    price = Column(Float)
    quantity = Column(Float)
    aggressor_side = Column(String)
    maker_order_id = Column(String)
    taker_order_id = Column(String)
    maker_fee = Column(Float, default=0)
    taker_fee = Column(Float, default=0)


# Create tables
def init_db():
    Base.metadata.create_all(bind=engine)
