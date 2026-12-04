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
