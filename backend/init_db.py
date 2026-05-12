import os
import sys
from datetime import datetime

                                           
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from main import app
    from core.database import db
    from app.models.models import TrafficData, Incident, UserActivity
except ImportError as e:
    print(f"Error importing modules: {e}")
    print("Make sure you're running this from the backend directory")
    sys.exit(1)


def init_database():
                                                 
    try:
        with app.app_context():
            print("Creating database tables...")
            db.create_all()
            print("✓ Database tables created successfully!")
            return True
    except Exception as e:
        print(f"Error creating database: {e}")
        return False


def add_sample_data():
                                         
    try:
        with app.app_context():
                                          
            if TrafficData.query.first() is not None:
                print("Sample data already exists. Skipping...")
                return True

            print("Adding sample traffic data...")

                                 
            sample_traffic = [
                TrafficData(
                    sensor_id="S001",
                    location_name="Downtown Main Street",
                    vehicle_count=45,
                    average_speed=25.5,
                    congestion_level="high",
                    latitude=28.5383,
                    longitude=-81.3792,
                    timestamp=datetime.utcnow()
                ),
                TrafficData(
                    sensor_id="S002",
                    location_name="Highway I-4 East",
                    vehicle_count=120,
                    average_speed=60.0,
                    congestion_level="low",
                    latitude=28.5421,
                    longitude=-81.3650,
                    timestamp=datetime.utcnow()
                ),
                TrafficData(
                    sensor_id="S003",
                    location_name="Airport Road",
                    vehicle_count=85,
                    average_speed=45.5,
                    congestion_level="medium",
                    latitude=28.4312,
                    longitude=-81.3081,
                    timestamp=datetime.utcnow()
                ),
            ]

            for traffic in sample_traffic:
                db.session.add(traffic)

            print("Adding sample incidents...")

                              
            sample_incidents = [
                Incident(
                    title="Vehicle Breakdown",
                    description="Vehicle disabled on Main Street blocking one lane",
                    severity="medium",
                    location="Downtown Main Street",
                    latitude=28.5383,
                    longitude=-81.3792,
                    is_active=True,
                    timestamp=datetime.utcnow()
                ),
                Incident(
                    title="Construction Work",
                    description="Road construction on Highway I-4, two lanes closed",
                    severity="high",
                    location="Highway I-4 East",
                    latitude=28.5421,
                    longitude=-81.3650,
                    is_active=True,
                    timestamp=datetime.utcnow()
                ),
            ]

            for incident in sample_incidents:
                db.session.add(incident)

            db.session.commit()
            print("✓ Sample data added successfully!")
            return True
    except Exception as e:
        print(f"Error adding sample data: {e}")
        db.session.rollback()
        return False


def main():
                       
    print("=" * 60)
    print("Traffic Digital Twin Database Initialization")
    print("=" * 60)
    print()

                         
    if not init_database():
        sys.exit(1)

                                     
    if len(sys.argv) > 1 and sys.argv[1] == "--sample":
        if not add_sample_data():
            print("Warning: Sample data addition failed, but database is initialized")

    print()
    print("=" * 60)
    print("Database initialization complete!")
    print("=" * 60)
    print()
    print("To run the application:")
    print("  python main.py              (development)")
    print("  gunicorn -w 4 -b 0.0.0.0:8001 main:app  (production)")
    print()


if __name__ == "__main__":
    main()

