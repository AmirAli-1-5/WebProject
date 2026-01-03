from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime

# --- Requests ---

class ConnectManualRequest(BaseModel):
    username: str
    password: str
    client_id: Optional[int] = None # Optional for now, assuming context or single client, but good practice to have

class BrainConsultRequest(BaseModel):
    query: str
    client_id: Optional[int] = None

# --- Responses ---

class ClientHealth(BaseModel):
    client_id: int
    name: str
    health_score: float
    last_metric_date: Optional[datetime]
    recent_roi: Optional[float]

class AgencyStatusResponse(BaseModel):
    clients: List[ClientHealth]
    total_clients: int
    global_health: float

class ConnectManualResponse(BaseModel):
    status: str
    message: str
    data: Optional[Dict[str, Any]] = None

class BrainConsultResponse(BaseModel):
    response: str
    sources: List[str] = []
