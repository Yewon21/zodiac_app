# ✨ 내 탄생 별자리, 사실은 거짓말?!

지구과학Ⅱ 교과연계 천문 데이터 시각화 웹앱 (Streamlit)

## 프로젝트 소개

별자리 운세에서 말하는 "탄생 별자리"는 사실 **그날 밤 하늘에서 가장 안 보이는 별자리**입니다.
이 앱은 초등학생도 이해할 수 있는 인터랙티브 스토리로 이 사실을 보여주면서, 그 배경에는
**지구과학Ⅱ 수준의 실제 좌표 변환 계산**을 그대로 사용합니다.

- 대상: 초등학생(직관적 이해) + 고등학생(정확한 과학적 근거)
- 사용 데이터: 실제 별 좌표(적경·적위), 실제 관측 위성/망원경 이미지(FITS)
- 핵심 질문: "왜 내 탄생 별자리는 오늘 밤 하늘에 안 보일까?"

## 성취기준 매핑

| 앱 기능 (페이지) | 대응 성취기준 | 설명 |
|---|---|---|
| 1️⃣ 생일 입력 → 전통 별자리 | 배경 지식 | 황도 12궁(전통 별자리 날짜표) 조회 |
| 2️⃣ 실제 별자리 계산 + 공전 다이어그램 | [12지과Ⅱ06-01] | 지구 공전에 따라 태양의 겉보기 위치(별자리 방향)가 달라짐을 시각화 |
| 3️⃣ 데이터로 확인하기 (고도-시간 그래프, 계산 과정) | **[12지과Ⅱ06-01]** | 적경·적위(적도좌표) → 지방항성시·시간각 → 고도·방위각(지평좌표) 변환을 직접 구현하고, 전 과정을 화면에 그대로 표시 |
| 4️⃣ FITS 실제 관측 사진 + 별 자동 검출 | 데이터 처리·분석 | MAST(Pan-STARRS1) 실제 관측 FITS를 불러와 밝기 스트레칭, `photutils`로 별 자동 검출 |

### 핵심 계산 로직 검증

`src/step2_check.py`에서 **북극성의 고도가 관측 위도와 거의 같아야 한다**는 천문학적 사실을
이용해 좌표 변환 공식(`src/astro_calc.py`)의 정확성을 자체 검증했습니다.

## 폴더 구조

```
zodiac_app/
├── app.py                  # Streamlit 메인 앱 (4페이지)
├── requirements.txt
├── data/
│   ├── stars.csv            # 별자리별 대표 밝은 별 좌표
│   ├── traditional_zodiac.csv   # 전통 12궁 날짜표
│   ├── modern_zodiac.csv        # 실제 태양 위치 기준 별자리 날짜표(세차운동 반영)
│   ├── dso_targets.csv          # FITS용 딥스카이 천체 좌표
│   └── fits/                    # 다운로드한 실제 관측 FITS (fetch_fits.py로 생성)
└── src/
    ├── astro_calc.py         # 핵심 좌표 변환 계산 (지평좌표 ↔ 적도좌표)
    ├── viz.py                 # Plotly 시각화 (공전 다이어그램, 고도 그래프, 고도/방위각 원리도)
    ├── fits_viz.py             # FITS 이미지 처리 + 별 자동 검출
    ├── fetch_fits.py           # MAST(PS1) FITS 다운로드 스크립트
    ├── step1_check_data.py     # 데이터 검증 스크립트
    └── step2_check.py          # 좌표 변환 공식 검증 스크립트
```

## 로컬 실행 방법

```bash
pip install -r requirements.txt
cd src && python3 fetch_fits.py && cd ..   # 최초 1회, 실제 FITS 이미지 다운로드
streamlit run app.py
```

## 사용한 데이터 출처

- 별 좌표: Bright Star Catalogue 기반 대표 밝은 별
- 실제 관측 이미지: [MAST](https://mast.stsci.edu/) (Pan-STARRS1, STScI 제공 이미지 커트아웃 서비스)
- 별자리 날짜표: 전통 12궁(약 2,000년 전 기준) vs 세차운동을 반영한 실제 태양 통과 구간

## 기술 스택

Python, Streamlit, Plotly, Astropy, Photutils, Pandas, NumPy
