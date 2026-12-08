import pandas as pd
from chart_utils import (
    average_trips_by_weekday_hour,
    busiest_average_cell,
    rider_share_by_hour,
    station_flow_records,
    stations_matching,
)


def _trips(rows):
    frame = pd.DataFrame(rows)
    frame['started_at'] = pd.to_datetime(frame['started_at'])
    frame['hour'] = frame['started_at'].dt.hour
    frame['weekday'] = frame['started_at'].dt.day_name()
    frame['date'] = frame['started_at'].dt.date
    frame['day_group'] = frame['started_at'].dt.dayofweek.map(lambda i: 'Weekend' if i >= 5 else 'Weekday')
    return frame


def test_heatmap_average_uses_unrounded_values_and_selected_days_only():
    # Four Mondays with 8 trips at 8am (average 2.0).
    # Five Thursdays with 9 trips at 5pm (average 1.8). Rounding both to 2 would hide the winner.
    rows = []
    for day in (5, 12, 19, 26):
        rows.append({'started_at': f'2026-10-{day:02d} 08:00:00', 'member_casual': 'member'})
        rows.append({'started_at': f'2026-10-{day:02d} 08:00:00', 'member_casual': 'member'})
    for day in (1, 8, 15, 22, 29):
        rows.append({'started_at': f'2026-10-{day:02d} 17:00:00', 'member_casual': 'member'})
        if day != 29:
            rows.append({'started_at': f'2026-10-{day:02d} 17:00:00', 'member_casual': 'member'})
    # 8 Monday trips / 4 days = 2. 9 Thursday trips / 5 days = 1.8.
    frame = _trips(rows)
    weekend = frame[frame['day_group'] == 'Weekend']
    averages, counts = average_trips_by_weekday_hour(weekend)
    assert averages.empty or set(averages.index).isdisjoint({'Monday', 'Thursday'})

    averages, counts = average_trips_by_weekday_hour(frame)
    assert list(averages.index) == ['Monday', 'Thursday']
    assert counts['Monday'] == 4 and counts['Thursday'] == 5
    assert averages.loc['Monday', 8] == 2
    assert averages.loc['Thursday', 17] == 1.8
    assert busiest_average_cell(averages) == ('Monday', 8, 2.0)


def test_station_net_flow_is_in_minus_out_and_skips_incomplete_trips():
    # Two Alpha→Beta and one Beta→Alpha. Missing or blank endpoints do not count as in or out.
    frame = pd.DataFrame([
        {'start_station_name': 'Alpha', 'end_station_name': 'Beta'},
        {'start_station_name': 'Alpha', 'end_station_name': 'Beta'},
        {'start_station_name': 'Beta', 'end_station_name': 'Alpha'},
        {'start_station_name': 'Alpha', 'end_station_name': pd.NA},
        {'start_station_name': 'Alpha', 'end_station_name': '   '},
        {'start_station_name': '  ', 'end_station_name': 'Beta'},
        {'start_station_name': 'Brigham Circle', 'end_station_name': 'Longwood Ave'},
    ])
    flow, summary = station_flow_records(frame)
    assert summary['missing_end_station'] == 2
    assert summary['excluded_trips'] == 3
    assert flow.loc['Alpha', 'trips_out'] == 2
    assert flow.loc['Alpha', 'trips_in'] == 1
    assert flow.loc['Alpha', 'net'] == -1
    assert flow.loc['Beta', 'trips_out'] == 1
    assert flow.loc['Beta', 'trips_in'] == 2
    assert flow.loc['Beta', 'net'] == 1
    matched = stations_matching(flow, ['Brigham', 'Longwood'])
    assert set(matched.index) == {'Brigham Circle', 'Longwood Ave'}
    assert matched.loc['Brigham Circle', 'Net'] == -1
    assert matched.loc['Longwood Ave', 'Net'] == 1


def test_heatmap_divides_by_calendar_days_not_days_with_trips():
    # Eight Monday trips on a single Monday, nine Thursday trips on a single Thursday.
    # October 2026 has four Mondays and five Thursdays. Counting only dates that
    # have trips would call Thursday busier (9 vs 8). The daily average does not.
    rows = [{'started_at': '2026-10-05 08:00:00', 'member_casual': 'member'}] * 8
    rows += [{'started_at': '2026-10-01 17:00:00', 'member_casual': 'member'}] * 9
    frame = _trips(rows)
    averages, counts = average_trips_by_weekday_hour(frame, months=['2026-10'])
    assert counts['Monday'] == 4
    assert counts['Thursday'] == 5
    assert averages.loc['Monday', 8] == 2
    assert averages.loc['Thursday', 17] == 1.8
    assert averages.loc['Monday', 0] == 0
    assert busiest_average_cell(averages) == ('Monday', 8, 2.0)


def test_busiest_cell_uses_unrounded_average():
    # Both cells round to 4, and Monday comes first, so a rounded search would pick Monday.
    averages = pd.DataFrame(
        [[3.5, 0.0], [0.0, 3.6]],
        index=['Monday', 'Thursday'],
        columns=[8, 17],
    )
    assert busiest_average_cell(averages.round(0))[:2] == ('Monday', 8)
    assert busiest_average_cell(averages) == ('Thursday', 17, 3.6)


def test_weekend_only_heatmap_hides_weekdays():
    rows = [
        {'started_at': '2026-10-03 11:00:00', 'member_casual': 'casual'},  # Saturday
        {'started_at': '2026-10-04 12:00:00', 'member_casual': 'casual'},  # Sunday
        {'started_at': '2026-10-05 08:00:00', 'member_casual': 'member'},  # Monday, filtered out
    ]
    frame = _trips(rows)
    weekend = frame[frame['day_group'] == 'Weekend']
    averages, counts = average_trips_by_weekday_hour(
        weekend, months=['2026-10'], day_groups=['Weekend'],
    )
    assert list(averages.index) == ['Saturday', 'Sunday']
    assert counts['Saturday'] == 5
    assert counts['Sunday'] == 4
    assert averages.loc['Saturday', 11] == 0.2
    assert averages.loc['Sunday', 12] == 0.25
    assert averages.loc['Saturday', 0] == 0


def test_rider_share_includes_hours_with_zero_trips():
    frame = _trips([
        {'started_at': '2026-10-05 08:00:00', 'member_casual': 'member'},
        {'started_at': '2026-10-05 08:30:00', 'member_casual': 'member'},
        {'started_at': '2026-10-05 12:00:00', 'member_casual': 'casual'},
    ])
    shares = rider_share_by_hour(frame)
    assert set(shares['hour']) == set(range(24))
    member = shares[shares['member_casual'] == 'member']
    casual = shares[shares['member_casual'] == 'casual']
    assert len(member) == 24 and len(casual) == 24
    assert member.loc[member['hour'] == 0, 'trips'].item() == 0
    assert member.loc[member['hour'] == 8, 'share'].item() == 100
    assert casual.loc[casual['hour'] == 12, 'share'].item() == 100


def test_empty_frames_do_not_raise():
    empty = pd.DataFrame(columns=['started_at', 'weekday', 'hour', 'date', 'member_casual', 'start_station_name', 'end_station_name'])
    averages, _counts = average_trips_by_weekday_hour(empty)
    assert averages.empty
    assert busiest_average_cell(averages) is None
    flow, summary = station_flow_records(empty)
    assert flow.empty and summary['trips_out'] == 0
    assert stations_matching(flow, ['Brigham']).empty
    assert rider_share_by_hour(empty).empty
