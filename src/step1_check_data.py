"""
STEP 1 검증 스크립트
- stars.csv, traditional_zodiac.csv, modern_zodiac.csv가 잘 로드되는지
- 두 날짜표(전통/실제)가 1년(365일)을 빈틈없이 나누는지 확인
"""
import pandas as pd
import datetime

DATA_DIR = "../data"

def day_count(row, year=2024):  # 2024는 윤년이라 2/29 케이스도 체크 겸용
    start = datetime.date(year if row.start_month <= row.end_month else year, row.start_month, row.start_day)
    if row.start_month <= row.end_month:
        end = datetime.date(year, row.end_month, row.end_day)
        return (end - start).days + 1
    else:
        # 연도를 넘어가는 경우 (예: 12/22 ~ 1/19)
        end = datetime.date(year + 1, row.end_month, row.end_day)
        return (end - start).days + 1

def check_table(path, name):
    df = pd.read_csv(path)
    total_days = df.apply(day_count, axis=1).sum()
    print(f"[{name}] 별자리 개수: {len(df)}, 합계 일수: {total_days}")
    print(df[["constellation_kr", "start_month", "start_day", "end_month", "end_day"]].to_string(index=False))
    print()
    return df

if __name__ == "__main__":
    stars = pd.read_csv(f"{DATA_DIR}/stars.csv")
    print(f"[별 카탈로그] 총 별 개수: {len(stars)}, 별자리 수: {stars['constellation_kr'].nunique()}")
    print(stars.groupby("constellation_kr").size())
    print()

    check_table(f"{DATA_DIR}/traditional_zodiac.csv", "전통 12궁")
    check_table(f"{DATA_DIR}/modern_zodiac.csv", "실제 별자리(세차운동 반영)")
