from datetime import datetime
from core.database import db


class TrafficData(db.Model):
                            
    __tablename__ = "traffic_data"

    id = db.Column(db.Integer, primary_key=True, index=True)
    sensor_id = db.Column(db.String, index=True)
    location_name = db.Column(db.String)
    vehicle_count = db.Column(db.Integer)
    average_speed = db.Column(db.Float)
    congestion_level = db.Column(db.String)
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'sensor_id': self.sensor_id,
            'location_name': self.location_name,
            'vehicle_count': self.vehicle_count,
            'average_speed': self.average_speed,
            'congestion_level': self.congestion_level,
            'latitude': self.latitude,
            'longitude': self.longitude,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class Incident(db.Model):
                        
    __tablename__ = "incidents"

    id = db.Column(db.Integer, primary_key=True, index=True)
    title = db.Column(db.String)
    description = db.Column(db.String)
    severity = db.Column(db.String)
    location = db.Column(db.String)
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    is_active = db.Column(db.Boolean, default=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'severity': self.severity,
            'location': self.location,
            'latitude': self.latitude,
            'longitude': self.longitude,
            'is_active': self.is_active,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class UserActivity(db.Model):
                             
    __tablename__ = "user_activities"

    id = db.Column(db.Integer, primary_key=True, index=True)
    user_id = db.Column(db.String)
    activity_type = db.Column(db.String)
    details = db.Column(db.String)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'activity_type': self.activity_type,
            'details': self.details,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


