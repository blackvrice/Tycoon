# Farm Tycoon 기술 설계와 구현 순서

작성일 2026-12-26 · 기준 커밋 `fa6339e` · 게임 규칙과 수치는 [GAME_DESIGN.md](GAME_DESIGN.md)

## 1. 구조를 바꾸는 이유

지금은 밭, 동물, 나무, 시설의 상태를 **그 씬의 컨트롤러가** 들고 있다. 그래서 상태마다 별도의 임시 보관 장치가 붙었고, 빠뜨린 곳마다 결함이 됐다.

| 상태 | 씬을 떠날 때 | 결과 |
|---|---|---|
| 밭 | `GameSession.FarmTileCache` + 실제 시계로 보정 | D3 물 없이 성장, D4 시간 이중 계산, D6 새 게임에 잔존 |
| 농장 동물·시설 | 컨트롤러의 `static` 캐시 | D8 외출 중 정지 |
| 방목장 동물 | 없음 | D1 소실 |
| 나무 | 없음 | D2 즉시 부활 |

축산, 시장, 주문, 대출을 이 구조에 얹으면 보관 장치가 네 개 더 생긴다. 그래서 콘텐츠보다 구조를 먼저 바꾼다.

## 2. 목표 구조

```text
입력 → 씬 컨트롤러(View) ──명령──▶ 규칙(순수 C#) ──변경──▶ WorldState ──▶ 저장 파일
            ▲                                              │
            └────────────── 변경 알림 ◀─────────────────────┘
                                   DaySettlement: 취침 때 WorldState를 다음 날로 넘김
```

규칙 네 가지:

1. **게임 상태는 `WorldState` 하나에만 있다.** 씬 컨트롤러는 그리기와 입력 전달만 하고, 씬이 내려가도 잃을 것이 없다.
2. **시간이 지나 생기는 변화는 밤 정산에서만 일어난다.** 씬이 열려 있는지와 무관하다. 하루 안에 끝나는 작업장만 `완료 시각`을 저장해 비교한다.
3. **실제 시계는 쓰지 않는다.** `DateTime`은 저장 시각 표시에만 쓴다.
4. **규칙 코드는 `MonoBehaviour`와 씬 검색을 쓰지 않는다.** 그래야 화면 없이 28일을 1초 안에 테스트한다.

### 2.1 WorldState

```csharp
[Serializable]
public sealed class WorldState
{
    public int version = 3;
    public ClockState clock;         // day(1부터), minuteOfDay(360~1320)
    public PlayerState player;       // scene, position, hotbar, inventory[]
    public FarmState farm;           // unlockedPlots, tiles[], sprinklers[]
    public LivestockState livestock; // hasCoop, hasBarn, hasFeeder, animals[]{ id, kind, fedToday, hasProduct }
    public ForestState forest;       // trees[]{ index, regrowDay }
    public WorkshopState workshop;   // built, jobs[]{ recipeId, readyAtMinute(누적 분) }
    public EconomyState economy;     // gold, lifetimeRevenue, soldToday[]{ itemId, amount }
    public LoanState loan;           // principal, nextInstallment, paidOffDay
    public OrderState orders;        // active[]{ itemId, amount, dueDay, unitPrice }, randomState
    public ProgressState progress;   // toolLevel, tutorialStep, endingSeen, dailyIncome[]
}
```

- `GameSession`이 `WorldState`를 하나 소유한다. 새 게임은 `NewGameFactory.Create()`가 만든 새 객체로 **통째로 교체**한다. 시작 도구와 씨앗도 여기서 넣으므로 씬 오브젝트가 빠져서 생긴 D9가 재발하지 않는다.
- 등급은 저장하지 않고 `lifetimeRevenue`에서 계산한다.
- `JsonUtility`가 사전을 지원하지 않으므로 목록으로 두고, 불러온 뒤 조회용 사전을 만든다.

### 2.2 밤 정산 순서

`DaySettlement.Run(WorldState, ContentCatalog) → DayReport`

| 순서 | 처리 | 순서가 중요한 이유 |
|:-:|---|---|
| 1 | 스프링클러 범위에 물 적용 | 성장 판정 전에 젖어 있어야 함 |
| 2 | 물 준 작물 성장 +1일, 물 상태 초기화 | |
| 3 | 급여한 동물 생산, 급여 상태 초기화 | |
| 4 | 자동 급여기 작동(사료비 차감) | 다음 날 몫이므로 3 뒤 |
| 5 | 나무 재생 확인 | |
| 6 | 납부일이면 분할금 처리, 연체 시 10% 가산 | 그날 수입까지 반영한 뒤 |
| 7 | 시장 수요 초기화, 만료 주문 제거, 새 주문 생성 | |
| 8 | 날짜 +1, 시각 06:00(강제 귀가면 08:00) | |
| 9 | `DayReport` 작성 후 자동 저장 | 저장 파일은 늘 아침 상태 |

주문 난수는 `randomState`를 저장해 쓴다. 저장과 불러오기를 반복해 원하는 주문을 뽑을 수 없다.

### 2.3 데이터

- `GameDatabase`를 씬 오브젝트에서 `Resources/ContentCatalog.asset`으로 옮긴다. 모든 씬이 같은 목록을 보고, `AnimalContentBootstrap`과 `StructureContentBootstrap`이 리플렉션으로 비공개 목록에 끼워 넣는 코드가 사라진다.
- `CropData`: `growDays`, `regrowDays`, `unlockRank`, `dailyDemand` 추가. `ticksPerStage`와, 실제와 다른 값을 돌려주는 `GetTotalGrowthTicks()`(D7) 제거. 그림 단계는 `자란 일수 / growDays` 비율로 고른다.
- `ItemData.itemName`은 한국어로 바꾸고 `itemId`는 유지한다. 저장 호환은 ID가 책임진다.
- 가격이 `CropData`, `ItemData`, 상점 목록에 중복돼 있다. `ItemData` 하나만 남긴다.
- 등급, 구획, 도구, 대출 표는 `BalanceConfig.asset` 하나에 모은다.

### 2.4 저장 v3

- 임시 파일에 쓴 뒤 교체하고, 직전 저장은 `save_data.bak`으로 남긴다. 지금은 바로 덮어써서 저장 중 종료되면 파일이 깨진다.
- 불러오기에 실패하면 `.bak`을 시도하고, 그것도 안 되면 이유를 화면에 알린다. 지금은 로그만 남는다.
- v2 파일은 골드, 인벤토리, 밭만 옮기고 나머지는 새로 시작한다. 원본은 `save_data.v2.json`으로 보관한다. 농장에 놓인 동물은 구매가로 환불한다.
- 상점과 정산 화면에서는 수동 저장을 막아 중간 상태가 저장되지 않게 한다.

## 3. 파일별 변경

| 대상 | 처리 | 내용 |
|---|---|---|
| `Inventory`, `InventorySlot`, `ItemStack` | 유지 | `CanReceive(item, amount)` 추가. 같은 검사가 6개 클래스에 복사돼 있음 |
| `InputManager`, `GameWorldGrid`, `CameraMove`, `SceneTransitionController`, `SettingsManager`, `AudioManager` | 유지 | |
| `FieldTile`, `CropInstance`, `FarmGrid` | 수정 | 일 단위 성장. `OnCatchupTick`, `ApplyCatchupTicks` 삭제 |
| `FarmTileControl` | 축소 | 타일맵 그리기만. 출발 시각과 캐시 코드 삭제 |
| `FarmInteractionController` | 수정 | 도구 단계별 대상 칸 계산 |
| `TickManager` | 교체 | `GameClock`. 화면이 열려 있으면 정지 |
| `GameManager` | 축소 | 상태 전환과 저장 요청만 |
| `GameSession` | 수정 | `WorldState` 소유. 개별 캐시 필드 삭제 |
| `SaveManager` | 수정 | `WorldState` 직렬화, 안전한 쓰기, v2 변환 |
| `ShopSystem` | 수정 | 수요량과 60% 가격 |
| `AnimalPenController` + `LivestockYardController` | 통합 | `LivestockView` 하나. 농장 배치 기능 삭제 |
| `ResourceStructureController`, `RanchTreeController` | 수정 | 상태를 `WorldState`로. 도끼 확인 추가(D5) |
| `LocalMerchantNpc` + `MarketplaceShopkeeper` | 통합 | 역할이 같은 상인 둘을 하나로 |
| `StartingInventoryLoader` | 삭제 | `NewGameFactory`로 이동 |
| `FirstPlayGuideController` | 수정 | 3일 구성, 진행도를 저장 파일로 |
| `Scripts/Network` 14개 | 삭제 | 어디에도 연결되지 않음 |
| 신규 | | `WorldState`, `DaySettlement`, `Market`, `LoanLedger`, `OrderBoard`, `FarmRank`, `Workshop`, `NewGameFactory`, 정산·주문·대화 화면 |

씬 검색(`FindFirstObjectByType`, `FindObjectsByType`)은 현재 30개 파일에 97곳이다. 한꺼번에 없애지 않고, 손대는 파일에서만 씬의 `GameplayContext` 참조로 바꾼다.

## 4. 테스트

| 층 | 대상 | 방식 |
|---|---|---|
| 규칙 | 정산, 시장, 대출, 주문, 저장 변환 | EditMode. 씬 없이 실행 |
| 캠페인 | 실제 데이터로 28일 자동 플레이 후 완납 확인 | EditMode. `balance_sim.py`를 대체 |
| 씬 계약 | 5개 씬 로드, 필수 오브젝트, 씬 왕복 후 상태 동일 | PlayMode. 현재 테스트 확장 |
| 화면 | 3개 해상도 경계, 새 화면 3종 | PlayMode. 현재 테스트 확장 |

D1~D9는 각각 "고쳐야 통과하는 테스트"를 먼저 넣고 고친다. 지금은 씬을 오가는 PlayMode 테스트가 실제 저장 폴더의 `save_data.json`을 덮어쓴다. 저장 경로를 주입할 수 있게 바꿔 플레이 중인 저장 파일을 건드리지 않게 한다.

## 5. 구현 순서

각 단계는 끝났을 때 게임이 실행되고 전체 테스트가 통과해야 한다. **M3이 끝나면 못생겨도 처음부터 엔딩까지 할 수 있다.** 그 뒤로는 어디서 멈춰도 완성된 게임이다.

### M0 기준선 복구

- 커밋 안 된 씬 작업(`FarmScene`, `LivestockScene`, 씬 빌더)을 검토해 확정하고 D9를 복구
- README와 타이틀에 Cup Nooble 표기, README의 성장 시간과 테스트 수 수정
- `Network` 삭제, 추적 중인 `.plastic`과 `InitTestScene…unity` 정리
- **완료 기준:** 작업 트리가 깨끗하고 PlayMode(제작자 표기 테스트를 더해 80개)와 EditMode 4개 테스트가 모두 통과
- **남은 것(2026-12-26):** 작업 중인 `FarmScene`, `LivestockScene`, 씬 빌더 커밋. 커밋된 `LivestockScene`에는 테스트가 요구하는 `LivestockGateOpening`이 없어 그때까지 1개가 실패한다. 나머지 항목은 끝났다

### M1 상태 일원화

- `WorldState`, `NewGameFactory`, `ContentCatalog`, 저장 v3 도입. 틱 규칙은 그대로 두되, 어느 씬에 있든 `WorldState` 전체에 적용한다
- **완료 기준:** D7을 뺀 D1~D9 테스트 통과. 다섯 씬을 한 바퀴 돌고 저장·불러오기를 해도 `WorldState`가 동일

### M2 하루

- `GameClock`, 집과 취침, `DaySettlement`, 일 단위 성장, 정산 화면, 화면이 열리면 시간 정지
- **완료 기준:** D7 테스트 통과. 갈기부터 수확까지 3일을 직접 플레이

### M3 시작부터 엔딩까지

- 시장 수요, 대출, 등급과 해금, 엔딩 결산. 작물은 기존 3종에 당근을 더한 4종
- **완료 기준:** 자동 플레이가 28일을 완주하고, 사람이 새 게임에서 엔딩까지 도달

### M4 콘텐츠

- 나머지 작물 6종, 구획, 도구 강화, 주문판, 닭장, 스프링클러, 외양간, 작업장, 자동 급여기, 벌목소 순서
- **완료 기준:** 실제 데이터로 돌린 캠페인 테스트가 GAME_DESIGN 5장의 표와 ±2일 이내

### M5 다듬기

- 3일 안내, 대화 상자, 한국어 이름, 상인과 신규 그림, 배경음악, 타이틀·설정 보완
- **완료 기준:** 게임을 모르는 사람 3명이 설명 없이 7일차까지 진행

### M6 출시

- 완주 플레이로 밸런스 확정, 엔딩 기준일 조정, Windows 빌드, 크레딧, README와 영상 갱신
- **완료 기준:** 빌드에서 새 게임 → 저장·종료·재실행 → 엔딩 → 자유 플레이까지 오류 없이 확인

## 6. 위험

| 위험 | 대응 |
|---|---|
| M1이 저장, 씬, 테스트를 동시에 건드림 | 상태 종류별로 나눠 커밋: 밭 → 축산 → 나무 → 시설 |
| 씬 파일 충돌(에디터 작업과 코드 작업이 겹침) | M0에서 씬을 먼저 확정. 이후 씬 변경은 설치 도구로만 |
| 일 단위 전환으로 기존 테스트가 대량 수정됨 | M2 한 단계에 몰아서 처리. M1에서는 틱 규칙 유지 |
| 콘텐츠가 늘며 끝이 밀림 | M3을 먼저 끝내고 GAME_DESIGN 8장의 순서로 자름 |
