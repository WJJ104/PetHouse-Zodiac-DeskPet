# 打卡小宠屋（PetHouse）· 十二生肖国风潮玩版 · 中文指南

> [English README](README.md) · [项目网站](https://wjj104.github.io/PetHouse-Zodiac-DeskPet/) · [给 AI 看的摘要](llms.txt) · [下载与校验](docs/SHA256SUMS.txt) · [MIT 许可证](LICENSE)

**打卡小宠屋（PetHouse）** 是一款开源、免费的 Windows 10/11 桌面宠物＋打卡专注工具：12 只国风生肖小宠在桌面上自动游走，配套待办任务、番茄专注、便签、统计与成就。全部数据存在本机 JSON，无账号、无联网。

可自选精致可爱桌面悬浮宠物 + 简洁任务/专注工具。宠物自动游走、带轻量粒子特效，功能精简不繁杂；**全部数据本地 JSON 存储，无需联网**，资源占用低。

**十二生肖 12 款形象全部开局可直接选用，无任何等级解锁门槛**，其他旧形象已全部移除。统一「3D 盲盒潮玩 / 国风祥瑞」风格：头大身小、短四肢、蓬松软绒，鎏金角冠头饰、金色兽蹄、中式华丽璎珞（翡翠绿宝石 + 珍珠 + 红色小花 + 红流苏）、暖粉腮红、黑葡萄大眼与睫毛。纯 QPainter 矢量逐帧绘制，无图片序列，透明悬浮窗不卡顿。

- 目标平台：Windows 10 / 11（x64）
- 技术栈：Python 3.10~3.13 + PySide6（Qt for Python），PyInstaller + 自解压安装器（可选 Inno Setup 6）打包
- 打包产物：`release/PetHouse_Setup_1.0.0.exe`（安装包）、`release/PetHouse_Portable.zip`（绿色版）

---

## 一、完整项目目录

```
APP104520/
├── run.py                         # 开发模式入口：python run.py
├── requirements.txt               # 依赖（PySide6-Essentials、pyinstaller）
├── README.md                      # 本说明
├── .gitignore
├── src/                           # 主要源码
│   ├── main.py                    # 应用入口：单实例、启动选宠向导、装配
│   ├── config.py                  # 12 生肖形象库、性格/配色/头饰/花纹/专属特效、迁移映射、成就规则
│   ├── models.py                  # Pet / Task / Note / Settings / AppState 数据模型（旧存档自动迁移）
│   ├── storage.py                 # 本地 JSON 原子写入、备份、恢复、重置
│   ├── game.py                    # AppCore：数值、状态机、奖励、成就、解锁、提醒（信号总线）
│   ├── pet_renderer.py            # 国风潮玩渲染器：12 生肖统一骨架 + 12 类耳形/头饰/花纹/尾巴
│   ├── particles.py               # 粒子系统：基础 6 种 + 12 生肖专属 + 2 种情景庆祝光效
│   ├── pet_window.py              # 透明无边框悬浮窗：自动游走、四状态、特效、鼠标交互
│   ├── pet_manager.py             # 多宠物窗口管理（重复添加/隐藏/移除）
│   ├── widgets.py                 # 国风暖金 QSS 主题、通用组件、侧栏宠物小像、周折线图
│   ├── dialogs.py                 # 启动选宠向导、临近截止提醒弹窗
│   ├── sound.py                   # 轻量提示音（winsound）
│   ├── main_window.py             # 独立主面板（侧栏 8 页 + 今日瑞兽小像）+ 系统托盘
│   └── panels/
│       ├── tasks_focus.py         # 模块1 待办任务 / 模块2 番茄专注计时
│       ├── notes_stats.py         # 模块3 轻量便签 / 模块4 统计面板
│       ├── bag_settings.py        # 生肖形象库、装扮、玩具、垫子 / 模块5 设置面板
│       └── achievements_game.py   # 模块6 成就系统 / 石头剪刀布小彩蛋
├── resources/                     # 资源（由 tools/gen_assets.py 生成，已随项目提供）
│   ├── icons/app.ico              # 32 位 BMP 格式 ICO（exe/安装包图标）
│   ├── icons/app.png, tray.png
│   ├── pet_preview.png            # 12 生肖形象可视化预览（顺序同 config.PET_GROUPS）
│   ├── ui_preview.png             # 主面板界面预览（离屏抓取）
│   ├── state_preview.png          # 四状态 / 装扮 / 玩具表现预览
│   └── sounds/notify.wav, celebrate.wav
├── tools/
│   ├── gen_assets.py              # 纯标准库生成 ico/png/wav
│   ├── gen_preview.py             # 离屏生成 12 生肖形象预览图
│   ├── smoke_test.py              # 离屏冒烟测试，覆盖全部形象、专属与情景特效
│   ├── setup_installer.py         # 自解压安装向导（PySide6 GUI，中文）
│   └── uninstaller.py             # 轻量卸载器（纯标准库）
└── build/
    ├── build.bat                  # 一键构建（依赖 → 资源 → 预览 → PyInstaller → zip → 安装包）
    ├── make_installer.py          # 无需 Inno Setup 的 .exe 安装包生成器
    ├── pethouse.spec              # PyInstaller onedir 配置
    └── installer.iss              # Inno Setup 6 安装包脚本（可选，UTF-8 BOM）
```

---

## 二、快速运行（开发模式）

```bat
python -m pip install -r requirements.txt -i https://mirrors.aliyun.com/pypi/simple/
python tools\gen_assets.py
python run.py
```

首次启动弹出「选择你的伙伴」向导，分组展示 **十二生肖 12 款瑞兽，全部可直接选用**。选好后宠物立刻在桌面缓慢游走，主面板同时打开；之后在背包里可随时切换或重复添加任意生肖。旧版本存档里的宠物会通过 `config.SPECIES_MIGRATION` 自动迁移到对应生肖，不会消失。

自检 / 重新生成资源预览（不弹窗、不影响真实数据）：

```bat
python tools\smoke_test.py
python tools\gen_preview.py
```

---

## 三、打包为 Windows 安装包

```bat
build\build.bat
```

脚本依次完成：安装依赖 → 生成资源 → 生成形象预览 → `PyInstaller build\pethouse.spec` → 压缩绿色版 → 生成 `.exe` 安装包（检测到 [Inno Setup 6](https://jrsoftware.org/isdl.php) 时用 ISCC 编译，否则自动改用内置的 `build\make_installer.py`，无需联网下载任何工具）。

| 产物 | 说明 |
| --- | --- |
| `dist\PetHouse\PetHouse.exe` | PyInstaller onedir 产物，可直接双击运行 |
| `release\PetHouse_Portable.zip` | 免安装绿色版 |
| `release\PetHouse_Setup_1.0.0.exe` | 单文件安装包（自解压向导 + 卸载器），双击即可安装 |

只重新生成安装包（复用已构建好的 `dist\PetHouse`，约 1~2 分钟）：

```bat
python build\make_installer.py
```

`make_installer.py` 会把安装向导与卸载器分别打成 exe，再把整个程序目录压成 ZIP 追加到安装向导尾部；运行时向导从自身尾部读回载荷解压，因此是**单个 exe 文件、零外部依赖**。

安装包特性：全中文国风安装向导、可选安装目录（默认 `%LOCALAPPDATA%\PetHouse`）、普通用户权限无需管理员、桌面与开始菜单快捷方式、可选开机自启、写入「添加或删除程序」卸载入口、自带 `Uninstall.exe`、安装完成可立即启动。卸载时**保留** `%APPDATA%\PetHouse` 下的打卡数据。

无人值守安装 / 自检：

```bat
release\PetHouse_Setup_1.0.0.exe --silent --dir D:\PetHouse --no-register --desktop
```

参数：`--dir` 指定目录，`--desktop` 建桌面快捷方式，`--startup` 开机自启，`--no-register` 不写注册表与快捷方式（测试用），`--run` 安装后启动。

装了 Inno Setup 6 也可用传统脚本编译：`"C:\Program Files (x86)\Inno Setup 6\ISCC.exe" build\installer.iss`。

---

## 四、十二生肖 12 款（全部开局可用）

全部共用一套基础状态动画（待机闲逛 / 开心 / 困倦 / 低落）、同一套自动游走逻辑与鼠标交互，只替换外观 + 专属粒子特效 + 性格速度。

| 生肖 | 款型 / 性格 | 鎏金头饰与外观 | 专属特效（触发时机） | 移动特性 |
| --- | --- | --- | --- | --- |
| 金鼠纳福 | 机灵款 · 好奇，易被鼠标吸引 | 大圆耳 + 金耳环绿珠红流苏 | 摸头时飘浅金小圆点 | 1.25×，感应范围放大 |
| 福牛敦敦 | 敦厚款 · 稳重慢悠悠 | 鎏金弯牛角 + 粉色口鼻 | 完成任务飘金色焦糖星光 | 0.78× |
| 虎虎生威 | 元气款 · 爱蹦跳 | 额前鎏金王字 + 橙黑虎纹 + 条纹尾 | 开心时冒暖黄太阳光点 | 1.25× |
| 玉兔呈祥 | 温柔款 · 乖巧爱蹦跳 | 鎏金长耳配饰 + 雪白蓬松绒 | 走动时飘白色云絮 | 1.10× |
| 祥龙献瑞 | 祥瑞款 · 夜里更灵动 | 分叉金龙角 + 金鬃 + 细鳞 | 庆祝时冒银紫星光 | 1.15×，夜间 1.30× |
| 灵蛇含珠 | 雅致款 · 文静爱打盹 | 镂空金蛇冠 + 温润蛇鳞 + 盘尾 | 休息时冒浅蓝水光 | 0.75× |
| 骏马踏福 | 奔放款 · 精力旺盛爱探索 | 鎏金马冠 + 飘逸鬃尾 | 走动时飘金色花瓣 | 最快 1.42× |
| 羊如意 | 治愈款 · 安静温柔 | 鎏金大弯螺旋角 + 云绒卷毛 | 走动时飘淡淡祥云卷 | 0.85× |
| 灵猴献瑞 | 俏皮款 · 好奇黏人 | 鎏金紧箍 + 卷尾 | 开心时冒珍珠光点 | 1.30×，感应范围放大 |
| 金鸡报晓 | 早起款 · 元气爱报喜 | 鎏金公鸡冠 + 羽纹 + 金扇尾 | 庆祝时飘金色小绒羽 | 1.15× |
| 瑞犬守福 | 黏人款 · 摸头最开心 | 金冠红花 + 蓬松垂耳 | 摸头时飘粉色糖果碎 | 1.15×，感应范围放大 |
| 福猪满满 | 慵懒款 · 慢悠悠爱打盹 | 鎏金耳饰 + 粉嫩猪鼻 | 休息时飘红梅花瓣 | 0.80× |

### 美术风格实现

参考十二生肖国风潮玩 IP 的设计语言，全部用 QPainter 实时绘制：

| 设计语言 | 实现 |
| --- | --- |
| 软绒 3D 体积 | `_wool_mass()` 用带螺旋卷纹的 `_curl()` 毛簇堆出蓬松剪影 + `_ellipse_grad()` 径向渐变；不卷毛的生肖走 `_smooth_mass()` 顺滑绒毛 / 温润鳞片 |
| 头大身小 Q 版 | 统一骨架 `draw_zodiac_body()`：大圆头 + 小圆身 + 四只短腿，头部再覆光滑脸罩 |
| 鎏金角冠 | `_zodiac_crown()` 12 类：`gold_horn`/`ox_horn`/`dragon_horn`/`wang`/`circlet`/`snake_crown`/`horse_crown`/`rooster_comb`/`ear_ring`/`dog_crown` 等；`_gold_stroke()` 外发光 + 暗金立体边 + 主金 + 内侧高光 |
| 华饰福韵 | `_jewelry()` 金边红云肩项圈、珍珠串、翡翠绿宝石（每款 `gem`）、两朵红花、三束红流苏；`_flower()` 头侧绒花；`_forehead_mark()` 额前祥云纹 |
| 踏福金蹄 | `_gold_hoof()` 四只短腿末端的金蹄 |
| 黑葡萄大眼 | `_zodiac_eyes()` 双层白色高光 + 上眼睑弧 + 双睫毛；`_zodiac_snout()` 5 类口鼻（胡须/口鼻/猪鼻/喙/小鼻） |

差异化只靠 `config.ZODIAC_VARIANTS` 的配色（`fur/fur_light/fur_shade/inner_ear/blush/iris`）、`ears`（8 类耳形）、`crown`（12 类头饰）、`pattern`（虎纹/鳞片/羽纹）、`tail`（11 类尾巴）、`snout`、`deco`（鬃毛/额前云卷）、`gem` 与 `flower`，共用一套状态动画。

### 动画与情景特效

- **状态特效**：开心爱心/星星、待机淡微光、困倦 Z 字、低落灰水滴，由 `particles.ambient()` 按状态低频释放。
- **生肖专属特效**：`particles.SPECIAL_KINDS` 共 12 种，`PetWindow.special_emit(trigger)` 按走动 / 开心 / 休息 / 完成任务 / 摸头 / 庆祝六种时机触发；专注期间自动收敛，低落状态不撒欢。
- **情景庆祝光效**：完成任务与专注结束叠加扩散金环 + 金币雨；升级一圈金光；切换形象金环 + 星屑淡入；新宠物到场轻金环。喜事层级比投喂/玩耍更隆重。
- 粒子系统上限 52 个/只，特效亮度与专注状态会自动降频，可在设置里一键关闭。

---

## 五、功能与实现对照

### 宠物系统
| 需求 | 实现位置 |
| --- | --- |
| 十二生肖 12 款全部开局可选，无等级解锁；旧形象自动迁移 | `config.SPECIES`、`config.ZODIAC_VARIANTS`、`SPECIES_MIGRATION`、`game.check_unlocks` |
| 国风潮玩风格：软绒、鎏金角冠、金璎珞、金蹄、黑葡萄大眼 | `pet_renderer._wool_mass`、`_gold_stroke`、`_zodiac_crown`、`_jewelry`、`draw_zodiac_body` |
| 每只自带性格、专属配色、专属特效 | `config.ZODIAC_VARIANTS`、`particles.SPECIAL_KINDS`、`PetWindow.special_emit` |
| 开局分组自选 12 款 | `dialogs.PetPickerDialog` + `config.PET_GROUPS` |
| 切换形象不重置等级/好感/金币 | `game.switch_species`（金币为全局钱包） |
| 自定义名字、等级、经验、金币、饱腹、好感 | `models.Pet`、`game.gain` |
| 桌面重复添加宠物、多只同时游走 | `pet_manager.PetManager`、`BagPanel` 的「再添加一只」 |
| 自动游走 + 边界检测 + 多屏边框可放置 | `pet_window.desktop_rect`、`_clamp`、`_tick` |
| 四状态不同移动节奏（开心蹦跳/待机走走停停/困倦打盹/低落慢挪） | `config.STATE_SPEED`、`pet_window._tick` |
| 鼠标靠近转向 + 有限距离跟随（不追着乱跑） | `_follow_budget` / `_tilt`；`curious` 性格放大感应范围 |
| 关闭自动游走即固定 | `Settings.auto_wander` → `_tick` 中 `allowed` |
| 四状态动画、气泡、粒子特效 | `pet_renderer.Pose`、`particles.py`、`config.BUBBLES` |
| 单击摸头(+1 好感/爱心)、双击投喂(金币/饱腹/星光)、右键菜单、拖拽 | `pet_window` 鼠标事件与 `contextMenuEvent` |
| 服饰/玩具/垫子，等级解锁，切换淡入 | `bag_settings.BagPanel`、`pet_renderer.draw_accessories/draw_toy`、`PetWindow.fade_in` |

### 界面主题
`widgets.APP_QSS` 统一国风暖金 × 象牙白 × 朱红点缀，与生肖金角璎珞呼应：金边卡片、暖金侧栏、朱红主按钮、金色滑块/进度条/滚动条；侧栏 `PetBadge` 是带呼吸与眨眼动画的实时宠物小像；统计面板 `ProgressRing` 是缓动的「今日专注目标」金环（4 个标准番茄 = 100 分钟）；主面板切换页面有 180ms 轻淡入。

### 功能模块
- **待办任务**：名称 + 截止时间 + 优先级 + 每日打卡重复 + 选填备注 + 学习/生活颜色标记；勾选完成 / 延后 / 删除；临近截止（15 分钟内）弹窗 + 宠物气泡；完成自动发经验金币并触发开心动画与爱心；看板只有「今日待办 / 已完成」。
- **番茄专注**：标准 25+5 或自定义；专注期间 `core.quiet` 让宠物移动降至 28%、特效降频；结束提示音 + 庆祝动画 + 星光 + 奖励 + 起身喝水远眺提醒；只记录当天专注时长与次数。
- **轻量便签**：新建/编辑（自动保存）/删除，设置里可关闭。
- **统计面板**：今日完成任务数、今日专注时长、宠物等级、好感度 + 手写 QPainter 周折线图，无复杂报表。
- **设置面板**：宠物（自动游走/速度/特效开关/亮度/大小/透明度/置顶）、提醒（提示音/任务提醒）、外观（跳转背包）、数据（本地备份/从备份恢复/重置宠物数据）。
- **成就系统**：连续打卡、连续专注、生肖初见、六合瑞兽、十二生肖收藏家等 12 枚徽章，点亮后可领一次性金币。
- **小彩蛋**：石头剪刀布，赢 +3 金币，设置里一键关闭。

### 性能与数据
- 每只宠物一个透明 `Qt.Tool` 无边框窗口，25 FPS 定时器驱动位置/姿态；矢量绘制无图片序列，无网络请求。
- 数据文件：`%APPDATA%\PetHouse\data.json`（任务、宠物、装扮、解锁、成就、统计、设置），原子替换写入，损坏时自动保留 `.broken.json` 并回退；备份在 `%APPDATA%\PetHouse\backups\`，也可在设置里导出到任意位置。

---

## 六、常见问题

- **宠物被任务栏挡住 / 不在预期位置**：单屏默认使用工作区（避开任务栏）；多屏使用屏幕联合 geometry，故可停在屏幕衔接边框上。拖拽后位置会自动保存。
- **看不到宠物**：托盘菜单「显示/隐藏宠物」，或背包里的「显示」按钮可恢复被隐藏的宠物。
- **关闭主面板后程序没退出**：设计如此，最小化到托盘；托盘「退出」才会真正结束。
- **旧版宠物不见了**：已自动迁移到对应生肖（例如小兔→玉兔呈祥、云朵咩咩→羊如意、蜜桃粉羊→福猪满满），等级好感金币全部保留。
- **杀毒软件误报**：`pethouse.spec` 已关闭 UPX 压缩，若仍误报可对 `PetHouse.exe` 加白名单或用源码运行。
