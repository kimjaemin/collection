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
| 지형, 도로 선형, 하천, 성곽 노선, 행정경계 | 공개 데이터 좌표 그대로 (고도는 잡음을 줄이려고 평활하고, 랜드마크 마당은 평평하게 고름) |
| 건물 윤곽 (`02_건물_윤곽데이터`) | 공개 데이터. 전체 1,756동, 부암동 안 330동 |
| 건물 위치 (`03_건물_추정`) | **추정**. 전체 2,593동, 부암동 안 954동. 윤곽 데이터가 없는 시가지 화소에 도로 방향으로 배치 |
| 건물 높이, 외벽, 창문 | 대부분 **추정**. 부암동 안에서 층수 자료가 있는 건물은 9동뿐 |
| 지붕색 | 위성영상의 붉은 정도와 밝기를 참고한 **추정** |
| 나무 약 11만 그루 | 위성 식생지수로 분포 결정, 개별 위치와 수종은 **추정** |
| 바위의 잔굴곡, 골목 담장, 전선, 차량, 전신주 | 연출 |

추정 건물만 숨기려면 Outliner에서 `03_건물_추정` 컬렉션을 끄세요.

## 랜드마크 (사진 대조)

2026-12-27에 기사와 미술관 공식 페이지에 실린 사진을 보고 형태를 다시 맞췄습니다. 치수는 따로 적은 것 말고는 모두 사진 비례로 어림한 값입니다. 사진은 눈으로 참고만 했고 이 저장소에는 넣지 않았습니다.

| 이름 | 사진에서 확인해 반영한 것 | 추정하거나 뺀 것 | 본 사진 |
|---|---|---|---|
| 서울미술관 | 꺾인 세로 골 외벽, 북쪽 끝 청록 유리면, 잔디 언덕과 세로 골 단, 작은 사각창, 옥상 정원과 고리 조각, 간판 | 꺾임의 각도와 치수. 현수막은 빈 색면 | [1](https://mediahub.seoul.go.kr/archives/1206880), [2](https://mediahub.seoul.go.kr/archives/1146133), [3](https://mediahub.seoul.go.kr/archives/2003735) |
| 서울미술관 신관(M2) | 크림색 세로 골 벽, 3층 유리면, 청록 층간띠, 옥상 유리 상자 | 위치와 크기. 사진 설명에 'M2'라는 이름은 없고 모양과 위치로 신관이라고 판단 | [1](https://mediahub.seoul.go.kr/archives/1278396) |
| 석파정 | 회색 전돌과 장대석을 두른 긴 행랑채와 작은 높은 창, 팔작 사랑채, 축대 위 별채, 막돌 담장, 받침대로 받친 천세송, 관풍루, 너럭바위 | 관풍루와 너럭바위의 위치 | [1](https://mediahub.seoul.go.kr/archives/2001010), [2](https://mediahub.seoul.go.kr/archives/1278396), [3](https://mediahub.seoul.go.kr/archives/1287900) |
| 환기미술관 | 납회색 쌍둥이 볼트와 고창, 밝은 화강석, 작은 창 한 줄, 사선 난간벽, 떠 있는 입구 상자, 탑, 옥외계단 | 볼트 끝쪽 중정은 뺌. 별관·수향산방은 외관 사진이 없어 단순한 상자로 둠 | [1](https://whankimuseum.org/en/museum/gallery/architecture/), [2](https://www.harpersbazaar.co.kr/article/65922) |
| 무계원 | 돌기둥 위 누마루 사랑채와 난간, 한 단 위 안마당과 돌계단, 안채·행랑채, 벽돌 굴뚝, 사주문과 꽃담, 마당 나무 | 건물 사이 간격, 꽃담 무늬는 뺌 | [1](https://mediahub.seoul.go.kr/archives/2002007), [2](https://mediahub.seoul.go.kr/archives/2013848), [3](https://www.etoday.co.kr/news/view/891359) |
| 석파랑(석파정 별당) | 막돌 계단과 축대, ㄱ자 별당의 벽돌 박공, 북쪽 반원창·서쪽 둥근창, 검은 목재 한옥, 벽돌 홍예문 | 동쪽 네모창은 글로만 확인. 식당 건물은 일부만 | [1](https://mediahub.seoul.go.kr/archives/2000415), [2](https://mediahub.seoul.go.kr/archives/2007867), [3](https://mediahub.seoul.go.kr/archives/2011658) |
| 창의문 | 석루조, 회색 전돌 여장. 체성 높이 5.5 m·폭 7.62 m와 홍예 치수는 문헌값 | 문루 치수, 문 전체 길이 | [1](https://mediahub.seoul.go.kr/archives/1236279) |
| 홍지문, 오간대수문 | 전돌 여장과 협문, 석루조, 5칸 홍예. 수문 26.72×6.8 m는 문헌값 | 문루 치수, 수문의 정확한 자리 | [1](https://mediahub.seoul.go.kr/archives/2011658), [2](https://mediahub.seoul.go.kr/archives/870017), [3](https://mediahub.seoul.go.kr/archives/1051667) |
| 세검정 | 큰 바위 위 흰 돌기둥, 개천 쪽으로 나온 가운데 칸(이전 모델은 반대였음), 난간, 넓은 암반 | 치수, 바위 모양. 위치는 도로명주소로 계산 | [1](https://mediahub.seoul.go.kr/archives/2011658), [2](https://mediahub.seoul.go.kr/archives/1208989) |
| 골목, 주택가 | 막돌 축대와 판재 울타리, 시멘트블록·벽돌·화강석 담장, 생울타리, 전선, 계단길, 2~3층 주택, 외쪽지붕 벽돌집 | **담장과 집 하나하나의 위치와 종류는 추정**. 특정 골목을 그대로 옮긴 것이 아님 | [1](https://mediahub.seoul.go.kr/archives/2018386), [2](https://mediahub.seoul.go.kr/archives/2003165), [3](https://www.ohmynews.com/NWS_Web/View/at_pg.aspx?CNTN_CD=A0003291910), [4](https://kiramonthly.com/1162) |
| 클럽에스프레소, 세검정교회 첨탑, 백석동천, 윤동주문학관, 청운문학도서관 | 위치 (문학관·도서관은 윤곽도) | 외관은 사진과 맞추지 않음 | |

**한계**: 구글 이미지 검색은 robots.txt로 자동 접근을 막고 있어 쓰지 않았고, 네이버·구글 거리뷰도 쓰지 않았습니다. 위성영상은 해상도 10 m라 개별 주택은 구분되지 않습니다. 바위 노출부는 실제보다 넓고 밝습니다.

## 카메라와 야경

카메라 16대(`cam_01`–`cam_08`, `cam_10`–`cam_17`)가 들어 있습니다. 야경은 재질 `외벽`의 `야간조명` 값을 올리고 태양을 끄면 됩니다. 뷰포트에는 나무가 12%만 표시되고 렌더에는 모두 나옵니다.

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
