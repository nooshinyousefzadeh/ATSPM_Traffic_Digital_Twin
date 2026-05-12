from flask import Blueprint, request, jsonify

from ..services.intersection_service import IntersectionService

intersection_bp = Blueprint('intersection', __name__, url_prefix='/api/intersections')

                                        
try:
    intersection_service = IntersectionService()
except Exception as e:
    print(f"WARNING: Failed to initialize IntersectionService: {str(e)}")
    intersection_service = None


@intersection_bp.route('/', methods=['GET'], strict_slashes=False)
def get_all_intersections():
                                               
    if intersection_service is None or intersection_service.intersections is None or intersection_service.intersections.empty:
        return jsonify({
            'error': 'Intersection service not initialized. Make sure CSV files exist in data/Seminole directory',
            'status': 'service_error'
        }), 503
    
    skip = request.args.get('skip', 0, type=int)
    limit = request.args.get('limit', 100, type=int)
    data = intersection_service.get_all_intersections(skip=skip, limit=limit)
    return jsonify({
        'data': data,
        'count': len(data),
        'skip': skip,
        'limit': limit
    })


@intersection_bp.route('/county/<county>', methods=['GET'], strict_slashes=False)
def get_intersections_by_county(county: str):
                                                 
    data = intersection_service.get_intersections_by_county(county)
    if not data:
        return jsonify({
            'error': f'No intersections found for county: {county}',
            'county': county
        }), 404
    return jsonify({
        'data': data,
        'count': len(data),
        'county': county
    })


@intersection_bp.route('/name/<name>', methods=['GET'], strict_slashes=False)
def get_intersection_by_name(name: str):
                                             
    data = intersection_service.get_intersection_by_name(name)
    if not data:
        return jsonify({
            'error': f'Intersection not found: {name}',
            'name': name
        }), 404
    return jsonify(data)


@intersection_bp.route('/counties', methods=['GET'], strict_slashes=False)
def get_counties():
                                  
    counties = intersection_service.get_counties()
    return jsonify({
        'counties': counties,
        'count': len(counties)
    })


@intersection_bp.route('/statistics', methods=['GET'], strict_slashes=False)
def get_statistics():
                                                
    stats = intersection_service.get_statistics()
    return jsonify(stats)


@intersection_bp.route('/statistics/<county>', methods=['GET'], strict_slashes=False)
def get_county_statistics(county: str):
                                              
    stats = intersection_service.get_county_statistics(county)
    if 'error' in stats:
        return jsonify(stats), 404
    return jsonify(stats)
