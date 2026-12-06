"""DS 4200 Bluebikes trip-history dashboard, with real uploaded/downloaded CSVs."""
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st
from data_utils import load_trips
from download_data import ensure_month

st.set_page_config(page_title='Bluebikes | Usage Explorer', page_icon='🚲', layout='wide')
st.title('🚲 Boston Bluebikes | Usage Explorer')
st.caption('DS 4200 Data Visualization • Yonglin Yang, Amir Ablassanov, Neel • Public trip records')
st.markdown(
    '**Questions:** Where do trips start most often? When do people ride? How do member and casual patterns differ?'
)
st.markdown(
    'Each chart uses official Bluebikes trip records. A trip is one ride, not one person. '
    'Use the sidebar to change the month, rider type, or weekday/weekend — every chart updates together.'
)

RIDER_COLORS = {'member': '#1f4e79', 'casual': '#e07a3d'}
STATION_COLOR = '#1f4e79'

DATA_DIR = Path(__file__).resolve().parent / 'data'
available = sorted(path for path in DATA_DIR.glob('*.csv') if path.is_file())
if not available:
    with st.spinner('Downloading the official October 2026 Bluebikes trip file…'):
        try:
            available = ensure_month('202610', DATA_DIR)
        except Exception as err:
            st.error(f'Could not download the official October 2026 trip file: {err}')
            st.markdown('[Download official Bluebikes trip records](https://bluebikes.com/system-data)')
            st.stop()
if not available:
    st.warning('No trip CSV found. Run `python download_data.py --month 202610` or place an official Bluebikes trip CSV in the `data/` folder.')
    st.markdown('[Download official Bluebikes trip records](https://bluebikes.com/system-data)')
    st.stop()

st.sidebar.header('Filters')
st.sidebar.caption('Start with the defaults, then narrow the view. Clearing every option in a filter hides the charts.')
selected_paths = st.sidebar.multiselect('Trip data files', options=[str(p) for p in available], default=[str(available[-1])], format_func=lambda p:Path(p).name)
if not selected_paths:
    st.info('Select one or more data files in the sidebar.'); st.stop()

@st.cache_data(show_spinner='Reading and cleaning trip data…')
def read_selected(paths):
    return load_trips(list(paths))

try:
    raw, audit = read_selected(tuple(selected_paths))
except Exception as err:
    st.error(f'Data loading failed: {err}'); st.stop()

if raw.empty:
    st.error('No valid trips remain after the data quality filters.'); st.stop()

months = sorted(raw['month'].unique())
selected_months = st.sidebar.multiselect('Months', months, default=months)
users = st.sidebar.multiselect('Rider type', ['member','casual'], default=['member','casual'])
periods = st.sidebar.multiselect('Day type', ['Weekday','Weekend'], default=['Weekday','Weekend'])
df = raw[raw['month'].isin(selected_months) & raw['member_casual'].isin(users) & raw['day_group'].isin(periods)].copy()
if df.empty:
    st.info('No rides match the selected filters.'); st.stop()

span = f"{df['started_at'].min():%b %d, %Y} – {df['started_at'].max():%b %d, %Y}"
st.caption(f'Showing trips that start between {span}.')

metrics = st.columns(4)
metrics[0].metric('Trips in selection', f'{len(df):,}')
metrics[1].metric('Unique start stations', f"{df['start_station_name'].nunique():,}")
metrics[2].metric('Median trip (minutes)', f"{df['duration_min'].median():.1f}")
metrics[3].metric('Member share', f"{100 * (df['member_casual']=='member').mean():.1f}%")

st.subheader('1 · Which stations generate the most rides?')
st.markdown('Bar length is the number of trips that **start** at each station. The station at the top is the busiest origin in the current filters.')
top = df['start_station_name'].value_counts().head(12).rename_axis('Station').reset_index(name='Trips')
top = top.sort_values('Trips')
fig = px.bar(
    top, x='Trips', y='Station', orientation='h', text='Trips',
    title='Top 12 stations by trip starts',
)
fig.update_traces(
    marker_color=STATION_COLOR,
    texttemplate='%{text:,}',
    textposition='outside',
    cliponaxis=False,
    hovertemplate='%{y}<br>Trip starts: %{x:,}<extra></extra>',
)
fig.update_layout(
    height=520,
    margin=dict(l=10, r=80, t=55, b=10),
    xaxis_title='Trip starts',
    yaxis_title='',
)
st.plotly_chart(fig, width='stretch')
st.caption('These counts are recorded departures, not dock capacity or how many bikes are there right now.')

st.subheader('2 · When do riders use Bluebikes?')
st.markdown('Each cell is the number of trips that started on that weekday and hour. Darker blue means more trips.')
weekday_order = ['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday']
visible_days = [day for day in weekday_order if day in set(df['weekday'])]
heat = df.groupby(['weekday','hour'], as_index=False).size().rename(columns={'size': 'Trips'})
pivot = (
    heat.pivot(index='weekday', columns='hour', values='Trips')
    .reindex(index=visible_days, columns=range(24))
    .fillna(0)
)
fig = px.imshow(
    pivot,
    labels={'x': 'Hour of day (0–23)', 'y': 'Day of week', 'color': 'Trip starts'},
    aspect='auto',
    color_continuous_scale='Blues',
    title='Trip starts by weekday and hour',
)
fig.update_traces(hovertemplate='%{y} at %{x}:00<br>Trip starts: %{z:,.0f}<extra></extra>')
fig.update_layout(height=420, margin=dict(l=0, r=10, t=50, b=20))
fig.update_xaxes(dtick=1)
st.plotly_chart(fig, width='stretch')
busiest = heat.loc[heat['Trips'].idxmax()]
day_coverage = df.groupby('weekday')['date'].nunique()
coverage_note = ', '.join(f"{day} × {int(day_coverage[day])}" for day in visible_days if day in day_coverage.index)
st.caption(
    f"Busiest cell in this selection: {busiest['weekday']} at {int(busiest['hour']):02d}:00 "
    f"({int(busiest['Trips']):,} trip starts). "
    f"This is a total, not a per-day average. Dates included: {coverage_note}."
)

st.subheader('3 · How do members and casual riders differ?')
st.markdown(
    '**Member** trips use a pass. **Casual** trips are single rides or day passes. '
    'Blue is member and orange is casual in both charts. The left chart is how many trips; the right chart is a typical trip length.'
)
left, right = st.columns(2)
counts = (
    df.groupby('member_casual').size().rename('Trips').reset_index()
    .sort_values('member_casual')
)
fig = px.bar(
    counts, x='member_casual', y='Trips', color='member_casual', text='Trips',
    title='Trip volume by rider type',
    color_discrete_map=RIDER_COLORS,
    category_orders={'member_casual': ['member', 'casual']},
    labels={'member_casual': 'Rider type', 'Trips': 'Trip starts'},
)
fig.update_traces(texttemplate='%{text:,}', textposition='outside', cliponaxis=False)
fig.update_layout(showlegend=False, yaxis_range=[0, max(counts['Trips'].max() * 1.18, 1)])
left.plotly_chart(fig, width='stretch')
med = (
    df.groupby('member_casual')['duration_min'].median().round(1)
    .rename('Median minutes').reset_index()
)
fig = px.bar(
    med, x='member_casual', y='Median minutes', color='member_casual', text='Median minutes',
    title='Typical trip duration (median)',
    color_discrete_map=RIDER_COLORS,
    category_orders={'member_casual': ['member', 'casual']},
    labels={'member_casual': 'Rider type', 'Median minutes': 'Median duration (minutes)'},
)
fig.update_traces(texttemplate='%{text:.1f}', textposition='outside', cliponaxis=False)
fig.update_layout(showlegend=False, yaxis_range=[0, max(med['Median minutes'].max() * 1.25, 1)])
right.plotly_chart(fig, width='stretch')
member_n = int(counts.loc[counts['member_casual'] == 'member', 'Trips'].sum()) if (counts['member_casual'] == 'member').any() else 0
casual_n = int(counts.loc[counts['member_casual'] == 'casual', 'Trips'].sum()) if (counts['member_casual'] == 'casual').any() else 0
med_map = dict(zip(med['member_casual'], med['Median minutes']))
duration_bits = [
    f"{rider} median {med_map[rider]:.1f} min" for rider in ('member', 'casual') if rider in med_map
]
st.caption(
    f"In this selection: {member_n:,} member trips and {casual_n:,} casual trips"
    + (f" ({'; '.join(duration_bits)})." if duration_bits else '.')
    + ' These are trip records, not unique people. The median is used so a few very long rides do not set the typical length.'
)

st.subheader('4 · Where are those stations?')
st.markdown('Circle size and color both show how many trips start at that station. Hover a circle to read the station name.')
if {'start_lat','start_lng'}.issubset(df.columns):
    coords = df.dropna(subset=['start_lat','start_lng']).copy()
    coords = coords[coords['start_lat'].between(41.5, 43) & coords['start_lng'].between(-72, -69)]
    if not coords.empty:
        coords = coords.groupby('start_station_name', as_index=False).agg(
            start_lat=('start_lat', 'median'),
            start_lng=('start_lng', 'median'),
            trips=('start_station_name', 'size'),
        )
        fig = px.scatter_map(
            coords,
            lat='start_lat',
            lon='start_lng',
            size='trips',
            color='trips',
            hover_name='start_station_name',
            hover_data={'trips': ':,', 'start_lat': False, 'start_lng': False},
            color_continuous_scale='Blues',
            size_max=28,
            zoom=11,
            map_style='open-street-map',
            title='Trip starts by station location',
            labels={'trips': 'Trip starts'},
        )
        fig.update_layout(height=560, margin=dict(l=0, r=0, t=50, b=0))
        st.plotly_chart(fig, width='stretch')
        st.caption(
            f"{len(coords):,} stations with coordinates in Greater Boston. "
            'The map shows where trips begin. It does not show live bike or dock availability.'
        )
    else:
        st.info('No usable station coordinates in the selected records.')
else:
    st.info('Station coordinates are not present in these files, so the map is hidden.')

with st.expander('Data quality, sources & limitations'):
    st.write(
        f"Rows read: {audit['raw_rows']:,} · Rows retained: {audit['clean_rows']:,} · "
        f"Rows removed: {audit['excluded_rows']:,}"
    )
    st.write(
        f"Duplicate ride IDs removed: {audit['duplicate_ride_ids']:,} · "
        f"Missing start or end time: {audit['missing_timestamps']:,} · "
        f"Duration under 1 minute or over 24 hours: {audit['invalid_duration']:,} · "
        f"Missing start station: {audit['missing_start_station']:,} · "
        f"Unrecognized rider type: {audit['unrecognized_rider_type']:,}"
    )
    st.write('A row can fail more than one check, so those issue counts can overlap. The “rows removed” total counts each dropped row once, including duplicate ride IDs.')
    st.write('This is observational trip-history data. It does not establish why people ride or reveal individual demographics. Only the imported months are represented.')
    st.markdown('**Source:** [Bluebikes official system data](https://bluebikes.com/system-data). The project is independent and not endorsed by Boston Bikes.')
    st.write('Partner outreach: Boston Bikes was contacted; no response reported. User feedback and any later partner involvement should be documented accurately.')

st.download_button('Export filtered trip summary (daily counts)', df.groupby('date').size().rename('trips').reset_index().to_csv(index=False), file_name='daily_trip_counts.csv',mime='text/csv')
