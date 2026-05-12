from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class LocationPoint(BaseModel):
                               
    latitude: float
    longitude: float


class TrafficDataBase(BaseModel):
                                  
    sensor_id: str
    location_name: str
    vehicle_count: int
    average_speed: float
    congestion_level: str
    latitude: float
    longitude: float


class TrafficDataCreate(TrafficDataBase):
                                          
    pass


class TrafficDataResponse(TrafficDataBase):
                                          
    id: int
    timestamp: datetime
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class IncidentBase(BaseModel):
                              
    title: str
    description: str
    severity: str = Field(..., pattern="^(low|medium|high|critical)$")
    location: str
    latitude: float
    longitude: float


class IncidentCreate(IncidentBase):
                                      
    pass


class IncidentResponse(IncidentBase):
                                      
    id: int
    is_active: bool
    timestamp: datetime
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class UserActivityBase(BaseModel):
                                   
    user_id: str
    activity_type: str
    details: Optional[str] = None


class UserActivityCreate(UserActivityBase):
                                           
    pass


class UserActivityResponse(UserActivityBase):
                                           
    id: int
    timestamp: datetime
    created_at: datetime

    class Config:
        from_attributes = True

