"""Download a public monthly Bluebikes data ZIP and extract CSVs locally."""
import argparse
from pathlib import Path
import zipfile
import requests

OFFICIAL_URL = 'https://s3.amazonaws.com/hubway-data/{month}-bluebikes-tripdata.zip'


def project_data_dir() -> Path:
    return Path(__file__).resolve().parent / 'data'


def _valid_month(month: str) -> bool:
    return len(month) == 6 and month.isdigit() and 1 <= int(month[4:]) <= 12


def _download_zip(url: str, destination: Path) -> None:
    partial = destination.with_suffix(destination.suffix + '.partial')
    with requests.get(url, timeout=120, stream=True) as response:
        response.raise_for_status()
        with partial.open('wb') as handle:
            for chunk in response.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    handle.write(chunk)
    partial.replace(destination)


def _extract_csvs(archive_path: Path, folder: Path) -> list[Path]:
    saved = []
    with zipfile.ZipFile(archive_path) as archive:
        members = [
            item for item in archive.infolist()
            if item.filename.lower().endswith('.csv') and not item.is_dir()
        ]
        if not members:
            raise ValueError('No CSV files found inside the downloaded archive')
        for item in members:
            dest = folder / Path(item.filename).name
            with archive.open(item) as src, dest.open('wb') as out:
                while True:
                    piece = src.read(1024 * 1024)
                    if not piece:
                        break
                    out.write(piece)
            saved.append(dest)
    return sorted(saved)


def ensure_month(month: str = '202610', folder: Path | None = None) -> list[Path]:
    """Return trip CSVs, downloading the official ZIP only when the folder has none.

    The folder is next to this file unless a caller passes one. Existing CSVs are
    not replaced, so a cloud restart and a local run analyze the same official file.
    """
    if not _valid_month(month):
        raise ValueError('Month must be YYYYMM')
    folder = Path(folder) if folder is not None else project_data_dir()
    folder.mkdir(parents=True, exist_ok=True)
    existing = sorted(path for path in folder.glob('*.csv') if path.is_file())
    if existing:
        return existing
    destination = folder / f'{month}-bluebikes-tripdata.zip'
    if not destination.is_file():
        _download_zip(OFFICIAL_URL.format(month=month), destination)
    return _extract_csvs(destination, folder)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--month', default='202610', help='YYYYMM, e.g. 202610')
    args = parser.parse_args()
    if not _valid_month(args.month):
        parser.error('Month must be YYYYMM')
    folder = project_data_dir()
    folder.mkdir(parents=True, exist_ok=True)
    url = OFFICIAL_URL.format(month=args.month)
    destination = folder / f'{args.month}-bluebikes-tripdata.zip'
    print('Downloading', url)
    _download_zip(url, destination)
    for path in _extract_csvs(destination, folder):
        print('Saved', path)
    print('Done. Run: streamlit run app.py')


if __name__ == '__main__':
    main()
