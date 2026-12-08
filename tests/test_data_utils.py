import pandas as pd
from data_utils import load_trips


def test_load_trips_filters_invalid_and_duplicates(tmp_path):
    f = tmp_path / 'rides.csv'
    pd.DataFrame([
        {'ride_id':'a','started_at':'2026-10-05 08:00:00','ended_at':'2026-10-05 08:20:00','start_station_name':'Station A','member_casual':'member'},
        {'ride_id':'a','started_at':'2026-10-05 08:00:00','ended_at':'2026-10-05 08:20:00','start_station_name':'Station A','member_casual':'member'},
        {'ride_id':'b','started_at':'2026-10-05 10:00:00','ended_at':'2026-10-05 09:00:00','start_station_name':'Station B','member_casual':'casual'},
    ]).to_csv(f,index=False)
    result, audit = load_trips([f])
    assert len(result)==1
    assert audit['raw_rows']==3 and audit['excluded_rows']==2
    assert result.iloc[0]['hour']==8 and result.iloc[0]['weekday']=='Monday'
    assert audit['missing_end_station']==0


def test_missing_end_station_is_kept_and_counted(tmp_path):
    f = tmp_path / 'rides.csv'
    pd.DataFrame([
        {'ride_id':'a','started_at':'2026-10-05 08:00:00','ended_at':'2026-10-05 08:20:00','start_station_name':' Station A ','end_station_name':' Station B ','member_casual':'member'},
        {'ride_id':'b','started_at':'2026-10-05 09:00:00','ended_at':'2026-10-05 09:20:00','start_station_name':'Station A','end_station_name':'','member_casual':'casual'},
        {'ride_id':'c','started_at':'2026-10-05 10:00:00','ended_at':'2026-10-05 10:25:00','start_station_name':'Station A','end_station_name':'   ','member_casual':'member'},
    ]).to_csv(f, index=False)
    result, audit = load_trips([f])
    assert len(result)==3
    assert audit['missing_end_station']==2
    assert audit['clean_rows']==3
    kept = result.loc[result['ride_id']=='a', 'end_station_name'].item()
    assert kept=='Station B'
    assert result['end_station_name'].isna().sum()==2
