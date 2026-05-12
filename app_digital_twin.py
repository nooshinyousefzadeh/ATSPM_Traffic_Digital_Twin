import os
import sys
import subprocess
import platform
import json
import time
import signal
import urllib.request
import urllib.error
import socket
from pathlib import Path
from datetime import datetime

                                      
class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'

                       
PROJECT_CONFIG = {
    'name': 'Traffic Digital Twin',
    'version': '1.0.0',
    'subtitle': 'Intelligent Traffic Monitoring & Management System',
    'copyright': '© 2024-2026 FDOT Digital Twin Team',
    'backend': {
        'name': 'Python Flask API',
        'version': '3.0.0',
        'port': 8001,
        'directory': './backend'
    },
    'frontend': {
        'name': 'React Dashboard',
        'version': '1.0.0',
        'port': 3000,
        'directory': './frontend'
    }
}

TECH_STACK = {
    'Backend': [
        ('Framework', 'Flask 3.0.0'),
        ('Database ORM', 'SQLAlchemy 2.0.23'),
        ('Database', 'SQLite'),
        ('TimeSeries DB', 'DuckDB 0.9.2'),
        ('Data Processing', 'Pandas 2.1.3'),
        ('Task Queue', 'Gunicorn 21.2.0'),
        ('Config Management', 'Python-dotenv 1.0.0'),
        ('API Validation', 'Pydantic 2.5.0'),
        ('CORS Support', 'Flask-CORS 4.0.0'),
    ],
    'Frontend': [
        ('UI Framework', 'React 18.2.0'),
        ('Routing', 'React Router DOM 6.20.0'),
        ('Mapping Library', 'Leaflet 1.9.4'),
        ('HTTP Client', 'Axios 1.6.2'),
        ('Charts/Graphs', 'Recharts 2.10.3'),
        ('Build Tool', 'Create React App'),
    ],
    'Data Processing': [
        ('ETL Framework', 'Python + Pandas'),
        ('Geospatial Analysis', 'Shapely'),
        ('Jupyter Notebooks', 'Interactive Analysis'),
    ],
    'Infrastructure': [
        ('Containerization', 'Docker'),
        ('Container Orchestration', 'Docker Compose'),
        ('Version Control', 'Git'),
    ]
}

FEATURES = [
    'Real-time Traffic Monitoring Dashboard',
    'Interactive Location-based Maps (1,591+ Intersections)',
    'County-specific Intersection Analysis (Seminole, Orange, etc.)',
    'Incident Tracking & Management',
    'Traffic Data Analytics & Visualization',
    'Hover-enabled Coordinate Display',
    'RESTful API Backend',
    'SQLite Database',
    'Responsive Mobile-friendly UI',
]


def is_port_in_use(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.2)
        return sock.connect_ex(('127.0.0.1', port)) == 0


def find_available_port(start_port, limit=50):
    for port in range(start_port, start_port + limit):
        if not is_port_in_use(port):
            return port
    raise RuntimeError(f'No free port found in range {start_port}-{start_port + limit - 1}')

def print_header():
                                                     
    header = f"""{Colors.BOLD}{Colors.OKBLUE}
╔══════════════════════════════════════════════════════════════════════════════╗
║                                                                              ║
║              {Colors.OKCYAN}🚦  TRAFFIC DIGITAL TWIN  🚦{Colors.OKBLUE}                       ║
║                                                                              ║
║     {PROJECT_CONFIG['subtitle']:<62}                    ║
║                                                                              ║
║              Version {PROJECT_CONFIG['version']:<52} ║
║              {PROJECT_CONFIG['copyright']:<61} ║
║                                                                              ║
╚══════════════════════════════════════════════════════════════════════════════╝{Colors.ENDC}"""
    print(header)

def print_tech_stack():
                                    
    print(f"\n{Colors.BOLD}{Colors.HEADER}═══════════════════════════════════════════════════════════════════════════════{Colors.ENDC}")
    print(f"{Colors.BOLD}{Colors.OKGREEN}TECHNOLOGY STACK{Colors.ENDC}")
    print(f"{Colors.BOLD}{Colors.HEADER}═══════════════════════════════════════════════════════════════════════════════{Colors.ENDC}\n")
    
    for category, techs in TECH_STACK.items():
        print(f"{Colors.BOLD}{Colors.OKBLUE}{category}:{Colors.ENDC}")
        for tech_name, version in techs:
            print(f"  • {Colors.OKCYAN}{tech_name:<30}{Colors.ENDC} {Colors.WARNING}{version}{Colors.ENDC}")
        print()

def print_features():
                                
    print(f"{Colors.BOLD}{Colors.HEADER}═══════════════════════════════════════════════════════════════════════════════{Colors.ENDC}")
    print(f"{Colors.BOLD}{Colors.OKGREEN}KEY FEATURES{Colors.ENDC}")
    print(f"{Colors.BOLD}{Colors.HEADER}═══════════════════════════════════════════════════════════════════════════════{Colors.ENDC}\n")
    
    for idx, feature in enumerate(FEATURES, 1):
        print(f"  {Colors.OKGREEN}✓{Colors.ENDC} {feature}")
    print()

def print_project_info():
                                            
    print(f"{Colors.BOLD}{Colors.HEADER}═══════════════════════════════════════════════════════════════════════════════{Colors.ENDC}")
    print(f"{Colors.BOLD}{Colors.OKGREEN}PROJECT INFORMATION{Colors.ENDC}")
    print(f"{Colors.BOLD}{Colors.HEADER}═══════════════════════════════════════════════════════════════════════════════{Colors.ENDC}\n")
    
    project_root = Path(__file__).parent.absolute()
    
    print(f"{Colors.BOLD}Project Name:{Colors.ENDC} {PROJECT_CONFIG['name']}")
    print(f"{Colors.BOLD}Version:{Colors.ENDC} {PROJECT_CONFIG['version']}")
    print(f"{Colors.BOLD}Project Root:{Colors.ENDC} {project_root}")
    print(f"{Colors.BOLD}Python Version:{Colors.ENDC} {sys.version.split()[0]}")
    print(f"{Colors.BOLD}Platform:{Colors.ENDC} {platform.system()} {platform.release()}")
    print(f"{Colors.BOLD}Launch Time:{Colors.ENDC} {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()

def print_endpoints():
                                             
    print(f"{Colors.BOLD}{Colors.HEADER}═══════════════════════════════════════════════════════════════════════════════{Colors.ENDC}")
    print(f"{Colors.BOLD}{Colors.OKGREEN}APPLICATION ENDPOINTS{Colors.ENDC}")
    print(f"{Colors.BOLD}{Colors.HEADER}═══════════════════════════════════════════════════════════════════════════════{Colors.ENDC}\n")
    
    print(f"{Colors.OKBLUE}Frontend:{Colors.ENDC}")
    print(f"  • Application: {Colors.OKCYAN}http://localhost:{PROJECT_CONFIG['frontend']['port']}{Colors.ENDC}")
    print()
    
    print(f"{Colors.OKBLUE}Backend API:{Colors.ENDC}")
    print(f"  • Base URL: {Colors.OKCYAN}http://localhost:{PROJECT_CONFIG['backend']['port']}/api{Colors.ENDC}")
    print(f"  • Health Check: {Colors.OKCYAN}http://localhost:{PROJECT_CONFIG['backend']['port']}/health{Colors.ENDC}")
    print()
    
    print(f"{Colors.OKBLUE}API Endpoints:{Colors.ENDC}")
    endpoints = [
        ('/api/intersections/', 'Get all intersections'),
        ('/api/intersections/county/<county>', 'Get intersections by county'),
        ('/api/intersections/statistics', 'Get statistics'),
        ('/api/traffic/data', 'Get traffic data'),
        ('/api/incidents/', 'Get incident data'),
        ('/api/bluetooth/', 'Get Bluetooth detect data'),
    ]
    for endpoint, description in endpoints:
        print(f"  • {Colors.OKCYAN}{endpoint:<40}{Colors.ENDC} {description}")
    print()

def check_dependencies():
                                                      
    print(f"{Colors.BOLD}{Colors.HEADER}═══════════════════════════════════════════════════════════════════════════════{Colors.ENDC}")
    print(f"{Colors.BOLD}{Colors.OKGREEN}DEPENDENCY CHECK{Colors.ENDC}")
    print(f"{Colors.BOLD}{Colors.HEADER}═══════════════════════════════════════════════════════════════════════════════{Colors.ENDC}\n")
    
                           
    backend_dir = Path(__file__).parent / 'backend'
    backend_requirements = backend_dir / 'requirements.txt'
    root_requirements = Path(__file__).parent / 'requirements.txt'
    if backend_requirements.exists() or root_requirements.exists():
        print(f"{Colors.OKGREEN}✓{Colors.ENDC} Backend requirements.txt found")
    else:
        print(f"{Colors.FAIL}✗{Colors.ENDC} Backend requirements.txt {Colors.FAIL}NOT FOUND{Colors.ENDC}")
    
                             
    frontend_dir = Path(__file__).parent / 'frontend'
    if (frontend_dir / 'package.json').exists():
        print(f"{Colors.OKGREEN}✓{Colors.ENDC} Frontend package.json found")
    else:
        print(f"{Colors.FAIL}✗{Colors.ENDC} Frontend package.json {Colors.FAIL}NOT FOUND{Colors.ENDC}")
    
                      
    geo_files_dir = Path(__file__).parent / 'data' / 'Seminole'
    if geo_files_dir.exists():
        csv_files = list(geo_files_dir.glob('*.csv'))
        print(f"{Colors.OKGREEN}✓{Colors.ENDC} Geo files directory found ({len(csv_files)} CSV files)")
    else:
        print(f"{Colors.FAIL}✗{Colors.ENDC} Geo files directory {Colors.FAIL}NOT FOUND{Colors.ENDC}")
    
    print()

def start_project():
                                        
    print(f"{Colors.BOLD}{Colors.HEADER}═══════════════════════════════════════════════════════════════════════════════{Colors.ENDC}")
    print(f"{Colors.BOLD}{Colors.OKGREEN}STARTING APPLICATION{Colors.ENDC}")
    print(f"{Colors.BOLD}{Colors.HEADER}═══════════════════════════════════════════════════════════════════════════════{Colors.ENDC}\n")
    
    project_root = Path(__file__).parent.absolute()
    backend_dir = project_root / 'backend'
    frontend_dir = project_root / 'frontend'
    
    print(f"{Colors.WARNING}Note: Both services will run in the background.{Colors.ENDC}")
    print(f"{Colors.WARNING}Press Ctrl+C to stop the application.{Colors.ENDC}\n")
    
    processes = []

    backend_port = PROJECT_CONFIG['backend']['port']
    backend_url = f"http://localhost:{backend_port}/health"
    backend_process = None

                   
    print(f"{Colors.OKCYAN}Starting Backend (Flask API)...{Colors.ENDC}")
    backend_ready = False
    if is_port_in_use(backend_port):
        try:
            req = urllib.request.urlopen(backend_url, timeout=2)
            if req.status == 200:
                backend_ready = True
                print(f"{Colors.OKGREEN}✓ Backend is already running: http://localhost:{backend_port}{Colors.ENDC}\n")
        except (urllib.error.URLError, ConnectionRefusedError, OSError):
            print(f"{Colors.FAIL}✗ Port {backend_port} is in use, but the backend health check is not responding.{Colors.ENDC}")
            return False

    if not backend_ready:
        try:
            backend_process = subprocess.Popen(
                [sys.executable, 'main.py'],
                cwd=backend_dir,
                text=True
            )
            processes.append(('Backend', backend_process))
            print(f"{Colors.OKGREEN}✓ Backend process launched (PID: {backend_process.pid}){Colors.ENDC}")
        except Exception as e:
            print(f"{Colors.FAIL}✗ Failed to start backend: {str(e)}{Colors.ENDC}\n")
            return False

    print(f"  Waiting for backend to be ready on port {backend_port}...")
    if not backend_ready:
        for attempt in range(15):
            if backend_process is not None and backend_process.poll() is not None:
                print(f"{Colors.FAIL}✗ Backend process exited with code {backend_process.returncode}{Colors.ENDC}")
                print(f"{Colors.FAIL}  Check the output above for error details.{Colors.ENDC}\n")
                return False
            try:
                req = urllib.request.urlopen(backend_url, timeout=2)
                if req.status == 200:
                    backend_ready = True
                    break
            except (urllib.error.URLError, ConnectionRefusedError, OSError):
                pass
            time.sleep(1)

    if backend_ready:
        print(f"{Colors.OKGREEN}✓ Backend is running: http://localhost:{backend_port}{Colors.ENDC}\n")
    else:
        print(f"{Colors.WARNING}⚠ Backend may still be starting (health check not responding yet){Colors.ENDC}")
        print(f"  URL: http://localhost:{backend_port}\n")

                    
    print(f"{Colors.OKCYAN}Starting Frontend (React App)...{Colors.ENDC}")
    frontend_port = PROJECT_CONFIG['frontend']['port']
    try:
        if is_port_in_use(frontend_port):
            print(f"{Colors.FAIL}✗ Port {frontend_port} is already in use. UI is configured to run only on this port.{Colors.ENDC}")
            if backend_process is not None and backend_process.poll() is None:
                backend_process.terminate()
            return False

        frontend_env = os.environ.copy()
        frontend_env['PORT'] = str(frontend_port)
        frontend_env['REACT_APP_API_BASE_URL'] = f"http://localhost:{backend_port}/api"
        frontend_process = subprocess.Popen(
            ['npm', 'start'],
            cwd=frontend_dir,
            env=frontend_env,
            text=True
        )
        processes.append(('Frontend', frontend_process))
        print(f"{Colors.OKGREEN}✓ Frontend started (PID: {frontend_process.pid}){Colors.ENDC}")
        print(f"  Running on: http://localhost:{frontend_port}\n")
    except Exception as e:
        print(f"{Colors.FAIL}✗ Failed to start frontend: {str(e)}{Colors.ENDC}\n")
        if backend_process is not None and backend_process.poll() is None:
            backend_process.terminate()
        return False

    print(f"{Colors.OKGREEN}{Colors.BOLD}Application is running!{Colors.ENDC}\n")
    print(f"  {Colors.BOLD}Frontend:{Colors.ENDC} http://localhost:{frontend_port}")
    print(f"  {Colors.BOLD}Backend:{Colors.ENDC} http://localhost:{PROJECT_CONFIG['backend']['port']}/api")
    print(f"\n{Colors.WARNING}Waiting for processes... (Press Ctrl+C to stop){Colors.ENDC}\n")

    try:
                                         
        while True:
            for name, proc in processes:
                ret = proc.poll()
                if ret is not None:
                    print(f"{Colors.WARNING}{name} exited with code {ret}{Colors.ENDC}")
            if all(proc.poll() is not None for _, proc in processes):
                break
            time.sleep(1)
    except KeyboardInterrupt:
        print(f"\n{Colors.WARNING}Shutting down application...{Colors.ENDC}")
        for name, proc in processes:
            if proc.poll() is None:
                proc.terminate()
        for name, proc in processes:
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
        print(f"{Colors.OKGREEN}✓ Application stopped gracefully{Colors.ENDC}\n")

    return True

def print_footer():
                          
    print(f"{Colors.BOLD}{Colors.HEADER}═══════════════════════════════════════════════════════════════════════════════{Colors.ENDC}")
    print(f"{Colors.OKBLUE}For more information, visit: INTERSECTION_MAP_INTEGRATION.md{Colors.ENDC}")
    print(f"{Colors.OKBLUE}Documentation: README.md{Colors.ENDC}")
    print(f"{Colors.BOLD}{Colors.HEADER}═══════════════════════════════════════════════════════════════════════════════{Colors.ENDC}\n")

def main():
                          
    try:
        print_header()
        print_features()
        print_project_info()
        
        print_endpoints()
        check_dependencies()

                                    
        print(f"{Colors.BOLD}Auto-starting the application...{Colors.ENDC}\n")
        start_project()

        print_footer()
        
    except KeyboardInterrupt:
        print(f"\n{Colors.WARNING}Application startup interrupted.{Colors.ENDC}\n")
        sys.exit(0)
    except Exception as e:
        print(f"{Colors.FAIL}Error: {str(e)}{Colors.ENDC}\n")
        sys.exit(1)

if __name__ == '__main__':
    main()
