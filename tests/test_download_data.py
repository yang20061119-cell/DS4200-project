import zipfile
from download_data import ensure_month


def test_ensure_month_keeps_existing_csv_without_network(tmp_path, monkeypatch):
    csv_path = tmp_path / 'already-here.csv'
    csv_path.write_text('ride_id\n1\n')

    def fail_get(*args, **kwargs):
        raise AssertionError('network download should not run when a CSV is already present')

    monkeypatch.setattr('download_data.requests.get', fail_get)
    found = ensure_month('202610', tmp_path)
    assert found == [csv_path]


def test_ensure_month_extracts_local_zip(tmp_path, monkeypatch):
    archive_path = tmp_path / '202610-bluebikes-tripdata.zip'
    with zipfile.ZipFile(archive_path, 'w') as archive:
        archive.writestr('202610-bluebikes-tripdata.csv', 'ride_id\n1\n')

    def fail_get(*args, **kwargs):
        raise AssertionError('network download should not run when the ZIP is already present')

    monkeypatch.setattr('download_data.requests.get', fail_get)
    found = ensure_month('202610', tmp_path)
    assert len(found) == 1
    assert found[0].name == '202610-bluebikes-tripdata.csv'
    assert found[0].read_text() == 'ride_id\n1\n'


def test_ensure_month_rejects_bad_month(tmp_path):
    try:
        ensure_month('202613', tmp_path)
    except ValueError as err:
        assert 'YYYYMM' in str(err)
    else:
        raise AssertionError('expected ValueError')
