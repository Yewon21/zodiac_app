"""
STEP 4: FITS 다운로드 스크립트
- MAST가 서비스하는 Pan-STARRS1(PS1) 이미지 커트아웃 API를 이용해서
  dso_targets.csv에 있는 13개 천체의 실제 관측 FITS 이미지를 받아온다.
- 공식 API 문서: https://outerspace.stsci.edu/display/PANSTARRS/PS1+Image+Cutout+Service

사용법 (로컬에서, 인터넷 되는 환경에서 1회 실행):
    cd src
    python3 fetch_fits.py
"""
import os
import time
import requests
import pandas as pd

from astro_calc import hms_to_deg, dms_to_deg

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
FITS_DIR = os.path.join(DATA_DIR, "fits")

PS1_FILENAME_URL = "https://ps1images.stsci.edu/cgi-bin/ps1filenames.py"
PS1_CUTOUT_URL = "https://ps1images.stsci.edu/cgi-bin/fitscut.cgi"


def get_ps1_filename(ra, dec, filt="i"):
    """해당 좌표를 찍은 PS1 이미지의 파일명을 조회"""
    params = {"ra": ra, "dec": dec, "filters": filt}
    r = requests.get(PS1_FILENAME_URL, params=params, timeout=30)
    r.raise_for_status()
    lines = r.text.strip().split("\n")
    if len(lines) < 2:
        return None
    header = lines[0].split()
    idx = header.index("filename")
    row = lines[1].split()
    return row[idx]


def download_ps1_cutout(ra, dec, filename, size_pix=480):
    """실제 FITS 커트아웃 바이트를 다운로드 (size_pix: 0.25"/pixel 기준, 480 -> 약 2분(arcmin) 시야)"""
    params = {"ra": ra, "dec": dec, "size": size_pix, "format": "fits", "red": filename}
    r = requests.get(PS1_CUTOUT_URL, params=params, timeout=60)
    r.raise_for_status()
    return r.content


def fetch_one(ra, dec, out_path, filt="i", size_pix=480):
    fn = get_ps1_filename(ra, dec, filt)
    if fn is None:
        raise RuntimeError(f"RA={ra}, Dec={dec} 위치에 PS1 이미지가 없습니다.")
    data = download_ps1_cutout(ra, dec, fn, size_pix)
    with open(out_path, "wb") as f:
        f.write(data)


def main():
    os.makedirs(FITS_DIR, exist_ok=True)
    df = pd.read_csv(os.path.join(DATA_DIR, "dso_targets.csv"))
    df["ra_deg"] = df.apply(lambda r: hms_to_deg(r.ra_h, r.ra_m, r.ra_s), axis=1)
    df["dec_deg"] = df.apply(lambda r: dms_to_deg(r.dec_sign, r.dec_d, r.dec_m, r.dec_s), axis=1)

    for _, row in df.iterrows():
        out_path = os.path.join(FITS_DIR, f"{row.constellation_kr}.fits")
        if os.path.exists(out_path):
            print(f"[건너뜀] {row.constellation_kr} ({row.object_name}) - 이미 존재함")
            continue
        print(f"[다운로드 중] {row.constellation_kr} ({row.object_name}) RA={row.ra_deg:.3f} Dec={row.dec_deg:.3f} ...")
        try:
            fetch_one(row.ra_deg, row.dec_deg, out_path)
            print(f"  -> 저장 완료: {out_path}")
        except Exception as e:
            print(f"  !! 실패: {e}")
        time.sleep(1)  # 서버에 부담 안 주게 살짝 쉬기

    print("\n모두 완료! data/fits/ 폴더를 확인해보세요.")


if __name__ == "__main__":
    main()
