import sys
import os
import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

import streamlit as st
from astro_calc import (get_traditional_zodiac, get_real_zodiac, get_opposite_date,
                         analyze_visibility, load_stars, get_dso_info, explain_transform)
from viz import draw_orbit_diagram, draw_altitude_compare, draw_altitude_chart, draw_altitude_diagram, draw_azimuth_diagram
from fits_viz import draw_fits_image

st.set_page_config(page_title="내 탄생 별자리, 사실은?!", page_icon="✨", layout="centered")

# ----------------------------------------------------------------
# 세션 상태 초기화
# ----------------------------------------------------------------
if "page" not in st.session_state:
    st.session_state.page = 1
if "birth_month" not in st.session_state:
    st.session_state.birth_month = 11
if "birth_day" not in st.session_state:
    st.session_state.birth_day = 30


def go_to(n):
    st.session_state.page = n


CITY_COORDS = {
    "서울": (37.5665, 126.9780),
    "부산": (35.1796, 129.0756),
    "제주": (33.4996, 126.5312),
    "런던": (51.5074, -0.1278),
    "시드니": (-33.8688, 151.2093),
}

st.title("✨ 내 탄생 별자리, 사실은 거짓말?!")
st.caption(
    "지구과학Ⅱ [12지과Ⅱ06-01] 지평좌표·적도좌표 변환을 이용해서, "
    "탄생 별자리와 실제 밤하늘 별자리가 다른 이유를 직접 계산하고 확인해보는 탐구 웹앱"
)

with st.sidebar:
    st.markdown("### 📖 진행 단계")
    labels = {1: "1️⃣ 내 탄생 별자리", 2: "2️⃣ 반전! 실제로는?", 3: "3️⃣ 데이터로 확인하기",
              4: "4️⃣ 진짜 우주 사진 보기"}
    for i, label in labels.items():
        if st.button(label, use_container_width=True,
                     type="primary" if st.session_state.page == i else "secondary"):
            go_to(i)
    st.divider()
    st.caption("지구과학2 [12지과Ⅱ06-01] 지평좌표/적도좌표 변환을 이용한 탐구 활동")
    st.caption("별 좌표: Bright Star Catalogue 기반 · 관측 이미지: MAST(Pan-STARRS1)")

page = st.session_state.page

# ==================================================================
# 페이지 1: 생일 입력 -> 전통 별자리
# ==================================================================
if page == 1:
    st.header("1️⃣ 생일을 알려줘!")
    st.write("별자리 운세에서 말하는 '탄생 별자리'가 뭔지부터 확인해볼까?")

    col1, col2 = st.columns(2)
    month = col1.selectbox("태어난 달", list(range(1, 13)), index=st.session_state.birth_month - 1)
    max_day = 31
    day = col2.selectbox("태어난 날", list(range(1, max_day + 1)), index=st.session_state.birth_day - 1)

    st.session_state.birth_month = month
    st.session_state.birth_day = day

    trad_kr, trad_en = get_traditional_zodiac(month, day)

    st.success(f"### 네 탄생 별자리는 **{trad_kr}** ({trad_en})야! 🎉")
    st.write(
        "별자리 운세에서 '탄생 별자리'란, **내가 태어난 날 태양이 그 별자리 방향에 있다**는 뜻이야. "
        "그런데... 정말 그 별자리가 오늘 밤 하늘에 보일까?"
    )

    if st.button("다음 → 진실을 확인하러 가기 ➡️", type="primary"):
        go_to(2)

# ==================================================================
# 페이지 2: 반전 - 실제 별자리 계산 + 공전 다이어그램
# ==================================================================
elif page == 2:
    month, day = st.session_state.birth_month, st.session_state.birth_day
    trad_kr, trad_en = get_traditional_zodiac(month, day)
    real_kr, real_en = get_real_zodiac(month, day)
    opp_m, opp_d = get_opposite_date(month, day)
    visible_kr, visible_en = get_real_zodiac(opp_m, opp_d)

    st.header("2️⃣ 반전! 오늘 밤 진짜로 보이는 별자리는?")

    c1, c2 = st.columns(2)
    c1.metric("전통 별자리 (운세, 약 2000년 전 기준)", trad_kr)
    c2.metric("실제로 태양이 있는 별자리", real_kr)

    if trad_kr != real_kr:
        st.warning(
            f"옛날 기준({trad_kr})과 실제 태양의 위치({real_kr})가 서로 달라! "
            "지구 자전축이 아주 천천히 흔들리는 '세차운동' 때문에, 2000년 전에 정해둔 별자리 경계가 "
            "지금은 조금씩 밀렸거든."
        )
    else:
        st.info("이번엔 신기하게도 전통 기준과 실제 위치가 같게 나왔어! (드문 경우야)")

    st.markdown(
        f"**핵심 포인트**: 태양이 **{real_kr}** 방향에 있다는 건, 낮 동안 태양과 같이 하늘에 있어서 "
        f"**밤에는 보이지 않는다**는 뜻이야. 대신 오늘 자정에는 태양 반대편에 있는 "
        f"**{visible_kr}**가 보여!"
    )

    fig = draw_orbit_diagram(month, day)
    st.plotly_chart(fig, use_container_width=True)

    st.markdown(
        """
        - 🔴 **빨간 점선**: 지구 → 태양 → 그 너머 별자리 방향 (네 탄생 별자리 방향, 낮에만 하늘에 있음)
        - 🟢 **초록 점선**: 태양 반대 방향 (오늘 자정에 실제로 보이는 별자리 방향)
        """
    )

    if st.button("다음 → 진짜 계산 데이터로 확인하기 ➡️", type="primary"):
        go_to(3)

# ==================================================================
# 페이지 3: 데이터 분석 - 위도/도시 선택, 고도-시간 그래프, 수치 분석
# ==================================================================
elif page == 3:
    month, day = st.session_state.birth_month, st.session_state.birth_day
    real_kr, real_en = get_real_zodiac(month, day)
    opp_m, opp_d = get_opposite_date(month, day)
    visible_kr, visible_en = get_real_zodiac(opp_m, opp_d)

    st.header("3️⃣ 데이터로 직접 확인하기")
    st.write(
        "지평좌표 변환 공식으로 **밤새 별자리의 고도(하늘에서의 높이)** 를 직접 계산했어. "
        "관측 도시를 바꿔가면서 결과가 어떻게 달라지는지 실험해봐!"
    )

    city = st.selectbox("🏙️ 관측 도시", list(CITY_COORDS.keys()))
    lat, lon = CITY_COORDS[city]

    fig_compare = draw_altitude_compare([real_kr, visible_kr], lat, lon, month, day)
    st.plotly_chart(fig_compare, use_container_width=True)

    r_real = analyze_visibility(real_kr, lat, lon, month, day)
    r_visible = analyze_visibility(visible_kr, lat, lon, month, day)

    st.markdown("#### 🔎 분석 결과")
    colA, colB = st.columns(2)
    with colA:
        st.markdown(f"**{real_kr}** (탄생 별자리)")
        st.write(f"- 오늘 밤 지평선 위에 떠 있는 시간: **{r_real['visible_hours']}시간**")
        st.write(f"- 밤사이 최고 고도: **{r_real['max_altitude']:.1f}°**")
    with colB:
        st.markdown(f"**{visible_kr}** (오늘 밤 실제로 보이는 별자리)")
        st.write(f"- 오늘 밤 지평선 위에 떠 있는 시간: **{r_visible['visible_hours']}시간**")
        st.write(f"- 밤사이 최고 고도: **{r_visible['max_altitude']:.1f}°** (약 {r_visible['best_hour']:.0f}시경 최고)")

    if r_visible["visible_hours"] > r_real["visible_hours"]:
        st.success(
            f"➡️ 데이터로 확인됨: **{city}**에서는 오늘 밤 **{real_kr}**보다 **{visible_kr}**가 "
            f"훨씬 오래, 훨씬 높이 떠 있어. 네 '탄생 별자리'는 사실 오늘 밤 하늘에서 제일 안 보이는 별자리인 셈이야!"
        )

    st.divider()
    st.markdown("#### 🌍 별자리 하나를 골라서 개별 별들의 고도 변화도 볼 수 있어요")
    stars = load_stars()
    all_const = sorted(stars["constellation_kr"].unique().tolist())
    chosen = st.selectbox("별자리 선택", all_const, index=all_const.index(visible_kr))
    fig_single = draw_altitude_chart(chosen, lat, lon, month, day)
    st.plotly_chart(fig_single, use_container_width=True)

    st.divider()
    with st.expander("🧮 [12지과Ⅱ06-01] 이 그래프, 실제로 어떻게 계산됐는지 과정 보기"):
        st.write(
            f"위 그래프에 쓰인 **{chosen}**의 별 하나를 골라서, "
            "적도좌표(적경·적위)를 지평좌표(고도·방위각)로 바꾸는 계산을 처음부터 끝까지 그대로 보여줄게."
        )
        sub_stars = stars[stars["constellation_kr"] == chosen]
        star_choice = st.selectbox("계산해볼 별", sub_stars["star_name"].tolist(), key="calc_star_choice")
        srow = sub_stars[sub_stars["star_name"] == star_choice].iloc[0]

        calc_dt_local = datetime.datetime(2024, month, day, 0, 0, 0)
        calc_dt_utc = calc_dt_local - datetime.timedelta(hours=9)
        r = explain_transform(star_choice, srow.ra_deg, srow.dec_deg, lat, lon, calc_dt_utc)

        st.markdown(
            f"""
**① 입력값**
- 별: **{r['star_name']}** — 적경(α) = {r['ra_deg']:.3f}°, 적위(δ) = {r['dec_deg']:.3f}°
- 관측지 ({city}): 위도(φ) = {r['lat_deg']:.3f}°, 경도(λ) = {r['lon_deg']:.3f}°
- 관측 시각: {month}월 {day}일 자정 (KST)

**② 그리니치 항성시(GST) → 지방항성시(LST)**
- 이 시각의 GST = {r['gst_deg']:.3f}°
- LST = GST + 경도 = {r['gst_deg']:.3f}° + {r['lon_deg']:.3f}° = **{r['lst_deg']:.3f}°**

**③ 시간각(Hour Angle) 계산**
- H = LST − α = {r['lst_deg']:.3f}° − {r['ra_deg']:.3f}° = **{r['hour_angle_deg']:.3f}°**

**④ 지평좌표 변환 공식에 대입**
- sin(고도) = sin(φ)·sin(δ) + cos(φ)·cos(δ)·cos(H)
- sin(고도) = {r['sin_alt']:.4f}
- **→ 고도 = {r['alt_deg']:.2f}°, 방위각 = {r['az_deg']:.2f}°**
            """
        )

        st.markdown("#### 🖼️ 이 숫자가 그림으로는 이런 뜻이에요")
        col_pic1, col_pic2 = st.columns(2)
        with col_pic1:
            st.plotly_chart(draw_altitude_diagram(r["alt_deg"], r["star_name"]), use_container_width=True)
            st.caption(
                "관측자를 옆에서 본 모습이에요. 지평선(검은 가로선)에서 별까지 올라간 각도가 "
                "**고도 h**예요. 갈색으로 칠해진 아래쪽은 땅속(지평선 아래) — 별이 그 위치에 있으면 "
                "안 보인다는 뜻이에요."
            )
        with col_pic2:
            st.plotly_chart(draw_azimuth_diagram(r["az_deg"], r["star_name"]), use_container_width=True)
            st.caption(
                "이번엔 하늘 위에서 관측자를 내려다본 모습이에요. 북쪽(N)을 기준으로 시계 방향으로 "
                "얼마나 돌아간 방향에 별이 있는지가 **방위각 A**예요."
            )

    if st.button("다음 → 진짜 우주 사진으로 보기 🔭", type="primary"):
        go_to(4)

# ==================================================================
# 페이지 4: FITS 실제 관측 이미지 + 별 자동 검출 분석
# ==================================================================
elif page == 4:
    month, day = st.session_state.birth_month, st.session_state.birth_day
    real_kr, real_en = get_real_zodiac(month, day)
    opp_m, opp_d = get_opposite_date(month, day)
    visible_kr, visible_en = get_real_zodiac(opp_m, opp_d)

    st.header("4️⃣ 진짜 우주 사진으로 확인하기")
    st.write(
        "지금까지는 계산 결과였다면, 이번엔 **진짜 망원경으로 찍은 사진**(MAST가 제공하는 "
        "Pan-STARRS1 관측 데이터)을 직접 불러와서 볼 차례야."
    )

    all_const = sorted(load_stars()["constellation_kr"].unique().tolist())
    default_idx = all_const.index(visible_kr) if visible_kr in all_const else 0
    chosen = st.selectbox("어떤 별자리 방향의 사진을 볼까?", all_const, index=default_idx)

    info = get_dso_info(chosen)
    if info is None:
        st.error("이 별자리는 아직 준비된 천체 사진이 없어요.")
    else:
        fig, n_stars = draw_fits_image(chosen, object_name=info["object_name"])
        if fig is None:
            st.warning(
                f"'{chosen}.fits' 파일을 찾을 수 없어요. "
                "터미널에서 `python src/fetch_fits.py`를 먼저 실행해서 이미지를 받아주세요 "
                "(인터넷 연결이 필요해요)."
            )
        else:
            st.plotly_chart(fig, use_container_width=True)
            st.markdown(
                f"**{info['object_name']}** ({info['object_type']}) — {info['description']}  \n"
                f"적경 {info['ra_deg']:.2f}°, 적위 {info['dec_deg']:.2f}°"
            )
            st.success(f"🔍 이 사진에서 자동으로 검출된 별의 개수: **{n_stars}개**")
            st.caption(
                "밝은 픽셀 덩어리를 찾아서 별의 중심 위치를 자동으로 계산하는 알고리즘(DAOStarFinder)을 "
                "사용했어요. 빨간 동그라미가 검출된 별이에요."
            )

    st.divider()
    if chosen == real_kr:
        st.info(
            f"지금 보고 있는 건 네 '탄생 별자리'({real_kr}) 방향의 진짜 우주 사진이야. "
            "밤에는 안 보이지만, 낮에도 그 자리에 별들은 그대로 있어! "
            "지구가 자전해서 우리 눈에 태양빛에 가려질 뿐이야."
        )
    elif chosen == visible_kr:
        st.info(f"지금 보고 있는 건 오늘 밤 실제로 보이는 별자리({visible_kr}) 방향의 진짜 우주 사진이야!")

    st.divider()
    if st.button("⬅️ 처음부터 다시 해보기"):
        go_to(1)