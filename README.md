# Tycoon

Unity 6와 C#으로 만든 싱글 플레이 농장 경영 게임입니다. 대출 5,000G를 안고 물려받은 농장을 28일 안에 키워 빚을 갚습니다. 새 게임에서 세 가지 엔딩, 그 뒤의 자유 플레이까지 끝까지 할 수 있습니다.

![첫날의 밭부터 마지막 상환까지](PortfolioMedia/Tycoon_Campaign.gif)

**Campaign Preview:** [66초 무음 H.264 MP4](PortfolioMedia/Tycoon_Campaign_Silent.mp4) — Windows 빌드에서 자동 완주 도구가 새 게임부터 엔딩까지 하는 동안 찍은 화면을 골라 이었습니다.

**초기 버전 영상:** [YouTube](https://youtu.be/VSVncw0xsNU)는 캠페인을 만들기 전 3~5분 시연판입니다.

| 개발 | Engine | Language | 핵심 기술 | 최신 검증 |
|---|---|---|---|---|
| 개인 프로젝트 / 1인 개발 | Unity `6000.3.10f1` | C# | Domain State · ScriptableObject · Save/Load · UI Toolkit | EditMode 97/97 · PlayMode 179/179 · Windows Build |

## Overview

플레이어는 도구와 씨앗을 받아 농장으로 이동하고, `경작 → 파종 → 물주기 → 취침(성장) → 수확 → 판매 → 재투자`를 수행합니다. 하루는 06:00에 시작해 22:00에 끝나고, 할 일을 마치면 언제든 집에서 자고 다음 날로 넘어갑니다. 목표는 28일차 밤까지 대출 5,000G를 갚는 것이고, 다 갚은 날에 따라 세 가지 엔딩 중 하나를 봅니다(24일차까지 황금, 28일차까지 은빛, 그 뒤 정든 농장). 기능 수보다 상태 일관성과 책임 분리에 집중했으며, 첫 플레이 가이드는 게임 규칙을 직접 변경하지 않고 게임 상태를 관찰해 진행합니다.

## Core Gameplay Loop

```text
Title → New Game → Main → Farm
                         │
        Till → Plant → Water → Sleep → Harvest
                         ▲        │         │
                         │   밤 정산·자동 저장  │
                         │                  │
                         └── Buy Seed ← Sell
```

- 새 게임: 100G, 괭이, 물뿌리개, 도끼, 밀 씨앗 12개, 토마토 씨앗 8개
- 시장: 품목마다 하루에 정가로 팔리는 수량이 정해져 있고, 넘는 만큼은 60%만 받음
- 대출: 7, 14, 21, 28일차 밤에 자동 상환. `B` 장부에서 미리 갚을 수 있고, 모자라면 남은 원금에 10%가 붙음
- 농장 등급: 누적 매출로 ★1~★5가 되며 하루 수요가 늘고 새 상품이 열림
- 농장 확장: 밭 구획 4개, 괭이와 물뿌리개 강화 2단계(3칸, 3×3칸), 스프링클러, 벌목소
- 축산: 닭장과 외양간을 짓고 동물을 들여 매일 먹이면 다음 날 달걀과 우유를 얻음. 자동 급여기로 넘길 수 있음
- 주문과 가공: 마을 주문판에 작물을 가져다주면 정가의 1.4배, 작업장에서 밀가루·토마토 소스·마요네즈·치즈 생산
- 조작 피드백: 현재 날짜/시간, 골드, 등급과 다음 상환일, 선택 도구, 대상 타일/작물 상태와 수확까지 남은 날, 행동 메시지
- 밤 정산: 그날의 수입과 지출, 자란 작물과 물을 주지 못한 작물, 내일 거둘 것, 남은 대출과 등급을 한 화면에 표시
- 인벤토리, 상점, 장부, 설정, 정산 화면이 열려 있으면 시간과 이동이 멈춤
- 첫 플레이 가이드: 첫 사흘에 네 가지씩 나눈 상태 기반 안내. 다음에 할 자리나 나가는 길을 화살표로 가리킴
- 마을 사람: 은행원과 지역 상인 넷이 상환일, 등급 상승, 새 시설을 대화로 알려 줌
- 마을 꾸미기: 4일차부터 `V`로 길, 울타리, 꽃, 덤불을 놓고 옮기고 거둠. 거둔 물건은 다시 놓을 때 재료가 들지 않고, 집에서 출구와 사람들에게 가는 길은 막을 수 없음
- 배경음악: 타이틀, 낮, 저녁 세 곡이 씬을 오가도 끊기지 않고 이어짐
- 확장 지역: Main 허브에서 Farm, Pasture, Livestock로 이동하며 공통 UI와 지역별 상점 재고를 사용

## Technical Highlights

1. **상태와 표현 분리** — 밭, 동물, 나무, 시설, 골드, 인벤토리 상태는 `WorldState` 하나에만 있고, 씬의 컨트롤러는 이를 그리고 입력을 전달합니다. 시간이 지나 생기는 변화는 밤 정산 한 곳에서 처리합니다. 그래서 어느 씬에 있든 농장과 축사에 똑같이 하루가 지나고, 씬을 오가도 상태가 사라지지 않습니다.
2. **상태 흐름 연결** — `PlayerController`와 `FarmInteractionController`가 Inventory의 씨앗을 소모하고 수확물을 추가하며, `ShopSystem`과 `EconomyManager`가 판매·재투자를 처리합니다.
3. **안전한 Save / Load** — `SaveManager`가 `WorldState` 전체를 임시 파일에 쓴 뒤 교체하고 직전 저장을 백업으로 남깁니다. 최근 저장이 깨지면 백업으로 복구하고, 이전 버전(v2~v7) 저장은 자동으로 변환합니다.
4. **실제 씬 계약 자동 검증** — Editor installer가 런타임 오브젝트를 설치·검증하고, Scene Smoke가 Build Settings의 5개 씬을 실제로 로드합니다.

## Architecture

```text
Input / Player
      │
      ├── FarmInteraction ── Farm Domain ── Tilemap View
      │                              │
      └── Inventory / Hotbar ────────┤
                                     ├── GameSession ── WorldState ── SaveManager ── JSON
Local Merchant ── ShopSystem ── Economy                    ▲
                                                           │
GameManager ── GameClock ── SceneFlow ── DaySettlement ────┘
      │
Runtime Installer / UI Toolkit
```

- `GameSession`: 게임 상태 `WorldState`를 하나 소유하고, 새 게임과 불러오기 때 통째로 교체
- `GameManager`: 상태 전환, Save, Load, New Game 조율
- `GameClock`: 06:00~22:00을 10분 단위로 진행하고, 화면이 열려 있으면 멈춤. 22:00이 되면 집으로 돌려보냄
- `DaySettlement`: 하룻밤의 성장, 생산, 나무 재생을 열린 씬과 관계없이 전체 상태에 적용하고, 대출 상환과 시장 수요 초기화까지 마친 뒤 정산 화면에 쓸 `DayReport`를 작성
- `Market` / `FarmRank` / `LoanLedger` / `OrderBoard` / `Workshop` / `LivestockCare` / `Irrigation` / `EndingSummary` / `FirstPlayGuide` / `StoryTalks` / `Village`: 씬을 모르는 순수 규칙. 수치는 `BalanceConfig.asset`에서 읽음
- `FarmGrid` / `FieldTile` / `CropInstance`: 그리드 좌표와 경작·파종·물주기·수확 규칙
- `ContentCatalog`: 모든 씬이 함께 쓰는 콘텐츠 목록과 ID lookup, 상점 재고, 밸런스 수치, 새 게임 시작 구성
- UI Controller: 표시와 입력 위임만 담당하고 핵심 규칙은 Domain/System 계층에 유지

## Data-driven Design

아이템, 작물, 가격과 씨앗-작물 연결은 `Assets/Data`의 ScriptableObject와 `Assets/Resources/ContentCatalog.asset`에서 관리합니다. 작물 추가 시 Farm 규칙 코드를 복제하지 않습니다.

| 작물 | 성장 | 씨앗 구매 | 수확물 판매 | 하루 수요 | 해금 | 역할 |
|---|---:|---:|---:|---:|:-:|---|
| 밀 | 2일 | 4G | 11G | 30개 | ★1 | 빠른 회전 |
| 당근 | 3일 | 7G | 21G | 20개 | ★1 | 무난한 중간 |
| 토마토 | 4일, 수확 뒤 2일마다 다시 | 16G | 15G | 18개 | ★1 | 한 번 심어 오래 수확 |
| 감자 | 4일 | 12G | 38G | 18개 | ★2 | 안정 |
| 옥수수 | 5일, 수확 뒤 2일마다 다시 | 30G | 25G | 16개 | ★2 | 손이 적게 감 |
| 해바라기 | 5일 | 20G | 62G | 12개 | ★2 | 중반 고수익 |
| 가지 | 5일, 수확 뒤 2일마다 다시 | 40G | 42G | 16개 | ★3 | 장기 투자 |
| 호박 | 6일 | 40G | 130G | 12개 | ★3 | 고수익 |
| 멜론 | 7일 | 60G | 205G | 10개 | ★4 | 최고 수익, 한 주 묶임 |
| 파인애플 | 7일, 수확 뒤 3일마다 다시 | 110G | 115G | 10개 | ★4 | 후반 자동화용 |

가격, 하루 수요, 구매 등급은 `ItemData` 한 곳에만 있습니다. 작물 10종의 수치가 설계 표와 같은지, 되팔아 이득을 보는 상품이 없는지, 밀·당근·토마토·해바라기는 오래 기다릴수록 28일 동안의 이익이 큰지를 테스트가 검증합니다.

## Save / Load

저장 포맷 v8은 `WorldState` 전체를 `Application.persistentDataPath/save_data.json`에 기록합니다.

- 현재 Scene과 Player 위치, 선택 Hotbar 슬롯
- 날짜와 시각, Gold와 36-slot Inventory
- 남은 대출과 미리 갚은 금액, 누적 매출, 오늘 판 수량, 최근 수입과 수확 기록
- 각 밭의 좌표, 타일 상태, 수분, Crop ID, 자란 날 수
- 열린 밭 구획, 도구 단계, 축사 건물과 동물, 농장 시설, 베어낸 나무와 다시 자라는 날
- 진행 중인 주문, 작업장에서 만드는 중인 가공품
- 첫 플레이 안내의 단계와 들은 대화
- 마을에 놓은 물건과 거두어 둔 물건

Load는 ScriptableObject 자체를 직렬화하지 않고 ID로 `ContentCatalog`에서 다시 연결합니다. 저장 중에 꺼지거나 파일이 깨져도 직전 저장(`save_data.bak`)으로 이어 할 수 있고, 불러오지 못하면 이유를 화면에 표시합니다. 정산 직후의 자동 저장은 항상 다음 날 아침 상태입니다. v3·v4 저장은 가진 것을 그대로 두고 1일차부터 새 대출로 시작하며, v2 저장은 골드, 인벤토리, 밭, 시설을 옮기고 원본을 `save_data.v2.json`으로 남깁니다.

## Automated Testing

2026-12-27 Unity Test Runner 결과:

- **EditMode 97/97** — Runtime installer의 설치와 재설치 멱등성, 시장·등급·대출·엔딩과 구획·도구·주문·축산·작업장 규칙, 안내와 대화의 조건과 대본, 마을 꾸미기 규칙과 길 막힘 검사, 실제 데이터와 빌드에서 잰 작업 시간으로 여섯 가지 플레이를 100번씩 돌려 완납일이 설계의 ±2일인지 보는 자동 플레이, 아이템 이름에 맞는 조사
- **PlayMode 179/179** — Farm과 밤 정산 규칙, 실제 씬에서 이어서 보내는 사흘, Inventory/Shop/Economy, 저장 복구와 v2~v7 변환, 가상 마우스와 키보드로 하는 마을 꾸미기, 대화 상자와 안내 화살표, 타이틀과 설정, 가상 마우스와 키보드로 하는 밭 조준, 화면 크기별 카메라 배율과 창 크기, 시설을 사서 쓰는 흐름, 상인 거래와 장부 상환에서 엔딩까지의 화면 흐름, 씬 왕복 뒤 상태 동일성, UI, 씬 이동, 5개 실제 씬 smoke와 FarmScene 코어 루프
- **Responsive UI** — 1920×1080, 1600×900, 1280×720 UI Toolkit 렌더 타깃에서 타이틀/HUD/상점/장부/작업장/대화/설정/정산/엔딩 경계와 모달 겹침 검증
- **C# compile** — `Game.Runtime`, `Assembly-CSharp-Editor`, `PlayMode` 모두 warning 0 / error 0

테스트는 테스트 전용 대체 구현이 아니라 실제 `FarmGrid`, `Inventory`, `ShopSystem`, `SaveManager`와 프로젝트 씬을 사용합니다.

### 빌드에서 하는 자동 완주

에디터 테스트로는 "처음부터 끝까지 되는가"를 알 수 없어서, 실제 Windows 빌드를 가상 키보드와 마우스로 끝까지 하는 도구를 만들었습니다(`Assets/Tests/FullRun`, 출시 빌드에는 들어가지 않음). 걸어가고, 가리키고, 버튼을 누르는 일을 모두 화면에서 하며, 가려진 버튼, 듣지 않는 클릭, 열려 버린 화면, 오류 로그를 문제로 기록합니다. 정한 날에 저장하고 끄거나 강제로 끈 뒤 다시 켜서 저장과 이어 한 상태를 비교합니다.

```powershell
python docs/full_run.py <확인용 빌드의 exe> <그 빌드의 저장 폴더> <결과 폴더>
```

2026-12-27 결과: 새 게임에서 시작해 31일을 마치는 동안 문제 0건이었습니다. 1, 5, 14, 24일에 저장하고 껐다 켜고 9일에는 강제로 껐으며, 다섯 번 모두 저장한 상태 그대로 이어졌습니다. 27일차에 대출을 갚아 "은빛 농장" 엔딩을 보고 31일차까지 계속했습니다. 마을 꾸미기를 넣은 뒤 같은 방법으로 다시 돌린 결과도 문제 0건입니다(28일차 완납, 은빛 농장). 4일차에 마우스로 놓은 길과 울타리가 그 뒤 네 번의 이어하기에서 저장한 그대로였습니다. 여기서 잰 작업 시간을 밸런스 테스트가 그대로 씁니다. 자동으로 한 결과이며, 사람이 처음부터 끝까지 해 본 기록은 아직 없습니다.

## Editor Tools

- `Tycoon/Runtime Prefab/Install And Validate Configured Scenes` — Build Settings 씬의 런타임 오브젝트 설치와 계약 검증
- `Tycoon/Farm/Setup Farm Scene` — Farm Tilemap, Player, 데이터 참조 구성
- `Tycoon/Build/Build Windows Portfolio` — 활성 Build Settings 씬으로 `Builds/Windows/Tycoon.exe` 생성
- CLI: `Tycoon.Editor.RuntimePrefabSceneInstaller.ReinstallAndValidateConfiguredScenesFromCommandLine`
- CLI: `Tycoon.Editor.PortfolioBuildTool.BuildWindowsPortfolioFromCommandLine`
- CLI: `Tycoon.Editor.PortfolioBuildTool.BuildFullRunFromCommandLine` — 자동 완주 도구가 든 확인용 빌드를 `Builds/FullRun`에 생성
- CLI: `Tycoon.Editor.GameplayFilmTool.CreateFromCommandLine` — 자동 완주가 찍은 화면으로 이 문서의 영상과 GIF 생성

## Problem Solving

### 테스트는 통과하는데 빌드에서만 막히던 문제

**원인:** 자동 완주가 밭 맨 윗줄에 물을 주려다 며칠 동안 상점만 열었습니다. 가까운 상인이 마우스 클릭을 먼저 가져가서, 플레이어가 가리킨 밭 칸이 무시됐습니다. 목장에서는 가장자리 나무를 베려고 옆에 서는 순간 마을로 나가는 출구를 밟았습니다. 두 곳 모두 기능별 테스트가 다른 자리에서만 확인하고 있었습니다.

**해결:** 마우스로 닿는 밭 칸을 가리키고 있으면 그 칸이 먼저 응답하게 하고, 상인은 직접 가리키거나 키보드로 부르게 했습니다. 나무는 어느 길로 들어와도 출구에서 한 칸 넘게 떨어지도록 옮겼습니다.

**검증:** 상인 옆 밭 칸을 누르는 테스트와 모든 나무가 출구에서 떨어져 있는지 보는 테스트를 추가하고, 31일을 다시 끝까지 돌려 문제가 0건인지 확인했습니다.

### 씬을 떠나면 상태가 사라지거나 멈추던 문제

**원인:** 밭, 동물, 나무, 시설 상태를 각 씬의 컨트롤러가 들고 있어 씬이 내려가면 축사 동물이 사라지고, 베어낸 나무가 되살아나고, 물을 주지 않은 작물이 자랐습니다.

**해결:** 모든 상태를 `WorldState` 하나로 옮기고, 시간에 따른 변화는 밤 정산(`DaySettlement`)이 전체 상태에 한 번에 적용하도록 바꿨습니다.

**검증:** 결함마다 고치기 전에 실패하는 테스트를 먼저 만들었고, 다섯 씬을 돌고 저장·불러오기를 해도 `WorldState`가 같은지 비교합니다.

### 성장 중 저장 시 진행도가 되감기던 문제

**원인:** 저장 데이터가 성장 단계만 보관하고 단계 내부의 `GrowthTick`을 누락했습니다.

**해결:** 단계와 진행도를 따로 두지 않고 작물마다 자란 날 수 하나만 저장합니다. 화면의 성장 단계는 이 값에서 계산하므로 저장과 표시가 어긋날 수 없습니다.

**검증:** 자라는 도중 저장한 뒤 상태를 바꾸고 불러와도 자란 날 수가 그대로인지, 실제 작물 10종이 정확히 정해진 날에 수확되는지 테스트합니다.

### Unity 6 씬 자동 조립의 레거시 Tile 경로

**원인:** 제작 도구가 삭제된 Tile asset 경로를 사용해 새로 조립한 Farm의 바닥/이동 계약이 불안정했습니다.

**해결:** 현재 `DarkDirtsRuleTile.asset`과 기본 walkable 규칙을 사용하도록 installer와 Farm setup을 맞췄습니다.

**검증:** 재설치 후 씬 검증, EditMode installer 계약, 실제 Scene Smoke를 함께 실행했습니다.

### 상점과 HUD가 서로 가리던 문제

**원인:** 공통 HUD와 Hotbar가 전체 화면 상점/설정과 동시에 렌더링됐습니다.

**해결:** `UIController`가 기존 패널들의 공개 상태를 관찰해 모달 동안 HUD/Hotbar의 VisualElement만 숨기고 상태는 유지합니다.

**검증:** 세 해상도 렌더 캡처와 자동 표시 계약으로 상점 제목·닫기 영역의 겹침 제거와 Hotbar 복원을 확인했습니다.

## AI-assisted Development

생성형 AI는 프로젝트 탐색, 반복 코드 초안, 테스트 후보 작성과 문서 구조화에 보조적으로 사용했습니다. 개발자가 요구사항, 도메인 책임, 데이터 값, 합격 기준을 결정하고 변경된 코드·Scene·ScriptableObject wiring을 검토했습니다. AI 결과는 정적 컴파일만으로 승인하지 않고 Unity Test Runner, 실제 씬 로드, 해상도별 렌더 캡처와 Windows Build로 다시 검증했습니다.

## How To Run

1. Unity Hub에서 Unity `6000.3.10f1`로 프로젝트를 엽니다.
2. `Assets/Scenes/TitleScene.unity`를 엽니다.
3. Play를 누르고 `새 게임`을 선택합니다.
4. 은행원의 이야기를 `E`로 넘긴 뒤, 화살표와 화면 오른쪽 위의 안내를 따라 첫 사흘을 보냅니다.
5. 물을 준 뒤 Main의 집 문 앞에서 `E`를 눌러 하루를 마치고, 다 자란 작물을 수확해 상인에게 팝니다.
6. `B` 장부에서 대출을 확인하며 28일차 밤까지 모두 갚습니다.

| 입력 | 동작 |
|---|---|
| WASD / Arrow | 이동 |
| Left Click | 가리킨 밭 칸(두 칸 거리까지)에 선택 도구·씨앗 사용. 더 멀면 바라보는 칸 |
| Enter / Space | 바라보는 칸에 선택 도구·씨앗 사용 |
| E | 수확 / 상인·은행원·주문판·작업장·축사 상호작용 / 집에서 잠자기 / 대화 넘기기 |
| 1–9 / Wheel / Q·R | Hotbar 선택 |
| I | Inventory |
| B | 장부 (대출, 등급, 최근 수입, 마을 주문) |
| V | 마을 꾸미기 (마을에서, 4일차부터). WASD 둘러보기, 클릭·Space 놓기, Q·R 물건, E 도구 |
| Esc | UI 닫기 / 대화 건너뛰기 / Settings |

Windows 실행 파일은 Unity 메뉴 `Tycoon/Build/Build Windows Portfolio`로 생성합니다.

## Scope

- 싱글 플레이, Windows, 한국어입니다. 계절, 호감도, 전투, 멀티플레이는 넣지 않았습니다.
- 밸런스는 자동 플레이로 맞췄습니다. 처음 하는 사람의 기록은 아직 없습니다([기록표](docs/PLAYTEST.md)).

## Documentation

- [Development Status](DEVELOPMENT_STATUS.md)
- [완성판 게임 설계](docs/GAME_DESIGN.md) · [기술 설계와 구현 순서](docs/TECH_DESIGN.md)
- [다음 버전 설계: 나만의 마을 만들기](docs/VILLAGE_DESIGN.md) (V1 짓기까지 구현)
- [플레이 테스트 기록표](docs/PLAYTEST.md)

## Asset Credits

**Assets — From: Sprout Lands — By: [Cup Nooble](https://cupnooble.itch.io/sprout-lands-asset-pack)**

`Assets/Sprite/Tycoon`의 시설과 가공품 그림은 이 프로젝트에서 새로 그렸고, 마을에 놓는 물건(`VillageDecor.png`)은 길과 징검돌만 새로 그리고 울타리와 식물은 Sprout Lands의 그림을 모은 것, 같은 폴더의 마을 사람(`Villagers.png`)은 Sprout Lands의 캐릭터를 고쳐 그린 것, 타이틀 배경(`TitleBackdrop.png`)은 게임의 마을 장면을 찍은 것입니다. `Assets/Audio/Music`의 배경음악 세 곡은 이 프로젝트의 `docs/compose_music.py`로 만들었습니다. 그 밖의 `Assets/Sprite` 그림, UI, 효과음은 모두 Cup Nooble의 Sprout Lands Basic Pack, UI Pack(Basic), Sorry Pack입니다. 이 에셋에는 다음 조건이 적용됩니다.

- 비상업 프로젝트에만 사용할 수 있으며 수정은 허용됩니다.
- 수정본을 포함해 에셋 팩 자체를 재배포하거나 판매할 수 없습니다.
- NFT와 AI 학습에 사용할 수 없습니다.
- 제작자(Cup Nooble)를 표기해야 합니다.

조건 전문은 `Assets/Sprite` 안 각 팩 폴더의 `read_me.txt`에 있습니다.
