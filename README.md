# 직무별 포트폴리오 (프로토타입)

정적 사이트입니다. 서버, 데이터베이스, 외부 스크립트, 외부 폰트 요청이 없습니다.

| 주소 | 내용 |
|---|---|
| `/` | 두 직무로 들어가는 첫 화면 |
| `/operations/` | 비즈니스 운영·업무 개선 (지원 시 이 주소만 전달) |
| `/content/` | 콘텐츠 기획·영상 편집 (지원 시 이 주소만 전달) |
| 그 외 | `404.html` |

## 구조

```
src/                  ← 편집하는 원본
  index.html, operations/index.html, content/index.html, 404.html
  assets/css/site.css   공통 토큰 + 페이지별 구역(HOME / OPERATIONS / CONTENT)
  assets/js/routing-demo.js   운영 페이지의 배정 규칙 시연(예시 데이터)
  assets/img/*.svg      편집 타임라인(숫자만으로 생성한 그림)
  assets/data/edits.json  콘텐츠 페이지 차트 숫자
  assets/fonts/*.woff2  IBM Plex Sans KR, Black Han Sans 서브셋 (SIL OFL 1.1)
build.py              src → docs 빌드, 차트 조각 삽입, 링크 검사
docs/                 GitHub Pages가 배포하는 결과물 (직접 수정하지 않음)
```

## 수정하는 법

1. 문구는 `src/` 안의 HTML을 바로 고칩니다. 사례 하나는 `<section class="case">` 한 덩어리입니다.
2. 근거 표시는 수치나 주장 옆에 붙입니다: `ev-m` 측정, `ev-f` 코드 확인, `ev-s` 본인 진술, `ev-x` 예시 데이터.
3. `python build.py` 실행 후 `docs/`를 커밋하면 배포됩니다. 로컬 미리보기는 `python build.py --base /` 후 `docs/`에서 `python -m http.server`.
4. 새 글자를 많이 넣었다면 폰트 서브셋을 다시 만듭니다: `python build.py --fonts <전체 TTF 폴더>` (fonttools, brotli 필요). 빠진 글자는 시스템 글꼴로 대체되어 보입니다.

## 실제 지원용으로 바꿀 때

- `○○○`을 이름으로, `재직 기간 입력 예정`을 실제 기간으로 교체
- 콘텐츠 첫 화면 `.screen`을 공개 권한이 확인된 영상(유튜브 임베드 또는 mp4)으로 교체
- 연락처·이력서 링크는 확인된 값이 생겼을 때 푸터에 추가
- 각 HTML의 `<meta name="robots" content="noindex">`는 검색 노출을 원할 때 제거

폰트 라이선스: `assets/fonts/OFL-*.txt`.
