from sqlalchemy import Column, Integer, String, DateTime
from datetime import datetime
from database import Base


class PageVisual(Base):
    __tablename__ = "page_visuals"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, nullable=False)

    filename = Column(String(255), nullable=False)
    page = Column(Integer, nullable=False)

    image_path = Column(String(500), nullable=False)
    nearby_text = Column(String(3000), nullable=True)

    vision_summary = Column(String(3000), nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)