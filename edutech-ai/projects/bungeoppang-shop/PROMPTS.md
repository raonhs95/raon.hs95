# AI 프롬프트 기록

## 2026-12-04 · 색칠용 선화 10장

- 도구와 모델: Higgsfield 연결 도구 → GPT Image 2.6 (`gpt_image_2_6`), quality `low`, resolution `1k`
- 작업 목적: 유치원 붕어빵 가게 역할놀이 도안에 넣을 색칠용 그림
- 비용: 1장 0.75크레딧 × 10장 = 7.5크레딧
- 입력 자료: 없음 (글로만 요청)

모든 프롬프트 끝에 아래 조건을 붙였습니다.

```text
Bold thick clean black outlines only, pure white background, no shading, no gray, no color, no text.
```

| 파일 | 비율 | 프롬프트 (공통 조건 앞부분) |
| --- | --- | --- |
| fish.png | 3:2 | Children's coloring book page: one single Korean bungeoppang (fish-shaped pastry), side view, facing left, cute smiling face with a round eye, simple fish-scale pattern on the body, fan-shaped tail fin. Large and centered, simple shapes easy for 5-year-olds to color and cut out. |
| fish-half.png | 3:2 | ... a Korean bungeoppang fish-shaped pastry broken in half, showing the sweet red bean paste filling inside, small steam swirls rising. Cute style. |
| stall.png | 3:4 | ... a cute small Korean winter street food stall (pojangmacha cart) that sells fish-shaped bungeoppang pastries. Striped awning on top, an empty blank rectangular sign board above the awning, a counter with a cast-iron fish mold and a tray piled with fish-shaped pastries, steam swirls, wheels at the bottom, a few snowflakes. absolutely no text or letters anywhere. |
| mold.png | 3:2 | ... an open cast-iron bungeoppang mold seen from above, a long rectangular tray with three empty fish-shaped cavities in a row, a long handle on the right side. |
| fillings.png | 1:1 | ... arranged as a 2x2 grid of four separate cute food icons with lots of white space between them: top-left a small bowl of sweet red beans, top-right a dollop of custard cream in a small bowl, bottom-left a whole sweet potato, bottom-right a wedge of cheese with holes. no grid lines. |
| baker.png | 3:4 | ... a cheerful Korean kindergarten child wearing a tall chef hat and an apron, holding a tray of fish-shaped bungeoppang pastries, full body, standing, big smile. Simple cute chibi style. |
| customer.png | 3:4 | ... a happy Korean kindergarten child customer in a winter coat, scarf and knit hat, holding a small paper bag with a fish-shaped pastry peeking out, and a small coin in the other hand, full body, standing. |
| cashier.png | 3:4 | ... a smiling Korean kindergarten child wearing an apron standing behind a cute toy cash register, holding up a coin, full upper body visible. no numbers. |
| packer.png | 3:4 | ... a smiling Korean kindergarten child wearing an apron putting a fish-shaped bungeoppang pastry into a small paper bag on a table, full body, standing. |
| promoter.png | 3:4 | ... a cheerful Korean kindergarten child wearing an apron, cupping one hand by the mouth as if calling out to people, other hand holding up a fish-shaped bungeoppang pastry, full body, standing, musical notes floating. |

### 결과와 수정

- 생성된 결과 요약: 10장 모두 한 번에 사용 가능. 선이 굵고 배경이 흰색이라 색칠용으로 적합.
- 오류 또는 개선할 점: 붕어빵 틀 그림은 "빈 칸"을 요청했지만 칸 안에 붕어빵이 그려져 나옴 (색칠용으로는 그대로 사용).
- 사람이 수정한 부분: 회색 잡티 제거·여백 자르기(`src/prepare_images.py`), 속 재료 그림을 4칸으로 분리, 한글은 모두 HTML 글자로 추가.
- 다음에 적용할 프롬프트: 붕어빵 틀은 "cavities are completely empty, nothing inside"처럼 더 강하게 지정.
- 결과 파일 위치: `assets/raw/` (원본), `assets/img/` (정리본)

## 수업용 PPT (붕어빵가게_미술활동.pptx)

- 작업 목적: 만 4~5세 15명에게 TV로 보여 주며 미술 활동을 진행할 10장짜리 PPT
- 요청 요약: "붕어빵 가게 역할놀이 미술 활동 PPT 9~10장. 글은 짧고 크게, 그림 중심, 교사 말은 슬라이드 노트. 전환 효과와 그림 등장 애니메이션, 움직이는 GIF 1~2개."
- 새 AI 그림 생성: 없음 (비용 0). GPT Image 2.6으로 GIF·색 입힌 그림을 만들 계획이었으나 크레딧 사용 승인이 나지 않아, 기존 선화 `assets/img/*.png`를 그대로 썼습니다.
- 색 입히기: `src/ppt_assets.py`가 선화의 닫힌 흰 영역을 칸별로 채워 `assets/ppt/*-color.png`를 만듭니다 (붕어빵은 황금색, 팥은 팥색, 아이·가게는 따뜻한 파스텔).
- 움직이는 그림: 같은 스크립트가 PIL로 GIF 2개를 그립니다. `fish-steam.gif`(김이 모락모락, 16프레임), `fish-swim.gif`(헤엄치는 붕어빵과 물방울, 16프레임).
- 조판: `src/build_ppt.py` (python-pptx). 등장 애니메이션(확대·날아오기·나타나기·닦아내기)은 슬라이드 XML에 `<p:timing>`을 직접 넣었고, 전환은 밀어내기·닦아내기·덮기·확대·나타나기를 슬라이드마다 다르게 넣었습니다. 글꼴은 맑은 고딕.
- 확인: LibreOffice로 PDF → 그림으로 바꿔 10장 모두 글자 넘침·겹침 확인, validate 통과. PowerPoint 실제 재생(애니메이션 순서)은 아직 확인하지 않았습니다.
- 다음에 적용할 점: 아이·가게 그림 색은 칸 순서대로 자동으로 정해져 얼굴과 옷 색이 정확하지 않을 수 있습니다. 필요하면 AI로 색 입힌 그림을 따로 만들어 바꿉니다.
