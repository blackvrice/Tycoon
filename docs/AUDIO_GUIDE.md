# 사운드 안내

소리를 넣고, 바꾸고, 게임에서 부르는 방법입니다. 코드는 `Assets/Scripts/Audio`(네임스페이스 `Tycoon.Audio`), 소리 목록은 `Assets/Resources/AudioLibrary.asset`에 있습니다.

## 1. 새 소리 넣기

1. 아래 폴더에 이름을 맞춰 파일을 넣습니다. 가져오기 설정은 폴더에 맞춰 저절로 정해집니다.
2. `AudioLibrary` 자산을 열고 **폴더에서 빈칸 채우기**를 누릅니다. 이미 넣은 클립은 바뀌지 않습니다.
3. **▶**로 들어 보고 크기를 맞춥니다. 배경음악은 반복 구간도 정합니다.

클립이 없는 소리는 조용히 넘어가므로, 파일이 모자라도 게임은 그대로 돌아갑니다.

```
Assets/Audio
├─ MainAudioMixer.mixer
├─ BGM            bgm_이름.mp3 (또는 .ogg)
│  ├─ Core        title, settlement
│  ├─ TimeOfDay   morning, day, sunset, night
│  ├─ Season      spring, summer, autumn, winter
│  ├─ Weather     rain, snow
│  ├─ Indoor      room, shop
│  ├─ Location    workshop, forest, beach, mine, river
│  └─ Event       festival, crisis
├─ Ambience       amb_rain, amb_waves, amb_forest, amb_mine, amb_fireplace, amb_river
└─ SFX            이름_01, 이름_02 … (번호가 변주가 됨)
   ├─ Farm        farm_hoe ×3, farm_seed, farm_water ×2, harvest_pull ×3, harvest_bonus
   ├─ Mine        mine_stone ×3, mine_ore ×3, mine_break, mine_pickup
   ├─ Craft       wood_chop ×3, wood_fall, craft_saw ×2, craft_hammer ×3, craft_complete
   ├─ Fish        fish_cast, fish_plop, fish_bite, fish_reel_loop, fish_catch
   ├─ Shop        shop_door, shop_buy, shop_fail
   ├─ UI          ui_click, ui_page, ui_error, ui_talk
   └─ Move        footstep ×2
```

### 가져오기 설정

`Assets/Editor/Audio/AudioImportRules.cs`가 새 파일에 한 번 넣습니다. 그 뒤에 손으로 바꾼 값은 지켜집니다.

| 종류 | Load Type | Compression | Quality | Preload | Background | Mono | 까닭 |
|---|---|---|---|---|---|---|---|
| BGM | Streaming | Vorbis | 60% | 끔 | 켬 | 끔 | 3분 곡을 풀면 30MB가 넘어 조금씩 읽음 |
| Ambience | Compressed In Memory | Vorbis | 50% | 켬 | 켬 | 끔 | 여러 개가 함께 돌아 디스크를 덜 읽게 함 |
| 짧은 SFX, UI | Decompress On Load | ADPCM | – | 켬 | 끔 | 켬 | 누르는 순간 나야 함 |
| 징글(완성, 낚음, 정산) | Decompress On Load | Vorbis로 바꿔도 됨 | 70% | 켬 | 끔 | 끔 | 2초가 넘거나 스테레오면 손으로 바꿈 |

## 2. 지금 들어 있는 것

| 상황 | 파일 | 원래 제목 | 반복 구간(초) |
|---|---|---|---|
| Title | `bgm_title` | Sowing at Sunrise | 26.15 ~ 137.37 |
| Settlement | `bgm_settlement` | Sunset Over the Acre | 23.00 ~ 151.78 |
| Morning | `bgm_morning` | Fields at First Light | 14.50 ~ 156.74 |
| Day | `bgm_day` | The Flourishing Field | 17.00 ~ 156.64 |
| Sunset | `bgm_sunset` | Last Light on the Valley | 11.25 ~ 143.01 |
| Night | `bgm_night` | The Sleepy Valley | 24.00 ~ 153.50 |
| Spring | `bgm_spring` | Dew on the Clover | 31.00 ~ 149.85 |
| Summer | `bgm_summer` | Market Day Morning | 21.00 ~ 163.82 |
| Autumn | `bgm_autumn` | Last of the Amber Light | 23.50 ~ 151.50 |
| Winter, Snow | `bgm_winter` | First Snow in the Valley | 16.00 ~ 146.00 |
| Workshop | `bgm_workshop` | Morning at the Workbench | 30.95 ~ 152.07 |
| Forest | `bgm_forest` | The Grove's First Light | 20.25 ~ 131.47 |
| Beach | `bgm_beach` | Salt and Wood | 13.25 ~ 144.41 |
| Mine | `bgm_mine` | The Hidden Vein | 15.55 ~ 151.08 |
| River | `bgm_river` | Sunlight on the Stream | 14.25 ~ 166.50 |
| Festival | `bgm_festival` | The Mayor's Festival Jig | 20.25 ~ 152.25 |
| Crisis | `bgm_crisis` | The Morning Harvest Dash | 11.50 ~ 143.50 |

- Title부터 Night까지(Settlement 제외)는 개발자가 정한 짝입니다. **나머지는 제목과 측정한 빠르기를 가이드의 BPM과 견주어 고른 짝**이라 들어 보고 확인해야 합니다. Crisis가 가장 불확실합니다.
- 반복 구간은 가이드의 권장값이 실제 곡의 마디와 어긋나(가이드 80 BPM, 실제 82 BPM 등), 곡마다 박자, 화음, 크기가 맞는 곳을 다시 찾아 정했습니다. 귀로 확인하지는 않았습니다. 빠르기가 뚜렷하지 않은 Morning, Night, River를 먼저 들어 보세요.
- **비어 있음:** BGM Rain, Shop, Room. 환경음 전부. 효과음은 괭이·씨앗·물·수확 하나씩, 발소리 둘, 실패음만 있고 말풍선은 씨앗 소리를 함께 씁니다.

지금 게임에서 실제로 나오는 곡은 Title, Morning, Day, Sunset, Night, Workshop(작업장 화면), Settlement(정산과 엔딩 화면)입니다. 계절, 날씨, 축제, 광산, 낚시는 아직 게임에 없어 곡만 준비되어 있습니다.

## 3. MainAudioMixer

```
Master
├─ BGM           Lowpass Simple
├─ Ambience      실내에서 나는 소리(벽난로, 동굴)
│  └─ Outdoor    Lowpass Simple. 비, 파도, 숲, 강
├─ SFX
└─ UI
```

| Expose한 이름 | 대상 | 범위 |
|---|---|---|
| `MasterVolume` | Master / Volume | -80 ~ 0 dB |
| `BgmVolume` | BGM / Volume | -80 ~ 0 dB |
| `AmbienceVolume` | Ambience / Volume | -80 ~ 0 dB |
| `SfxVolume` | SFX / Volume | -80 ~ 0 dB |
| `UiVolume` | UI / Volume | -80 ~ 0 dB |
| `BgmLowpass` | BGM / Lowpass Simple / Cutoff freq | 1,200(실내) ~ 22,000 Hz |
| `AmbienceLowpass` | Outdoor / Lowpass Simple / Cutoff freq | 800(실내) ~ 22,000 Hz |

믹서를 다시 만들 때 확인할 것:

- [ ] 그룹 이름과 위아래 관계가 위와 같은가 (`AudioManager`가 `Master/Ambience/Outdoor`처럼 경로로 찾음)
- [ ] Expose한 이름이 글자까지 같은가
- [ ] 컷오프의 기본값이 22,000 Hz인가 (유니티 기본값은 5,000)
- [ ] `AudioLibrary`의 Mixer 칸에 연결했는가

이름이 틀리면 `AudioRulesEditModeTests`가 실패합니다.

음량 막대 0~1은 `20 × log10(값)`으로 바뀌고 0은 -80dB입니다. 저장은 `SettingsManager`가 PlayerPrefs `Settings.*Volume`에 합니다.

## 4. 코드 구성

| 파일 | 맡은 일 |
|---|---|
| `AudioIds.cs` | `BgmId`, `AmbienceId`, `SfxId`, `AudioChannel` |
| `AudioLibrary.cs` | 클립과 재생 값을 담는 자산, Dictionary 조회 |
| `AudioVolume.cs` | 데시벨 변환, 믹서 이름 |
| `BgmSelector.cs` | 상황을 보고 곡을 고르는 규칙 (재생하지 않음) |
| `BgmPlayer.cs` | 음원 둘로 크로스페이드와 반복 |
| `AmbiencePlayer.cs` | 여러 환경음을 겹쳐 재생 |
| `SfxPlayer.cs` | 음원 돌려쓰기, 변주, 쿨다운, 반복음 |
| `AudioDirector.cs` | 씬, 시각, 화면, 구역을 읽어 상황을 만듦 |
| `AudioZone.cs` | 들어서면 곡이 바뀌는 트리거 구역 |
| `AudioManager.cs` | 게임 코드가 부르는 입구, 믹서 적용 |

곡의 순서는 `타이틀·정산 > 돌발 상황 > 축제 > 특수 공간 > 비·눈 > 시간대와 계절`입니다. 한낮은 계절 곡, 아침·노을·밤은 시간대 곡이 맡고, 곡이 없는 상황은 다음 순위로 내려갑니다. 가게와 작업장은 화면을 연 동안을 실내로 봅니다. 곡마다 겹치는 시간은 가이드대로 돌발 0.8초, 화면 1.5초, 축제와 공간 2초, 날씨 2.5초, 시간대와 계절 3초입니다.

## 5. 부르는 법

농사. 결과가 난 자리에서 한 줄이면 됩니다. 이미 연결되어 있습니다.

```csharp
AudioManager.Play(tilled > 0 ? SfxId.FarmHoe : SfxId.UiError);
AudioManager.Play(SfxId.HarvestPull);

if (isBonus)
    AudioManager.Play(SfxId.HarvestBonus);
```

채광. 광산 입구에 `AudioZone`(Mine, Is Indoors 켬)을 놓으면 곡과 동굴 소리는 저절로 바뀝니다.

```csharp
public void Hit(OreRock rock)
{
    AudioManager.Play(rock.HasOre ? SfxId.MineOre : SfxId.MineStone);

    if (rock.TakeDamage())
        AudioManager.Play(SfxId.MineBreak);
}
```

낚시. 반복음은 표를 받아 두었다가 멈춥니다. 놓치거나 꺼질 때도 멈추도록 `OnDisable`에서도 부릅니다.

```csharp
private SfxLoop reel;

private void Cast() => AudioManager.Play(SfxId.FishCast);
private void Land() => AudioManager.Play(SfxId.FishPlop);
private void Bite() => AudioManager.Play(SfxId.FishBite);
private void StartReel() => reel = AudioManager.PlayLoop(SfxId.FishReelLoop);

private void Catch()
{
    AudioManager.StopLoop(reel);
    AudioManager.Play(SfxId.FishCatch);
}

private void OnDisable() => AudioManager.StopLoop(reel);
```

상점. 화면을 열면 `AudioDirector`가 문소리를 내고 곡을 바꾸므로 사고판 결과만 알립니다. 따로 들어가는 방을 만들면 그 안에 `AudioZone`(Shop, Is Indoors 켬)을 놓습니다.

```csharp
AudioManager.Play(shopSystem.BuyItem(item, amount) ? SfxId.ShopBuy : SfxId.ShopFail);
```

하루 정산. 정산 화면이 열려 있는 동안 곡이 저절로 바뀌고, 닫으면 아침 곡으로 돌아갑니다. 따로 부를 것이 없습니다.

날씨, 계절, 축제, 돌발 상황을 만들면 바뀌는 순간에 알립니다.

```csharp
AudioManager.SetWeather(AudioWeather.Rain);
AudioManager.SetSeason(AudioSeason.Autumn);
AudioManager.SetFestival(true);
AudioManager.SetCrisis(false);
```

## 6. 까다로운 경우

- **씬 전환:** `AudioManager`는 게임이 켜질 때 한 번 만들어져 남습니다. 같은 곡이면 이어지고, 멈추지 않은 반복음은 씬이 내려갈 때 거둡니다. 구역 안에서 씬이 바뀌면 `AudioZone`이 꺼지며 스스로 빠집니다.
- **긴 프레임:** 씬을 여느라 한 프레임이 길어져도 페이드는 한 번에 0.1초까지만 나아갑니다.
- **일시 정지:** 페이드는 `Time.unscaledDeltaTime`, 반복은 DSP 시각을 씁니다. `Time.timeScale = 0`이어도 음악은 흐릅니다. `AudioListener.pause`를 쓰면 효과음만 멈추고 음악, 환경음, 화면 소리는 남습니다.
- **같은 곡을 여러 번 요청:** 아무 일도 하지 않습니다.
- **바뀌는 도중에 또 바뀜:** 사라지던 곡을 되부르면 그 자리에서 되살리고, 다른 곡이면 남은 페이드를 네 배로 끝낸 뒤 바꿉니다. 여러 번 불러도 마지막 곡만 틉니다.
- **잠깐 다녀옴:** 2분 안에 돌아온 곡은 듣던 곳부터 이어집니다.
- **반복 이음새:** 끝나기 1초 전에 다른 음원을 예약해 1.5초 겹칩니다. 겹치기 전에 곡이 바뀌면 예약을 거둡니다.
- **같은 효과음이 몰림:** 쿨다운(기본 0.05초) 안의 요청은 버립니다. 음원은 24개까지 늘고, 다 차면 가장 오래된 것을 빼앗습니다. 반복음은 빼앗지 않습니다.
- **반복음을 두 번 틀거나 두 번 멈춤:** 하나만 울리고, 이미 멈춘 표로는 다른 소리를 끄지 못합니다.
- **소리 장치가 바뀜:** 이어폰을 뽑으면 유니티가 모든 음원을 멈추므로, 음악은 제자리에서 다시 틉니다.
- **새 게임과 불러오기:** 앞 게임의 날씨, 계절, 축제, 돌발 상황을 지웁니다.
- **켜진 직후의 음량:** 믹서는 첫 프레임에 자기 값으로 돌아가므로 세 번째 프레임까지 음량을 다시 넣습니다.
