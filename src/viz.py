"""
STEP 3: 시각화 함수 (Plotly 버전)
- matplotlib은 배포 서버에 한글 폰트가 없으면 글자가 깨지므로,
  브라우저 폰트를 그대로 쓰는 Plotly로 구현 (한글 안전)
1) draw_orbit_diagram: 지구 공전 궤도 위 태양-지구-별자리 배치 다이어그램
2) draw_altitude_chart: 하룻밤 동안의 별자리 고도 변화 그래프
"""
import math
import datetime
import numpy as np
import plotly.graph_objects as go

from astro_calc import load_stars, altitude_at, _load_zodiac_table, _match_date

MONTH_DAYS_CUM = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334, 365]

PALETTE = ["#e57373", "#f06292", "#ba68c8", "#9575cd", "#7986cb", "#64b5f6",
           "#4fc3f7", "#4dd0e1", "#4db6ac", "#81c784", "#aed581", "#dce775", "#ffd54f"]


def day_of_year(month, day):
    return MONTH_DAYS_CUM[month - 1] + day


def date_to_angle(month, day):
    """1/1을 0도로 두고 날짜를 궤도상의 각도(도)로 변환"""
    return day_of_year(month, day) / 365 * 360


def draw_orbit_diagram(month, day):
    R_BG = 10.0
    R_ORBIT = 4.0
    modern = _load_zodiac_table("modern_zodiac.csv")

    sun_dir_angle = date_to_angle(month, day)
    earth_angle = (sun_dir_angle + 180) % 360

    fig = go.Figure()

    # 배경 별자리 13칸 (파이 조각 형태)
    for idx, row in modern.iterrows():
        a1 = date_to_angle(int(row.start_month), int(row.start_day))
        a2 = date_to_angle(int(row.end_month), int(row.end_day))
        if a2 < a1:
            a2 += 360
        is_sun_sector = _match_date(row, month, day)
        thetas = np.linspace(a1, a2, 40)
        xs = [0.0] + [R_BG * math.cos(math.radians(t)) for t in thetas] + [0.0]
        ys = [0.0] + [R_BG * math.sin(math.radians(t)) for t in thetas] + [0.0]
        fig.add_trace(go.Scatter(
            x=xs, y=ys, fill="toself", mode="lines",
            line=dict(color="crimson" if is_sun_sector else "white",
                      width=3 if is_sun_sector else 1),
            fillcolor=PALETTE[idx % len(PALETTE)],
            opacity=0.9,
            hoverinfo="text", text=row.constellation_kr,
            showlegend=False,
        ))
        mid = math.radians((a1 + a2) / 2)
        fig.add_annotation(
            x=(R_BG + 1.3) * math.cos(mid), y=(R_BG + 1.3) * math.sin(mid),
            text=f"<b>{row.constellation_kr}</b>" if is_sun_sector else row.constellation_kr,
            showarrow=False, font=dict(size=13))

    # 태양
    fig.add_trace(go.Scatter(x=[0], y=[0], mode="markers+text",
                              marker=dict(size=30, color="orange", symbol="star",
                                          line=dict(color="darkorange", width=1)),
                              text=["태양"], textposition="bottom center", showlegend=False,
                              hoverinfo="skip"))

    # 지구 공전 궤도(점선 원)
    theta = np.linspace(0, 360, 100)
    fig.add_trace(go.Scatter(
        x=[R_ORBIT * math.cos(math.radians(t)) for t in theta],
        y=[R_ORBIT * math.sin(math.radians(t)) for t in theta],
        mode="lines", line=dict(color="royalblue", dash="dot", width=1),
        showlegend=False, hoverinfo="skip"))

    # 지구 위치
    ex = R_ORBIT * math.cos(math.radians(earth_angle))
    ey = R_ORBIT * math.sin(math.radians(earth_angle))
    fig.add_trace(go.Scatter(x=[ex], y=[ey], mode="markers+text",
                              marker=dict(size=22, color="royalblue",
                                          line=dict(color="navy", width=1)),
                              text=["지구(오늘)"], textposition="bottom center",
                              showlegend=False, hoverinfo="skip"))

    # 시선(視線): 태양 방향(빨강, 낮에 그 방향의 별자리가 안 보임)
    sr = math.radians(sun_dir_angle)
    fig.add_trace(go.Scatter(x=[ex, R_BG * math.cos(sr)], y=[ey, R_BG * math.sin(sr)],
                              mode="lines", line=dict(color="red", dash="dot", width=2),
                              showlegend=False, hoverinfo="skip"))
    # 시선: 한밤중 반대 방향(초록, 자정에 이 방향의 별자리가 보임)
    nr = math.radians(earth_angle)
    fig.add_trace(go.Scatter(x=[ex, R_BG * math.cos(nr)], y=[ey, R_BG * math.sin(nr)],
                              mode="lines", line=dict(color="green", dash="dot", width=2),
                              showlegend=False, hoverinfo="skip"))

    fig.update_layout(
        xaxis=dict(visible=False, range=[-R_BG - 2, R_BG + 2]),
        yaxis=dict(visible=False, range=[-R_BG - 2, R_BG + 2], scaleanchor="x"),
        width=600, height=600,
        title=f"{month}월 {day}일, 태양-지구-별자리의 배치",
        plot_bgcolor="white",
        margin=dict(l=10, r=10, t=50, b=10),
    )
    return fig


def draw_altitude_compare(constellations, lat, lon, month, day, year=2024):
    """여러 별자리의 '평균 고도' 변화를 한 그래프에서 비교 (예: 태양이 있는 별자리 vs 자정에 보이는 별자리)"""
    stars = load_stars()
    hours = np.arange(18, 30.5, 0.5)
    base_date = datetime.date(year, month, day)
    line_colors = ["crimson", "seagreen", "royalblue", "darkorange"]

    fig = go.Figure()
    for i, c in enumerate(constellations):
        sub = stars[stars["constellation_kr"] == c]
        avg_alts = []
        for h in hours:
            actual_h = h % 24
            the_date = base_date + datetime.timedelta(days=1 if h >= 24 else 0)
            dt_local = datetime.datetime(the_date.year, the_date.month, the_date.day,
                                          int(actual_h), int(round((actual_h % 1) * 60)))
            dt_utc = dt_local - datetime.timedelta(hours=9)
            alts = [altitude_at(row.ra_deg, row.dec_deg, lat, lon, dt_utc)[0]
                    for _, row in sub.iterrows()]
            avg_alts.append(sum(alts) / len(alts))
        fig.add_trace(go.Scatter(x=hours, y=avg_alts, mode="lines+markers", name=c,
                                  line=dict(color=line_colors[i % len(line_colors)], width=3)))

    fig.add_hline(y=0, line_dash="dash", line_color="gray")
    fig.add_hrect(y0=-90, y1=0, fillcolor="gray", opacity=0.12, line_width=0)

    tick_hours = np.arange(18, 31, 2)
    fig.update_xaxes(tickvals=list(tick_hours), ticktext=[f"{int(h) % 24}시" for h in tick_hours],
                      title="시각")
    fig.update_yaxes(range=[-90, 90], title="평균 고도 (도)")
    fig.update_layout(title=f"{month}/{day} 밤, 위도 {lat:.1f}°에서 별자리 고도 비교",
                       height=420, margin=dict(l=40, r=20, t=60, b=40))
    return fig


def draw_altitude_diagram(alt_deg, star_name="별 S"):
    """옆에서 본 모습: 고도(h) 원리를 그림으로 보여주는 다이어그램 (교과서 스타일)"""
    R = 1.0
    fig = go.Figure()

    # 지평선 아래쪽(땅) 반원 채우기
    theta_below = np.linspace(180, 360, 100)
    xs = [0] + [R * math.cos(math.radians(t)) for t in theta_below] + [0]
    ys = [0] + [R * math.sin(math.radians(t)) for t in theta_below] + [0]
    fig.add_trace(go.Scatter(x=xs, y=ys, fill="toself", mode="lines",
                              line=dict(color="peru", width=1),
                              fillcolor="rgba(180,140,90,0.35)", showlegend=False, hoverinfo="skip"))

    # 천구 원
    theta_full = np.linspace(0, 360, 200)
    fig.add_trace(go.Scatter(
        x=[R * math.cos(math.radians(t)) for t in theta_full],
        y=[R * math.sin(math.radians(t)) for t in theta_full],
        mode="lines", line=dict(color="lightgray", width=1), showlegend=False, hoverinfo="skip"))

    # 지평선
    fig.add_trace(go.Scatter(x=[-R, R], y=[0, 0], mode="lines",
                              line=dict(color="black", width=2), showlegend=False, hoverinfo="skip"))
    fig.add_annotation(x=-R - 0.22, y=0, text="지평선", showarrow=False, font=dict(size=12))

    # 천정
    fig.add_trace(go.Scatter(x=[0, 0], y=[0, R], mode="lines",
                              line=dict(color="royalblue", dash="dot", width=1),
                              showlegend=False, hoverinfo="skip"))
    fig.add_annotation(x=0, y=R + 0.15, text="천정", showarrow=False, font=dict(size=12, color="royalblue"))

    # 관측자
    fig.add_trace(go.Scatter(x=[0], y=[0], mode="markers+text", marker=dict(size=14, color="black"),
                              text=["관측자"], textposition="bottom center", showlegend=False, hoverinfo="skip"))

    # 별 S
    a = math.radians(alt_deg)
    sx, sy = R * math.cos(a), R * math.sin(a)
    star_color = "gold" if alt_deg > 0 else "dimgray"
    fig.add_trace(go.Scatter(x=[0, sx], y=[0, sy], mode="lines",
                              line=dict(color="crimson", width=2), showlegend=False, hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=[sx], y=[sy], mode="markers+text",
                              marker=dict(size=17, color=star_color, symbol="star",
                                          line=dict(color="orange", width=1)),
                              text=[star_name], textposition="top center", showlegend=False, hoverinfo="skip"))

    # 고도 h 호
    arc_r = 0.38
    arc_thetas = np.linspace(0, alt_deg, 30)
    fig.add_trace(go.Scatter(
        x=[arc_r * math.cos(math.radians(t)) for t in arc_thetas],
        y=[arc_r * math.sin(math.radians(t)) for t in arc_thetas],
        mode="lines", line=dict(color="seagreen", width=3), showlegend=False, hoverinfo="skip"))
    mid_a = math.radians(alt_deg / 2)
    fig.add_annotation(x=(arc_r + 0.17) * math.cos(mid_a), y=(arc_r + 0.17) * math.sin(mid_a),
                        text=f"고도 h={alt_deg:.1f}°", showarrow=False, font=dict(size=13, color="seagreen"))

    fig.update_layout(
        xaxis=dict(visible=False, range=[-R - 0.7, R + 0.7]),
        yaxis=dict(visible=False, range=[-R - 0.3, R + 0.5], scaleanchor="x"),
        width=380, height=380, margin=dict(l=10, r=10, t=40, b=10),
        title="① 옆에서 본 모습 — 고도 h", plot_bgcolor="white",
    )
    return fig


def draw_azimuth_diagram(az_deg, star_name="별 S"):
    """위에서 내려다본 모습: 방위각(A) 원리를 그림으로 보여주는 다이어그램 (북쪽 기준 시계방향)"""
    R = 1.0
    fig = go.Figure()

    theta_full = np.linspace(0, 360, 200)
    fig.add_trace(go.Scatter(
        x=[R * math.sin(math.radians(t)) for t in theta_full],
        y=[R * math.cos(math.radians(t)) for t in theta_full],
        mode="lines", line=dict(color="black", width=2), showlegend=False, hoverinfo="skip"))

    for label, ang in [("북(N)", 0), ("동(E)", 90), ("남(S)", 180), ("서(W)", 270)]:
        x = R * 1.18 * math.sin(math.radians(ang))
        y = R * 1.18 * math.cos(math.radians(ang))
        fig.add_annotation(x=x, y=y, text=label, showarrow=False, font=dict(size=13))

    fig.add_trace(go.Scatter(x=[0], y=[0], mode="markers+text", marker=dict(size=14, color="black"),
                              text=["관측자"], textposition="bottom center", showlegend=False, hoverinfo="skip"))

    ax = R * math.sin(math.radians(az_deg))
    ay = R * math.cos(math.radians(az_deg))
    fig.add_trace(go.Scatter(x=[0, ax], y=[0, ay], mode="lines",
                              line=dict(color="crimson", width=2), showlegend=False, hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=[ax], y=[ay], mode="markers+text",
                              marker=dict(size=14, color="orange", symbol="triangle-up"),
                              text=[f"{star_name} 방향"], textposition="top center",
                              showlegend=False, hoverinfo="skip"))

    arc_r = 0.38
    arc_thetas = np.linspace(0, az_deg, 30)
    fig.add_trace(go.Scatter(
        x=[arc_r * math.sin(math.radians(t)) for t in arc_thetas],
        y=[arc_r * math.cos(math.radians(t)) for t in arc_thetas],
        mode="lines", line=dict(color="purple", width=3), showlegend=False, hoverinfo="skip"))
    mid_a = math.radians(az_deg / 2)
    fig.add_annotation(x=(arc_r + 0.17) * math.sin(mid_a), y=(arc_r + 0.17) * math.cos(mid_a),
                        text=f"방위각 A={az_deg:.1f}°", showarrow=False, font=dict(size=13, color="purple"))

    fig.update_layout(
        xaxis=dict(visible=False, range=[-R - 0.5, R + 0.5]),
        yaxis=dict(visible=False, range=[-R - 0.5, R + 0.5], scaleanchor="x"),
        width=380, height=380, margin=dict(l=10, r=10, t=40, b=10),
        title="② 위에서 내려다본 모습 — 방위각 A", plot_bgcolor="white",
    )
    return fig


def draw_altitude_chart(constellation_kr, lat, lon, month, day, year=2024):
    stars = load_stars()
    sub = stars[stars["constellation_kr"] == constellation_kr]
    hours = np.arange(18, 30.5, 0.5)  # 저녁 6시 ~ 다음날 새벽 6시

    base_date = datetime.date(year, month, day)

    fig = go.Figure()
    for _, row in sub.iterrows():
        alts = []
        for h in hours:
            actual_h = h % 24
            the_date = base_date + datetime.timedelta(days=1 if h >= 24 else 0)
            dt_local = datetime.datetime(the_date.year, the_date.month, the_date.day,
                                          int(actual_h), int(round((actual_h % 1) * 60)))
            dt_utc = dt_local - datetime.timedelta(hours=9)  # KST -> UTC
            alt, az = altitude_at(row.ra_deg, row.dec_deg, lat, lon, dt_utc)
            alts.append(alt)
        fig.add_trace(go.Scatter(x=hours, y=alts, mode="lines+markers", name=row.star_name))

    fig.add_hline(y=0, line_dash="dash", line_color="gray")
    fig.add_hrect(y0=-90, y1=0, fillcolor="gray", opacity=0.12, line_width=0)

    tick_hours = np.arange(18, 31, 2)
    fig.update_xaxes(tickvals=list(tick_hours), ticktext=[f"{int(h) % 24}시" for h in tick_hours],
                      title="시각")
    fig.update_yaxes(range=[-90, 90], title="고도 (도)")
    fig.update_layout(
        title=f"{month}/{day} 밤, 위도 {lat:.1f}°에서 본 {constellation_kr}의 고도 변화",
        height=420, margin=dict(l=40, r=20, t=60, b=40))
    return fig
