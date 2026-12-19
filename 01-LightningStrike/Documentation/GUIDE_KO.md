# 2D Lightning Strike 한국어 가이드

사이드뷰 2D 게임용 낙뢰 이펙트입니다. 75장의 벡터 드로잉을 30fps(2.5초)로 재생합니다. 픽셀 아트나 3D 렌더를 평면화한 것이 아니며, 요소마다 레이어가 따로 있습니다.

## 타이밍

| 단계 | 프레임 (30fps) | 시간 |
| --- | --- | --- |
| 예고 동작: 지면 전류, 충돌 지점으로 모이는 파편, 하늘의 충전 | 1–12 | 0.00–0.40초 |
| 형성: 갈라지며 내려오는 리더, 지면에서 올라오는 스트리머 | 13–17 | 0.40–0.57초 |
| 스미어: 길게 늘어난 한 장 | 18 | 0.57초 |
| 1차 충돌 프레임 | 19 | 0.60초 |
| 지면 방전, 충격파, 스파크 | 20–36 | 0.63–1.20초 |
| 2차 낙뢰: 리더가 같은 경로로 내려온 뒤(36–37) 번개 전체가 다시 내리침(38–41) | 36–41 | 1.17–1.37초 |
| 소멸: 번개가 조각나 잠깐 다시 이어졌다가 하나씩 사라짐 | 42–75 | 1.37–2.50초 |

1차 충돌(19프레임, 0.600초)과 2차 낙뢰(38프레임, 1.233초)는 3D Lightning Strike 및 그 사운드의 두 굉음과 같은 시점입니다.

## 어떤 파일을 쓰면 되나요

| 용도 | 파일 |
| --- | --- |
| 아무 엔진에서 일반 알파 블렌딩 | `Assets/SpriteSheets/LightningStrike_Alpha_*` 또는 `Assets/PNGSequence/Alpha/` |
| 빛처럼 더해지는 가산 블렌딩 | `Assets/Flipbooks/LightningStrike_Additive_*` 또는 `Assets/PNGSequence/Additive/` |
| 요소별 켜기/끄기, 타이밍 조정 | `Assets/Layers/` (8개 레이어, 모두 같은 그리드와 피벗) |
| 흰 코어를 유지한 채 색 변경 | `Assets/Masks/` + 램프 셰이더 (Unity 셰이더 포함) |
| 손으로 프레임 수정 | `Source/LightningStrike2D.aseprite` |
| 설정을 바꿔 전체 재생성 | `Scripts/` (Python) |

- **알파 버전**: 불투명한 색 띠와 얇은 어두운 외곽선이 있어 밝은 배경에서도 잘 보입니다.
- **가산 버전**: 순수한 빛입니다. `SrcAlpha, One`으로 블렌딩하세요. 어두운 장면과 중간 톤 장면에 맞습니다.

## 스프라이트 시트 규격

| 시트 | 아틀라스 | 셀 | 그리드 | 프레임 |
| --- | --- | --- | --- | --- |
| 알파 고화질 (5장) | 4096 × 2048 | 512 × 1024 | 8 × 2 | 75 (장당 16, 마지막 11) |
| 알파 표준 | 3840 × 2560 | 256 × 512 | 15 × 5 | 75 |
| 알파 경량 | 1920 × 1280 | 128 × 256 | 15 × 5 | 75 |
| 가산 표준 / 경량 | 3840 × 2560 / 1920 × 1280 | 256 × 512 / 128 × 256 | 15 × 5 | 75 |
| 레이어 8종, 마스크 | 3840 × 2560 | 256 × 512 | 15 × 5 | 75 |

- 순서: 왼쪽 위부터 행 단위로 읽습니다.
- 셀 사이 여백은 없지만, 각 표준 셀 안에 최소 6px의 투명 여백이 있습니다.
- 피벗: x 0.5, y 0.12(아래에서). 이 점이 충돌 지점이므로 지면 라인에 맞추세요.
- 30fps로 재생하고 루프는 끕니다.

## Unity 6 (URP 2D Renderer)

1. Assets → Import Package → Custom Package에서 `Unity/LightningStrike2D_URP2D.unitypackage`를 가져옵니다.
2. `Assets/Dotmoss/LightningStrike2D/Scenes/LightningStrike2D_Demo.unity`를 열고 Play를 누릅니다. 3초마다 다시 칩니다.
3. `Prefabs/`의 프리팹을 씬에 끌어다 놓습니다.

| 프리팹 | 용도 |
| --- | --- |
| `LightningStrike2D_Layered` | 8개 레이어와 2D 라이트. 토글, 글로우, 속도, 틴트, 루프를 조절합니다 |
| `LightningStrike2D_Additive` | Animator로 한 번 재생하는 가산 버전 (어두운 장면) |
| `LightningStrike2D_Alpha` | Animator로 한 번 재생하는 알파 버전 (밝은 배경) |
| `LightningStrike2D_Recolor` | 코어, 안쪽, 바깥, 잔류 색을 바꾸는 버전 |

`LightningStrike2D` 컴포넌트 설정:
- 속도, 틴트, 글로우 세기
- 충격파, 스파크, 지면 방전 켜기/끄기
- 루프 간격, 2D 라이트 세기

코드에서는 `Play()`, `StopAndHide()`, `SetTime(초)`를 쓸 수 있습니다.

Unity 6000.6.6f1, URP 17.6, Windows에서 검증했습니다. 다른 버전은 테스트하지 않았습니다. 자세한 내용은 [UNITY_GUIDE.md](UNITY_GUIDE.md)와 [VALIDATION.md](VALIDATION.md)에 있습니다.

## Godot 4

테스트하지 않았습니다. [GODOT_GUIDE.md](GODOT_GUIDE.md)의 절차를 참고하세요.

## 라이선스

- 에셋, Aseprite 파일, Unity 패키지, 문서는 2D Lightning Strike Asset License v1.0을 따릅니다. 개인·상업 게임에 무료로 쓸 수 있고 **2D Lightning Strike — Dotmoss** 크레딧이 필요합니다. 에셋 자체를 재판매하는 것은 금지입니다.
- `Scripts/`의 생성 스크립트는 GPL-3.0-or-later입니다.
- 전문은 [LICENSE.md](../LICENSE.md)에 있습니다.
