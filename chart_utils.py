"""Chart calculations for the Bluebikes dashboard. No synthetic trip records."""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
RIDER_COLORS = {'member': '#1f4e79', 'casual': '#e07a3d'}
PLOTLY_CONFIG = {'displayModeBar': False, 'scrollZoom': False}


def fmt_hour(hour: int) -> str:
    """0 -> 12am, 13 -> 1pm."""
    return f"{hour % 12 or 12}{'am' if hour < 12 else 'pm'}"


HOUR_LABELS = [fmt_hour(hour) for hour in range(24)]
HOUR_TICKS = list(range(0, 24, 3))


def _clean_station_names(series: pd.Series) -> pd.Series:
    names = series.astype('string').str.strip()
    return names.mask(names.isna() | (names == ''))


def _allowed_weekdays(day_groups) -> set[str]:
    """Weekday names included by the sidebar day-type filter."""
    if day_groups is None:
        return set(DAYS)
    allowed = set()
    groups = set(day_groups)
    if 'Weekday' in groups:
        allowed.update(DAYS[:5])
    if 'Weekend' in groups:
        allowed.update(DAYS[5:])
    return allowed


def _months_in_frame(df: pd.DataFrame) -> list[str]:
    if 'month' in df.columns and df['month'].notna().any():
        return [str(month) for month in df['month'].dropna().unique()]
    if 'started_at' in df.columns and df['started_at'].notna().any():
        return [str(month) for month in df['started_at'].dt.to_period('M').astype(str).unique()]
    if 'date' in df.columns and df['date'].notna().any():
        return [str(month) for month in pd.to_datetime(df['date']).dt.to_period('M').astype(str).unique()]
    return []


def calendar_dates(months=None, start=None, end=None, day_groups=None) -> pd.DatetimeIndex:
    """Calendar dates in the selected months, or in an explicit inclusive range.

    Day-type filters drop weekday or weekend dates. Rider type does not change
    the calendar: it only changes which trips are averaged.
    """
    if start is not None and end is not None:
        dates = pd.date_range(pd.Timestamp(start).normalize(), pd.Timestamp(end).normalize(), freq='D')
    else:
        chunks = []
        for month in dict.fromkeys(str(month) for month in (months or [])):
            period = pd.Period(month, freq='M')
            chunks.append(pd.date_range(period.start_time.normalize(), period.end_time.normalize(), freq='D'))
        dates = chunks[0].append(chunks[1:]) if len(chunks) > 1 else (chunks[0] if chunks else pd.DatetimeIndex([]))
    if len(dates) == 0 or day_groups is None:
        return dates
    groups = pd.Series(dates.dayofweek).map(lambda i: 'Weekend' if i >= 5 else 'Weekday')
    return dates[groups.isin(set(day_groups)).to_numpy()]


def calendar_weekday_counts(dates: pd.DatetimeIndex, weekdays: list[str]) -> pd.Series:
    if len(dates) == 0:
        return pd.Series(0, index=weekdays, dtype='int64')
    counts = pd.Series(dates.day_name()).value_counts()
    return counts.reindex(weekdays).fillna(0).astype(int)


def average_trips_by_weekday_hour(
    df: pd.DataFrame,
    months=None,
    day_groups=None,
    start=None,
    end=None,
) -> tuple[pd.DataFrame, pd.Series]:
    """Average trip starts for each weekday and hour in the current filters.

    The denominator is the number of calendar dates of that weekday in the
    selected months (or in start/end when a caller passes an explicit range).
    A Tuesday with no trips still counts, so the average is not inflated.
    Only weekdays present in the filtered trips are returned. Values are unrounded.
    """
    empty = pd.DataFrame(columns=range(24))
    if df.empty or 'weekday' not in df.columns:
        return empty, pd.Series(dtype='int64')
    allowed = _allowed_weekdays(day_groups)
    visible = [day for day in DAYS if day in set(df['weekday'].dropna()) and day in allowed]
    if not visible:
        return empty, pd.Series(dtype='int64')
    if months is None and start is None:
        months = _months_in_frame(df)
    dates = calendar_dates(months=months, start=start, end=end, day_groups=day_groups)
    day_counts = calendar_weekday_counts(dates, visible)
    day_counts = day_counts[day_counts > 0]
    visible = [day for day in visible if day in day_counts.index]
    if not visible:
        return empty, pd.Series(dtype='int64')
    counts = (
        df.groupby(['weekday', 'hour']).size()
        .unstack(fill_value=0)
        .reindex(index=visible, columns=range(24), fill_value=0)
    )
    averages = counts.div(day_counts, axis=0).astype(float)
    return averages, day_counts


def busiest_average_cell(averages: pd.DataFrame) -> tuple[str, int, float] | None:
    """Weekday, hour, and unrounded average of the busiest cell."""
    if averages.empty or averages.isna().all().all():
        return None
    stacked = averages.stack()
    day, hour = stacked.idxmax()
    return str(day), int(hour), float(stacked.loc[(day, hour)])


def heatmap_figure(averages: pd.DataFrame):
    if averages.empty:
        figure = go.Figure()
        figure.update_layout(title='Average trip starts by weekday and hour', height=320)
        return figure
    # Color and hover use one decimal. The busiest-cell search stays on the unrounded frame.
    labeled = averages.round(1)
    labeled.columns = [fmt_hour(hour) for hour in labeled.columns]
    figure = px.imshow(
        labeled,
        color_continuous_scale='Blues',
        aspect='auto',
        labels={'x': 'Hour of day', 'y': 'Day of week', 'color': 'Avg trips per day'},
        title='Average trip starts by weekday and hour',
    )
    figure.update_traces(hovertemplate='%{y} at %{x}<br>Average trip starts: %{z:.1f}<extra></extra>')
    figure.update_xaxes(
        tickmode='array',
        tickvals=[HOUR_LABELS[hour] for hour in HOUR_TICKS],
        ticktext=[HOUR_LABELS[hour] for hour in HOUR_TICKS],
    )
    figure.update_layout(height=420, margin=dict(l=0, r=10, t=50, b=20))
    return figure


def station_flow_records(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Net flow = trips in minus trips out.

    A trip counts only when both the start and end station names are present.
    Rows missing either name are left out of both the departure and arrival totals.
    """
    columns = ['trips_out', 'trips_in', 'net']
    empty_summary = {'missing_end_station': 0, 'excluded_trips': 0, 'trips_out': 0, 'trips_in': 0}
    if df.empty or 'start_station_name' not in df.columns:
        return pd.DataFrame(columns=columns), empty_summary
    starts = _clean_station_names(df['start_station_name'])
    if 'end_station_name' in df.columns:
        ends = _clean_station_names(df['end_station_name'])
    else:
        ends = pd.Series(pd.NA, index=df.index, dtype='string')
    paired = starts.notna() & ends.notna()
    starts_ok = starts[paired]
    ends_ok = ends[paired]
    trips_out = starts_ok.groupby(starts_ok).size().rename('trips_out')
    trips_in = ends_ok.groupby(ends_ok).size().rename('trips_in')
    flow = pd.concat([trips_out, trips_in], axis=1).fillna(0).astype(int)
    flow['net'] = flow['trips_in'] - flow['trips_out']
    flow.index.name = 'station'
    flow = flow.sort_values(['net', 'station'])
    summary = {
        'missing_end_station': int(ends.isna().sum()),
        'excluded_trips': int((~paired).sum()),
        'trips_out': int(trips_out.sum()) if len(trips_out) else 0,
        'trips_in': int(trips_in.sum()) if len(trips_in) else 0,
    }
    return flow, summary


def net_flow_figure(flow: pd.DataFrame, top_n: int = 12):
    if flow.empty:
        figure = go.Figure()
        figure.update_layout(title='Stations where more trips leave than arrive', height=320)
        return figure
    drains = flow.nsmallest(top_n, 'net').sort_values('net', ascending=False)
    figure = px.bar(
        drains.reset_index(),
        x='net',
        y='station',
        orientation='h',
        text='net',
        title='Stations where more trips leave than arrive',
        labels={'net': 'Trips in minus trips out', 'station': ''},
        color_discrete_sequence=['#e07a3d'],
    )
    figure.update_traces(
        texttemplate='%{text:,}',
        textposition='outside',
        cliponaxis=False,
        hovertemplate='%{y}<br>Net flow: %{x:,}<extra></extra>',
    )
    figure.update_layout(height=520, margin=dict(l=10, r=90, t=55, b=10))
    # First category sits at the bottom, so the most negative station (last) is at the top.
    figure.update_yaxes(categoryorder='array', categoryarray=list(drains.index))
    return figure


def stations_matching(flow: pd.DataFrame, keywords: list[str]) -> pd.DataFrame:
    """Stations whose names contain any keyword, sorted from most negative net flow."""
    if flow.empty:
        return flow.copy()
    pattern = '|'.join(keywords)
    mask = flow.index.astype('string').str.contains(pattern, case=False, na=False)
    matched = flow.loc[mask].sort_values(['net', 'station'])
    return matched.rename(columns={'trips_out': 'Trips out', 'trips_in': 'Trips in', 'net': 'Net'})


def rider_share_by_hour(df: pd.DataFrame) -> pd.DataFrame:
    """Share of each rider group's trips by hour, including hours with zero trips."""
    riders = [rider for rider in ('member', 'casual') if rider in set(df.get('member_casual', []))]
    if df.empty or not riders:
        return pd.DataFrame(columns=['member_casual', 'hour', 'trips', 'share'])
    index = pd.MultiIndex.from_product([riders, range(24)], names=['member_casual', 'hour'])
    counts = (
        df.groupby(['member_casual', 'hour']).size()
        .reindex(index, fill_value=0)
        .rename('trips')
        .reset_index()
    )
    totals = counts.groupby('member_casual')['trips'].transform('sum')
    counts['share'] = 0.0
    nonzero = totals > 0
    counts.loc[nonzero, 'share'] = counts.loc[nonzero, 'trips'] / totals[nonzero] * 100
    return counts


def rider_hour_figure(shares: pd.DataFrame):
    if shares.empty:
        figure = go.Figure()
        figure.update_layout(title='When each rider group starts trips', height=320)
        return figure
    figure = px.line(
        shares,
        x='hour',
        y='share',
        color='member_casual',
        color_discrete_map=RIDER_COLORS,
        category_orders={'member_casual': ['member', 'casual']},
        markers=True,
        title='When each rider group starts trips',
        labels={'hour': 'Hour of day', 'share': "Share of that group's trips (%)", 'member_casual': ''},
    )
    figure.update_xaxes(
        tickmode='array',
        tickvals=HOUR_TICKS,
        ticktext=[HOUR_LABELS[hour] for hour in HOUR_TICKS],
    )
    figure.update_layout(
        height=440,
        margin=dict(l=10, r=10, t=70, b=10),
        legend=dict(orientation='h', yanchor='bottom', y=1.02, x=0),
        yaxis_ticksuffix='%',
    )
    figure.update_traces(hovertemplate='%{fullData.name}<br>%{x}<br>%{y:.1f}% of that group<extra></extra>')
    return figure
