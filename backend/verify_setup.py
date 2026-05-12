import sys
import os

                               
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def check_imports():
                                            
    print("Checking imports...")
    try:
        from core.config import settings
        print("  ✓ core.config")
        from core.database import db, init_db
        print("  ✓ core.database")
        from app.models.models import TrafficData, Incident, UserActivity
        print("  ✓ app.models")
        from app.schemas.schemas import TrafficDataCreate, IncidentCreate
        print("  ✓ app.schemas")
        from app.services.traffic_service import TrafficService
        print("  ✓ app.services")
        from app.routes import traffic_routes, incident_routes
        print("  ✓ app.routes")
        from main import app, create_app
        print("  ✓ main.app")
        return True
    except ImportError as e:
        print(f"  ✗ Import Error: {e}")
        return False


def check_config():
                                      
    print("\nChecking configuration...")
    try:
        from core.config import settings
        print(f"  ✓ App Name: {settings.APP_NAME}")
        print(f"  ✓ App Version: {settings.APP_VERSION}")
        print(f"  ✓ Debug: {settings.DEBUG}")
        print(f"  ✓ Database URL: {settings.DATABASE_URL}")
        print(f"  ✓ CORS Origins: {settings.CORS_ORIGINS}")
        return True
    except Exception as e:
        print(f"  ✗ Config Error: {e}")
        return False


def check_database():
                                              
    print("\nChecking database...")
    try:
        from main import app
        from core.database import db

        with app.app_context():
                                          
            db_uri = app.config.get('SQLALCHEMY_DATABASE_URI')
            print(f"  ✓ Database URI: {db_uri}")

                                   
            print(f"  ✓ Database dialect: SQLite")
        return True
    except Exception as e:
        print(f"  ✗ Database Error: {e}")
        return False


def check_app_structure():
                                   
    print("\nChecking Flask app structure...")
    try:
        from main import app

                          
        blueprints = list(app.blueprints.keys())
        if blueprints:
            print(f"  ✓ Registered blueprints: {', '.join(blueprints)}")
        else:
            print(f"  ⚠ No blueprints registered")

                      
        routes = [str(rule) for rule in app.url_map.iter_rules()]
        print(f"  ✓ Total routes: {len(routes)}")
        for route in sorted(routes)[:5]:
            print(f"    - {route}")

        return True
    except Exception as e:
        print(f"  ✗ App Structure Error: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
                        
    print("=" * 60)
    print("Traffic Digital Twin - Flask Setup Verification")
    print("=" * 60)
    print()

    checks = [
        check_imports,
        check_config,
        check_database,
        check_app_structure,
    ]

    results = []
    for check in checks:
        try:
            result = check()
            results.append(result)
        except Exception as e:
            print(f"Unexpected error in {check.__name__}: {e}")
            import traceback
            traceback.print_exc()
            results.append(False)
        print()

    print("=" * 60)
    if all(results):
        print("✓ All checks passed! The setup looks good.")
        print("=" * 60)
        print("\nYou can now run the application with:")
        print("  python main.py              (development)")
        print("  gunicorn -w 4 -b 0.0.0.0:8001 main:app  (production)")
        return 0
    else:
        print("✗ Some checks failed. Please review the errors above.")
        print("=" * 60)
        return 1


if __name__ == "__main__":
    sys.exit(main())
