import pandas as pd
import os
from typing import List, Dict, Optional
from pathlib import Path


REQUIRED_INTERSECTION_COLUMNS = {"name", "ATSPM_ID", "latitude", "longitude", "county"}


def _resolve_geo_data_dir() -> Path:
    here = Path(__file__).resolve()
                                                        
    app_dir = here.parents[1]               
    candidate = app_dir / "data" / "Seminole"
    if candidate.exists():
        return candidate

                                                                                  
    for base in here.parents:
        legacy = base / "data" / "Seminole"
        if legacy.exists():
            return legacy

                                                                 
    return candidate


def _pick_intersection_csv(geo_data_dir: Path) -> Path:
    csv_files = sorted(geo_data_dir.glob("*.csv"))
    if not csv_files:
        raise FileNotFoundError(f"No CSV files found in {geo_data_dir}")

    preferred = geo_data_dir / "MAPPINGS_DET_INFO_OCT_2022.csv"
    if preferred.exists():
        return preferred

    for csv_file in csv_files:
        try:
            cols = set(pd.read_csv(csv_file, nrows=0).columns)
        except Exception:
            continue
        if REQUIRED_INTERSECTION_COLUMNS.issubset(cols):
            return csv_file

    raise FileNotFoundError(
        f"No CSV with required columns {sorted(REQUIRED_INTERSECTION_COLUMNS)} found in {geo_data_dir}"
    )


class IntersectionService:
                                                  

    def __init__(self):
                                                           
        self.geo_data_dir = _resolve_geo_data_dir()
        self.df = None
        self.intersections = None
        self._load_data()

    def _load_data(self):
                                                         
        try:
            csv_file = _pick_intersection_csv(self.geo_data_dir)
            self.df = pd.read_csv(csv_file)

                                                                    
            self.intersections = (
                self.df.groupby('name')
                .agg({
                    'ATSPM_ID': 'first',
                    'latitude': 'mean',
                    'longitude': 'mean',
                    'county': 'first'
                })
                .reset_index()
                .rename(columns={'latitude': 'center_lat', 'longitude': 'center_lon'})
            )
        except Exception as e:
            print(f"Error loading intersection data: {str(e)}")
            self.intersections = pd.DataFrame()

    @staticmethod
    def _intersection_to_dict(row) -> Dict:
                                                    
        return {
            'name': row['name'],
            'ATSPM_ID': str(row['ATSPM_ID']),
            'county': row['county'],
            'latitude': float(row['center_lat']),
            'longitude': float(row['center_lon'])
        }

    def get_all_intersections(self, skip: int = 0, limit: int = 100) -> List[Dict]:
                                   
        if self.intersections.empty:
            return []
        
        data = self.intersections.iloc[skip:skip+limit]
        return [self._intersection_to_dict(row) for _, row in data.iterrows()]

    def get_intersections_by_county(self, county: str) -> List[Dict]:
                                                     
        if self.intersections.empty:
            return []
        
        filtered = self.intersections[self.intersections['county'] == county.upper()]
        return [self._intersection_to_dict(row) for _, row in filtered.iterrows()]

    def get_intersection_by_name(self, name: str) -> Optional[Dict]:
                                                 
        if self.intersections.empty:
            return None
        
        filtered = self.intersections[self.intersections['name'] == name]
        if filtered.empty:
            return None
        
        return self._intersection_to_dict(filtered.iloc[0])

    def get_counties(self) -> List[str]:
                                         
        if self.intersections.empty:
            return []
        
        return sorted(self.intersections['county'].unique().tolist())

    def get_statistics(self) -> Dict:
                                                
        if self.intersections.empty:
            return {
                'total_intersections': 0,
                'counties_covered': 0,
                'coverage_area': {}
            }
        
        return {
            'total_intersections': len(self.intersections),
            'counties_covered': self.intersections['county'].nunique(),
            'coverage_area': {
                'latitude_min': float(self.intersections['center_lat'].min()),
                'latitude_max': float(self.intersections['center_lat'].max()),
                'longitude_min': float(self.intersections['center_lon'].min()),
                'longitude_max': float(self.intersections['center_lon'].max()),
            },
            'map_center': {
                'latitude': float(self.intersections['center_lat'].mean()),
                'longitude': float(self.intersections['center_lon'].mean())
            }
        }

    def get_county_statistics(self, county: str) -> Dict:
                                                  
        if self.intersections.empty:
            return {}
        
        county_data = self.intersections[self.intersections['county'] == county.upper()]
        if county_data.empty:
            return {'error': f'County {county} not found'}
        
        return {
            'county': county.upper(),
            'total_intersections': len(county_data),
            'coverage_area': {
                'latitude_min': float(county_data['center_lat'].min()),
                'latitude_max': float(county_data['center_lat'].max()),
                'longitude_min': float(county_data['center_lon'].min()),
                'longitude_max': float(county_data['center_lon'].max()),
            },
            'map_center': {
                'latitude': float(county_data['center_lat'].mean()),
                'longitude': float(county_data['center_lon'].mean())
            }
        }
