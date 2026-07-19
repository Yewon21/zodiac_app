"""
STEP 4: FITS 이미지 처리 및 시각화
- 실제 관측 FITS 파일을 불러와서 밝기 스트레칭 후 화면에 표시
- photutils로 실제 별을 자동 검출해서 "몇 개 찾았는지" 분석 (진짜 데이터 분석 파트)
"""
import os
import numpy as np
import plotly.graph_objects as go
from astropy.io import fits
from astropy.visualization import ZScaleInterval

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
FITS_DIR = os.path.join(DATA_DIR, "fits")


def load_fits_image(constellation_kr):
    """저장된 FITS 파일을 불러와서 2D numpy 배열로 반환. 없으면 None."""
    path = os.path.join(FITS_DIR, f"{constellation_kr}.fits")
    if not os.path.exists(path):
        return None
    data = None
    with fits.open(path) as hdul:
        for hdu in hdul:
            if hdu.data is not None:
                data = hdu.data
                break
    if data is None:
        return None
    return np.array(data, dtype=float)


def detect_stars(data, fwhm=3.0, threshold_sigma=5.0):
    """photutils로 별을 자동 검출. 설치 안 되어 있으면 간단한 국소극값 방식으로 대체."""
    try:
        from photutils.detection import DAOStarFinder
        from astropy.stats import sigma_clipped_stats

        _, median, std = sigma_clipped_stats(data, sigma=3.0)
        finder = DAOStarFinder(fwhm=fwhm, threshold=threshold_sigma * std)
        sources = finder(data - median)
        if sources is None:
            return []
        return [(float(x), float(y)) for x, y in zip(sources["xcentroid"], sources["ycentroid"])]
    except Exception:
        from scipy.ndimage import maximum_filter, label

        bg = np.median(data)
        std = np.std(data)
        mask = data > (bg + 5 * std)
        local_max = (maximum_filter(data, size=5) == data) & mask
        labeled, n = label(local_max)
        coords = []
        for i in range(1, n + 1):
            ys, xs = np.where(labeled == i)
            if len(xs) > 0:
                coords.append((float(xs.mean()), float(ys.mean())))
        return coords


def draw_fits_image(constellation_kr, object_name="", show_stars=True):
    """FITS 이미지를 Plotly 히트맵으로 그리고, 검출된 별 개수를 함께 반환"""
    data = load_fits_image(constellation_kr)
    if data is None:
        return None, 0

    interval = ZScaleInterval()
    try:
        vmin, vmax = interval.get_limits(data)
    except Exception:
        vmin, vmax = np.nanpercentile(data, [1, 99])

    stars = detect_stars(data) if show_stars else []

    fig = go.Figure(data=go.Heatmap(
        z=data, colorscale="gray", zmin=vmin, zmax=vmax,
        showscale=False, hoverinfo="skip"
    ))

    if stars:
        fig.add_trace(go.Scatter(
            x=[s[0] for s in stars], y=[s[1] for s in stars], mode="markers",
            marker=dict(size=11, color="rgba(0,0,0,0)",
                        line=dict(color="red", width=1.5), symbol="circle"),
            name="자동 검출된 별", hoverinfo="skip"
        ))

    title = f"{constellation_kr} 방향 실제 관측 사진 (MAST/PS1)"
    if object_name:
        title += f" — {object_name}"

    fig.update_layout(
        title=title,
        xaxis=dict(visible=False, scaleanchor="y"),
        yaxis=dict(visible=False),
        width=520, height=520,
        margin=dict(l=10, r=10, t=50, b=10),
        plot_bgcolor="black",
    )
    return fig, len(stars)
