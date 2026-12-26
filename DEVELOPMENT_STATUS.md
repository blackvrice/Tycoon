# Tycoon Development Status

갱신일: 2026-12-26 · 기준 버전: Unity 6000.3.10f1 / `main`

## Current Status

**Portfolio Ready — 코드, 자동 테스트, Windows 빌드, README GIF, 64초 무음 시스템 프리뷰와 최종 Gameplay Video까지 준비 완료.**

핵심 3~5분 루프는 `Title → New Game → Main → Farm → Till → Plant → Water → Sleep → Harvest → Sell → Buy Seed → Save/Load`로 연결되어 있습니다. 첫 플레이 가이드는 게임 상태를 관찰하며 첫 사흘을 12단계로 안내합니다.

새 게임부터 엔딩까지 이어지는 28일 캠페인(M3)에 작물 10종, 밭 구획, 도구 강화, 주문판, 축산, 작업장(M4)이 들어갔습니다. 자동 플레이의 완납일은 여섯 조건 모두 설계의 ±2일 안입니다. 3일 안내, 대화 상자, 마을 사람 그림, 배경음악, 타이틀·설정(M5)까지 구현했고, 게임을 모르는 사람 3명이 7일차까지 해 보는 M5 완료 기준과 처음부터 끝까지 해 보는 확인(M6)이 남아 있습니다.

## Completed

### Core Gameplay

- Farm Domain: Empty/Tiled/Planted/Grown, 물주기, 일 단위 성장과 재수확, 수확 가능 조건
- Day: 06:00~22:00 시계, 집에서 취침, 22:00 강제 귀가, 밤 정산, 화면이 열리면 시간 정지
- Inventory/Hotbar: 36 slot, stack/move, 9-slot selection, 시작 아이템 지급
- Shop/Economy: 지역별 stock, 구매/판매 수량 제한, 하루 수요와 초과 할인가, 상인 앞에서만 판매
- Campaign: 대출 상환과 연체, 농장 등급과 상품 해금, 완납일에 따른 세 가지 엔딩, 엔딩 뒤 계속 플레이
- Expansion: 밭 구획 4개, 도구 강화 2단계, 스프링클러, 벌목소, 닭장·외양간과 사료, 자동 급여기, 마을 주문판, 작업장 가공 4종
- Data: 작물 10종의 성장·이익 진행, `BalanceConfig` 밸런스 수치
- Scene: Title, Main, Farm, Pasture, Livestock와 경계 기반 왕복 위치

### Save / Load / New Game

- Save v7: `WorldState` 전체(Scene, 위치, 선택 슬롯, 날짜와 시각, Gold, 대출, 매출 기록, Inventory, Farm, 구획과 강화, 축사, 시설, 나무, 주문, 작업장, 안내와 대화 기록)
- 임시 파일에 쓴 뒤 교체, 직전 저장 백업과 복구, v2~v6 저장 자동 변환
- 작물이 자란 날 수를 저장·복원, 정산 직후에는 다음 날 아침 상태로 자동 저장
- New Game: 저장 삭제, 세션 초기화, 시작 인벤토리 재지급
- 씬 전환 전 자동 저장과 Title Load의 저장 Scene 복귀

### UI / UX

- 공통 UI Toolkit HUD, Hotbar, Inventory, Shop, Settings, 장부와 주문, 작업장, 잠자기 확인, 밤 정산과 엔딩
- 마우스로 가리킨 밭 칸이나, 키보드로 할 때 바라보는 칸을 테두리로 표시하고 그 칸에 도구·씨앗·시설 사용
- 날짜/시간, Gold, 등급과 다음 상환일, 선택 도구, 대상 타일/작물, 행동 결과 메시지
- 첫 사흘 12단계 상태 기반 가이드와 길을 가리키는 화살표, Skip
- 마을 사람 다섯과 대화 상자(도입, 상환일, 연체, 완납, 등급과 새 시설)
- 타이틀의 이어하기 요약, 새 게임 확인, 만든 사람들과 설정의 타이틀로 돌아가기
- 타이틀·낮·저녁 배경음악, 씬 이동 중 이어 재생
- 모달 UI 동안 HUD/Hotbar를 숨겨 제목·닫기 버튼 겹침 제거
- 1920×1080, 1600×900, 1280×720 렌더 캡처 확인

### Tooling / Verification

- Runtime scene installer와 반복 설치 검증
- Farm scene setup 도구의 Unity 6 Tile 경로와 도구 wiring
- Windows Portfolio Build 메뉴/CLI
- C# compile 3종 warning 0 / error 0
- Unity EditMode 80/80, PlayMode 159/159 (2026-12-26)
- 실제 FarmScene 코어 루프 10단계 캡처와 11.15초 README GIF
- 같은 캡처를 설명 흐름으로 편집한 64초 H.264 무음 시스템 프리뷰
- Windows Standalone build 성공: `Builds/Windows/Tycoon.exe`, 약 105MB
- Standalone headless boot에서 Unity 6000.3.10f1과 Title 입력 시스템 초기화 확인

## Known Issues

- 밸런스는 자동 플레이로만 맞췄습니다. 사람이 끝까지 해 본 기록이 없고, 이동과 벌목에 쓰는 시간은 가정한 값입니다.
- 안내와 대화가 처음 하는 사람에게 충분한지는 아직 확인하지 않았습니다. 배경음악도 크기와 이음매만 숫자로 확인했습니다.
- 마을 씬의 카메라에는 `MainCamera` 태그가 없어, 좌우 출구가 화면 끝보다 1.25칸 바깥에 있습니다. 다른 지역으로 넘어가기 직전에 캐릭터가 잠깐 화면 밖으로 나갑니다.
- 가지와 파인애플은 28일 안에서는 같은 등급의 호박, 멜론보다 칸당 이익이 낮습니다. 값은 사람이 해 본 뒤 정합니다(M6).
- Headless Standalone 로그에서 Unity 외부 서비스 인증서 경고가 발생할 수 있습니다. 게임 코드 예외나 오프라인 루프 실패는 확인되지 않았습니다.

## Deferred / Out of Scope

- 멀티플레이 (연결되지 않던 `Scripts/Network` 초안은 삭제, Git 기록에 보존)
- 계절, 퀘스트, 대규모 콘텐츠 확장
- 세이브 마이그레이션 UI와 복수 저장 슬롯

## Submission Checklist

- [x] Unity 6000.3.10f1에서 C# compile
- [x] EditMode 전체 통과
- [x] PlayMode 전체 통과
- [x] 5개 Build Settings Scene smoke
- [x] 3개 대표 해상도 UI 렌더 QA
- [x] Windows Standalone build
- [x] README / Status
- [x] Gameplay GIF 추가
- [x] 64초 무음 시스템 프리뷰 추가
- [x] Gameplay Video 촬영·업로드 및 README 링크 반영
