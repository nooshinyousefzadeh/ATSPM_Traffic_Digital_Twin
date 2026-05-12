import React, { useCallback, useEffect, useMemo, useState } from 'react';
import Plot from 'react-plotly.js';
import './AtspmAnalysis.css';

const API_BASE = `${process.env.REACT_APP_API_BASE_URL || 'http://localhost:8001/api'}/atspm`;
const COUNTY = 'SEMINOLE';

const FIGURES = [
  {
    key: 'aog_gor_overlay',
    title: 'AOG vs GOR Overlay',
  },
  {
    key: 'sur_alerts',
    title: 'SUR + Operational Alerts',
  },
  {
    key: 'aog_vs_delay',
    title: 'AOG vs Delay Proxy',
  },
  {
    key: 'split_vs_gor',
    title: 'Split vs GOR',
  },
  {
    key: 'traffic_interruption',
    title: 'Traffic Interruption Score',
  },
  {
    key: 'maxout_alerts',
    title: 'Phase Termination and Max-out Alerts',
  },
  {
    key: 'phase_skip_alerts',
    title: 'Phase Wait Time and Skip Alerts',
  },
];

const PHASE_OPTIONS = [
  { value: '', label: 'All phases' },
  { value: '1', label: '1' },
  { value: '2', label: '2' },
  { value: '3', label: '3' },
  { value: '4', label: '4' },
  { value: '5', label: '5' },
  { value: '6', label: '6' },
  { value: '7', label: '7' },
  { value: '8', label: '8' },
  { value: '2,6', label: '2&6' },
  { value: '4,8', label: '4&8' },
  { value: '1,3,5,7', label: '1&3&5&7' },
];

const formatTimestamp = (value) => {
  if (!value) return '';
  return value.replace('T', ' ') + ':00';
};

const formatMetric = (value, digits = 1) => {
  if (value === null || value === undefined || Number.isNaN(value)) return '—';
  if (typeof value === 'number') return value.toFixed(digits);
  return value;
};

const parsePhases = (value) => {
  if (!value) return [];
  const phases = value
    .split(',')
    .map((part) => Number(part.trim()))
    .filter((num) => Number.isInteger(num) && num >= 1 && num <= 8);
  return Array.from(new Set(phases));
};

const getLosClassName = (los) => `atspm-los atspm-los-${(los || '-').toLowerCase()}`;
const LOS_SORT_RANK = { A: 1, B: 2, C: 3, D: 4, E: 5, F: 6, '-': 99 };

const PERFORMANCE_COLUMNS = [
  { key: 'phase', label: 'Phase' },
  { key: 'aog_pct', label: 'AOG %' },
  { key: 'split_pct', label: 'Split %' },
  { key: 'maxout_intervals', label: 'Max-outs' },
  { key: 'mean_delay_proxy', label: 'Delay (s)' },
  { key: 'gor_total', label: 'GOR (s)' },
  { key: 'sur_total', label: 'SUR (s)' },
  { key: 'los', label: 'LOS' },
];

const RANKING_COLUMNS = [
  { key: 'rank', label: '#' },
  { key: 'signal', label: 'Signal' },
  { key: 'worst_los', label: 'Worst LOS' },
  { key: 'max_sur_ratio', label: 'Max SUR Ratio' },
  { key: 'maxout_rate', label: 'Max-out Rate' },
  { key: 'composite_score', label: 'Score' },
];

const PHASE_DETAIL_COLUMNS = [
  { key: 'phase', label: 'Phase' },
  { key: 'los', label: 'LOS' },
  { key: 'sur_ratio', label: 'SUR Ratio' },
  { key: 'maxout_rate', label: 'Max-out Rate' },
  { key: 'aog_pct', label: 'AOG %' },
  { key: 'split_pct', label: 'Split %' },
  { key: 'maxout_intervals', label: 'Max-outs' },
  { key: 'mean_delay_proxy', label: 'Delay (s)' },
];

const getPerformanceSortValue = (row, key) => {
  if (key === 'los') {
    const los = String(row.los || '-').toUpperCase();
    return LOS_SORT_RANK[los] ?? 99;
  }
  return toNumber(row[key]);
};

const sortRowsByState = (rows, sortState, getValue) => {
  return [...rows].sort((a, b) => {
    const aVal = getValue(a, sortState.key);
    const bVal = getValue(b, sortState.key);
    const aNull = aVal === null || aVal === undefined;
    const bNull = bVal === null || bVal === undefined;
    if (aNull && bNull) return 0;
    if (aNull) return 1;
    if (bNull) return -1;
    if (aVal < bVal) return sortState.direction === 'asc' ? -1 : 1;
    if (aVal > bVal) return sortState.direction === 'asc' ? 1 : -1;
    return 0;
  });
};

const buildPhaseLabel = (analysisResult, phasesInput) => {
  const phases = parsePhases(phasesInput);
  const resolved = phases.length > 0 ? phases : (analysisResult?.phases || []);
  if (!resolved.length) return '';
  return `Selected phases: ${resolved.join(', ')}`;
};

const generateAtspmInterpretation = (figKey, analysisResult, phasesInput) => {
  const stats = analysisResult?.stats || {};
  const phaseLabel = buildPhaseLabel(analysisResult, phasesInput);
  const aogPct = formatMetric(stats.mean_AOG_percent, 1);
  const gorMean = formatMetric(stats.mean_GOR_seconds, 1);
  const surMean = formatMetric(stats.mean_SUR_seconds, 1);
  const delayMean = formatMetric(stats.mean_delay_proxy, 1);
  const splitMean = formatMetric(stats.mean_split_percent, 1);
  const maxouts = formatMetric(stats.maxout_intervals, 0);

  switch (figKey) {
    case 'aog_gor_overlay':
      return `AOG (green arrivals proxy) and GOR trends indicate progression quality; mean AOG is ${aogPct}% with mean GOR ${gorMean}s. ${phaseLabel}`.trim();
    case 'sur_alerts':
      return `SUR highlights demand pressure; mean SUR is ${surMean}s with ${maxouts} max-out intervals over the window. ${phaseLabel}`.trim();
    case 'aog_vs_delay':
      return `Delay vs AOG shows efficiency tradeoffs; mean delay is ${delayMean}s with mean AOG ${aogPct}%. ${phaseLabel}`.trim();
    case 'split_vs_gor':
      return `Split efficiency averages ${splitMean}% while mean GOR is ${gorMean}s; low split/high GOR clusters signal timing imbalance. ${phaseLabel}`.trim();
    case 'traffic_interruption':
      return `Traffic interruption score uses detector occupancy vs volume to flag likely non-signal interruptions (high occupancy with low transitions). Scores near 1.0 suggest a possible blockage/stall. ${phaseLabel}`.trim();
    case 'maxout_alerts':
      return `Hourly max-out monitoring flags threshold exceedances by phase; use legend toggles to isolate selected phase trends and alert markers. ${phaseLabel}`.trim();
    case 'phase_skip_alerts':
      return `Phase skip screening compares phase wait time to dynamic thresholds; legend controls show selected phase traces, thresholds, and skip alerts. ${phaseLabel}`.trim();
    default:
      return phaseLabel;
  }
};

const toNumber = (value) => {
  if (value === null || value === undefined) return null;
  const numeric = Number(value);
  return Number.isNaN(numeric) ? null : numeric;
};

const buildRankingInsights = (rankingResult) => {
  const rows = rankingResult?.ranking || [];
  if (rows.length === 0) return [];

  const worst = rows[0];
  const best = rows[rows.length - 1];
  const losCriticalCount = rows.filter((row) => ['E', 'F'].includes(row.worst_los)).length;
  const avgScore = (
    rows.reduce((sum, row) => sum + (toNumber(row.composite_score) || 0), 0) / rows.length
  ).toFixed(2);

  const maxSurRow = rows.reduce((acc, row) => {
    const value = toNumber(row.max_sur_ratio);
    if (value == null) return acc;
    if (!acc || value > acc.value) return { row, value };
    return acc;
  }, null);

  const maxoutRow = rows.reduce((acc, row) => {
    const value = toNumber(row.maxout_rate);
    if (value == null) return acc;
    if (!acc || value > acc.value) return { row, value };
    return acc;
  }, null);

  const insights = [];
  if (worst) {
    insights.push(
      `${worst.name} (Signal ${worst.signal_id}) is the worst-performing intersection with a score of ${formatMetric(worst.composite_score, 2)}, worst LOS "${worst.worst_los}", and max SUR ratio ${formatMetric(worst.max_sur_ratio, 2)}.`
    );
  }
  if (best && rows.length > 1) {
    insights.push(
      `${best.name} (Signal ${best.signal_id}) performs best in this window with a score of ${formatMetric(best.composite_score, 2)} and LOS "${best.worst_los}".`
    );
  }
  if (losCriticalCount > 0) {
    insights.push(
      `${losCriticalCount} intersection${losCriticalCount === 1 ? '' : 's'} operate at LOS E/F, indicating sustained capacity pressure or split imbalance.`
    );
  }
  if (maxSurRow) {
    insights.push(
      `${maxSurRow.row.name} (Signal ${maxSurRow.row.signal_id}) shows the highest SUR ratio (${formatMetric(maxSurRow.value, 2)}), pointing to near-saturation demand.`
    );
  }
  if (maxoutRow) {
    insights.push(
      `${maxoutRow.row.name} (Signal ${maxoutRow.row.signal_id}) has the highest max-out rate (${formatMetric(maxoutRow.value, 2)}), suggesting frequent split failures.`
    );
  }
  insights.push(
    `Across ${rows.length} intersections, the average composite score is ${avgScore}.`
  );

  return insights;
};

const AtspmAnalysis = ({ selectedIntersection, onRankingResult, onAnalyzeClick }) => {
  const [startTime, setStartTime] = useState('2024-10-17T00:00');
  const [endTime, setEndTime] = useState('2024-10-17T23:00');
  const [phasesInput, setPhasesInput] = useState('');
  const [analysisResult, setAnalysisResult] = useState(null);
  const [rankingResult, setRankingResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [performanceSort, setPerformanceSort] = useState({ key: 'phase', direction: 'asc' });
  const [rankingSort, setRankingSort] = useState({ key: 'rank', direction: 'asc' });
  const [phaseSortBySignal, setPhaseSortBySignal] = useState({});

  const selectedSignal = selectedIntersection?.ATSPM_ID || '';

  useEffect(() => {
    setAnalysisResult(null);
    setRankingResult(null);
    setError(null);
    setPhasesInput('');
    setPerformanceSort({ key: 'phase', direction: 'asc' });
    setRankingSort({ key: 'rank', direction: 'asc' });
    setPhaseSortBySignal({});
    if (onRankingResult) onRankingResult(null);
  }, [selectedIntersection, onRankingResult]);

  const sortedPerformanceRows = useMemo(() => {
    const rows = (analysisResult?.performance_indices || []).filter((row) => {
      const phases = parsePhases(phasesInput);
      return phases.length === 0 || phases.includes(row.phase);
    });

    return sortRowsByState(rows, performanceSort, getPerformanceSortValue);
  }, [analysisResult, phasesInput, performanceSort]);

  const sortedRankingRows = useMemo(() => {
    const rows = rankingResult?.ranking || [];
    const getRankingSortValue = (row, key) => {
      if (key === 'worst_los') return LOS_SORT_RANK[String(row.worst_los || '-').toUpperCase()] ?? 99;
      if (key === 'signal') return `${row.name || ''} ${row.signal_id || ''}`.toLowerCase();
      return toNumber(row[key]);
    };
    return sortRowsByState(rows, rankingSort, getRankingSortValue);
  }, [rankingResult, rankingSort]);

  const onPerformanceSort = (key) => {
    setPerformanceSort((prev) => {
      if (prev.key === key) {
        return { key, direction: prev.direction === 'asc' ? 'desc' : 'asc' };
      }
      return { key, direction: 'asc' };
    });
  };

  const onRankingSort = (key) => {
    setRankingSort((prev) => {
      if (prev.key === key) {
        return { key, direction: prev.direction === 'asc' ? 'desc' : 'asc' };
      }
      return { key, direction: 'asc' };
    });
  };

  const onPhaseSort = (signalId, key) => {
    setPhaseSortBySignal((prev) => {
      const current = prev[signalId] || { key: 'phase', direction: 'asc' };
      if (current.key === key) {
        return {
          ...prev,
          [signalId]: { key, direction: current.direction === 'asc' ? 'desc' : 'asc' },
        };
      }
      return { ...prev, [signalId]: { key, direction: 'asc' } };
    });
  };

  const getSortedPhaseRows = (signalId, rows) => {
    const sortState = phaseSortBySignal[signalId] || { key: 'phase', direction: 'asc' };
    const getPhaseSortValue = (row, key) => {
      if (key === 'los') return LOS_SORT_RANK[String(row.los || '-').toUpperCase()] ?? 99;
      return toNumber(row[key]);
    };
    return sortRowsByState(rows || [], sortState, getPhaseSortValue);
  };

  const runAnalysis = useCallback(async () => {
    if (onAnalyzeClick) onAnalyzeClick();
    setLoading(true);
    setError(null);
    setAnalysisResult(null);
    setRankingResult(null);

    if (startTime && endTime && startTime > endTime) {
      setError('End time must be after start time.');
      setLoading(false);
      return;
    }

    try {
      const startStamp = formatTimestamp(startTime);
      const endStamp = formatTimestamp(endTime);

      if (selectedSignal) {
        const phases = parsePhases(phasesInput);
        const params = new URLSearchParams({
          signal_id: selectedSignal,
        });
        if (phases.length > 0) params.set('phases', phases.join(','));
        if (startStamp) params.set('start_time', startStamp);
        if (endStamp) params.set('end_time', endStamp);

        const res = await fetch(`${API_BASE}/kpi?${params.toString()}`);
        if (!res.ok) {
          const errData = await res.json().catch(() => ({}));
          throw new Error(errData.error || `Server returned ${res.status}`);
        }
        const json = await res.json();
        setAnalysisResult(json);
        if (!json.has_data) {
          setError('No KPI data found for the selected intersection and time window.');
        }
      } else {
        const params = new URLSearchParams({
          county: COUNTY,
          top_k: '20',
        });
        if (startStamp) params.set('start_time', startStamp);
        if (endStamp) params.set('end_time', endStamp);

        const res = await fetch(`${API_BASE}/ranking?${params.toString()}`);
        if (!res.ok) {
          const errData = await res.json().catch(() => ({}));
          throw new Error(errData.error || `Server returned ${res.status}`);
        }
        const json = await res.json();
        setRankingResult(json);
        if (json.has_data && json.ranking && onRankingResult) {
          const losMap = {};
          json.ranking.forEach((row) => {
            losMap[String(row.signal_id)] = {
              kind: 'atspm',
              los: row.worst_los,
              max_sur_ratio: row.max_sur_ratio,
              maxout_rate: row.maxout_rate,
            };
          });
          onRankingResult(losMap);
        } else if (onRankingResult) {
          onRankingResult(null);
        }
        if (!json.has_data) {
          setError('No KPI data found for the selected county/time window.');
        }
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [startTime, endTime, onRankingResult, selectedSignal, phasesInput, onAnalyzeClick]);

  const renderFigure = (figJson, key) => {
    if (!figJson) return null;
    const interpretation = generateAtspmInterpretation(key, analysisResult, phasesInput);
    const fullWidthFigure = key === 'maxout_alerts' || key === 'phase_skip_alerts';
    const isTallFigure = key === 'maxout_alerts' || key === 'phase_skip_alerts';
    return (
      <div className={`atspm-figure-card ${fullWidthFigure ? 'atspm-figure-card--full' : ''}`} key={key}>
        <Plot
          data={figJson.data || []}
          layout={{
            ...(figJson.layout || {}),
            autosize: true,
            margin: { t: 100, b: 60, l: 60, r: 260 },
            legend: {
              ...(figJson.layout?.legend || {}),
              orientation: 'v',
              x: 1.02,
              y: 1,
              xanchor: 'left',
              yanchor: 'top',
            },
          }}
          config={{
            responsive: true,
            displayModeBar: true,
            modeBarButtonsToRemove: ['toImage', 'sendDataToCloud'],
          }}
          useResizeHandler
          style={{ width: '100%', height: isTallFigure ? '620px' : '460px' }}
        />
        {interpretation && (
          <p className="atspm-figure-interpretation">{interpretation}</p>
        )}
      </div>
    );
  };

  return (
    <div className="atspm-analysis-container">
      <div className="atspm-header">
        <h2>Intersection ATSPM Analysis</h2>
        <p className="atspm-subtitle">
          {selectedIntersection
            ? <>Choose a date and time window, then click <strong>Analyze</strong> to monitor traffic operation at the selected intersection.</>
            : <>Choose a date and time window, then click <strong>Analyze</strong> to discover the worst performing intersections.</>
          }
        </p>
      </div>
      <div className="atspm-filter-bar">
        <div className="atspm-filter-group">
          <label htmlFor="atspm-start">Start</label>
          <input
            id="atspm-start"
            type="datetime-local"
            value={startTime}
            onChange={(event) => setStartTime(event.target.value)}
          />
        </div>
        <div className="atspm-filter-group">
          <label htmlFor="atspm-end">End</label>
          <input
            id="atspm-end"
            type="datetime-local"
            value={endTime}
            onChange={(event) => setEndTime(event.target.value)}
          />
        </div>
        {selectedIntersection && (
          <div className="atspm-filter-group">
            <label htmlFor="atspm-phases">Phases</label>
            <select
              id="atspm-phases"
              value={phasesInput}
              onChange={(event) => setPhasesInput(event.target.value)}
            >
              {PHASE_OPTIONS.map((option) => (
                <option key={option.value || 'all'} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </div>
        )}
        <div className="atspm-filter-group atspm-filter-btn-group">
          <button
            className="atspm-analyze-btn"
            onClick={runAnalysis}
            disabled={loading}
          >
            {loading ? 'Analyzing...' : 'Analyze'}
          </button>
        </div>
      </div>

      {loading && (
        <div className="atspm-loading">
          <div className="atspm-spinner"></div>
          <p>Running ATSPM KPI analysis...</p>
        </div>
      )}

      {error && !loading && (
        <div className="atspm-error">
          <strong>Note:</strong> {error}
        </div>
      )}

      {rankingResult && rankingResult.has_data && !loading && (
        <div className="atspm-results">
          <div className="atspm-insights-card">
            <h4>Ranking intersections from worst to best (auto-generated)</h4>
            <p className="atspm-ranking-note">
              {rankingResult.count} intersections evaluated using SUR ratio and max-out frequency (higher score = worse performance).
            </p>
            <ul>
              {buildRankingInsights(rankingResult).map((text, index) => (
                <li key={index}>{text}</li>
              ))}
            </ul>
          </div>

          <div className="atspm-spi-card">
            <h4>Top {rankingResult.count} Intersections</h4>
            <table className="atspm-ranking-table">
              <thead>
                <tr>
                  {RANKING_COLUMNS.map((col) => {
                    const active = rankingSort.key === col.key;
                    const indicator = active
                      ? (rankingSort.direction === 'asc' ? '▲' : '▼')
                      : '↕';
                    return (
                      <th key={col.key} className={active ? 'atspm-sort-active' : ''}>
                        <button
                          type="button"
                          className="atspm-sortable-header"
                          onClick={() => onRankingSort(col.key)}
                          aria-label={`Sort by ${col.label}`}
                        >
                          <span className="atspm-sort-label">{col.label}</span>
                          <span className="atspm-sort-indicator" aria-hidden="true">{indicator}</span>
                        </button>
                      </th>
                    );
                  })}
                </tr>
              </thead>
              <tbody>
                {sortedRankingRows.map((row) => (
                  <tr key={row.signal_id}>
                    <td>{row.rank}</td>
                    <td>{row.signal_id}</td>
                    <td>
                      <span className={getLosClassName(row.worst_los)}>{row.worst_los || '—'}</span>
                    </td>
                    <td>{formatMetric(row.max_sur_ratio, 2)}</td>
                    <td>{formatMetric(row.maxout_rate, 2)}</td>
                    <td><strong className="atspm-score-value">{formatMetric(row.composite_score, 2)}</strong></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {rankingResult.ranking.map((row) => (
            <div className="atspm-spi-card" key={`phase-${row.signal_id}`}>
              <h4>{row.name} ({row.signal_id}) – LOS by Phase (1-8)</h4>
              <table className="atspm-spi-table">
                <thead>
                  <tr>
                    {PHASE_DETAIL_COLUMNS.map((col) => {
                      const sortState = phaseSortBySignal[row.signal_id] || { key: 'phase', direction: 'asc' };
                      const active = sortState.key === col.key;
                      const indicator = active
                        ? (sortState.direction === 'asc' ? '▲' : '▼')
                        : '↕';
                      return (
                        <th key={`${row.signal_id}-${col.key}`} className={active ? 'atspm-sort-active' : ''}>
                          <button
                            type="button"
                            className="atspm-sortable-header"
                            onClick={() => onPhaseSort(row.signal_id, col.key)}
                            aria-label={`Sort by ${col.label}`}
                          >
                            <span className="atspm-sort-label">{col.label}</span>
                            <span className="atspm-sort-indicator" aria-hidden="true">{indicator}</span>
                          </button>
                        </th>
                      );
                    })}
                  </tr>
                </thead>
                <tbody>
                  {getSortedPhaseRows(row.signal_id, row.phases).map((phaseRow) => (
                    <tr key={`${row.signal_id}-${phaseRow.phase}`}>
                      <td>{phaseRow.phase}</td>
                      <td><span className={getLosClassName(phaseRow.los)}>{phaseRow.los || '—'}</span></td>
                      <td>{formatMetric(phaseRow.sur_ratio, 2)}</td>
                      <td>{formatMetric(phaseRow.maxout_rate, 2)}</td>
                      <td>{formatMetric(phaseRow.aog_pct, 1)}</td>
                      <td>{formatMetric(phaseRow.split_pct, 1)}</td>
                      <td>{formatMetric(phaseRow.maxout_intervals, 0)}</td>
                      <td>{formatMetric(phaseRow.mean_delay_proxy, 1)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ))}
        </div>
      )}

      {analysisResult && analysisResult.has_data && !loading && (
        <div className="atspm-results">
          <div className="atspm-stats-grid">
            <div className="atspm-stat">
              <span>Mean AOG %</span>
              <strong>{formatMetric(analysisResult.stats?.mean_AOG_percent, 1)}</strong>
            </div>
            <div className="atspm-stat">
              <span>Mean GOR (s)</span>
              <strong>{formatMetric(analysisResult.stats?.mean_GOR_seconds, 1)}</strong>
            </div>
            <div className="atspm-stat">
              <span>Mean SUR (s)</span>
              <strong>{formatMetric(analysisResult.stats?.mean_SUR_seconds, 1)}</strong>
            </div>
            <div className="atspm-stat">
              <span>Max-out Intervals</span>
              <strong>{formatMetric(analysisResult.stats?.maxout_intervals, 0)}</strong>
            </div>
            <div className="atspm-stat">
              <span>Mean Delay (s)</span>
              <strong>{formatMetric(analysisResult.stats?.mean_delay_proxy, 1)}</strong>
            </div>
            <div className="atspm-stat">
              <span>Mean Split %</span>
              <strong>{formatMetric(analysisResult.stats?.mean_split_percent, 1)}</strong>
            </div>
          </div>

          {analysisResult.insights && analysisResult.insights.length > 0 && (
            <div className="atspm-insights-card">
              <h4>Insights (auto-generated)</h4>
              <ul>
                {analysisResult.insights.map((text, index) => (
                  <li key={index}>{text}</li>
                ))}
              </ul>
            </div>
          )}

          {analysisResult.performance_indices && analysisResult.performance_indices.length > 0 && (
            <div className="atspm-spi-card">
              <h4>Performance Indices</h4>
              <table className="atspm-spi-table">
                <thead>
                  <tr>
                    {PERFORMANCE_COLUMNS.map((col) => {
                      const active = performanceSort.key === col.key;
                      const indicator = active
                        ? (performanceSort.direction === 'asc' ? '▲' : '▼')
                        : '↕';
                      return (
                        <th key={col.key} className={active ? 'atspm-sort-active' : ''}>
                          <button
                            type="button"
                            className="atspm-sortable-header"
                            onClick={() => onPerformanceSort(col.key)}
                            aria-label={`Sort by ${col.label}`}
                          >
                            <span className="atspm-sort-label">{col.label}</span>
                            <span className="atspm-sort-indicator" aria-hidden="true">{indicator}</span>
                          </button>
                        </th>
                      );
                    })}
                  </tr>
                </thead>
                <tbody>
                  {sortedPerformanceRows.map((row) => (
                    <tr key={`phase-${row.phase}`}>
                      <td>{row.phase}</td>
                      <td>{formatMetric(row.aog_pct, 1)}</td>
                      <td>{formatMetric(row.split_pct, 1)}</td>
                      <td>{formatMetric(row.maxout_intervals, 0)}</td>
                      <td>{formatMetric(row.mean_delay_proxy, 1)}</td>
                      <td>{formatMetric(row.gor_total, 1)}</td>
                      <td>{formatMetric(row.sur_total, 1)}</td>
                      <td><span className={getLosClassName(row.los)}>{row.los || '—'}</span></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          <div className="atspm-figure-grid">
            {FIGURES.map((fig) => renderFigure(analysisResult.figures?.[fig.key], fig.key))}
          </div>
        </div>
      )}
    </div>
  );
};

export default AtspmAnalysis;
