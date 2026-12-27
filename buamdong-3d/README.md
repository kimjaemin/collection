# 서울 종로구 부암동 3D 모델 (Blender)

실제 좌표·고도·위성영상으로 만든 2.8 km × 2.8 km 모델입니다. 1 단위 = 1 m, 수직 과장은 없습니다.

![전경](renders/01_전경.jpg)

- `buamdong.blend`: 완성 파일 (Blender 5.x, 텍스처 포함)
- `renders/`: 렌더 이미지, `09_위성영상_비교.jpg`는 위성영상(좌)과 모델(우) 비교
- `src/`: 데이터 수집, 전처리, 조립, 렌더 스크립트

## 지역 분석

| 항목 | 값 | 근거 |
|---|---|---|
| 면적 | 2.28 km² | 행정동 경계 (Overture) |
| 고도 | 약 60–321 m, 중앙값 142 m | 공개 DEM |
| 평균 경사 | 약 14°, 15° 초과 지역 40% | DEM을 평활한 뒤 계산 |
| 식생 우세(NDVI > 0.6) | 61% | Sentinel-2, 2026-05-31과 10-08 중 최댓값 |
| 시가지(NDVI < 0.42) | 26% | 위와 같음 |

- **지형**: 남서쪽 인왕산과 동쪽 북악산 사이의 골짜기입니다. 시가지는 자하문로를 따라 남북으로 길고, 창의문 고개에서 도심과 갈립니다. 북서쪽 끝에서 홍제천을 만납니다.
- **경계**: 남쪽과 동쪽 경계는 한양도성 성벽과 거의 일치합니다.
- **지표**: 인왕산 쪽에 화강암 노출부가 넓습니다.

## 실측과 추정

| 요소 | 구분 |
|---|---|
| 지형, 도로 선형, 하천, 성곽 노선, 행정경계 | 공개 데이터 좌표 그대로 (고도는 잡음을 줄이려고 평활) |
| 건물 윤곽 (`02_건물_윤곽데이터`) | 공개 데이터. 전체 1,756동, 부암동 안 330동 |
| 건물 위치 (`03_건물_추정`) | **추정**. 전체 2,572동, 부암동 안 940동. 윤곽 데이터가 없는 시가지 화소에 도로 방향으로 배치 |
| 건물 높이, 외벽, 창문 | 대부분 **추정**. 부암동 안에서 층수 자료가 있는 건물은 9동뿐 |
| 지붕색 | 위성영상의 붉은 정도와 밝기를 참고한 **추정** |
| 나무 약 11만 그루 | 위성 식생지수로 분포 결정, 개별 위치와 수종은 **추정** |
| 바위의 잔굴곡, 차량, 전신주 | 연출 |

추정 건물만 숨기려면 Outliner에서 `03_건물_추정` 컬렉션을 끄세요.

## 랜드마크

| 이름 | 반영한 자료 내용 | 추정한 부분 |
|---|---|---|
| 창의문 | 위치, 정면 3칸·측면 2칸 우진각지붕, 체성 높이 5.5 m·폭 7.62 m, 홍예 바깥 3.75×3.87 m·안 3.75×4.83 m, 총안 없는 전돌 여장, 협문, 등성계단, 잡상 | 문의 전체 길이, 문루 치수 |
| 홍지문, 오간대수문 | 정면 3칸·측면 2칸 우진각지붕, 수문 길이 26.72 m·너비 6.8 m·월단 5칸 | 문루 치수, 수문의 정확한 자리 |
| 석파정 | 7칸 행랑채, ㅁ자 안채, 왼쪽의 맞배 ㄱ자 사랑채, 뒤 언덕의 6칸 별채, 노송 | 치수, 방향, 담장 |
| 환기미술관 | 쌍둥이 원통 볼트 지붕, 화강석, 살짝 틀어진 남·북 두 덩어리 | 치수, 창, 방향 |
| 세검정 | 丁자형 평면, 팔작지붕, 화강암 암반 위. 위치는 도로명주소(세검정로 244)로 계산 | 치수, 방향, 암반 모양 |
| 서울미술관 | 지상 3층, 연면적 8,650㎡, 통유리 3층 신관 M2 | 외벽, 창, 방향, 신관 위치 |
| 무계원, 석파랑, 클럽에스프레소, 세검정교회 첨탑, 백석동천 별서터 | 대략의 위치 (클럽에스프레소는 붉은 벽돌) | 형태 대부분 |
| 윤동주문학관, 청운문학도서관 | 위치와 윤곽 | 높이, 외관 |

**한계**: 참고 사진을 직접 대조하지 못했습니다. Openverse는 요청 한도에 걸렸고 Wikimedia Commons는 연락처를 밝히지 않은 자동 다운로드를 받아주지 않아서, 랜드마크는 글로 된 설명을 근거로 만들었습니다. 위성영상은 해상도 10 m라 개별 주택의 모습은 구분되지 않습니다. 비교판에서 보듯 바위 노출부는 실제보다 넓고 밝게 표현되었습니다.

## 카메라와 야경

카메라 9대(`cam_01`–`cam_08`, `cam_10`)가 들어 있습니다. 야경은 재질 `외벽`의 `야간조명` 값을 올리고 태양을 끄면 됩니다. 뷰포트에는 나무가 12%만 표시되고 렌더에는 모두 나옵니다.

## 다시 만들기

```bash
pip install bpy numpy scipy pillow rasterio shapely pyproj pyarrow requests
```

```bash
mkdir -p data out && for t in divisions/division_area buildings/building buildings/building_part transportation/segment base/land base/land_use base/water base/infrastructure; do python src/fetch_overture.py $t; done && python src/fetch_sat_dem.py && python src/fetch_far.py
```

```bash
python src/prep.py data out && python src/build.py out buamdong.blend && python src/render.py buamdong.blend renders all 1600 36
```

## 출처

- 건물·도로·경계: Overture Maps 2026-12-16 릴리스, © OpenStreetMap contributors (ODbL). 건물 일부는 [Zenodo 8174931](https://doi.org/10.5281/zenodo.8174931)
- 위성영상: Copernicus Sentinel-2 L2A (2026), AWS Open Data
- 고도: Mapzen/Tilezen Terrain Tiles, AWS Open Data
- 창의문: [머니S](https://www.sidae.com/article/2015120216228091667), [한국민족문화대백과](https://encykorea.aks.ac.kr/Article/E0055516)
- 창의문 실측치와 여장: [서울타임스](http://www.seoultimes.net/news/articleView.html?idxno=1240), [정책뉴스](https://www.korea.kr/news/policyNewsView.do?newsId=148808397)
- 세검정: [한국관광공사 자료](https://www.ktriptips.com/kor/tourspot/126494), [한국경제](https://www.hankyung.com/amp/2019012014281)
- 서울미술관: [건축도시공간연구소 건축기록](http://www.aurum.re.kr/Bits/BuildingDoc.aspx?num=2703), [브릿지경제](https://www.viva100.com/20190127010008453)
- 홍지문·오간수문: [한국민족문화대백과](https://encykorea.aks.ac.kr/Article/E0064435)
- 석파정: [문화유산신문](http://kchn.kr/heritage/?bmode=view&idx=1840680), [나무위키](https://namu.wiki/w/%EC%84%9D%ED%8C%8C%EC%A0%95?uuid=ef094c54-5c69-471d-a3a7-7b079680824c)
- 환기미술관: [건축가 우규승의 글](http://whankimuseum.org/en/museum/gallery/message/), [Vogue Korea](https://www.vogue.co.kr/?p=300279), [Korea Herald](https://koreaherald.com/view.php?ud=20241216050063)
