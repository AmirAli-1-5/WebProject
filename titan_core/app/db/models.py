from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from titan_core.app.db.base import Base

class Client(Base):
    __tablename__ = "clients"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    contract_value = Column(Float)
    ai_summary = Column(Text, nullable=True)

    credentials = relationship("Credential", back_populates="client")
    metric_logs = relationship("MetricLog", back_populates="client")

class Credential(Base):
    __tablename__ = "credentials"

    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"))
    platform = Column(String)
    username_encrypted = Column(String)
    password_encrypted = Column(String)
    token = Column(String, nullable=True)

    client = relationship("Client", back_populates="credentials")

class MetricLog(Base):
    __tablename__ = "metric_logs"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(DateTime, default=datetime.utcnow)
    client_id = Column(Integer, ForeignKey("clients.id"))
    reach = Column(Integer)
    spend = Column(Float)
    roi = Column(Float)

    client = relationship("Client", back_populates="metric_logs")

class ChatHistory(Base):
    __tablename__ = "chat_history"

    id = Column(Integer, primary_key=True, index=True)
    user_query = Column(Text)
    ai_response = Column(Text)
    timestamp = Column(DateTime, default=datetime.utcnow)
