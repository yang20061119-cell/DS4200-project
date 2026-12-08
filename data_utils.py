"""Bluebikes CSV ingestion and quality checks. No synthetic results."""
from pathlib import Path
import pandas as pd

REQUIRED = {'started_at', 'ended_at', 'start_station_name', 'member_casual'}


def load_trips(paths: list[str | Path]) -> tuple[pd.DataFrame, dict]:
    if not paths:
        raise ValueError('No CSV files supplied. Download one from the official Bluebikes system data page.')
    frames = []
    raw_count = 0
    for path in paths:
        path = Path(path)
        frame = pd.read_csv(path, low_memory=False)
        missing = REQUIRED.difference(frame.columns)
        if missing:
            raise ValueError(f'{path.name}: missing required columns: {sorted(missing)}')
        raw_count += len(frame)
        keep = list(REQUIRED | {'ride_id','start_lat','start_lng','end_station_name','end_lat','end_lng'}.intersection(frame.columns))
        frames.append(frame[keep])
    df = pd.concat(frames, ignore_index=True)
    df['started_at'] = pd.to_datetime(df['started_at'], errors='coerce')
    df['ended_at'] = pd.to_datetime(df['ended_at'], errors='coerce')
    df['duration_min'] = (df['ended_at'] - df['started_at']).dt.total_seconds() / 60
    df['member_casual'] = df['member_casual'].astype('string').str.strip().str.lower()
    df['start_station_name'] = df['start_station_name'].astype('string').str.strip()
    if 'end_station_name' in df.columns:
        df['end_station_name'] = df['end_station_name'].astype('string').str.strip()
        df.loc[df['end_station_name'] == '', 'end_station_name'] = pd.NA
    duplicate_ids = 0
    if 'ride_id' in df.columns:
        duplicate_ids = int(df['ride_id'].duplicated().sum())
        df = df.drop_duplicates(subset=['ride_id'])
    # Filter invalid times, missing stations, unspecified rider types, and implausibly long trips.
    # Issue counts can overlap, so they are not expected to sum to excluded_rows.
    has_times = df['started_at'].notna() & df['ended_at'].notna()
    missing_timestamps = int((~has_times).sum())
    invalid_duration = int((has_times & ~df['duration_min'].between(1, 1440, inclusive='both')).sum())
    missing_start_station = int((df['start_station_name'].isna() | (df['start_station_name'] == '')).sum())
    if 'end_station_name' in df.columns:
        missing_end_station = int(df['end_station_name'].isna().sum())
    else:
        missing_end_station = 0
    unrecognized_rider = int((~df['member_casual'].isin(['member', 'casual'])).sum())
    valid = (has_times
             & df['duration_min'].between(1, 1440, inclusive='both')
             & df['start_station_name'].notna() & (df['start_station_name'] != '')
             & df['member_casual'].isin(['member', 'casual']))
    df = df.loc[valid].copy()
    df['hour'] = df['started_at'].dt.hour
    df['weekday_index'] = df['started_at'].dt.dayofweek
    df['weekday'] = df['started_at'].dt.day_name()
    df['date'] = df['started_at'].dt.date
    df['month'] = df['started_at'].dt.to_period('M').astype(str)
    df['day_group'] = df['weekday_index'].map(lambda i: 'Weekend' if i >= 5 else 'Weekday')
    for c in ('start_lat','start_lng'):
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors='coerce')
    audit = {
        'raw_rows': raw_count,
        'clean_rows': len(df),
        'excluded_rows': raw_count - len(df),
        'duplicate_ride_ids': duplicate_ids,
        'missing_timestamps': missing_timestamps,
        'invalid_duration': invalid_duration,
        'missing_start_station': missing_start_station,
        'missing_end_station': missing_end_station,
        'unrecognized_rider_type': unrecognized_rider,
    }
    return df, audit
