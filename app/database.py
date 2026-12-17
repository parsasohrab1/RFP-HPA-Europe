import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker,DeclarativeBase
URL=os.getenv("DATABASE_URL","sqlite:///./carebridge_dev.db")
engine=create_engine(URL,pool_pre_ping=True,connect_args={"check_same_thread":False} if URL.startswith("sqlite") else {})
SessionLocal=sessionmaker(bind=engine,autoflush=False,autocommit=False)
class Base(DeclarativeBase):pass
def get_db():
 db=SessionLocal()
 try:yield db
 finally:db.close()
