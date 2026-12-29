# Farm Tycoon 기술 설계와 구현 순서

작성일 2026-12-26 · 기준 커밋 `fa6339e` · 게임 규칙과 수치는 [GAME_DESIGN.md](GAME_DESIGN.md)

## 1. 구조를 바꾸는 이유

M1 전에는 밭, 동물, 나무, 시설의 상태를 **그 씬의 컨트롤러가** 들고 있었다. 그래서 상태마다 별도의 임시 보관 장치가 붙었고, 빠뜨린 곳마다 결함이 됐다.

| 상태 | 씬을 떠날 때 | 결과 |
|---|---|---|
| 밭 | `GameSession.FarmTileCache` + 실제 시계로 보정 | D3 물 없이 성장, D4 시간 이중 계산, D6 새 게임에 잔존 |
| 농장 동물·시설 | 컨트롤러의 `static` 캐시 | D8 외출 중 정지 |
| 방목장 동물 | 없음 | D1 소실 |
| 나무 | 없음 | D2 즉시 부활 |

축산, 시장, 주문, 대출을 이 구조에 얹으면 보관 장치가 네 개 더 생긴다. 그래서 콘텐츠보다 구조를 먼저 바꿨다(M1).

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

2.0의 V1까지 마친 모습이다. 필드는 그 기능을 만드는 단계에서 추가한다.

```csharp
[Serializable]
public sealed class WorldState
{
    public int version = 8;
    public ClockState clock;         // day(1부터), minuteOfDay(360~1320)
    public PlayerState player;       // scene, position, hotbar, inventory[]
    public FarmState farm;           // unlockedPlots, tiles[], structures[](스프링클러, 벌목소)
    public LivestockState livestock; // hasCoop, hasBarn, hasFeeder, animals[]{ id, kind, isFed, hasProduct }
    public ForestState forest;       // felledTrees[]{ index, regrowDay }
    public WorkshopState workshop;   // isBuilt, jobs[]{ recipeId, amount, readyAtMinute(누적 분) }
    public EconomyState economy;     // gold, lifetimeRevenue, soldToday[]{ itemId, amount }
    public LoanState loan;           // principal, prepaid, missedPayments, paidOffDay
    public OrderState orders;        // active[]{ itemId, amount, dueDay, unitPrice }, randomState
    public ProgressState progress;   // toolLevel, endingSeen, guideStep, introPending, seen[], dailyIncome[], bestIncome, harvests[]
    public VillageState village;     // placed[]{ decorId, x, y }, stored[]{ decorId, amount }
}
```

종류별 필드는 다음과 같다.

| 상태 | 필드 |
|---|---|
| `clock` | `day`, `minuteOfDay` |
| `player` | `scene`, `position`, `hotbarSlot`, `inventory[]` |
| `farm` | `tiles[]{ x, y, state, isWatered, cropId, grownDays }`(빈 땅 제외), `unlockedPlots`, `structures[]{ x, y, structureId, hasProduct }` |
| `livestock` | `nextAnimalId`, `animals[]{ id, kind, isFed, hasProduct }`, `hasCoop`, `hasBarn`, `hasFeeder` |
| `forest` | `felledTrees[]{ index, regrowDay }` |
| `economy` | `gold`, `todayIncome`, `todaySpending`, `lifetimeRevenue`, `soldToday[]{ itemId, amount }` |
| `loan` | `principal`, `prepaid`, `missedPayments`, `paidOffDay` |
| `orders` | `active[]{ itemId, amount, unitPrice, dueDay }`, `randomState` |
| `workshop` | `isBuilt`, `jobs[]{ recipeId, amount, readyAtMinute }` |
| `progress` | `toolLevel`, `endingSeen`, `guideStep`, `introPending`, `seen[]`(들은 대화와 열어 본 화면), `dailyIncome[]`(최근 7일), `bestIncome`, `bestIncomeDay`, `harvests[]{ cropId, count }` |
| `village` | `placed[]{ decorId, x, y }`(마을에 놓은 물건), `stored[]{ decorId, amount }`(거두어 둔 물건) |
| `shipping` | `items[]{ itemId, amount }`(출하 상자에 넣어 둔 물건) |

하루 안에서 저절로 바뀌는 것은 `clock.minuteOfDay`뿐이다. 나머지 변화는 모두 밤에 `DaySettlement.Run` 한 곳에서 일어난다. 상태가 통째로 바뀌면 `GameSession.WorldReplaced`가 알리고, 열려 있는 씬의 컨트롤러가 다시 그린다.

- `GameSession`이 `WorldState`를 하나 소유한다. 새 게임은 `NewGameFactory.Create()`가 만든 새 객체로 **통째로 교체**한다. 시작 도구와 씨앗도 여기서 넣으므로 씬 오브젝트가 빠져서 생긴 D9가 재발하지 않는다.
- 등급은 저장하지 않고 `lifetimeRevenue`에서 계산한다. 이 값에는 상점에서 살 수 없는 것(수확물, 생산물, 목재)을 판 돈만 더하므로, 씨앗을 사고되파는 것으로는 등급이 오르지 않는다.
- 다음 납부액도 저장하지 않는다. `BalanceConfig`의 일정, 남은 원금, 미리 낸 돈(`prepaid`)에서 `LoanLedger.GetSchedule`이 매번 계산한다.
- (M5 완료) 마을 사람이 할 말도 저장하지 않는다. `StoryTalks.GetPending`이 날짜, 등급, 대출, 건물을 보고 아직 하지 않은 말을 고르고, 다 들은 것만 `seen`에 남긴다. 안내 단계는 `FirstPlayGuide`가 같은 방식으로 판단한다.
- `JsonUtility`가 사전을 지원하지 않으므로 목록으로 두고, 불러온 뒤 조회용 사전을 만든다.

### 2.2 밤 정산 순서

`DaySettlement.Run(WorldState, ContentCatalog) → DayReport`

| 순서 | 처리 | 순서가 중요한 이유 |
|:-:|---|---|
| 1 | 스프링클러 범위에 물 적용 | 성장 판정 전에 젖어 있어야 함 |
| 2 | 물 준 작물 성장 +1일, 물 상태 초기화 | |
| 3 | 먹인 동물과 벌목소 생산, 급여 상태 초기화 | |
| 4 | 출하 상자의 물건을 판 뒤, 납부일이면 분할금 처리, 연체 시 10% 가산 | 그날 수입까지 반영한 뒤 |
| 5 | 자동 급여기 작동(사료비 차감) | 다음 날 몫이므로 3 뒤. 사료비 때문에 연체하지 않도록 4 뒤 |
| 6 | 그날 수입을 기록하고 날짜 +1, 시각 06:00(강제 귀가면 08:00) | |
| 7 | 시장 수요 초기화, 스프링클러 다시 적용 | 아침에 보는 밭도 젖어 있어야 함 |
| 8 | 기한 지난 주문 제거, 새 주문 생성, 나무 재생 확인 | 기한과 다시 자랄 날은 새 날짜와 비교함 |
| 9 | `DayReport` 작성 후 자동 저장 | 저장 파일은 늘 아침 상태 |

하루는 `SceneFlowManager.EndDay`로만 끝낸다. 집 문(`HomeDoor`)에서 자거나 22:00이 되면 화면을 가린 채 정산하고 저장한 뒤 `MainScene`을 새로 연다. 집에서 잤더라도 씬을 새로 열기 때문에, 밤사이 바뀐 상태를 각 컨트롤러가 따로 갱신할 필요가 없다. 정산 화면(`DayEndScreen`)은 새 씬이 열린 뒤 `DayReport`를 읽어 보여 주기만 하므로, 화면을 보다가 게임을 꺼도 잃는 것이 없다.

주문 난수는 `randomState`를 저장해 쓴다. 저장과 불러오기를 반복해 원하는 주문을 뽑을 수 없다.

### 2.3 데이터

- (M1 완료) 아이템, 작물, 동물, 시설, 상점 재고, 시작 구성을 `Resources/ContentCatalog.asset` 하나에 모았다. 모든 씬이 같은 목록을 보므로 어디서 불러와도 아이템이 사라지지 않는다(D10). 씬마다 있던 `GameDatabase`와, 리플렉션으로 목록을 끼워 넣던 코드는 없앴다. **새 콘텐츠는 이 에셋에 등록해야 저장된다.**
- `CropData`: (M2 완료) `growDays`, `regrowDays`를 넣고, `ticksPerStage`와 실제와 다른 값을 돌려주던 `GetTotalGrowthTicks()`(D7)를 없앴다. 그림 단계는 `자란 일수 / growDays` 비율로 고른다. (M3 완료) 씨앗 연결(`seedItem`)을 넣어, 씬마다 따로 적던 씨앗-작물 목록을 없앴다.
- (M4 완료) `ItemData.itemName`은 한국어로 바꾸고 `itemId`는 유지했다. 새 작물 여섯과 함께 바꾸는 편이 일이 적어 M5에서 당겨 왔다. 저장 호환은 ID가 책임진다.
- (M3 완료) `CropData`, `ItemData`, 상점 목록에 중복돼 있던 가격을 `ItemData` 하나에 모았다. `buyPrice`, `sellPrice`, `dailyDemand`, `unlockRank`가 모두 여기 있고 0은 "거래하지 않음"과 "수요 제한 없음"을 뜻한다. 상점 목록은 파는 순서만 정하는 `ItemData` 참조다.
- (M3 완료) 등급 기준, 수요 증가율, 초과 판매가, 대출 일정, 연체료, 엔딩 기준일은 `Resources/BalanceConfig.asset`에 있다. 주문 수와 값, 작업장 칸 수도 여기에 있다(M4).
- (M4 완료) 한 번만 사는 강화(구획, 도구, 닭장, 외양간, 작업장, 자동 급여기)는 `UpgradeData`, 가공법은 `RecipeData`에 두고 `ContentCatalog`에 등록한다. 값과 등급은 다른 물건처럼 `ItemData`에 있고, 목재가 드는 물건은 `woodCost`를 쓴다. 강화는 사는 즉시 `FarmUpgrades`가 `WorldState`에 적용하며 인벤토리에 들어가지 않는다.
- (M4 완료) `StructureData.waterRange`가 0보다 크면 스프링클러, `AnimalData`의 `home`, `capacity`, `feedPerDay`가 사는 건물, 수용 수, 사료를 정한다.

### 2.4 저장 v10 (2.0 R2 완료)

- 임시 파일에 쓴 뒤 교체하고, 직전 저장은 `save_data.bak`으로 남긴다. 저장 중에 꺼져도 둘 중 하나는 온전하다.
- 최근 저장이 깨졌으면 `save_data.corrupt.json`으로 옮기고 `.bak`을 불러온다. 둘 다 안 되면 이유를 화면에 알린다. 더 새로운 버전의 저장은 불러오지도 덮어쓰지도 않도록 타이틀에서 멈춘다.
- v2 파일은 골드, 인벤토리, 밭, 농장 시설을 옮기고 시간과 위치는 새로 시작한다. 원본은 `save_data.v2.json`으로 보관한다. 농장에 놓인 동물은 구매가로 환불하고, 도끼가 없으면 하나 넣어 준다. 이제 도끼 없이는 나무를 벨 수 없기 때문이다.
- v3(M1)와 v4(M2) 파일은 골드, 아이템, 밭, 동물, 위치를 그대로 두고 **1일차 06:00에 새 대출로 시작한다.** 대출이 없던 저장을 원래 날짜로 이으면 상환일이 이미 지나 있기 때문이다. 이 사실은 불러온 뒤 화면에 알린다. v3의 작물은 자란 비율을 지키되, 덜 자란 작물이 변환만으로 수확 가능해지지는 않는다. v3에서 베어 둔 나무는 다음 날 아침에 자라고, v4의 나무는 남은 날 수를 지킨다.
- v5(M3)와 그 이전 파일은 쓰던 밭 구획을 열어 주고, 길이 된 가운데 줄의 작물과 없어진 목장 시설은 구매가로 돌려준다. 이미 동물이 있으면 그 동물이 사는 건물도 지어 준다. v5는 날짜와 대출을 그대로 잇는다.
- v6(M4)은 안내와 대화 기록만 더한다. v6과 그 이전 저장은 하던 농장이므로 안내를 마친 것으로 치고, 이미 지난 일의 대화는 다시 나오지 않는다.
- v7(M5, 1.0)은 하던 농장을 그대로 두고 마을만 빈 땅으로 더한다. 그때 없던 마을 꾸미기 이야기는 하던 저장에서도 한 번 나온다.
- v8(V1)과 그 이전 파일은 네 지역을 내 마을로 합친다. 밭 구획의 윗줄과 아랫줄을 바꾸고, 새 시설과 겹치는 꾸미기 물건은 보관함에 넣고, 집 앞에서 시작한다. 작물, 시설, 동물, 골드, 날짜는 그대로다.
- v9(R1)는 열린 밭 구획을 칠한 칸(`farm.cells`)으로 바꾸고, 방목장, 건물, 나무는 `HomeLayout`의 처음 자리에 둔다. 이 자리들은 `village.pen`, `buildings`, `trees`에 칸으로 저장되며, 기록이 어긋나면 그 종류만 처음 자리로 되돌린다.
- 타이틀은 `SaveManager.Peek`으로 어디까지 했는지만 읽어 보여 준다. 깨진 파일을 옮기는 일은 실제로 불러올 때만 한다.
- 정산 직후의 자동 저장은 늘 다음 날 아침 집 앞이다. 씬을 옮길 때, 게임을 끌 때, 설정에서 저장할 때는 하루 중간의 시각과 위치를 그대로 저장한다.
- 상점, 장부, 대화, 잠자기 확인, 정산, 엔딩 화면이 열려 있으면 설정이 열리지 않아 수동 저장도 할 수 없다.

## 3. 파일별 변경

**M1**~**M6**이 붙은 것은 그 단계에서 끝난 항목이다. 2.0에서 더하는 것은 [VILLAGE_DESIGN.md](VILLAGE_DESIGN.md) 9장에 있다.

| 대상 | 처리 | 내용 |
|---|---|---|
| `Inventory`, `InventorySlot`, `ItemStack` | 유지 | **M1** `CanReceive(item, amount)`로 6개 클래스에 복사돼 있던 검사를 모음 |
| `GameWorldGrid`, `SceneTransitionController` | 유지 | |
| `CameraMove`, `SettingsManager` | 수정 | **M6** 그림의 한 픽셀이 화면 픽셀 정수 개를 차지하는 카메라 크기, 바탕 화면에 들어가는 창 크기 |
| `AudioManager` | 수정 | **M5** 배경음악은 씬이 바뀌어도 남는 `MusicPlayer`가 재생. `AudioManager`는 곡과 음량만 알려 줌. **2.0** `Tycoon.Audio`로 다시 만듦. 씬에 놓지 않고 켜질 때 한 번 생김. `MusicPlayer`와 `GameAudioLibrary`는 삭제([사운드 안내](AUDIO_GUIDE.md)) |
| `FieldTile`, `CropInstance`, `FarmGrid` | 수정 | **M1** 상태를 `WorldState` 기록에 두고 실제 시계 보정 삭제. **M2** 일 단위 성장과 재수확 |
| `FarmTileControl` | 축소 | **M1** 타일맵 그리기만. 출발 시각과 캐시 코드 삭제 |
| `FarmInteractionController` | 수정 | **M4** 도구 단계별 대상 칸 계산과 범위 표시. **M5** 마우스로 가리킨 칸 고르기. **M6** 가리킨 밭 칸이 옆의 상인보다 먼저 답함(`IsPointingAtField`) |
| `InputManager` | 수정 | **M5** 마우스로 조준하는지 키보드로 하는지 구분(`IsAimingWithMouse`) |
| `TickManager` | 교체 | **M2** `GameClock`. 화면이 열려 있거나 씬을 옮기는 동안 정지 |
| `GameManager` | 축소 | **M1** 상태 전환과 저장 요청만 |
| `GameExit` | 신규 | **1.0.1** Windows 빌드에서 `OnApplicationQuit`의 저장이 끝나면 프로세스를 직접 끝냄. Unity 마무리 단계가 끝나지 않아 프로세스가 남는 일을 피함. 끌 때 할 일은 `OnApplicationQuit`까지 마쳐야 하고, 그 뒤의 `OnDisable`·`OnDestroy`는 불리지 않음 |
| `GameSession` | 수정 | **M1** `WorldState` 소유. 개별 캐시 필드 삭제 |
| `SaveManager` | 수정 | **M1** `WorldState` 직렬화, 안전한 쓰기, v2 변환. **M2** v3 변환. **M3** v4 변환. **M4** v5 변환. **M5** v6 변환, 타이틀용 요약 읽기 |
| `ShopSystem` | 수정 | **M3** 가격과 등급은 `ItemData`, 판매 대금은 `Market`을 따름. 판매는 상점이 열려 있을 때만. **M4** 강화와 동물은 사는 즉시 적용, 목재 비용, 살 수 없는 이유 |
| `GameplayHudInputBridge`, `ShopItemData`, `ShopItemEntry` | 삭제 | **M3** `B` 키는 `UIController`가 장부에 연결하고, 상점 재고는 `ItemData` 목록으로 대체 |
| `AnimalPenController` + `LivestockYardController` | 통합 | **M1** 농장 배치 기능을 삭제하고 `LivestockYardController`만 남김 |
| `ResourceStructureController`, `RanchTreeController` | 수정 | **M1** 상태를 `WorldState`로. 도끼 확인 추가(D5). **M4** 시설을 길에도 놓고 괭이로 거둘 수 있음 |
| `LocalMerchantNpc` + `MarketplaceShopkeeper` | 통합 | **M5** 역할이 같은 상인 둘을 `LocalMerchantNpc` 하나로. 겉모습과 다가갔을 때의 안내는 `VillagerFigure`가 맡음 |
| `StartingInventoryLoader`, `GameDatabase`, `GameStartRequest` | 삭제 | **M1** `NewGameFactory`, `ContentCatalog`, `GameSession`으로 이동 |
| `FirstPlayGuideController` | 수정 | **M5** 3일 구성, 진행도를 저장 파일로. 판단은 `FirstPlayGuide`로 옮기고 문구와 화살표만 맡음 |
| `TitleUIController`, `SettingUIController` | 수정 | **M5** 이어하기 요약, 새 게임 확인, 만든 사람들, 타이틀로 돌아가기 |
| `Scripts/Network` 14개 | 삭제 | M0. 어디에도 연결되지 않음 |
| 신규 | | **M1** `WorldState`, `NewGameFactory`, `SaveMigration`, `ContentCatalog`. **M2** `DaySettlement`(M1의 `WorldTicker`를 대체), `DayReport`, `HomeDoor`, `DayEndScreen`. **M3** `Market`, `FarmRank`, `LoanLedger`, `EndingSummary`, `BalanceConfig`, `LedgerScreen`. **M4** `FarmPlots`, `FarmUpgrades`, `ToolArea`, `Irrigation`, `LivestockCare`, `OrderBoard`, `Workshop`, `FacilityBuilding`, `VillageProps`, `WorkshopScreen`. **M5** `FirstPlayGuide`, `StoryTalks`, `TalkScripts`, `TalkScreen`, `GuideArrow`, `VillagerData`, `VillagerFigure`, `BankerNpc`, `MusicPlayer` |

씬 검색(`FindFirstObjectByType`, `FindObjectsByType`)은 M1 전에 30개 파일에 97곳이었다. 한꺼번에 없애지 않고, 손대는 파일에서만 씬의 `GameplayContext` 참조로 바꾼다.

## 4. 테스트

| 층 | 대상 | 방식 |
|---|---|---|
| 규칙 | 시장, 등급, 대출, 엔딩 / 구획, 도구, 물, 주문, 축산, 작업장 | EditMode `CampaignRulesEditModeTests` / `FarmExpansionRulesEditModeTests`. 씬 없이 실행 (정산과 저장 변환은 PlayMode) |
| 이야기 | 안내 단계, 대화가 나오는 때와 순서, 빠진 대본 | EditMode `StoryRulesEditModeTests` |
| 마을 꾸미기 | 놓기, 옮기기, 거두기, 재료, 길 막힘 검사 / 실제 마을에서 키보드와 마우스로 꾸미고 저장했다 불러오기 | EditMode `VillageRulesEditModeTests` / PlayMode `VillageBuildPlayModeTests` |
| 캠페인 | 실제 데이터로 여섯 가지 플레이를 100번씩 돌려 완납일이 설계의 ±2일인지 확인 | EditMode `CampaignBotEditModeTests` |
| 빌드 | 새 게임부터 엔딩 뒤까지 화면에서 하고, 저장·종료·강제 종료 뒤 이어하기를 확인 | `Assets/Tests/FullRun`을 넣은 빌드를 `docs/full_run.py`로 실행. 약 8분 |
| 출하 | 넣기·꺼내기, 밤 정산에서 상점과 수요 나누기, 상환보다 먼저 팔기 / 실제 마을에서 상자를 열어 넣고 저장했다 불러오기 | EditMode `ShippingRulesEditModeTests` / PlayMode `ShippingPlayModeTests` |
| 씬 계약 | 세 씬 로드, 필수 오브젝트, 씬 왕복 후 상태 동일 | PlayMode. 현재 테스트 확장 |
| 화면 | 3개 해상도 경계, 새 화면 4종 | PlayMode. 현재 테스트 확장 |

결함은 각각 "고쳐야 통과하는 테스트"를 먼저 넣고 고친다. D1~D6, D8, D10은 `WorldPersistencePlayModeTests`에, D7과 D9는 `WorldRulesPlayModeTests`에 있다. 하루의 흐름(취침, 강제 귀가, 정산, 시간 정지, 3일 플레이)은 `DayCyclePlayModeTests`가 실제 씬에서 확인한다. 상인 거래, 장부 상환, 엔딩으로 이어지는 화면은 `CampaignFlowPlayModeTests`가 확인한다. PlayMode 테스트는 `PlayModeTestEnvironment`가 지정한 임시 폴더에 저장하므로 플레이 중인 저장 파일을 건드리지 않는다. 구획부터 작업장까지 M4 시설을 사서 쓰는 흐름은 `FarmExpansionPlayModeTests`에 있고, 새로 세우는 것이 바닥에 가려지지 않는지도 여기서 확인한다. 대화가 다른 화면과 겹치지 않고 키 입력으로 넘어가는지, 모든 대사가 말풍선에 들어가는지는 `TalkPlayModeTests`가 확인한다. 가리킨 밭 칸에 도구가 쓰이는지는 `MouseAimPlayModeTests`가 실제 농장 씬에 가상 마우스와 키보드를 연결해 확인한다. 농장 카메라의 `MainCamera` 태그가 다시 빠져도 이 테스트가 잡는다.

## 5. 구현 순서

각 단계는 끝났을 때 게임이 실행되고 전체 테스트가 통과해야 한다. **M3이 끝나면 못생겨도 처음부터 엔딩까지 할 수 있다.** 그 뒤로는 어디서 멈춰도 완성된 게임이다.

### M0 기준선 복구

- 커밋 안 된 씬 작업(`FarmScene`, `LivestockScene`, 씬 빌더)을 검토해 확정하고 D9를 복구
- README와 타이틀에 Cup Nooble 표기, README의 성장 시간과 테스트 수 수정
- `Network` 삭제, 추적 중인 `.plastic`과 `InitTestScene…unity` 정리
- **완료 기준:** 작업 트리가 깨끗하고 PlayMode(제작자 표기 테스트를 더해 80개)와 EditMode 4개 테스트가 모두 통과
- **완료(2026-12-26).** 씬과 무관한 Unity 설정 변경과 빈 `ChickenAnimator`는 커밋하지 않고 남겨 두었다

### M1 상태 일원화

- `WorldState`, `NewGameFactory`, `ContentCatalog`, 저장 v3 도입. 틱 규칙은 그대로 두되, 어느 씬에 있든 `WorldState` 전체에 적용한다
- **완료 기준:** D7을 뺀 D1~D9 테스트 통과. 다섯 씬을 한 바퀴 돌고 저장·불러오기를 해도 `WorldState`가 동일
- **완료(2026-12-26).** D10을 추가로 찾아 함께 고쳤다. 씬과 프리팹에서는 쓰지 않게 된 오브젝트와 필드만 지웠고, 설치 도구도 같은 구성을 만들도록 맞췄다

### M2 하루

- `GameClock`, 집과 취침, `DaySettlement`, 일 단위 성장, 정산 화면, 화면이 열리면 시간 정지
- **완료 기준:** D7 테스트 통과. 갈기부터 수확까지 3일을 직접 플레이
- **구현 완료(2026-12-26).** D7과 3일 플레이는 자동 테스트로 통과했다. 사람이 직접 해 보는 확인은 아직 남아 있다.

### M3 시작부터 엔딩까지

- 시장 수요, 대출, 등급과 해금, 엔딩 결산. 작물은 기존 3종에 당근을 더한 4종
- **완료 기준:** 자동 플레이가 28일을 완주하고, 사람이 새 게임에서 엔딩까지 도달
- **구현 완료(2026-12-26).** 하루에 쓰는 시간과 투자 비율이 다른 봇 셋이 실제 데이터로 28일을 마치고 연체 없이 18~19일차에 완납했다. 설계 목표(25일)보다 빠른 것은 16×16 밭 전체가 처음부터 열려 있고 도구, 구획, 건물, 사료에 드는 돈이 아직 없어서다. M4에서 이들을 넣으며 맞춘다. **사람이 엔딩까지 해 보는 확인은 아직 남아 있다**

### M4 콘텐츠

- 나머지 작물 6종, 구획, 도구 강화, 주문판, 닭장, 스프링클러, 외양간, 작업장, 자동 급여기, 벌목소 순서
- **완료 기준:** 실제 데이터로 돌린 캠페인 테스트가 GAME_DESIGN 5장의 표와 ±2일 이내
- **완료(2026-12-26).** 여섯 조건 모두 ±2일 안이다. 설계 수치는 바꾸지 않았다. 바닥보다 뒤 레이어에 그려져 보이지 않던 농장의 대상 칸 표시와 시설도 함께 고쳤다. 사람이 직접 해 보는 확인은 아직 남아 있다

### M5 다듬기

- 3일 안내(새 시설 안내 포함), 대화 상자, 상인 그림, 배경음악, 타이틀·설정 보완
- **완료 기준:** 게임을 모르는 사람 3명이 설명 없이 7일차까지 진행
- **구현 완료(2026-12-26).** 만들면서 설정을 열면 실제와 달리 음량이 0%로 보이던 것과, 농장의 안내가 다른 지역까지 따라오던 것을 함께 고쳤다. **완료 기준인 세 사람의 플레이는 아직 하지 않았다.** 배경음악은 크기와 이음매만 숫자로 확인했으므로 사람이 들어 봐야 한다

### M6 출시

- 완주 플레이로 밸런스 확정, 엔딩 기준일 조정, Windows 빌드, 크레딧, README와 영상 갱신
- **완료 기준:** 빌드에서 새 게임 → 저장·종료·재실행 → 엔딩 → 자유 플레이까지 오류 없이 확인
- **완료(2026-12-27).** 아래의 자동 완주 도구가 실제 Windows 빌드에서 새 게임부터 엔딩을 지나 31일차까지, 저장·종료 네 번과 강제 종료 한 번을 섞어 문제 없이 마쳤다. 밸런스와 엔딩 기준일의 근거는 GAME_DESIGN 5장에 있다. **사람이 처음부터 끝까지 해 보는 확인은 아직 하지 않았다**
- 완주하며 찾아 고친 것: 상인 옆 밭을 누르면 상점이 열림, 출구에 붙은 나무를 베다 다른 지역으로 넘어감, 전체 화면을 끄면 창이 화면보다 큼, 배율이 정수가 아니어서 도트가 고르지 않음, 마을 카메라에 `MainCamera` 태그가 없음, 농장의 밭 정보가 다른 지역에도 남음, 해바라기 씨앗과 수확물의 해금 등급이 다름, "을(를)" 표기

#### 자동 완주 도구

`Assets/Tests/FullRun`은 `TYCOON_FULL_RUN`을 정의한 빌드에만 들어간다. 출시 빌드에는 코드도 남지 않는다.

- 게임 상태는 읽기만 하고, 행동은 모두 Input System의 가상 키보드와 마우스로 한다. 버튼은 화면 좌표를 눌러 보고, 다른 것에 가려져 있거나 눌러도 답이 없으면 문제로 적는다.
- `Time.captureDeltaTime`을 1/60로 고정해 60fps로 하는 것과 같은 결과를 10~20배 빨리 얻는다. 화면이 열려 있으면 게임이 시계를 멈추므로, 하루에 쓴 시간은 실제로 일한 시간만 잰다.
- 정한 날에 저장하고 끄거나(1, 5, 14, 24일) 저장 없이 강제로 끈다(9일). `docs/full_run.py`가 다시 켜면, 이어 한 상태가 저장 파일과 같은지 비교한 뒤 남은 일부터 한다.
- 저장은 제품 이름으로 정해지는 폴더에 쓰므로, **자기 저장이 있는 이름으로 만든 빌드로는 돌리지 않는다.** 저장이 이미 있으면 드라이버가 시작하지 않는다.
- 창으로 도는 것이 기본이다. `--fullscreen`을 주면 게임의 기본값인 전체 화면으로 돈다.
- `--film-days`로 고른 날은 화면을 PNG로 남기고, `GameplayFilmTool`이 이를 이어 README의 영상과 GIF를 만든다.

## 6. 위험

| 위험 | 대응 |
|---|---|
| M1이 저장, 씬, 테스트를 동시에 건드림 | 상태 종류별로 나눠 커밋: 밭 → 축산 → 나무 → 시설 |
| 씬 파일 충돌(에디터 작업과 코드 작업이 겹침) | M0에서 씬을 먼저 확정. 이후 씬 변경은 설치 도구로만 |
| 일 단위 전환으로 기존 테스트가 대량 수정됨 | M2 한 단계에 몰아서 처리. M1에서는 틱 규칙 유지 |
| 콘텐츠가 늘며 끝이 밀림 | M3을 먼저 끝내고 GAME_DESIGN 8장의 순서로 자름 |
