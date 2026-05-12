from __future__ import annotations

from datetime import timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import json as _json

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import sqlite3


THEME = "plotly_white"
PRIMARY = "#1f77b4"
PHASE_COLORS = [
    "#ff7f00",
    "#1f77b4",
    "#2ca02c",
    "#d62728",
    "#9467bd",
    "#8c564b",
    "#17becf",
    "#bcbd22",
]


def _resolve_seminole_dir() -> Path:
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


SEMINOLE_DIR = _resolve_seminole_dir()
MAPPINGS_CSV = SEMINOLE_DIR / "MAPPINGS_DET_INFO_OCT_2022.csv"
ATSPM_DB = SEMINOLE_DIR / "atspm.db"
ATSPM_INTERMEDIATE_DB = SEMINOLE_DIR / "atspm_moes.db"
COUNTY_SIGNAL_LIMIT = {"1470", "1475", "1478", "1670"}


def _fig_to_json(fig) -> dict:
    return _json.loads(fig.to_json())


def _sanitize(obj):
    if isinstance(obj, dict):
        return {k: _sanitize(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_sanitize(v) for v in obj]
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating,)):
        return float(obj)
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    if isinstance(obj, float) and (np.isnan(obj) or np.isinf(obj)):
        return None
    return obj


def get_signal_phases(signal_id: str) -> List[int]:
    if not MAPPINGS_CSV.exists():
        return []
    df = pd.read_csv(MAPPINGS_CSV)
    if "ATSPM_ID" not in df.columns or "phase" not in df.columns:
        return []
    subset = df[df["ATSPM_ID"].astype(str) == str(signal_id)]
    phases = (
        pd.to_numeric(subset["phase"], errors="coerce")
        .dropna()
        .astype(int)
        .tolist()
    )
    return sorted({p for p in phases if p > 0})


def _parse_ts(value):
    if pd.isna(value):
        return pd.NaT
    if isinstance(value, (int, float, np.integer, np.floating)) and value == 0:
        return pd.NaT

    s = str(value).strip()
    if s in {"", "0", "0.0", "None", "nan", "NaT"}:
        return pd.NaT

    for fmt in (
        "%m-%d-%Y %H:%M:%S.%f",
        "%Y-%m-%d %H:%M:%S.%f",
        "%m-%d-%Y %H:%M:%S",
        "%Y-%m-%d %H:%M:%S",
    ):
        try:
            return pd.to_datetime(s, format=fmt)
        except (ValueError, TypeError):
            continue

    return pd.to_datetime(s, errors="coerce")


def _to_sql_ts(ts: pd.Timestamp) -> str:
    return pd.to_datetime(ts).strftime("%Y-%m-%d %H:%M:%S")


def _load_events_for_signal(
    signal_id: str,
    start_time: Optional[str],
    end_time: Optional[str],
) -> pd.DataFrame:
    if not ATSPM_DB.exists():
        return pd.DataFrame()

    conn = sqlite3.connect(str(ATSPM_DB))
    try:
        df = pd.read_sql_query(
            "SELECT SignalID, Timestamp, EventCode, EventParam FROM traffic_logs WHERE SignalID = ?",
            conn,
            params=(str(signal_id),),
        )
    finally:
        conn.close()

    if df.empty:
        return df

    df["Timestamp"] = df["Timestamp"].apply(_parse_ts)
    df = df.dropna(subset=["Timestamp"]).sort_values("Timestamp")

    if start_time:
        start_dt = pd.to_datetime(start_time, errors="coerce")
        if pd.notna(start_dt):
            df = df[df["Timestamp"] >= start_dt]
    if end_time:
        end_dt = pd.to_datetime(end_time, errors="coerce")
        if pd.notna(end_dt):
            df = df[df["Timestamp"] <= end_dt]

    return df


def _intermediate_db_is_stale() -> bool:
    if not ATSPM_INTERMEDIATE_DB.exists():
        return True
    try:
        inter_mtime = ATSPM_INTERMEDIATE_DB.stat().st_mtime
    except OSError:
        return True

    source_files = [ATSPM_DB, MAPPINGS_CSV]
    for src in source_files:
        if src.exists() and src.stat().st_mtime > inter_mtime:
            return True

                                                           
    try:
        conn = sqlite3.connect(str(ATSPM_INTERMEDIATE_DB))
        cur = conn.cursor()
        cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='moe_intervals'")
        has_table = cur.fetchone() is not None
        if not has_table:
            conn.close()
            return True
        cur.execute("SELECT COUNT(*) FROM moe_intervals")
        row_count = int(cur.fetchone()[0])
        conn.close()
        if row_count == 0:
            return True
    except Exception:
        return True

    return False


def _prepare_intermediate_rows(df: pd.DataFrame, signal_id: str) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame()

    work = df.copy()
    work["System_time"] = pd.to_datetime(work.get("System_time"), errors="coerce")
    work = work.dropna(subset=["System_time"])
    if work.empty:
        return pd.DataFrame()

    def _num_series(col_name: str) -> pd.Series:
        if col_name in work.columns:
            return pd.to_numeric(work[col_name], errors="coerce").fillna(0)
        return pd.Series(0, index=work.index, dtype=float)

    frames = []
    for phase in range(1, 9):
        row = pd.DataFrame({
            "SignalID": str(signal_id),
            "System_time": work["System_time"].dt.floor("s"),
            "phase": phase,
            "AOG": _num_series(f"AOG_{phase}"),
            "AOR": _num_series(f"AOR_{phase}"),
            "GOR": _num_series(f"GOR_{phase}"),
            "SUR": _num_series(f"SUR_{phase}"),
            "GT": _num_series(f"GT_{phase}"),
            "RT": _num_series(f"RT_{phase}"),
            "M": _num_series(f"M_{phase}").astype(int),
        })
        frames.append(row)

    out = pd.concat(frames, ignore_index=True)
    out["System_time"] = out["System_time"].dt.strftime("%Y-%m-%d %H:%M:%S")
    return out


def build_intermediate_db(force_rebuild: bool = False) -> Dict[str, object]:
    if not ATSPM_DB.exists():
        return {"ok": False, "reason": f"Source database not found: {ATSPM_DB}"}

    if not force_rebuild and not _intermediate_db_is_stale():
        return {"ok": True, "rebuilt": False, "path": str(ATSPM_INTERMEDIATE_DB)}

    signal_ids = _get_available_signal_ids_raw()
    if not signal_ids:
        return {
            "ok": False,
            "reason": "No SignalID values found in source traffic_logs table.",
        }
    ATSPM_INTERMEDIATE_DB.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(ATSPM_INTERMEDIATE_DB))
    try:
        cur = conn.cursor()
        cur.execute("DROP TABLE IF EXISTS moe_intervals")
        cur.execute(
            """
            CREATE TABLE moe_intervals (
                SignalID TEXT NOT NULL,
                System_time TEXT NOT NULL,
                phase INTEGER NOT NULL,
                AOG REAL NOT NULL,
                AOR REAL NOT NULL,
                GOR REAL NOT NULL,
                SUR REAL NOT NULL,
                GT REAL NOT NULL,
                RT REAL NOT NULL,
                M INTEGER NOT NULL
            )
            """
        )

        inserted_rows = 0
        for sid in signal_ids:
            try:
                events = _load_events_for_signal(sid, start_time=None, end_time=None)
                if events.empty:
                    continue
                moe_wide = _build_moe_df(events)
                long_rows = _prepare_intermediate_rows(moe_wide, sid)
                if long_rows.empty:
                    continue
                long_rows.to_sql("moe_intervals", conn, if_exists="append", index=False)
                inserted_rows += len(long_rows)
            except Exception:
                                                                                         
                continue

        cur.execute("CREATE INDEX IF NOT EXISTS idx_moe_signal_time ON moe_intervals (SignalID, System_time)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_moe_time ON moe_intervals (System_time)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_moe_signal_phase ON moe_intervals (SignalID, phase)")
        conn.commit()
        return {
            "ok": True,
            "rebuilt": True,
            "path": str(ATSPM_INTERMEDIATE_DB),
            "signal_count": len(signal_ids),
            "row_count": inserted_rows,
        }
    finally:
        conn.close()


def _ensure_intermediate_db() -> None:
    try:
        build_intermediate_db(force_rebuild=False)
    except Exception:
                                                                      
        return


def _load_precomputed_moe(
    signal_id: str,
    start_time: Optional[str],
    end_time: Optional[str],
) -> pd.DataFrame:
    _ensure_intermediate_db()
    if not ATSPM_INTERMEDIATE_DB.exists():
        return pd.DataFrame()

    where_parts = ["SignalID = ?"]
    params: List[object] = [str(signal_id)]

    if start_time:
        start_dt = pd.to_datetime(start_time, errors="coerce")
        if pd.notna(start_dt):
            where_parts.append("System_time >= ?")
            params.append(_to_sql_ts(start_dt))
    if end_time:
        end_dt = pd.to_datetime(end_time, errors="coerce")
        if pd.notna(end_dt):
            where_parts.append("System_time <= ?")
            params.append(_to_sql_ts(end_dt))

    query = (
        "SELECT SignalID, System_time, phase, AOG, AOR, GOR, SUR, GT, RT, M "
        "FROM moe_intervals WHERE " + " AND ".join(where_parts)
    )
    conn = sqlite3.connect(str(ATSPM_INTERMEDIATE_DB))
    try:
        df = pd.read_sql_query(query, conn, params=params)
    finally:
        conn.close()

    if df.empty:
        return df
    df["System_time"] = pd.to_datetime(df["System_time"], errors="coerce")
    return df.dropna(subset=["System_time"]).sort_values("System_time")


def _build_approach_mapping() -> Tuple[pd.DataFrame, List[str]]:
    if not MAPPINGS_CSV.exists():
        return pd.DataFrame(), []
    meta = pd.read_csv(MAPPINGS_CSV)
    meta = meta[meta["county"] == "SEMINOLE"] if "county" in meta.columns else meta

    adv_mask = (meta["distanceToStopbar"] >= 150) & (meta["distanceToStopbar"] <= 350)
    adv_detectors = meta[adv_mask]
    advanced_detector_list = [
        str(int(row["ATSPM_ID"])) + str(int(row["channel"])).zfill(2)
        for _, row in adv_detectors.iterrows()
    ]
    advanced_detector_list = sorted(set(advanced_detector_list))

    detector_col = meta["detectorID"].unique()
    phase_col = meta["phase"].unique()
    all_combos = [(det, phase) for det in detector_col for phase in phase_col]
    approaches = pd.DataFrame(all_combos, columns=["Detector ID", "Protected Phase Number"])
    approaches["Approach ID"] = approaches["Protected Phase Number"]
    approaches["Detector ID"] = approaches["Detector ID"].astype(int)
    approaches.set_index("Detector ID", inplace=True)
    return approaches, advanced_detector_list


def _dictionary_creator(approach: pd.DataFrame, advanced_detector_list: List[str]):
    d = {2: 0, 4: 0, 6: 0, 8: 0}
    for index, row in approach.iterrows():
        key = row["Approach ID"]
        if key in d:
            if str(index) not in advanced_detector_list:
                d[key] += 1
    return d


class PhaseCycle:
    def __init__(self, s_ts, e_ts, r_ts, y_ts, r, g1, g2, m, f=0, is_g=0, ped=0):
        self.sTimestamp = s_ts
        self.eTimestamp = e_ts
        self.rTimestamp = r_ts
        self.yTimestamp = y_ts
        self.aor_adv = r
        self.aog_adv = g1
        self.aog_stop = g2
        self.aor = r
        self.aog = g2
        self.isMaxed = m
        self.isForced = f
        self.isGreen = is_g
        self.pedstatus = ped
        self.skipDetector = 0
        self.finish = 0
        self.sIndex = 0
        self.eIndex = 0
        self.cumaor = 0
        self.cumaog = 0
        self.gordict = {}


def _set_signal_state(current_signal_state, event_param, state):
    if event_param > 7:
        return
    if state == "green":
        current_signal_state[event_param] = 1
        current_signal_state[event_param + 8] = 0
    elif state == "red":
        current_signal_state[event_param] = 0
        current_signal_state[event_param + 8] = 1
    elif state == "end":
        current_signal_state[event_param + 8] = 0


def _build_moe_df(df_data: pd.DataFrame) -> pd.DataFrame:
    if df_data.empty:
        return pd.DataFrame()

    newdf = pd.DataFrame(
        columns=[
            "System_time",
            "CL",
            "M_1",
            "M_2",
            "M_3",
            "M_4",
            "M_5",
            "M_6",
            "M_7",
            "M_8",
            "AOG_2",
            "AOR_2",
            "TOT_2",
            "GOR_2",
            "GOR_ADV_2",
            "SUR_2",
            "SUR_ADV_2",
            "AOG_6",
            "AOR_6",
            "TOT_6",
            "GOR_6",
            "GOR_ADV_6",
            "SUR_6",
            "SUR_ADV_6",
            "AOG_4",
            "AOR_4",
            "TOT_4",
            "GOR_4",
            "GOR_ADV_4",
            "SUR_4",
            "SUR_ADV_4",
            "AOG_8",
            "AOR_8",
            "TOT_8",
            "GOR_8",
            "GOR_ADV_8",
            "SUR_8",
            "SUR_ADV_8",
            "P_4",
            "P_8",
            "GT_1",
            "RT_1",
            "GT_2",
            "RT_2",
            "GT_3",
            "RT_3",
            "GT_4",
            "RT_4",
            "RT_5",
            "GT_5",
            "GT_6",
            "RT_6",
            "GT_7",
            "RT_7",
            "GT_8",
            "RT_8",
            "SignalID",
        ],
        index=range(50000),
    )

    approach, advanced_detector_list = _build_approach_mapping()
    if approach.empty:
        return pd.DataFrame()
    lookup = _dictionary_creator(approach, advanced_detector_list)

    df1 = df_data.sort_values(by="Timestamp", ascending=True)
    report_time = pd.to_datetime("today")
    base_time = pd.to_datetime("today")
    start_cycle_time = pd.to_datetime("today")
    is_base_set = 0
    stepseconds = 60
    step = timedelta(seconds=stepseconds)

    phase_info = []
    num_phases = 16
    current_signal_state = [0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1]
    for _ in range(num_phases + 1):
        phase_info.append([])

    cycle_mark = -1
    lineno = 0
    signal_index = 0
    time_stamp_index = 1
    event_code_index = 2
    event_param_index = 3

    i = 0
    j = -1

    for row in df1.values:
        lineno += 1
        time_stamp = row[time_stamp_index]
        event_code = row[event_code_index]
        event_param = row[event_param_index]

        current_time = _parse_ts(time_stamp)
        if pd.isna(current_time):
            continue
        if current_time > report_time:
            j += 1
            newdf.loc[j]["System_time"] = report_time
            newdf.loc[j]["CL"] = int(stepseconds)
            newdf.loc[j]["SignalID"] = row[signal_index]
            k = 1
            while k <= num_phases:
                aor = 0
                aog = 0
                gt = 0
                rt = 0
                pedcall = 0
                is_maxed = 0
                gor = 0
                sur = 0
                length = len(phase_info[k])
                if length == 0:
                    if current_signal_state[k - 1] == 0:
                        rt = stepseconds
                    else:
                        gt = stepseconds
                p_index = 0
                while p_index < length:
                    current_cycle = phase_info[k][p_index]
                    e_ts = _parse_ts(current_cycle.eTimestamp)
                    g_ts = _parse_ts(current_cycle.sTimestamp)
                    r_ts = _parse_ts(current_cycle.rTimestamp)
                    y_ts = _parse_ts(current_cycle.yTimestamp)

                    if pd.isna(g_ts):
                        g_ts = report_time - step
                    if pd.isna(r_ts):
                        r_ts = g_ts
                    if pd.isna(e_ts):
                        e_ts = r_ts

                    diffgt = 0
                    if (report_time - step) <= g_ts and e_ts <= report_time and (report_time - step) < e_ts:
                        diffgt = pd.Timedelta(r_ts - g_ts).seconds
                        current_cycle.sIndex = j
                        current_cycle.eIndex = j
                        current_cycle.finish = 1
                    elif (report_time - step) <= g_ts and r_ts <= report_time and (report_time - step) < r_ts:
                        diffgt = pd.Timedelta(r_ts - g_ts).seconds
                        current_cycle.sIndex = j
                        current_cycle.eIndex = j
                        current_cycle.finish = 1
                    elif (report_time - step) <= r_ts and e_ts <= report_time and (report_time - step) < e_ts:
                        diffgt = pd.Timedelta(r_ts - (report_time - step)).seconds
                        current_cycle.eIndex = j
                        current_cycle.finish = 1
                    elif (report_time - step) <= e_ts and e_ts < report_time:
                        diffgt = 0
                        current_cycle.eIndex = j
                        current_cycle.finish = 1
                    elif (report_time - step) <= r_ts and r_ts < report_time:
                        diffgt = pd.Timedelta(r_ts - (report_time - step)).seconds
                    elif (report_time - step) <= g_ts and g_ts < report_time:
                        diffgt = pd.Timedelta(report_time - g_ts).seconds
                        current_cycle.sIndex = j
                    elif g_ts < (report_time - step) and g_ts >= base_time:
                        diffgt = stepseconds
                    elif (r_ts < (report_time - step) and r_ts >= base_time) or (e_ts < (report_time - step) and e_ts >= base_time):
                        diffgt = 0
                    else:
                        current_cycle.finish = 1

                    diffrt = stepseconds - diffgt
                    if diffrt < 0:
                        current_cycle.finish = 1
                    else:
                        gt += diffgt
                        if diffgt > 0:
                            gor += diffgt
                        if diffrt > 0:
                            sur += diffrt
                    aor += current_cycle.aor
                    aog += current_cycle.aog
                    current_cycle.aor = 0
                    current_cycle.aog = 0
                    if current_cycle.pedstatus == 1:
                        pedcall = 1
                        current_cycle.pedstatus = 0
                    if current_cycle.isMaxed == 1:
                        is_maxed = 1
                        current_cycle.isMaxed = 0
                    p_index += 1
                    if current_cycle.finish == 1:
                        phase_info[k].remove(current_cycle)
                        length -= 1
                        p_index -= 1
                newdf.loc[j][f"AOG_{k}"] = aog
                newdf.loc[j][f"AOR_{k}"] = aor
                newdf.loc[j][f"P_{k}"] = pedcall
                newdf.loc[j][f"M_{k}"] = is_maxed
                if gt > stepseconds:
                    gt = stepseconds
                newdf.loc[j][f"GT_{k}"] = gt
                newdf.loc[j][f"RT_{k}"] = stepseconds - gt
                newdf.loc[j][f"GOR_{k}"] = gor
                newdf.loc[j][f"SUR_{k}"] = sur
                k += 1
            report_time = report_time + timedelta(hours=1)

        if event_code == 7:
            if is_base_set == 0:
                base_time = current_time
                is_base_set = 1
            if i == 0 and (event_param == 2 or event_param == 6):
                i += 1
                cycle_mark = event_param
                start_cycle_time = current_time
            elif i > 0 and event_param == cycle_mark:
                stepseconds = (current_time - start_cycle_time).total_seconds()
                start_cycle_time = current_time
                step = timedelta(seconds=stepseconds)
                report_time = current_time
        elif i == 0:
            continue
        elif event_code == 1:
            _set_signal_state(current_signal_state, event_param - 1, "green")
            if len(phase_info[event_param]) > 0:
                current_cycle = phase_info[event_param][0]
                current_cycle.isGreen = 0
                current_cycle.eTimestamp = row[1]
            current_cycle = PhaseCycle(0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0)
            phase_info[event_param].insert(0, current_cycle)
            current_cycle.sTimestamp = row[1]
            current_cycle.isGreen = 1
        elif event_code == 81:
            det_channel = event_param
            signalid = row[signal_index]
            combined = str(signalid) + str(det_channel).zfill(2)
            try:
                phase = approach.loc[int(combined)]["Protected Phase Number"]
                if 0 < phase <= 16:
                    current_cycle = phase_info[phase][0]
                    if current_cycle.isGreen:
                        current_cycle.aog += 1
                        current_cycle.cumaog += 1
                        if current_cycle.aog > stepseconds:
                            aid = approach.loc[int(combined)]["Approach ID"]
                            lanes = lookup[aid]
                            if lanes and current_cycle.aog / lanes > stepseconds:
                                pass
                    else:
                        current_cycle.aor += 1
                        current_cycle.cumaor += 1
                else:
                    current_cycle.skipDetector = 1
            except Exception:
                pass
        elif event_code in (5, 6):
            if len(phase_info[event_param]) > 0:
                current_cycle = phase_info[event_param][0]
                current_cycle.isMaxed = 1
        elif event_code == 21:
            if len(phase_info[event_param]) > 0:
                current_cycle = phase_info[event_param][0]
                if event_param in (4, 8):
                    current_cycle.pedstatus = 1
        elif event_code == 10:
            _set_signal_state(current_signal_state, event_param - 1, "red")
            length = len(phase_info[event_param])
            index = 0
            while index < length:
                current_cycle = phase_info[event_param][index]
                if current_cycle.eTimestamp == 0:
                    current_cycle.isGreen = 0
                    current_cycle.rTimestamp = row[1]
                    break
                current_cycle.rTimestamp = current_cycle.eTimestamp
                index += 1
        elif event_code in (11, 12):
            _set_signal_state(current_signal_state, event_param - 1, "end")
            length = len(phase_info[event_param])
            index = 0
            while index < length:
                current_cycle = phase_info[event_param][index]
                if current_cycle.eTimestamp == 0:
                    current_cycle.isGreen = 0
                    current_cycle.eTimestamp = row[1]
                    break
                current_cycle.rTimestamp = current_cycle.eTimestamp
                index += 1

    resultdf = newdf.dropna(axis=0, how="all")
    resultdf = resultdf.fillna(0)
    cols = resultdf.columns.tolist()
    if "SignalID" in cols:
        cols.remove("SignalID")
        cols = ["SignalID"] + cols
        resultdf = resultdf[cols]
    return resultdf


def _los_from_sur_maxout(sur_ratio: float, maxout_rate: float) -> str:
\
\
\
       
    if sur_ratio > 1.1 or maxout_rate >= 0.2:
        return "F"
    if sur_ratio >= 1.0 or maxout_rate >= 0.1:
        return "E"
    if sur_ratio >= 0.9 or maxout_rate >= 0.05:
        return "D"
    if sur_ratio >= 0.75:
        return "C"
    if sur_ratio >= 0.6:
        return "B"
    return "A"


def _get_available_signal_ids_raw() -> List[str]:
    if not ATSPM_DB.exists():
        return []
    try:
        conn = sqlite3.connect(str(ATSPM_DB))
        rows = conn.execute(
            "SELECT DISTINCT SignalID FROM traffic_logs"
        ).fetchall()
        conn.close()
    except Exception:
        return []

    return [str(r[0]) for r in rows if r and r[0] is not None]


def _get_available_signal_ids(county: Optional[str] = None) -> List[str]:
    _ensure_intermediate_db()
    signal_ids: List[str] = []

    if ATSPM_INTERMEDIATE_DB.exists():
        try:
            conn = sqlite3.connect(str(ATSPM_INTERMEDIATE_DB))
            rows = conn.execute("SELECT DISTINCT SignalID FROM moe_intervals").fetchall()
            conn.close()
            signal_ids = [str(r[0]) for r in rows if r and r[0] is not None]
        except Exception:
            signal_ids = []

    if not signal_ids:
        signal_ids = _get_available_signal_ids_raw()

    if county:
        if MAPPINGS_CSV.exists():
            meta = pd.read_csv(MAPPINGS_CSV)
            if not meta.empty:
                county_ids = (
                    meta[meta["county"].str.upper().str.contains(county.upper(), na=False)]
                    ["ATSPM_ID"].astype(str).unique().tolist()
                )
                signal_ids = [sid for sid in signal_ids if sid in set(county_ids)]

    return signal_ids


def _sum_metric(df: pd.DataFrame, prefix: str, phase_list: List[int]):
    cols = [f"{prefix}_{p}" for p in phase_list if f"{prefix}_{p}" in df.columns]
    if not cols:
        return pd.Series(0.0, index=df.index), []
    vals = df[cols].apply(pd.to_numeric, errors="coerce").fillna(0).sum(axis=1)
    return vals, cols


def _phase_detector_counts(signal_id: str) -> Dict[int, int]:
    """Return number of mapped stopbar detectors per phase (1-8).

    Uses the mappings CSV and excludes advanced detectors (150-350ft) to reduce
    upstream-queue bias in the interruption heuristic.
    """
    if not MAPPINGS_CSV.exists():
        return {p: 0 for p in range(1, 9)}

    try:
        meta = pd.read_csv(MAPPINGS_CSV)
    except Exception:
        return {p: 0 for p in range(1, 9)}

    required = {"ATSPM_ID", "channel", "phase", "distanceToStopbar"}
    if not required.issubset(set(meta.columns)):
        return {p: 0 for p in range(1, 9)}

    subset = meta[meta["ATSPM_ID"].astype(str) == str(signal_id)].copy()
    if subset.empty:
        return {p: 0 for p in range(1, 9)}

    subset["channel"] = pd.to_numeric(subset["channel"], errors="coerce")
    subset["phase"] = pd.to_numeric(subset["phase"], errors="coerce")
    subset["distanceToStopbar"] = pd.to_numeric(subset["distanceToStopbar"], errors="coerce")
    subset = subset.dropna(subset=["channel", "phase"]).copy()
    if subset.empty:
        return {p: 0 for p in range(1, 9)}

    # Exclude advanced detectors (150-350ft) to reduce upstream-queue bias.
    subset = subset[~subset["distanceToStopbar"].between(150, 350, inclusive="both")].copy()

    counts = {p: 0 for p in range(1, 9)}
    for phase in range(1, 9):
        channels = subset[subset["phase"].astype(int) == phase]["channel"].dropna().astype(int).unique()
        counts[phase] = int(len(channels))
    return counts


def _channel_to_phase_map(signal_id: str) -> Tuple[Dict[int, int], Dict[int, int]]:
    """Return (channel->phase, detector_count_by_phase) for stopbar detectors."""
    if not MAPPINGS_CSV.exists():
        return {}, {p: 0 for p in range(1, 9)}

    try:
        meta = pd.read_csv(MAPPINGS_CSV)
    except Exception:
        return {}, {p: 0 for p in range(1, 9)}

    required = {"ATSPM_ID", "channel", "phase", "distanceToStopbar"}
    if not required.issubset(set(meta.columns)):
        return {}, {p: 0 for p in range(1, 9)}

    subset = meta[meta["ATSPM_ID"].astype(str) == str(signal_id)].copy()
    if subset.empty:
        return {}, {p: 0 for p in range(1, 9)}

    subset["channel"] = pd.to_numeric(subset["channel"], errors="coerce")
    subset["phase"] = pd.to_numeric(subset["phase"], errors="coerce")
    subset["distanceToStopbar"] = pd.to_numeric(subset["distanceToStopbar"], errors="coerce")
    subset = subset.dropna(subset=["channel", "phase"]).copy()
    if subset.empty:
        return {}, {p: 0 for p in range(1, 9)}

    subset = subset[~subset["distanceToStopbar"].between(150, 350, inclusive="both")].copy()
    subset["channel"] = subset["channel"].astype(int)
    subset["phase"] = subset["phase"].astype(int)
    subset = subset[(subset["phase"] >= 1) & (subset["phase"] <= 8)].copy()
    if subset.empty:
        return {}, {p: 0 for p in range(1, 9)}

    # If multiple rows exist per channel, pick the most frequent phase.
    grouped = (
        subset.groupby(["channel", "phase"], as_index=False)
        .size()
        .sort_values(["channel", "size"], ascending=[True, False])
    )
    channel_phase = grouped.drop_duplicates(subset=["channel"], keep="first")
    channel_to_phase = dict(zip(channel_phase["channel"].astype(int), channel_phase["phase"].astype(int)))

    detector_counts = {p: 0 for p in range(1, 9)}
    for phase in range(1, 9):
        detector_counts[phase] = int(subset[subset["phase"] == phase]["channel"].nunique())

    return channel_to_phase, detector_counts


def _compute_phase_interruption_timeseries(
    signal_id: str,
    bin_starts: pd.Series,
    phases: List[int],
    start_time: Optional[str],
    end_time: Optional[str],
) -> pd.DataFrame:
    """Compute per-phase interruption score for each KPI interval.

    Heuristic: High detector occupancy (81/82 on-time) + low volume (81 transitions)
    suggests a stationary vehicle / blockage (non-signal interruption).
    """
    if bin_starts is None or len(bin_starts) == 0:
        return pd.DataFrame()

    try:
        raw = _load_events_for_signal(signal_id, start_time=start_time, end_time=end_time)
    except Exception:
        raw = pd.DataFrame()

    if raw.empty:
        return pd.DataFrame()

    raw = raw.copy()
    raw["Timestamp"] = pd.to_datetime(raw["Timestamp"], errors="coerce")
    raw = raw.dropna(subset=["Timestamp"])
    if raw.empty:
        return pd.DataFrame()

    raw["EventCode"] = pd.to_numeric(raw["EventCode"], errors="coerce").fillna(-1).astype(int)
    raw["EventParam"] = pd.to_numeric(raw["EventParam"], errors="coerce").fillna(-1).astype(int)
    raw = raw[raw["EventCode"].isin([81, 82])].sort_values("Timestamp")
    if raw.empty:
        return pd.DataFrame()

    channel_to_phase, detector_counts = _channel_to_phase_map(signal_id)
    if not channel_to_phase:
        return pd.DataFrame()

    raw["channel"] = pd.to_numeric(raw["EventParam"], errors="coerce").fillna(-1).astype(int)
    raw["phase"] = raw["channel"].map(channel_to_phase)
    raw = raw.dropna(subset=["phase"]).copy()
    raw["phase"] = pd.to_numeric(raw["phase"], errors="coerce").fillna(0).astype(int)
    raw = raw[(raw["phase"] >= 1) & (raw["phase"] <= 8)].copy()
    raw["detector_id"] = raw["channel"].astype(str)
    if raw.empty:
        return pd.DataFrame()
    raw = raw[raw["phase"].isin(phases)].copy()
    if raw.empty:
        return pd.DataFrame()

    bin_starts_dt = pd.to_datetime(bin_starts, errors="coerce").dropna().sort_values()
    if bin_starts_dt.empty:
        return pd.DataFrame()

    results: List[dict] = []
    # Maintain on/off state per (phase, detector_id) across bins.
    is_on: Dict[Tuple[int, str], bool] = {}
    last_on_time: Dict[Tuple[int, str], pd.Timestamp] = {}

    # Iterate bins using KPI timestamps; assume uniform hourly bins when next bin is missing.
    bin_list = bin_starts_dt.tolist()
    for i, bin_start in enumerate(bin_list):
        if i + 1 < len(bin_starts_dt):
            bin_end = bin_starts_dt.iloc[i + 1]
        else:
            bin_end = bin_start + pd.Timedelta(hours=1)

        if pd.isna(bin_start) or pd.isna(bin_end) or bin_end <= bin_start:
            continue

        window = raw[(raw["Timestamp"] >= bin_start) & (raw["Timestamp"] < bin_end)]
        bin_seconds = float((bin_end - bin_start).total_seconds())
        if bin_seconds <= 0:
            continue

        # Track occupancy/volume per phase.
        occ_seconds = {p: 0.0 for p in phases}
        vol_counts = {p: 0 for p in phases}

        for _, row in window.iterrows():
            phase = int(row["phase"])
            det = str(row["detector_id"])
            key = (phase, det)
            code = int(row["EventCode"])
            ts = row["Timestamp"]

            if code == 81:
                vol_counts[phase] = vol_counts.get(phase, 0) + 1
                if not is_on.get(key, False):
                    is_on[key] = True
                    last_on_time[key] = ts
            elif code == 82:
                if is_on.get(key, False):
                    start_ts = last_on_time.get(key)
                    if start_ts is not None and pd.notna(start_ts):
                        duration = (ts - start_ts).total_seconds()
                        if duration > 0:
                            occ_seconds[phase] = occ_seconds.get(phase, 0.0) + float(duration)
                    is_on[key] = False
                    last_on_time.pop(key, None)

        # Close any open "on" states at bin_end.
        open_keys = [k for k, v in is_on.items() if v]
        for phase, det in open_keys:
            start_ts = last_on_time.get((phase, det))
            if start_ts is None or pd.isna(start_ts):
                continue
            duration = (bin_end - start_ts).total_seconds()
            if duration > 0 and phase in occ_seconds:
                occ_seconds[phase] += float(duration)
            # Carry state forward (still on) by setting last_on_time to bin_end.
            last_on_time[(phase, det)] = bin_end

        for phase in phases:
            det_count = max(int(detector_counts.get(int(phase), 0)), 1)
            occ_ratio = float(occ_seconds.get(int(phase), 0.0)) / (bin_seconds * det_count)
            occ_ratio = float(np.clip(occ_ratio, 0.0, 1.0))
            vol_per_det = float(vol_counts.get(int(phase), 0)) / det_count
            results.append({
                "System_time": bin_start,
                "phase": int(phase),
                "occupancy_seconds": float(occ_seconds.get(int(phase), 0.0)),
                "occupancy_ratio": occ_ratio,
                "volume": int(vol_counts.get(int(phase), 0)),
                "volume_per_detector": vol_per_det,
            })

    out = pd.DataFrame(results)
    if out.empty:
        return out

    # Build a per-phase baseline volume and compute the interruption score.
    out["interruption_score"] = 0.0
    for phase in sorted(out["phase"].unique().tolist()):
        phase_mask = out["phase"] == phase
        phase_df = out[phase_mask]
        baseline_pool = phase_df[phase_df["occupancy_ratio"] < 0.30]["volume_per_detector"]
        baseline = float(np.nanmedian(baseline_pool)) if not baseline_pool.empty else float(np.nanmedian(phase_df["volume_per_detector"]))
        baseline = max(baseline, 1.0)

        occ = pd.to_numeric(phase_df["occupancy_ratio"], errors="coerce").fillna(0.0).clip(0.0, 1.0)
        vol = pd.to_numeric(phase_df["volume_per_detector"], errors="coerce").fillna(0.0)
        low_factor = (1.0 - np.minimum(vol / baseline, 1.0)).clip(0.0, 1.0)
        gated = np.where(occ >= 0.60, occ * low_factor, 0.0)
        out.loc[phase_mask, "interruption_score"] = gated

    return out


def build_kpi(
    signal_id: str,
    phases: Optional[List[int]] = None,
    start_time: Optional[str] = None,
    end_time: Optional[str] = None,
) -> dict:
    try:
        df_long = _load_precomputed_moe(signal_id, start_time, end_time)
    except Exception:
        df_long = pd.DataFrame()

    result = {
        "signal_id": str(signal_id),
        "phases": phases or [],
        "stats": {},
        "figures": {},
        "performance_indices": [],
        "insights": [],
        "has_data": False,
    }

    if df_long.empty:
        return result

    df_long["phase"] = pd.to_numeric(df_long["phase"], errors="coerce").fillna(0).astype(int)
    if df_long.empty:
        return result

    if not phases:
        phases = get_signal_phases(signal_id)
        if not phases:
            phases = [2, 6]
    result["phases"] = phases

    selected = df_long[df_long["phase"].isin(phases)].copy()
    if selected.empty:
        return result

    time_group = selected.groupby("System_time", as_index=False).agg({
        "AOG": "sum",
        "AOR": "sum",
        "GOR": "sum",
        "SUR": "sum",
        "GT": "sum",
        "RT": "sum",
        "M": "max",
    })

    aog_total = pd.to_numeric(time_group["AOG"], errors="coerce").fillna(0)
    aor_total = pd.to_numeric(time_group["AOR"], errors="coerce").fillna(0)
    gor_total = pd.to_numeric(time_group["GOR"], errors="coerce").fillna(0)
    sur_total = pd.to_numeric(time_group["SUR"], errors="coerce").fillna(0)
    gt_total = pd.to_numeric(time_group["GT"], errors="coerce").fillna(0)
    rt_total = pd.to_numeric(time_group["RT"], errors="coerce").fillna(0)
    maxout_flag = (pd.to_numeric(time_group["M"], errors="coerce").fillna(0) > 0).astype(int)

    arrivals_total = aog_total + aor_total
    aog_pct = np.where(arrivals_total > 0, 100 * aog_total / arrivals_total, 0.0)
    delay_proxy = rt_total
    split_pct = np.where((gt_total + rt_total) > 0, 100 * gt_total / (gt_total + rt_total), 0.0)

                                                              
                                                                                         
    missing_data_flag = pd.Series(0, index=time_group.index)
    detector_failure_flag = pd.Series(0, index=time_group.index)
    split_failure_flag = pd.Series(0, index=time_group.index)

    red_arrival_ratio = np.where(
        pd.to_numeric(arrivals_total, errors="coerce").fillna(0) > 0,
        pd.to_numeric(aor_total, errors="coerce").fillna(0)
        / pd.to_numeric(arrivals_total, errors="coerce").fillna(0),
        0.0,
    )
    increased_red_flag = pd.Series((red_arrival_ratio >= 0.50).astype(int), index=time_group.index)

    operational_alert_count = (
        missing_data_flag + detector_failure_flag + split_failure_flag + increased_red_flag
    ).astype(int)

    kpi_view = pd.DataFrame({
        "System_time": time_group["System_time"],
        "aog_total": aog_total,
        "aor_total": aor_total,
        "arrivals_total": arrivals_total,
        "aog_pct": aog_pct,
        "gor_total": gor_total,
        "sur_total": sur_total,
        "maxout_flag": maxout_flag,
        "missing_data_flag": missing_data_flag,
        "detector_failure_flag": detector_failure_flag,
        "split_failure_flag": split_failure_flag,
        "increased_red_flag": increased_red_flag,
        "operational_alert_count": operational_alert_count,
        "delay_proxy": delay_proxy,
        "split_pct": split_pct,
    })

    interruption_df = _compute_phase_interruption_timeseries(
        signal_id=str(signal_id),
        bin_starts=kpi_view["System_time"],
        phases=phases,
        start_time=start_time,
        end_time=end_time,
    )

    result["has_data"] = True

    summary = {
        "rows": int(len(kpi_view)),
        "mean_AOG_percent": float(np.nanmean(kpi_view["aog_pct"])),
        "mean_GOR_seconds": float(np.nanmean(kpi_view["gor_total"])),
        "mean_SUR_seconds": float(np.nanmean(kpi_view["sur_total"])),
        "maxout_intervals": int(kpi_view["maxout_flag"].sum()),
        "mean_delay_proxy": float(np.nanmean(kpi_view["delay_proxy"])),
        "mean_split_percent": float(np.nanmean(kpi_view["split_pct"])),
    }
    result["stats"] = summary

    per_phase = []
    total_intervals = int(df_long["System_time"].nunique())
    for phase in range(1, 9):
        phase_df = df_long[df_long["phase"] == phase]
        if phase_df.empty:
            aog_p = pd.Series([0.0])
            aor_p = pd.Series([0.0])
            gor_p = pd.Series([0.0])
            sur_p = pd.Series([0.0])
            gt_p = pd.Series([0.0])
            rt_p = pd.Series([0.0])
            m_p = pd.Series([0.0])
        else:
            aog_p = pd.to_numeric(phase_df["AOG"], errors="coerce").fillna(0)
            aor_p = pd.to_numeric(phase_df["AOR"], errors="coerce").fillna(0)
            gor_p = pd.to_numeric(phase_df["GOR"], errors="coerce").fillna(0)
            sur_p = pd.to_numeric(phase_df["SUR"], errors="coerce").fillna(0)
            gt_p = pd.to_numeric(phase_df["GT"], errors="coerce").fillna(0)
            rt_p = pd.to_numeric(phase_df["RT"], errors="coerce").fillna(0)
            m_p = pd.to_numeric(phase_df["M"], errors="coerce").fillna(0)

        arrivals = aog_p + aor_p
        aog_pct_p = float(np.nanmean(np.where(arrivals > 0, 100 * aog_p / arrivals, 0.0)))
        split_pct_p = float(np.nanmean(np.where((gt_p + rt_p) > 0, 100 * gt_p / (gt_p + rt_p), 0.0)))
        gor_total_p = float(gor_p.sum())
        sur_total_p = float(sur_p.sum())
        phase_maxout_intervals = int(m_p.sum())
        sur_ratio = sur_total_p / max(gor_total_p, 1.0)
        phase_maxout_rate = phase_maxout_intervals / max(total_intervals, 1)
        los = _los_from_sur_maxout(sur_ratio, phase_maxout_rate)

        mean_int = 0.0
        max_int = 0.0
        if not interruption_df.empty:
            phase_int = interruption_df[interruption_df["phase"] == phase]["interruption_score"]
            if not phase_int.empty:
                mean_int = float(np.nanmean(pd.to_numeric(phase_int, errors="coerce")))
                max_int = float(np.nanmax(pd.to_numeric(phase_int, errors="coerce")))

        per_phase.append({
            "phase": phase,
            "aog_total": float(aog_p.sum()),
            "aor_total": float(aor_p.sum()),
            "gor_total": gor_total_p,
            "sur_total": sur_total_p,
            "aog_pct": round(aog_pct_p, 1),
            "split_pct": round(split_pct_p, 1),
            "maxout_intervals": phase_maxout_intervals,
            "los": los,
            "mean_delay_proxy": round(float(rt_p.mean()), 1) if len(rt_p) else 0.0,
            "mean_interruption_score": round(mean_int, 3),
            "max_interruption_score": round(max_int, 3),
        })

    result["performance_indices"] = per_phase

    insights = []
    if per_phase:
        by_maxout = sorted(per_phase, key=lambda r: r["maxout_intervals"], reverse=True)
        if by_maxout[0]["maxout_intervals"] > 0:
            insights.append(
                f"Phase {by_maxout[0]['phase']} has the most max-out intervals ({by_maxout[0]['maxout_intervals']})."
            )

        by_split = sorted(per_phase, key=lambda r: r["split_pct"])
        insights.append(
            f"Phase {by_split[0]['phase']} has the lowest average split ({by_split[0]['split_pct']}%)."
        )

        by_aog = sorted(per_phase, key=lambda r: r["aog_pct"])
        insights.append(
            f"Phase {by_aog[0]['phase']} has the lowest arrivals-on-green share ({by_aog[0]['aog_pct']}%)."
        )

    result["insights"] = insights

    figs = {}

    # Traffic interruption score (detector occupancy vs volume)
    if not interruption_df.empty:
        fig_int = go.Figure()
        has_trace = False
        for idx, phase in enumerate(phases):
            phase_series = interruption_df[interruption_df["phase"] == int(phase)].copy()
            if phase_series.empty:
                continue
            has_trace = True
            color = PHASE_COLORS[idx % len(PHASE_COLORS)]
            fig_int.add_trace(
                go.Scatter(
                    x=phase_series["System_time"],
                    y=phase_series["interruption_score"],
                    mode="lines+markers",
                    name=f"Phase {phase}",
                    line=dict(color=color, width=2),
                    marker=dict(size=6, color=color),
                    customdata=np.stack(
                        [
                            phase_series["occupancy_ratio"].to_numpy(),
                            phase_series["volume"].to_numpy(),
                        ],
                        axis=-1,
                    ),
                    hovertemplate=(
                        f"Phase {phase}<br>%{{x}}<br>Interruption: %{{y:.3f}}"
                        "<br>Occ: %{customdata[0]:.2f}"
                        "<br>Vol: %{customdata[1]}<extra></extra>"
                    ),
                )
            )
        if has_trace:
            fig_int.add_hline(
                y=0.50,
                line=dict(color="#d62728", width=2, dash="dash"),
                annotation_text="Threshold 0.50",
                annotation_position="top right",
            )
        fig_int.update_layout(
            title="Traffic Interruption Score",
            template=THEME,
            xaxis_title="Time",
            yaxis_title="Score (0-1)",
            yaxis=dict(range=[0, 1]),
            legend=dict(orientation="h", y=1.08),
        )
        figs["traffic_interruption"] = _fig_to_json(fig_int)

    aog_seconds = pd.to_numeric(time_group["GT"], errors="coerce").fillna(0)
    gor_seconds = kpi_view["gor_total"]
    fig1 = go.Figure()
    fig1.add_trace(
        go.Scatter(
            x=kpi_view["System_time"],
            y=aog_seconds,
            mode="lines",
            name="AOG (GT proxy)",
            line=dict(color=PRIMARY, width=2),
        )
    )
    fig1.add_trace(
        go.Scatter(
            x=kpi_view["System_time"],
            y=gor_seconds,
            mode="lines",
            name="GOR",
            line=dict(color="#ff7f0e", width=2),
        )
    )
    fig1.update_layout(
        title="AOG vs GOR Overlay (seconds)",
        template=THEME,
        legend=dict(orientation="h", y=1.08),
        xaxis_title="Time",
        yaxis_title="Seconds",
    )
    figs["aog_gor_overlay"] = _fig_to_json(fig1)

    fig2 = go.Figure()
    fig2.add_trace(
        go.Bar(
            x=kpi_view["System_time"],
            y=kpi_view["sur_total"],
            name="SUR (sec)",
            marker_color="#17becf",
            opacity=0.78,
        )
    )
    y_top = max(float(kpi_view["sur_total"].max()), 1.0)
    flag_specs = [
        ("Max-out flag", kpi_view["maxout_flag"], "#dc143c"),
        ("Missing Data", kpi_view["missing_data_flag"], "#6a3d9a"),
        ("Detector Failures", kpi_view["detector_failure_flag"], "#e31a1c"),
        ("Split Failures", kpi_view["split_failure_flag"], "#ff7f00"),
        ("Increased Arrival on Red", kpi_view["increased_red_flag"], "#1f78b4"),
    ]
    for i, (label, flag_series, color) in enumerate(flag_specs):
        y_level = y_top * (1.02 + 0.06 * i)
        marker_style = dict(symbol="triangle-down", size=11, color=color, line=dict(width=1, color=color))
        flagged = kpi_view[pd.Series(flag_series, index=kpi_view.index).fillna(0).astype(int) > 0]
        if not flagged.empty:
            fig2.add_trace(
                go.Scatter(
                    x=flagged["System_time"],
                    y=[y_level] * len(flagged),
                    mode="markers",
                    name=label,
                    marker=marker_style,
                )
            )
        else:
            fig2.add_trace(
                go.Scatter(
                    x=[None],
                    y=[None],
                    mode="markers",
                    name=label,
                    marker=marker_style,
                    visible="legendonly",
                )
            )
    fig2.update_layout(
        title=dict(text="SUR + Operational Alerts", x=0.5, y=0.94, xanchor="center", yanchor="top"),
        xaxis_title="Time",
        yaxis_title="SUR (seconds)",
        template=THEME,
        barmode="overlay",
        margin=dict(t=85, r=60, b=140),
        legend=dict(orientation="h", y=-0.28, x=0, xanchor="left", yanchor="top"),
    )
    figs["sur_alerts"] = _fig_to_json(fig2)

    plot_df = kpi_view.copy()
    plot_df["raw_volume"] = pd.to_numeric(plot_df["arrivals_total"], errors="coerce").fillna(0)
    plot_df["size_volume"] = np.where(plot_df["raw_volume"] > 0, plot_df["raw_volume"], 1.0)

    fig3 = px.scatter(
        plot_df,
        x="delay_proxy",
        y="aog_total",
        size="size_volume",
        size_max=36,
        hover_data=["System_time", "gor_total", "sur_total", "split_pct", "aog_pct", "raw_volume"],
        title="AOG vs Delay Proxy (bubble size = raw volume)",
        labels={
            "delay_proxy": "Delay Proxy (sum RT seconds)",
            "aog_total": "AOG (arrivals)",
            "size_volume": "Raw Volume (AOG + AOR)",
        },
    )
    fig3.update_traces(
        marker=dict(color=PRIMARY, opacity=0.75, line=dict(width=0.5, color="white"), sizemin=6)
    )

    trend_df = plot_df[["delay_proxy", "aog_total"]].apply(pd.to_numeric, errors="coerce").dropna()
    if len(trend_df) >= 2 and trend_df["delay_proxy"].nunique() >= 2:
        m, b = np.polyfit(trend_df["delay_proxy"], trend_df["aog_total"], 1)
        x_line = np.linspace(trend_df["delay_proxy"].min(), trend_df["delay_proxy"].max(), 100)
        y_line = m * x_line + b
        fig3.add_trace(
            go.Scatter(
                x=x_line,
                y=y_line,
                mode="lines",
                name="Trend (linear regression)",
                showlegend=False,
                line=dict(color="black", width=2, dash="dash"),
            )
        )
    fig3.update_layout(
        template=THEME,
        legend=dict(
            x=0.01,
            y=0.99,
            xanchor="left",
            yanchor="top",
            bgcolor="rgba(255,255,255,0.7)",
        ),
    )
    figs["aog_vs_delay"] = _fig_to_json(fig3)

    sv = kpi_view.copy()
    sv["System_time"] = pd.to_datetime(sv["System_time"], errors="coerce")
    hour = sv["System_time"].dt.hour
    sv["time_of_day"] = np.select(
        [hour.between(6, 9), hour.between(15, 18)],
        ["AM Peak", "PM Peak"],
        default="Off-Peak",
    )
    rolling_window = max(3, min(6, len(sv)))
    sv["maxout_frequency_pct"] = (
        pd.to_numeric(sv["maxout_flag"], errors="coerce")
        .fillna(0)
        .rolling(window=rolling_window, min_periods=1)
        .mean() * 100.0
    )
    sv["maxout_size"] = np.clip(8 + 0.35 * sv["maxout_frequency_pct"], 8, 30)

    tod_color_map = {
        "AM Peak": "#1f77b4",
        "PM Peak": "#d62728",
        "Off-Peak": "#2ca02c",
    }

    fig4 = px.scatter(
        sv,
        x="split_pct",
        y="gor_total",
        color="time_of_day",
        size="maxout_size",
        size_max=30,
        hover_data=["System_time", "aog_total", "aog_pct", "delay_proxy", "maxout_frequency_pct"],
        title="Split% (GT/(GT+RT)) vs GOR",
        labels={
            "split_pct": "Split %",
            "gor_total": "GOR (seconds)",
            "time_of_day": "Time of Day",
            "maxout_size": "Max-out frequency (rolling %)",
        },
        color_discrete_map=tod_color_map,
    )

    present_tod = set(sv["time_of_day"].dropna().astype(str).unique().tolist())
    for tod_name, tod_color in tod_color_map.items():
        if tod_name not in present_tod:
            fig4.add_trace(
                go.Scatter(
                    x=[None],
                    y=[None],
                    mode="markers",
                    name=tod_name,
                    marker=dict(size=10, color=tod_color),
                    visible="legendonly",
                )
            )

    target_split_pct = 50.0
    fig4.add_vline(
        x=target_split_pct,
        line_width=2,
        line_dash="dash",
        line_color="#7f7f7f",
        annotation_text=f"Target Split {target_split_pct:.0f}%",
        annotation_position="top right",
    )

    if not sv["gor_total"].dropna().empty:
        gor_sat_threshold = float(np.nanpercentile(pd.to_numeric(sv["gor_total"], errors="coerce"), 80))
        gor_ymax = float(np.nanmax(pd.to_numeric(sv["gor_total"], errors="coerce")))
        if gor_ymax > gor_sat_threshold:
            fig4.add_hrect(
                y0=gor_sat_threshold,
                y1=gor_ymax,
                fillcolor="rgba(214,39,40,0.12)",
                line_width=0,
                annotation_text=f"Saturation zone (GOR >= {gor_sat_threshold:.1f}s)",
                annotation_position="top left",
            )

    fig4.update_layout(
        template=THEME,
        legend=dict(orientation="h", y=1.08),
    )
    figs["split_vs_gor"] = _fig_to_json(fig4)

                                                           
    fig5 = go.Figure()
    maxout_long = df_long.copy()
    maxout_long["System_time"] = pd.to_datetime(maxout_long["System_time"], errors="coerce")
    maxout_long = maxout_long.dropna(subset=["System_time"])
    maxout_long["M"] = pd.to_numeric(maxout_long["M"], errors="coerce").fillna(0)

    other_maxout = maxout_long[~maxout_long["phase"].isin(phases)].copy()
    other_maxout["hour_ts"] = other_maxout["System_time"].dt.floor("h")
    other_phase_ids = sorted(other_maxout["phase"].dropna().astype(int).unique().tolist())
    for idx, phase in enumerate(other_phase_ids):
        phase_hist = other_maxout[other_maxout["phase"] == phase]
        if phase_hist.empty:
            continue
        series = (
            phase_hist.assign(maxout_pct=np.where(phase_hist["M"] > 0, 100.0, 0.0))
            .groupby("hour_ts", as_index=False)["maxout_pct"]
            .mean()
            .rename(columns={"hour_ts": "System_time"})
            .sort_values("System_time")
        )
        if series.empty:
            continue
        fig5.add_trace(
            go.Scatter(
                x=series["System_time"],
                y=series["maxout_pct"],
                mode="lines",
                name="Other Phases",
                showlegend=(idx == 0),
                legendgroup="other_phases_maxout",
                line=dict(color="#cfcfcf", width=2),
                opacity=0.65,
                hovertemplate=f"Phase {phase}<br>%{{x}}<br>Max-out: %{{y:.1f}}%<extra></extra>",
            )
        )

    alert_trace_added = False

    for idx, phase in enumerate(phases):
        phase_hist = maxout_long[maxout_long["phase"] == phase].copy()
        if phase_hist.empty:
            continue
        phase_hist["hour_ts"] = phase_hist["System_time"].dt.floor("h")
        current_alert = (
            phase_hist.assign(maxout_pct=np.where(phase_hist["M"] > 0, 100.0, 0.0))
            .groupby("hour_ts", as_index=False)["maxout_pct"]
            .mean()
            .rename(columns={"hour_ts": "System_time"})
            .sort_values("System_time")
        )
        if current_alert.empty:
            continue

        current_alert["hod"] = current_alert["System_time"].dt.hour
        baseline_by_hod = current_alert.groupby("hod")["maxout_pct"].mean().reindex(range(24))
        baseline_by_hod = baseline_by_hod.fillna(current_alert["maxout_pct"].mean())
        current_alert["baseline_pct"] = current_alert["hod"].map(baseline_by_hod).astype(float)
        current_alert["alert_threshold"] = np.maximum(
            current_alert["baseline_pct"] + 20.0,
            current_alert["baseline_pct"] * 1.5,
        )
        current_alert["alert_flag"] = current_alert["maxout_pct"] > current_alert["alert_threshold"]

        line_color = PHASE_COLORS[idx % len(PHASE_COLORS)]
        fig5.add_trace(
            go.Scatter(
                x=current_alert["System_time"],
                y=current_alert["maxout_pct"],
                mode="lines",
                name=f"Phase {phase}",
                legendgroup=f"phase_{phase}_maxout",
                line=dict(color=line_color, width=3),
                hovertemplate=f"Phase {phase}<br>%{{x}}<br>Max-out: %{{y:.1f}}%<extra></extra>",
            )
        )
        fig5.add_trace(
            go.Scatter(
                x=current_alert["System_time"],
                y=current_alert["alert_threshold"],
                mode="lines",
                name=f"Alert Threshold (Phase {phase})",
                legendgroup=f"phase_{phase}_maxout",
                line=dict(color=line_color, width=2, dash="dash"),
                hovertemplate=f"Phase {phase} threshold<br>%{{x}}<br>%{{y:.1f}}%<extra></extra>",
            )
        )

        alerts = current_alert[current_alert["alert_flag"]].copy()
        if not alerts.empty:
            fig5.add_trace(
                go.Scatter(
                    x=alerts["System_time"],
                    y=alerts["maxout_pct"],
                    mode="markers",
                    name="Max-out Alert",
                    showlegend=not alert_trace_added,
                    legendgroup="maxout_alert_markers",
                    marker=dict(color="#ff0000", size=10, symbol="diamond"),
                    hovertemplate=f"Phase {phase} alert<br>%{{x}}<br>Max-out: %{{y:.1f}}%<extra></extra>",
                )
            )
            alert_trace_added = True

    if not alert_trace_added:
        fig5.add_trace(
            go.Scatter(
                x=[None],
                y=[None],
                mode="markers",
                name="Max-out Alert",
                marker=dict(color="#ff0000", size=10, symbol="diamond"),
                visible="legendonly",
            )
        )

    fig5.update_layout(
        title="Phase Termination and Max-out Alerts",
        template=THEME,
        xaxis_title="Time",
        yaxis_title="Percent Max-out",
        yaxis=dict(range=[0, 100], ticksuffix="%"),
        legend=dict(orientation="h", y=1.08),
    )
    figs["maxout_alerts"] = _fig_to_json(fig5)

                                                       
    fig6 = go.Figure()
    skip_long = df_long.copy()
    skip_long["System_time"] = pd.to_datetime(skip_long["System_time"], errors="coerce")
    skip_long = skip_long.dropna(subset=["System_time"])
    skip_long["RT"] = pd.to_numeric(skip_long["RT"], errors="coerce").fillna(0)
    skip_long["GT"] = pd.to_numeric(skip_long["GT"], errors="coerce").fillna(0)

    other_wait = skip_long[~skip_long["phase"].isin(phases)].copy()
    other_wait_ids = sorted(other_wait["phase"].dropna().astype(int).unique().tolist())
    for idx, phase in enumerate(other_wait_ids):
        phase_series = other_wait[other_wait["phase"] == phase].sort_values("System_time")
        if phase_series.empty:
            continue
        fig6.add_trace(
            go.Scatter(
                x=phase_series["System_time"],
                y=phase_series["RT"],
                mode="lines",
                name="Other Phases",
                showlegend=(idx == 0),
                legendgroup="other_phases_wait",
                line=dict(color="#cfcfcf", width=2),
                opacity=0.7,
                hovertemplate=f"Phase {phase}<br>%{{x}}<br>Wait: %{{y:.1f}} s<extra></extra>",
            )
        )

    max_cycle_len = 0.0
    for idx, phase in enumerate(phases):
        phase_series = skip_long[skip_long["phase"] == phase].copy().sort_values("System_time")
        if phase_series.empty:
            continue

        phase_series["wait_s"] = phase_series["RT"]
        phase_series["cycle_len_s"] = (phase_series["GT"] + phase_series["RT"]).replace(0, np.nan)
        median_cycle = float(np.nanmedian(phase_series["cycle_len_s"]))
        fill_cycle = median_cycle if not np.isnan(median_cycle) else 120.0
        phase_series["cycle_len_s"] = phase_series["cycle_len_s"].fillna(fill_cycle)
        phase_series["skip_threshold_s"] = 1.5 * phase_series["cycle_len_s"]
        phase_series["skip_alert"] = phase_series["wait_s"] > phase_series["skip_threshold_s"]

        if not phase_series["cycle_len_s"].empty:
            max_cycle_len = max(max_cycle_len, float(np.nanmax(phase_series["cycle_len_s"])))

        line_color = PHASE_COLORS[idx % len(PHASE_COLORS)]
        fig6.add_trace(
            go.Scatter(
                x=phase_series["System_time"],
                y=phase_series["wait_s"],
                mode="lines",
                name=f"Phase {phase}",
                legendgroup=f"phase_{phase}_skip",
                line=dict(color=line_color, width=2),
                hovertemplate=f"Phase {phase}<br>%{{x}}<br>Wait: %{{y:.1f}} s<extra></extra>",
            )
        )
        fig6.add_trace(
            go.Scatter(
                x=phase_series["System_time"],
                y=phase_series["skip_threshold_s"],
                mode="lines",
                name=f"Skip Threshold (Phase {phase})",
                legendgroup=f"phase_{phase}_skip",
                line=dict(color=line_color, width=1.5, dash="dot"),
                hovertemplate=f"Phase {phase} threshold<br>%{{x}}<br>%{{y:.1f}} s<extra></extra>",
            )
        )

        alerts = phase_series[phase_series["skip_alert"]].copy()
        if not alerts.empty:
            fig6.add_trace(
                go.Scatter(
                    x=alerts["System_time"],
                    y=alerts["wait_s"],
                    mode="markers",
                    name=f"Phase Skip Alert (Phase {phase})",
                    legendgroup=f"phase_{phase}_skip",
                    marker=dict(color="#d62728", size=10, symbol="diamond"),
                    hovertemplate=f"Phase {phase} alert<br>%{{x}}<br>Wait: %{{y:.1f}} s<extra></extra>",
                )
            )

    if max_cycle_len > 0:
        x_min = skip_long["System_time"].min()
        x_max = skip_long["System_time"].max()
        if pd.notna(x_min) and pd.notna(x_max):
            fig6.add_trace(
                go.Scatter(
                    x=[x_min, x_max],
                    y=[max_cycle_len, max_cycle_len],
                    mode="lines",
                    name="Max Cycle Length",
                    line=dict(color="#4d4d4d", width=2, dash="dash"),
                    hovertemplate="Max Cycle Length: %{y:.1f} s<extra></extra>",
                )
            )

    fig6.update_layout(
        title="Phase Wait Time and Skip Alerts",
        template=THEME,
        xaxis_title="Time",
        yaxis_title="Phase Wait Time (s)",
        legend=dict(orientation="h", y=1.08),
    )
    figs["phase_skip_alerts"] = _fig_to_json(fig6)

    result["figures"] = figs
    return _sanitize(result)


def build_ranking(
    start_time: Optional[str] = None,
    end_time: Optional[str] = None,
    county: Optional[str] = None,
    top_k: int = 20,
) -> dict:
                                                                         
    signal_ids = _get_available_signal_ids(county)
    if county:
        signal_ids = [sid for sid in signal_ids if sid in COUNTY_SIGNAL_LIMIT]
    if not signal_ids:
        return _sanitize({"ranking": [], "count": 0, "has_data": False})

    _ensure_intermediate_db()
    if not ATSPM_INTERMEDIATE_DB.exists():
        return _sanitize({"ranking": [], "count": 0, "has_data": False})

    where_parts = []
    params: List[object] = []
    start_dt = pd.to_datetime(start_time, errors="coerce") if start_time else pd.NaT
    end_dt = pd.to_datetime(end_time, errors="coerce") if end_time else pd.NaT

    if pd.notna(start_dt):
        where_parts.append("System_time >= ?")
        params.append(_to_sql_ts(start_dt))
    if pd.notna(end_dt):
        where_parts.append("System_time <= ?")
        params.append(_to_sql_ts(end_dt))

    placeholders = ",".join(["?"] * len(signal_ids))
    where_parts.append(f"SignalID IN ({placeholders})")
    params.extend(signal_ids)

    query = (
        "SELECT SignalID, System_time, phase, AOG, AOR, GOR, SUR, GT, RT, M "
        "FROM moe_intervals WHERE " + " AND ".join(where_parts)
    )
    conn = sqlite3.connect(str(ATSPM_INTERMEDIATE_DB))
    try:
        raw = pd.read_sql_query(query, conn, params=params)
    finally:
        conn.close()

    if raw.empty:
        return _sanitize({"ranking": [], "count": 0, "has_data": False})

    raw["phase"] = pd.to_numeric(raw["phase"], errors="coerce").fillna(0).astype(int)

    meta = pd.read_csv(MAPPINGS_CSV) if MAPPINGS_CSV.exists() else pd.DataFrame()
    rows = []
    los_score_map = {"A": 1, "B": 2, "C": 3, "D": 4, "E": 5, "F": 6, "-": 0}

    for sid in signal_ids:
        df = raw[raw["SignalID"].astype(str) == str(sid)].copy()
        if df.empty:
            continue

        total_intervals = int(df["System_time"].nunique())
        phase_rows = []
        worst_los = "-"
        worst_los_score = 0
        max_sur_ratio = 0.0
        maxout_rate = 0.0

        for phase in range(1, 9):
            phase_df = df[df["phase"] == phase]
            if phase_df.empty:
                aog_p = pd.Series([0.0])
                aor_p = pd.Series([0.0])
                gor_p = pd.Series([0.0])
                sur_p = pd.Series([0.0])
                gt_p = pd.Series([0.0])
                rt_p = pd.Series([0.0])
                m_p = pd.Series([0.0])
            else:
                aog_p = pd.to_numeric(phase_df["AOG"], errors="coerce").fillna(0)
                aor_p = pd.to_numeric(phase_df["AOR"], errors="coerce").fillna(0)
                gor_p = pd.to_numeric(phase_df["GOR"], errors="coerce").fillna(0)
                sur_p = pd.to_numeric(phase_df["SUR"], errors="coerce").fillna(0)
                gt_p = pd.to_numeric(phase_df["GT"], errors="coerce").fillna(0)
                rt_p = pd.to_numeric(phase_df["RT"], errors="coerce").fillna(0)
                m_p = pd.to_numeric(phase_df["M"], errors="coerce").fillna(0)

            gor_total = float(gor_p.sum())
            sur_total = float(sur_p.sum())
            sur_ratio = sur_total / max(gor_total, 1.0)
            maxout_intervals = int(m_p.sum())
            phase_maxout_rate = maxout_intervals / max(total_intervals, 1)

            arrivals = aog_p + aor_p
            aog_pct = float(np.nanmean(np.where(arrivals > 0, 100 * aog_p / arrivals, 0.0)))
            split_pct = float(np.nanmean(np.where((gt_p + rt_p) > 0, 100 * gt_p / (gt_p + rt_p), 0.0)))

            los = _los_from_sur_maxout(sur_ratio, phase_maxout_rate)
            score = los_score_map.get(los, 0)
            if score > worst_los_score:
                worst_los_score = score
                worst_los = los
            max_sur_ratio = max(max_sur_ratio, sur_ratio)
            maxout_rate = max(maxout_rate, phase_maxout_rate)

            phase_rows.append({
                "phase": phase,
                "los": los,
                "sur_ratio": round(sur_ratio, 2),
                "maxout_rate": round(phase_maxout_rate, 2),
                "aog_pct": round(aog_pct, 1),
                "split_pct": round(split_pct, 1),
                "maxout_intervals": maxout_intervals,
                "mean_delay_proxy": round(float(rt_p.mean()), 1) if len(rt_p) else 0.0,
            })

        name = sid
        int_county = county or ""
        if not meta.empty:
            match = meta[meta["ATSPM_ID"].astype(str) == str(sid)]
            if not match.empty:
                first = match.iloc[0]
                name = first.get("name", sid)
                int_county = first.get("county", "")

        composite = worst_los_score * 10 + max_sur_ratio * 5 + maxout_rate * 20

        rows.append({
            "signal_id": sid,
            "name": name,
            "county": int_county,
            "worst_los": worst_los,
            "max_sur_ratio": round(max_sur_ratio, 2),
            "maxout_rate": round(maxout_rate, 2),
            "composite_score": round(composite, 2),
            "phases": phase_rows,
        })

    rows.sort(key=lambda r: r["composite_score"], reverse=True)
    rows = rows[:top_k]
    for i, row in enumerate(rows):
        row["rank"] = i + 1

    return _sanitize({"ranking": rows, "count": len(rows), "has_data": len(rows) > 0})
