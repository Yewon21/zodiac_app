"""
STEP 2 검증 스크립트
1) 북극성(Polaris) 테스트: 고도 ≈ 관측 위도 (거의 시간에 안 바뀜) -> 좌표변환 공식 자체가 맞는지 확인
2) 별자리 날짜표 조회 테스트
3) 핵심 로직 테스트: "생일에 태양이 있는 별자리"는 자정에 보이지 않고,
   그 "반대편(6개월 뒤) 별자리"가 자정에 보인다는 것을 실제로 계산해서 확인
"""
import datetime
from astro_calc import (
    hms_to_deg, dms_to_deg, altitude_at, get_traditional_zodiac, get_real_zodiac, load_stars
)

SEOUL_LAT = 37.5665
SEOUL_LON = 126.9780
KST_OFFSET = 9  # UTC+9


def test_polaris():
    print("=== 테스트 1: 북극성 고도 == 관측 위도인가? ===")
    polaris_ra = hms_to_deg(2, 31, 49)
    polaris_dec = dms_to_deg("+", 89, 15, 51)
    for hour in [0, 6, 12, 18]:
        dt_utc = datetime.datetime(2024, 6, 21, hour, 0, 0) - datetime.timedelta(hours=KST_OFFSET)
        alt, az = altitude_at(polaris_ra, polaris_dec, SEOUL_LAT, SEOUL_LON, dt_utc)
        print(f"  KST {hour:02d}시 -> 고도 {alt:.2f}° (서울 위도: {SEOUL_LAT}°), 방위각 {az:.1f}°")
    print("  -> 고도가 시간과 무관하게 위도(37.57°)에 가까우면 공식이 정확한 것\n")


def test_zodiac_lookup():
    print("=== 테스트 2: 별자리 날짜표 조회 ===")
    dates = [(1, 1), (3, 25), (6, 22), (11, 30), (12, 5)]
    for m, d in dates:
        trad_kr, trad_en = get_traditional_zodiac(m, d)
        real_kr, real_en = get_real_zodiac(m, d)
        same = "동일" if trad_kr == real_kr else "다름!"
        print(f"  {m}/{d} -> 전통: {trad_kr}({trad_en}) / 실제: {real_kr}({real_en})  [{same}]")
    print()


def test_visibility_logic(birth_month=11, birth_day=30):
    print(f"=== 테스트 3: {birth_month}/{birth_day}생 자정(서울)에 무슨 별자리가 보이나? ===")
    real_kr, real_en = get_real_zodiac(birth_month, birth_day)
    print(f"  이 날 태양이 실제로 있는 별자리: {real_kr} ({real_en}) -> 이 별자리는 낮에 떠서 밤엔 안 보여야 정상")

    stars = load_stars()
    dt_utc = datetime.datetime(2024, birth_month, birth_day, 0, 0, 0) - datetime.timedelta(hours=KST_OFFSET)

    results = []
    for constellation in stars["constellation_kr"].unique():
        sub = stars[stars["constellation_kr"] == constellation]
        alts = []
        for _, row in sub.iterrows():
            alt, az = altitude_at(row.ra_deg, row.dec_deg, SEOUL_LAT, SEOUL_LON, dt_utc)
            alts.append(alt)
        avg_alt = sum(alts) / len(alts)
        results.append((constellation, avg_alt))

    results.sort(key=lambda x: -x[1])
    print("  [자정 기준 고도가 높은 순]")
    for c, alt in results:
        visible = "밤하늘에 보임" if alt > 0 else "지평선 아래 (안 보임)"
        mark = "  <- 태양이 있는 별자리!" if c == real_kr else ""
        print(f"    {c:8s}: 고도 {alt:6.1f}°  ({visible}){mark}")
    print()


if __name__ == "__main__":
    test_polaris()
    test_zodiac_lookup()
    test_visibility_logic(11, 30)
