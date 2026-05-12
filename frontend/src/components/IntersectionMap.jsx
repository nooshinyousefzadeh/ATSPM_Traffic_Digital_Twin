import React, { useState, useEffect, useMemo } from 'react';
import Plot from 'react-plotly.js';
import './IntersectionMap.css';

const COUNTY = 'SEMINOLE';
const API_BASE = process.env.REACT_APP_API_BASE_URL || 'http://localhost:8001/api';


const LOS_COLORS = {
  A: '#fde2df', 
  B: '#fcb8b2',
  C: '#fa8b86',
  D: '#f45c57',
  E: '#e53935',
  F: '#b71c1c', 
};

const IntersectionMap = ({ selectedIntersection, onIntersectionChange, rankingLosData }) => {
  const [intersections, setIntersections] = useState([]);
  const [statistics, setStatistics] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  
  useEffect(() => {
    const fetchIntersections = async () => {
      try {
        setLoading(true);

        const endpoint = `${API_BASE}/intersections/county/${COUNTY}`;

        const response = await fetch(endpoint);
        if (!response.ok) {
          throw new Error(`Failed to fetch intersections: ${response.statusText}`);
        }

        const data = await response.json();
        setIntersections(data.data || []);

        
        const statsEndpoint = `${API_BASE}/intersections/statistics/${COUNTY}`;

        const statsResponse = await fetch(statsEndpoint);
        if (statsResponse.ok) {
          const statsData = await statsResponse.json();
          setStatistics(statsData);
        }

        setError(null);
      } catch (err) {
        setError(err.message);
        console.error('Error fetching intersections:', err);
      } finally {
        setLoading(false);
      }
    };

    fetchIntersections();
  }, []);

  
  const sortedIntersections = useMemo(() => {
    return [...intersections].sort((a, b) => a.name.localeCompare(b.name));
  }, [intersections]);

  
  const countyColor = '#1976d2';

  const { plotData, plotLayout } = useMemo(() => {
    
    
    
    const defaultLayout = {
      mapbox: {
        style: 'open-street-map',
        center: { lat: 28.55, lon: -81.38 },
        zoom: 10,
      },
      margin: { t: 0, b: 0, l: 0, r: 0 },
      showlegend: false,
      height: 600,
      autosize: true,
    };

    
    
    const emptyTrace = {
      type: 'scattermapbox',
      lat: [],
      lon: [],
      mode: 'markers',
      marker: { size: 8 },
      showlegend: false,
    };

    if (intersections.length === 0 || !statistics) {
      return { plotData: [emptyTrace], plotLayout: defaultLayout };
    }

    
    const traces = [emptyTrace];

    const selName = selectedIntersection?.name || null;
    const hasRanking = rankingLosData && Object.keys(rankingLosData).length > 0;
    const hasAtspmRanking = hasRanking
      ? Object.values(rankingLosData).some((entry) => entry && entry.kind === 'atspm')
      : false;

    if (selName) {
      
      const selected = intersections.filter(i => i.name === selName);
      const others = intersections.filter(i => i.name !== selName);

      if (others.length > 0) {
        traces.push({
          type: 'scattermapbox',
          lat: others.map(i => i.latitude),
          lon: others.map(i => i.longitude),
          text: others.map(i => i.name),
          customdata: others.map(i => [i.county, i.latitude.toFixed(4), i.longitude.toFixed(4)]),
          hovertemplate:
            '<b>%{text}</b><br>County: %{customdata[0]}<br>Lat: %{customdata[1]}<br>Lon: %{customdata[2]}<extra></extra>',
          mode: 'markers',
          marker: {
            size: 8,
            color: countyColor,
            opacity: 0.3,
          },
          name: 'Seminole Intersections',
        });
      }

      if (selected.length > 0) {
        traces.push({
          type: 'scattermapbox',
          lat: selected.map(i => i.latitude),
          lon: selected.map(i => i.longitude),
          text: selected.map(i => i.name),
          customdata: selected.map(i => [i.county, i.latitude.toFixed(4), i.longitude.toFixed(4)]),
          hovertemplate:
            '<b>%{text}</b><br>County: %{customdata[0]}<br>Lat: %{customdata[1]}<br>Lon: %{customdata[2]}<extra></extra>',
          mode: 'markers',
          marker: {
            size: 18,
            color: countyColor,
            opacity: 1,
            line: { color: '#0d47a1', width: 3 },
          },
          name: 'Selected',
        });
      }
    } else if (hasRanking) {
      
      const withTraj = intersections.filter(i => rankingLosData[String(i.ATSPM_ID)]);
      const withoutTraj = intersections.filter(i => !rankingLosData[String(i.ATSPM_ID)]);

      
      if (withoutTraj.length > 0) {
        traces.push({
          type: 'scattermapbox',
          lat: withoutTraj.map(i => i.latitude),
          lon: withoutTraj.map(i => i.longitude),
          text: withoutTraj.map(i => i.name),
          customdata: withoutTraj.map(i => [i.county, i.latitude.toFixed(4), i.longitude.toFixed(4)]),
          hovertemplate:
            '<b>%{text}</b><br>County: %{customdata[0]}<br>No data available<br>Lat: %{customdata[1]}<br>Lon: %{customdata[2]}<extra></extra>',
          mode: 'markers',
          marker: { size: 8, color: countyColor, opacity: 0.5 },
          name: 'No data available',
          showlegend: true,
        });
      }

      
      const losBuckets = {};
      withTraj.forEach(i => {
        const info = rankingLosData[String(i.ATSPM_ID)] || {};
        const los = info.los || '?';
        if (!losBuckets[los]) losBuckets[los] = [];
        losBuckets[los].push(i);
      });

      ['A', 'B', 'C', 'D', 'E', 'F'].forEach(grade => {
        const bucket = losBuckets[grade];
        if (!bucket || bucket.length === 0) return;
        const hoverTemplate = hasAtspmRanking
          ? '<b>%{text}</b><br>County: %{customdata[0]}<br>LOS: %{customdata[3]}' +
            '<br>Lat: %{customdata[1]}<br>Lon: %{customdata[2]}' +
            '<br>Max SUR Ratio: %{customdata[4]}<br>Max-out Rate: %{customdata[5]}<extra></extra>'
          : '<b>%{text}</b><br>County: %{customdata[0]}<br>LOS: %{customdata[3]}' +
            '<br>Lat: %{customdata[1]}<br>Lon: %{customdata[2]}' +
            '<br>Max Med TT: %{customdata[4]}s<br>Max Queue: %{customdata[5]}%<br>Hard Brakes: %{customdata[6]}<extra></extra>';
        traces.push({
          type: 'scattermapbox',
          lat: bucket.map(i => i.latitude),
          lon: bucket.map(i => i.longitude),
          text: bucket.map(i => i.name),
          customdata: bucket.map(i => {
            const info = rankingLosData[String(i.ATSPM_ID)] || {};
            if (hasAtspmRanking) {
              return [
                i.county,
                i.latitude.toFixed(4),
                i.longitude.toFixed(4),
                grade,
                info.max_sur_ratio != null ? info.max_sur_ratio : '—',
                info.maxout_rate != null ? info.maxout_rate : '—',
              ];
            }
            return [
              i.county,
              i.latitude.toFixed(4),
              i.longitude.toFixed(4),
              grade,
              info.max_median_tt != null ? info.max_median_tt : '—',
              info.max_pct_queued != null ? info.max_pct_queued : '—',
              info.hard_brakes != null ? info.hard_brakes : '—',
            ];
          }),
          hovertemplate: hoverTemplate,
          mode: 'markers',
          marker: { size: 14, color: LOS_COLORS[grade] || '#999', opacity: 1, symbol: 'circle' },
          name: `LOS ${grade}`,
          showlegend: true,
        });
      });
    } else {
      
      traces.push({
        type: 'scattermapbox',
        lat: intersections.map(i => i.latitude),
        lon: intersections.map(i => i.longitude),
        text: intersections.map(i => i.name),
        customdata: intersections.map(i => [i.county, i.latitude.toFixed(4), i.longitude.toFixed(4)]),
        hovertemplate:
          '<b>%{text}</b><br>County: %{customdata[0]}<br>Lat: %{customdata[1]}<br>Lon: %{customdata[2]}<extra></extra>',
        mode: 'markers',
        marker: {
          size: 10,
          color: countyColor,
          opacity: 0.85,
        },
        name: 'Seminole Intersections',
      });
    }

    
    let centerLat = statistics.map_center.latitude;
    let centerLon = statistics.map_center.longitude;
    let zoom = 11;

    if (selName) {
      const sel = intersections.find(i => i.name === selName);
      if (sel) {
        centerLat = sel.latitude;
        centerLon = sel.longitude;
        zoom = 15;
      }
    }

    const showLegend = hasRanking || Boolean(selName);

    const layout = {
      mapbox: {
        style: 'open-street-map',
        center: { lat: centerLat, lon: centerLon },
        zoom: zoom,
      },
      margin: showLegend ? { t: 0, b: 80, l: 0, r: 0 } : { t: 0, b: 0, l: 0, r: 0 },
      showlegend: showLegend,
      legend: showLegend
        ? {
            bgcolor: 'rgba(255,255,255,0.95)',
            font: { size: 12, color: '#0f172a' },
            bordercolor: '#ffffff',
            borderwidth: 0,
            yanchor: 'top',
            y: -0.06,
            xanchor: 'left',
            x: 0,
          }
        : undefined,
      height: 600,
      autosize: true,
      datarevision: Date.now(), 
    };

    return { plotData: traces, plotLayout: layout };
  }, [intersections, statistics, selectedIntersection, rankingLosData]);

  
  const handleMapClick = (eventData) => {
    if (!eventData || !eventData.points || eventData.points.length === 0) return;
    const pt = eventData.points[0];
    const clickedName = pt.text;
    if (!clickedName) return;
    const match = intersections.find(i => i.name === clickedName);
    if (match) {
      onIntersectionChange({ name: match.name, ATSPM_ID: match.ATSPM_ID });
    }
  };

  return (
    <div className="intersection-map-container">
      {loading && (
        <div className="loading-spinner" style={{ padding: '20px', textAlign: 'center' }}>
          <p>Loading intersections...</p>
          <div className="spinner"></div>
        </div>
      )}

      {error && !loading && (
        <div className="error-message" style={{ margin: '20px auto' }}>
          <strong>Warning: Error</strong>
          <p>{error}</p>
          <small>Make sure the backend API is running on the configured backend port.</small>
        </div>
      )}

      <div className="map-header">
        <h2>
          Intersections Map
        </h2>
        {statistics && (
          <div className="map-statistics">
            <span className="stat-item">
              <strong>{statistics.total_intersections}</strong> Intersections
            </span>
            <span className="stat-item">
              <small>
                Lat: {statistics.coverage_area.latitude_min.toFixed(4)} to{' '}
                {statistics.coverage_area.latitude_max.toFixed(4)}
              </small>
            </span>
            <span className="stat-item">
              <small>
                Lon: {statistics.coverage_area.longitude_min.toFixed(4)} to{' '}
                {statistics.coverage_area.longitude_max.toFixed(4)}
              </small>
            </span>
          </div>
        )}
      </div>

      <div className="filter-bar">
        <div className="intersection-selector">
          <label htmlFor="intersection-select">Intersection: </label>
          <select
            id="intersection-select"
            value={selectedIntersection?.name || ''}
            onChange={(e) => {
              const val = e.target.value;
              if (!val) {
                onIntersectionChange(null);
              } else {
                const match = intersections.find(i => i.name === val);
                if (match) onIntersectionChange({ name: match.name, ATSPM_ID: match.ATSPM_ID });
              }
            }}
          >
            <option value="">All Intersections ({intersections.length})</option>
            {sortedIntersections.map((intersection) => (
              <option key={intersection.name} value={intersection.name}>
                {intersection.name} ({intersection.ATSPM_ID})
              </option>
            ))}
          </select>
        </div>
      </div>

      <div className="plotly-map-wrapper">
        <Plot
          data={plotData}
          layout={plotLayout}
          config={{
            scrollZoom: true,
            displayModeBar: true,
            responsive: true,
            modeBarButtonsToRemove: ['toImage', 'sendDataToCloud'],
          }}
          useResizeHandler={true}
          style={{ width: '100%', height: '600px' }}
          onClick={handleMapClick}
        />
      </div>
    </div>
  );
};

export default IntersectionMap;
