"""
STEP 2: 핵심 계산 함수
- 적경/적위(hms, dms) -> 십진수 도(degree) 변환
- 율리우스 적일(Julian Date), 항성시(Sidereal Time) 계산
- 적도좌표계 -> 지평좌표계 변환 (지구과학2 06-01 핵심)
- 전통/실제 별자리 날짜표 조회
"""
import math
import datetime
import pandas as pd
import os

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")


# ---------------------------------------------------------
# 1. 좌표 단위 변환
# ---------------------------------------------------------
def hms_to_deg(h, m, s):
    """적경(시,분,초) -> 도(degree). 1시간 = 15도"""
    return (h + m / 60 + s / 3600) * 15


def dms_to_deg(sign, d, m, s):
    """적위(도,분,초) -> 도(degree)"""
    val = d + m / 60 + s / 3600
    return val if sign == "+" else -val


# ---------------------------------------------------------
# 2. 율리우스 적일 & 항성시 계산
# ---------------------------------------------------------
def to_julian_date(dt: datetime.datetime) -> float:
    """UTC datetime -> Julian Date (표준 천문 공식)"""
    y, m = dt.year, dt.month
    d = dt.day + (dt.hour + dt.minute / 60 + dt.second / 3600) / 24
    if m <= 2:
        y -= 1
        m += 12
    A = y // 100
    B = 2 - A + A // 4
    jd = math.floor(365.25 * (y + 4716)) + math.floor(30.6001 * (m + 1)) + d + B - 1524.5
    return jd


def greenwich_sidereal_time_deg(jd: float) -> float:
    """Julian Date -> 그리니치 항성시(GST, 도 단위)"""
    T = (jd - 2451545.0) / 36525.0
    gst = (280.46061837
           + 360.98564736629 * (jd - 2451545.0)
           + 0.000387933 * T ** 2
           - T ** 3 / 38710000.0)
    return gst % 360


def local_sidereal_time_deg(jd: float, longitude_deg: float) -> float:
    """관측지 경도(동경 +)를 반영한 지방 항성시(LST, 도 단위)"""
    gst = greenwich_sidereal_time_deg(jd)
    lst = (gst + longitude_deg) % 360
    return lst


# ---------------------------------------------------------
# 3. 적도좌표계 -> 지평좌표계 변환 (지2 06-01 핵심 공식)
# ---------------------------------------------------------
def equatorial_to_horizontal(ra_deg, dec_deg, lat_deg, lst_deg):
    """
    적경(ra_deg), 적위(dec_deg), 관측 위도(lat_deg), 지방항성시(lst_deg)
    -> 고도(altitude_deg), 방위각(azimuth_deg)

    시간각 H = LST - RA
    sin(alt) = sin(lat)sin(dec) + cos(lat)cos(dec)cos(H)
    """
    H = math.radians((lst_deg - ra_deg) % 360)
    lat = math.radians(lat_deg)
    dec = math.radians(dec_deg)

    sin_alt = math.sin(lat) * math.sin(dec) + math.cos(lat) * math.cos(dec) * math.cos(H)
    alt = math.asin(max(-1.0, min(1.0, sin_alt)))

    cos_az = (math.sin(dec) - math.sin(alt) * math.sin(lat)) / (math.cos(alt) * math.cos(lat) + 1e-12)
    cos_az = max(-1.0, min(1.0, cos_az))
    az = math.acos(cos_az)
    if math.sin(H) > 0:
        az = 2 * math.pi - az

    return math.degrees(alt), math.degrees(az)


def altitude_at(ra_deg, dec_deg, lat_deg, lon_deg, dt_utc: datetime.datetime):
    """특정 UTC 시각에 이 별의 고도/방위각을 바로 계산하는 편의 함수"""
    jd = to_julian_date(dt_utc)
    lst = local_sidereal_time_deg(jd, lon_deg)
    return equatorial_to_horizontal(ra_deg, dec_deg, lat_deg, lst)


# ---------------------------------------------------------
# 4. 별자리 날짜표 조회 (전통 vs 실제)
# ---------------------------------------------------------
def _load_zodiac_table(filename):
    return pd.read_csv(os.path.join(DATA_DIR, filename))


def _match_date(row, month, day):
    if row.start_month <= row.end_month:
        return (month, day) >= (row.start_month, row.start_day) and (month, day) <= (row.end_month, row.end_day)
    else:  # 연말~연초를 넘어가는 구간 (예: 12/22 ~ 1/19)
        return (month, day) >= (row.start_month, row.start_day) or (month, day) <= (row.end_month, row.end_day)


def get_traditional_zodiac(month, day):
    df = _load_zodiac_table("traditional_zodiac.csv")
    for _, row in df.iterrows():
        if _match_date(row, month, day):
            return row.constellation_kr, row.constellation_en
    return None, None


def get_real_zodiac(month, day):
    df = _load_zodiac_table("modern_zodiac.csv")
    for _, row in df.iterrows():
        if _match_date(row, month, day):
            return row.constellation_kr, row.constellation_en
    return None, None


def load_stars():
    df = pd.read_csv(os.path.join(DATA_DIR, "stars.csv"))
    df["ra_deg"] = df.apply(lambda r: hms_to_deg(r.ra_h, r.ra_m, r.ra_s), axis=1)
    df["dec_deg"] = df.apply(lambda r: dms_to_deg(r.dec_sign, r.dec_d, r.dec_m, r.dec_s), axis=1)
    return df


# ---------------------------------------------------------
# 5. 진짜 "분석" 함수: 오늘 밤 이 별자리가 몇 시간 보이는지,
#    최고 고도와 가장 잘 보이는 시각까지 계산해서 반환
# ---------------------------------------------------------
def analyze_visibility(constellation_kr, lat_deg, lon_deg, month, day, year=2024):
    stars = load_stars()
    sub = stars[stars["constellation_kr"] == constellation_kr]
    base_date = datetime.date(year, month, day)

    hours = [h / 2 for h in range(36, 61)]  # 18.0 ~ 30.0, 0.5시간 간격
    best_alt = -90.0
    best_hour = None
    visible_steps = 0

    for h in hours:
        actual_h = h % 24
        the_date = base_date + datetime.timedelta(days=1 if h >= 24 else 0)
        dt_local = datetime.datetime(the_date.year, the_date.month, the_date.day,
                                      int(actual_h), int(round((actual_h % 1) * 60)))
        dt_utc = dt_local - datetime.timedelta(hours=9)  # KST -> UTC

        alts = [altitude_at(row.ra_deg, row.dec_deg, lat_deg, lon_deg, dt_utc)[0]
                for _, row in sub.iterrows()]
        avg_alt = sum(alts) / len(alts)

        if avg_alt > 0:
            visible_steps += 1
        if avg_alt > best_alt:
            best_alt = avg_alt
            best_hour = actual_h

    return {
        "max_altitude": best_alt,
        "best_hour": best_hour,
        "visible_hours": visible_steps * 0.5,
    }


def get_opposite_date(month, day):
    """약 6개월(182일) 뒤 날짜를 계산 (자정에 보이는 반대편 별자리 찾기용)"""
    dummy_year = 2001  # 평년으로 고정해서 2/29 문제 방지
    d = min(day, 28) if (month, day) == (2, 29) else day
    base = datetime.date(dummy_year, month, d)
    opp = base + datetime.timedelta(days=182)
    return opp.month, opp.day


# ---------------------------------------------------------
# 6. STEP 4용: 별자리별 대표 딥스카이 천체(DSO) 정보 조회
# ---------------------------------------------------------
def load_dso_targets():
    df = pd.read_csv(os.path.join(DATA_DIR, "dso_targets.csv"))
    df["ra_deg"] = df.apply(lambda r: hms_to_deg(r.ra_h, r.ra_m, r.ra_s), axis=1)
    df["dec_deg"] = df.apply(lambda r: dms_to_deg(r.dec_sign, r.dec_d, r.dec_m, r.dec_s), axis=1)
    return df


def get_dso_info(constellation_kr):
    df = load_dso_targets()
    row = df[df["constellation_kr"] == constellation_kr]
    if row.empty:
        return None
    row = row.iloc[0]
    return {
        "object_name": row.object_name,
        "object_type": row.object_type,
        "description": row.description,
        "ra_deg": row.ra_deg,
        "dec_deg": row.dec_deg,
    }


# ---------------------------------------------------------
# 7. STEP 5용: 세차운동 정량 분석 (심화)
# ---------------------------------------------------------
PRECESSION_RATE_ARCSEC_PER_YEAR = 50.290966  # 세차운동 속도 (IAU 공인값, 각초/년)


def precession_shift_deg(years_ago):
    """years_ago년 동안 춘분점이 이동한 각도(도)"""
    return PRECESSION_RATE_ARCSEC_PER_YEAR * years_ago / 3600


def years_from_shift_deg(shift_deg):
    """이동각(도)으로부터 걸린 시간(년)을 역산"""
    return shift_deg * 3600 / PRECESSION_RATE_ARCSEC_PER_YEAR


def precession_full_cycle_years():
    """춘분점이 황도를 한 바퀴(360도) 도는 데 걸리는 시간 (1 주극년)"""
    return 360 * 3600 / PRECESSION_RATE_ARCSEC_PER_YEAR


def _wrap_shift(diff_days):
    if diff_days > 180:
        diff_days -= 365
    if diff_days < -180:
        diff_days += 365
    return diff_days


def observed_shift_table():
    """전통 별자리표와 실제 별자리표의 시작일 차이를 별자리별로 계산 (실제 관측 근거 데이터)"""
    trad = _load_zodiac_table("traditional_zodiac.csv")
    mod = _load_zodiac_table("modern_zodiac.csv")
    merged = trad.merge(mod, on="constellation_kr", suffixes=("_trad", "_mod"))

    def doy(m, d):
        return day_of_year_lookup(int(m), int(d))

    merged["doy_trad"] = merged.apply(lambda r: doy(r.start_month_trad, r.start_day_trad), axis=1)
    merged["doy_mod"] = merged.apply(lambda r: doy(r.start_month_mod, r.start_day_mod), axis=1)
    merged["shift_days"] = merged.apply(lambda r: _wrap_shift(r.doy_trad - r.doy_mod), axis=1)
    merged["shift_deg"] = merged["shift_days"] * 360 / 365.25
    return merged[["constellation_kr", "shift_days", "shift_deg"]]


_MONTH_DAYS_CUM = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334, 365]


def day_of_year_lookup(month, day):
    return _MONTH_DAYS_CUM[month - 1] + day


def get_personal_shift(constellation_kr):
    """내 탄생 별자리의 세차운동 이동량(일/도)을 조회"""
    table = observed_shift_table()
    row = table[table["constellation_kr"] == constellation_kr]
    if row.empty:
        return None
    row = row.iloc[0]
    return {"shift_days": float(row.shift_days), "shift_deg": float(row.shift_deg)}


# ---------------------------------------------------------
# 8. STEP 3 보강: [12지과Ⅱ06-01] 좌표 변환 계산 과정을 그대로 보여주는 함수
# ---------------------------------------------------------
def explain_transform(star_name, ra_deg, dec_deg, lat_deg, lon_deg, dt_utc):
    """지평좌표 변환의 모든 중간 계산값을 단계별로 반환 (화면에 그대로 보여주기 위함)"""
    jd = to_julian_date(dt_utc)
    gst_deg = greenwich_sidereal_time_deg(jd)
    lst_deg = local_sidereal_time_deg(jd, lon_deg)
    hour_angle_deg = (lst_deg - ra_deg) % 360

    H = math.radians(hour_angle_deg)
    lat = math.radians(lat_deg)
    dec = math.radians(dec_deg)
    sin_alt = math.sin(lat) * math.sin(dec) + math.cos(lat) * math.cos(dec) * math.cos(H)
    alt_deg, az_deg = equatorial_to_horizontal(ra_deg, dec_deg, lat_deg, lst_deg)

    return {
        "star_name": star_name,
        "ra_deg": ra_deg,
        "dec_deg": dec_deg,
        "lat_deg": lat_deg,
        "lon_deg": lon_deg,
        "jd": jd,
        "gst_deg": gst_deg,
        "lst_deg": lst_deg,
        "hour_angle_deg": hour_angle_deg,
        "sin_alt": sin_alt,
        "alt_deg": alt_deg,
        "az_deg": az_deg,
    }
