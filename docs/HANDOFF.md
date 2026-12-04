# Nanking Road, 30 May 1925 完整交接文档

> **2026-12-03 发布更新**：私有仓库已创建为 [jianiye-coder/Colonization-Final-Project](https://github.com/jianiye-coder/Colonization-Final-Project)，远程名 `origin`。Jenny 本次明确授权提交和推送。Essay 页面、路由、导航和正文已移除；参考书目独立保留在 Sources。下文“没有远程仓库”等描述是 11 月 28 日的历史状态。当前 Blender 源模型随项目保存，缓存、临时截图与 `.blend1` 备份不纳入版本控制。

写于 2026-11-28，对应 `master` 上的提交 `359b5b8` 之后。
仓库位置：`~/Developer/whose-shanghai`。
读法：新接手的人（或新的 AI 会话）先读第 0、2、3 节，就能开工；其余各节是参考资料。

这份文档覆盖整个项目：网页、剧情、史实、街道、电车、所有人物（路人和陈良，包括附录 A 的纯 Blender 写实人物路线）、部署和课程要求。还有两份专题笔记，需要细节时再看：
- 街上的路人：[people-notes.md](people-notes.md)
- 老闸捕房那段街景是怎么对照老照片建的：[louza-v2-notes.md](louza-v2-notes.md)

---

## 0. 一页速览

| | |
|---|---|
| **是什么** | 在浏览器里运行的第一人称 3D 历史叙事作品。时间地点是 1925 年 5 月 30 日、上海公共租界南京路老闸捕房门口，也就是五卅惨案那天。玩家用三种身份各过一遍同一天：人力车夫周德生、锡克巡捕 Bhag Singh、英国商人 Edward Lyle。贯穿三条线的是虚构的 19 岁大学生陈良。结尾把同一个下午留下的三份互相矛盾的"记录"放在一起，问：**Who gets to write history?** |
| **标题** | *Nanking Road, 30 May 1925*（2026-12-03 起；原名 *Whose Shanghai?*） |
| **用途** | Jenny 的个人项目，也是 Colonizations III（Prof. Bell）的期末作业。**12 月 10 日交一个能在线打开的网址。** |
| **技术** | React 19 + TypeScript + Vite 8 + React Three Fiber 9 + three r186 + drei + postprocessing + zustand。3D 资产全部用 Blender 5.2 的 Python 脚本生成（`blender/`）。 |
| **进度** | 约 70–75%。三个角色的一天都能从头玩到尾，结尾三份记录也做好了。**还没做**：部署、试玩测试、Sources 页按新流程整理、1943 年的收尾、AI 使用说明、人物脸的画风定方向、街道其余部分。 |
| **线上网址** | **https://nanking-road-1925.vercel.app**（12-03 首次部署，Vercel 项目 `nanking-road-1925`）。重新部署：`npm run deploy`（本地构建，把 `dist` 按 Build Output API 放进 `.vercel/output/static` 后 `vercel deploy --prebuilt --prod`，只上传构建产物，不传源码）。正式版里 `?people=` 试验画风关掉（`#/face`、`#/lineup` 测试页 12-03 已删），`people_comic/ink/manhua/native` 不打包（`vite.config.js`）。 |
| **最要紧的事** | ① ~~部署~~（已完成）② 找 2–3 个人试玩 ③ 史实和图片授权核对，写 Sources 和 AI 说明 ④ 修第 10 节列的已知 bug ⑤ 画风定方向 |

---

## 1. 项目背景与课程要求

### 课程
- 课程是 *Colonizations III: Decolonization, Revolution, Freedom*，授课老师 Prof. Bell。
- 课程资料在 `~/Developer/colonization-reference/`，包括大纲 PDF、`Final Project Proposal.pdf` 和每周阅读材料。
- **提交日期：2026-12-10**，交的是一个在线网址。
- Proposal 的原文是 `docs/Whose_Shanghai_Proposal.docx`，日期 10 月 23 日。

### 核心论点（proposal 原意）
上海租界是一种"没有殖民地的殖民主义"（colonialism without a colony）。权力按**法律身份**分配，不按领土：领事裁判权、会审公廨（Mixed Court）、由外国纳税人选出的工部局。所以同一条街上的人，活在不同的法律世界里。

结尾有两个问题：
1. 三份记录（中文报、外文报、警察档案）各说各话，引出 *who gets to write history*；
2. 1943 年废除治外法权，算不算去殖民化？

Proposal 用到的课程概念：半殖民城市、被分隔的殖民城市（Fanon）、定居殖民框架的局限、反殖民的声音、历史让谁沉默。Essay 页引用了 Loomba、Fanon、Wolfe、Kauanui、Kennedy、Tuck & Yang、Cabral、*The Space Between Worlds*。

### Proposal 的时间表（原文）
- Oct 24 – Nov 2：核对史实，给每条命写一页计划，收集照片，在 Blender 里建老闸捕房门面和学生。
- Nov 3 – 9：第一个能从头玩到尾的小片段，相机对照老照片匹配，尽早测加载时间。
- Nov 10 – 18：街道其余部分（店铺、招牌、弄堂口、外滩方向），其他角色，路人。
- Nov 19 – 27：车夫完整的一天、门口人群、只用声音表现枪击、三份记录、2–3 人初次试玩。
- Nov 28 – Dec 5：商人和巡捕的一天、开场历史介绍、1943 的收尾问题。
- **Dec 6 – 9：史实与引用核对，图片授权和署名，普通笔记本上的性能，找不了解这段历史的玩家做可用性测试，修改，部署。**
- **Dec 10：提交网址。**

### 成功标准（proposal 里的 checklist）
1. 在浏览器里运行，不用安装；街道约一分钟内加载完；一条命玩 10–15 分钟。
2. 三个身份真的不一样：对话、锁定的选项（写明原因）、面对的法庭、后果。
3. 下午在街上亲身经历，不做奇观、不计分，**先列出真实的死者姓名**。
4. 每个关于制度的说法都有引用；虚构的部分标明；综合人物和三份记录都要公开说明；Everson 只出现在有史料记载的那个动作里。
5. 街道认得出是 1925 年；距离压缩要说明。
6. 玩完的人能解释什么是治外法权。
7. 三份记录明显互相矛盾。
8. **所有图片都有授权和署名；AI 辅助写代码的范围经老师认可，并在网站上说明。**

### 关于 AI 使用（重要，别搞错）
- 课程大纲本身禁止用生成式 AI 完成作业，用了必须注明。
- **Jenny 在 2026-11-10 明确说过："Whose Shanghai 完全可以用 AI"。** 所以不要再拿这件事去问她。
- 但 proposal 的 checklist 第 8 条仍然要求"**在网站上说明** AI 的使用"。目前 `src/` 里**还没有 AI 使用说明**，提交前要加。可以放在 About 或 Sources 页。

---

## 2. 和 Jenny 合作的规则

1. **用中文和她沟通。** 游戏里的文字是英文；街上的招牌是繁体中文，点一下能看英文。
2. **每做完一块开发，都要先让一个独立的审查 agent 看一遍**（diff 加上实际运行效果），修完它找到的问题，才能算完成、合并或部署。
3. **Git**：
   - 这个项目里 AI 可以 commit，**但绝不 push**。
   - 只 `git add` 明确的路径，不用 `git add .`，因为工作区里常有别的会话没提交的改动。
   - 作者用 `Jenny Ye <jianiye@uchicago.edu>`；提交信息末尾加 `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`。
   - （她别的项目有"不要替我 commit"的规则；这个项目一直是 AI 提交、她自己 push。拿不准就先问。）
4. **人物都是综合虚构的**，不能复刻真实的人。唯一出现的真人是 Inspector Edward Everson，而且只出现在下令开枪这个有史料的动作里，不做反派化处理。
5. **枪击要克制**：不准星、不瞄准；只有声音和镜头震动；倒下的人远远地趴在门前、一动不动，不流血、镜头不靠近（12-03 Jenny 要求加上，见 A.16）；之后切到 1925 年的真实照片，再列出有名有姓的死者。
6. **判断画面好坏要实际看图**，不能拿"脚本跑通了""面数够了"当标准。她对"像人偶""恐怖谷"非常敏感。
7. **有版权的参考图**（比如她给的 Alamy 图库照片）只能在本地对照，不能进仓库。
8. 她不喜欢"数字博物馆"的感觉，要的是故事和冲突。她明确砍掉过："a small curated digital archive 就不用做了"。

---

## 3. 换地方开发：迁移步骤

### 3.1 现状
- **没有配置 git remote**。所有历史只在本机的 `.git` 里：115 MB，33 个提交，分支 `master`。
- **仓库里没有超过 20 MB 的文件**，历史里也没有，可以直接推到 GitHub。
- `node_modules` 是一个指向 `node_modules.nosync` 的符号链接。这是以前放在 iCloud 时为了防止文件被清掉做的；`vite.config.js` 里也因此设了 `preserveSymlinks: true`。
- 旧副本 `~/Desktop/Projects/whose-shanghai` 已在 11-28 移到废纸篓（`~/.Trash/whose-shanghai-desktop-old`）。删除前核对过，里面所有内容新仓库都有。
- 另有一个分叉副本 `~/Developer/overnight-1110/whose-shanghai`，见第 12 节。

### 3.2 建议步骤
1. 先把下面两项加进 `.gitignore`，否则一不小心就会把 166 MB 的临时文件提交进去：
   ```
   assets-src/people_tmp/
   __pycache__/
   ```
2. 决定怎么处理没提交的改动（第 13 节）：要么提交，要么 stash，要么丢弃。
3. 在 GitHub 建一个**私有**仓库，`git remote add origin …`，然后由 Jenny 自己 `git push -u origin master`。另外 proposal 里写的主分支名是 `main`，要不要改名她来定。
4. 在新地方 `git clone`，然后 `npm install`。不需要再用 `node_modules.nosync` 这个符号链接，`preserveSymlinks` 可以留着，不影响。
5. **不在 git 里、但可能需要单独拷贝的东西**：
   - `assets-src/mh_download/`（268 MB）：MakeHuman CC0 素材的原始压缩包。只有要加新的衣服或头发时才需要，`assets-src/mh/` 已经有用到的那部分。
   - `docs/screens/`（333 MB）：所有截图和渲染图，已被 gitignore。其中 `docs/screens/v2/louza-v2/blender/photo_fit.json` 是 `photo_compare.py` 需要的输入，也能重新生成。
   - `public/models/people_comic`、`people_ink`、`people_manhua`，`blender/people_inkdraw.py`，`src/walk/PopulationInk.tsx`：画风试验，还没提交。
   - `docs/Shanghai_Concessions_PRD.md`：最早的 PRD v0.1，没提交，已经过时。
6. **写死的路径**：
   - `blender/people_ue_export.py` 第 17 行和 `docs/metahuman-setup.md` 已在 11-28 改成 `~/Developer/whose-shanghai`。换到别的目录或别的电脑，要再改一次。
   - 字体：脚本写死了 macOS 的字体路径，`/System/Library/Fonts/Supplemental/Songti.ttc`（index 6）、Georgia Bold、Arial。换到非 Mac 系统要改。

### 3.3 只改网页（不重建 3D 资产）
只需要 Node 和 npm。所有 GLB 和图片都已经提交在 `public/` 里。

### 3.4 要重建 3D 资产
- **Blender 5.2.x**（现在用的是 5.2.2 LTS，路径 `/opt/homebrew/bin/blender`），所有脚本都用 `blender -b --factory-startup --python <脚本> -- <参数>` 运行。
- **MPFB 2.0.17**（MakeHuman for Blender 扩展），**必须装在 `user_default` 这个仓库名下**，因为脚本里写的是 `bl_ext.user_default.mpfb`。陈良和路人都靠它；纯原生的 `blender/native/` 不需要。
- 系统 Python 3 + numpy + Pillow，用于贴图脚本；matplotlib 只有 gaitlab 画图时用。
- 重建顺序见第 9.6 节。

---

## 4. 运行、调试与验证

```bash
npm install
npm run dev          # Vite，默认 5173；.claude/launch.json 里配的就是 5173
npx tsc --noEmit     # 类型检查；11-28 检查过，通过
npm run build        # tsc && vite build，输出到 dist/（vite base 是 './'）
```
桌面那份预览配置（`~/Desktop/.claude/launch.json` 里的 "whose-shanghai"）已经改成指向 `~/Developer/whose-shanghai`，端口 5183。仓库自己的 `.claude/launch.json` 用的是 5173。

### 入口网址
- `/#/`：首页，按钮直接进周德生的一天。
- `/#/select`：选身份。
- `/#/walk`：周德生。
- `/?as=bhag#/walk`：Bhag Singh。
- `/?as=lyle#/walk`：Edward Lyle。
- `/#/record`：结尾的三份记录。根据 localStorage 里的 `ws-story` 判断你刚玩的是谁。

### URL 参数
| 参数 | 作用 |
|---|---|
| `?as=bhag` / `?as=lyle` | 玩哪个身份，不写就是周德生 |
| `?intro=0` | 跳过开场 |
| `?nopause=1` | 不自动暂停（自动化测试用） |
| `?people=0` | 不加载街上的路人 |
| `?people=comic` / `?people=ink` | 画风试验，**依赖还没提交的代码** |
| `?debug=nofx` | 关掉后期处理 |
| `?signs=zh` | 招牌和电车牌改回中文贴图（默认是英文，2026-12-03 起） |
| `?sun=morning` / `?sun=afternoon` | 强制太阳位置 |

### 开发模式下的调试钩子（只在 `import.meta.env.DEV` 时存在）
- `window.__walk`：step、state、goto、look、faceChen、drawCalls、talk、hold/release、fp、chen、keys。
- `window.__story`：story、startPull、startAfternoon、go、choose、advance、beat、line。
- `window.__crowd`：下午的人群模拟。
- `window.__pop`：路人，包括 agents、footLock、probe、place。

### 怎么验证
- 以前用 `playwright-core` 加 Chrome for Testing，打开 `?nopause=1&intro=0` 的页面，用上面的钩子跳到指定阶段并截图。
- **这些脚本都放在会话的临时目录里，已经丢了**，仓库里没有测试。
- 新地方要的话，建议在仓库里建一个 `scripts/smoke.mjs`，把三个身份各跑一遍并截图。

### localStorage
- `whose-shanghai`：zustand 持久化的旧状态。
- `ws-story`：这一局的选择，结尾页读它。
- `ws-walk-guide-done`：新手引导是否完成。

测试时如果状态乱了，清掉这三个就行。

---

## 5. 代码地图

### 5.1 路由（`src/App.tsx`，hash 路由）
| 路由 | 内容 | 状态 |
|---|---|---|
| `#/` | Landing | 在用 |
| `#/walk`（`#/street` 是别名） | `walk/WalkPage` | **主游戏** |
| `#/record` | `pages/Record` | **结尾**（12-03 简化：记录后有醒目的换人面板，史料卡片和对照条折叠） |
| `#/select` | 选身份 | 在用。只有三个角色：C1 Lyle、C2 Zhou、C3 Bhag，卡片顶部是 AI 肖像（Nano Banana）。**2026-12-03 起，PRD 里的 C4 买办、C5 越南巡捕、C6 犹太难民已从数据和页面中彻底删除，Jenny 明确说不在她的计划里，任何地方都不要再加回来。** |
| ~~`#/sources` `#/about`~~ | 已删除 | **12-03 Jenny 决定连页面一起删掉**（导航栏、路由、`places.json`、`pages.json` 的 `about`/`readings` 都删了）。网站上现在没有引用列表，也没有 AI 使用和综合人物的说明；要恢复看 git 里 `fbfbdf6` 之前的版本 |

其他路由都显示 Landing。`#/compare`、`#/ending`、`#/diorama`、`#/lineup`、`#/face` **12-03 按 Jenny 的要求删了**（见 5.3）。

### 5.2 第一人称部分（`src/walk/`）
| 文件 | 作用 |
|---|---|
| `WalkPage.tsx` | 页面总控：Canvas、字幕和选项、各种覆盖层（开场、目标面板、操作说明框、新手引导、招牌翻译、Bhag 的声明、Lyle 的传单和信、下午卡片、黑场、街道变灰、Aftermath）、计时器 `later()`、开发钩子。`BEATS` 把所有剧情节点合在一起；`beatOf()` 生成随选择变化的节点。暂停画面（Esc）有 "End the day here →"：`endDay()` 清掉计时器、字幕和配音，存下已做的选择，进入照片和死难者名单，再到 `#/record`（没做的选择用结尾页的默认值）；开发时 `__story.end()`。 |
| `day.ts` | 共用的 `story` 状态机，加上周德生的剧本和关键坐标 |
| `bhag.ts` / `lyle.ts` | Bhag 和 Lyle 的剧本 |
| `scene.ts` | 每帧共享的状态（`fp`、`chen`、`crowd`）、街道边界、周德生雇车那段对话 `SCRIPT` |
| `Story.tsx` | 当天的 3D 部分：推进 `story.t`，生成黄包车、Rowe 警长、陈先生、吴老板、下午 26 人的人群、门口 8 人的枪队（步枪用实例化渲染）、Bhag 的第一人称步枪、Lyle 的手杖、46 张传单、散落的帽子鞋子、门柱底座 |
| `FirstPerson.tsx` | 鼠标锁定视角加方向键走路（WASD 也能用，界面只提示方向键）。走 2.1 m/s，按住 Shift 3.8 m/s；`lockMove` 时能看不能走；处理碰撞；`tether` 让 Bhag 上午能在岗位 3 米内走动（2026-12-03 起，之前完全锁住，玩家以为是 bug） |
| `ChenActor.tsx` | 陈良，加载 `/models/chen.glb`。**动画名必须是 `Idle`、`Walk`、`Talk`**；`Sit` 是从路人 `jacket_a` 借来重新映射的。眨眼用形变 `blink_L/R`，可选 `jaw`；骨骼要有 `eye_L/R`、`head`、`pelvis` |
| `Population*.tsx` | 早上街上的路人（行走的人、站着的人、4 辆黄包车），带脚部锁定 |
| `Intro.tsx` | 开场三屏（上海历史、1925 年 5 月、你是谁），配三张老照片 |
| `LouzaSection.tsx` | 老闸捕房那 60 米（x −32 到 28），`/models/louza_section.glb` |
| `TramCar.tsx` | 电车 |
| `TramTracks.tsx` | 两条电车轨道，铺满整条街，盖在 Blender 路口模型自带的几乎贴地的钢轨上：深色花岗岩路基带、黑色轨腹和轨槽、反光的钢轨头 |
| `Atmosphere.tsx` | 太阳、环境光、雾、调色；天穹 `SkyDome`（跟随镜头的着色器球：天顶烟蓝到地平线暖霭的渐变，地平线色与雾一致；太阳光晕和日轮；域扭曲 fbm 积云，从下看厚处偏暗，缓慢向东飘） |
| `sound.ts` | 全部用 Web Audio 实时合成：人群嘈杂声 `murmur`、齐射 `volley`。没有音频文件 |
| `voice.ts` + `voices.json` | 角色台词配音（2026-12-03 起）。`scripts/voice_lines.py` 用本机离线的 Kokoro 生成 `public/audio/voice/<key>.mp3`，key 是 “说话人\|原文” 的 FNV-1a 哈希。配陈良、陈先生、Rowe、吴老板和旁白（af_heart 女声，旁白里夹的中文词跳过不念）；玩家、上海话和中文原文的台词不配。定时出现的台词会等上一句念完再出；`GATE_CHOICE_AT` 因此从 7 秒改成 10.5 秒。**改了台词文字就要重新跑这个脚本**，否则那句会变成无声。按 V 或点右上角按钮开关配音 |
| `dead.ts` | 1925 年的照片、说明文字、13 位有名有姓的死者、出处 |

`src/game/` 里只剩 `World.tsx`、`geo.ts`、`textures.ts`，都还在用：老闸段以外的街道是 `World` 画的占位房子（12-03 起只有第一人称这一种，`variant` 参数、档案亭、点地走路都删了）。

### 5.3 旧代码（12-03 已删）
Jenny 12-03 要求删掉所有旧的、不用的代码。删掉的有：
- 旧的俯瞰版游戏：`src/game/` 的 Game、Crowd、Harness、Life、Npcs、Player；`src/ui/` 的 Hud、Dialogue、ScenarioView、Archive、Seal；
- 旧页面 `pages/Compare`、`pages/Ending`，开发测试页 `pages/Lineup`、`pages/FaceTest` 和它们用的 `game/Figure`、`people.ts`、`rickshaw.ts`；
- 内容 `content/npcs.json`、`scenario.json`、`compare.json`，`characters.json` 里的 `outfit`、`startCards`，`pages.json` 里的 `landing` 和 `ending.body` 第三段；
- `store.ts` 只剩 `charId`、`phase`、`start`、`setPhase`（档案卡、对话、完成记录、提示条都删了）；`nav.ts` 删了 `labelLayer`、`BOUNDS`、`KIOSK`、`STATION`、`nav.target`；`textures.ts` 的 `section()`，`geo.ts` 的 `between`、`dist`；电车停车的提示（本来就没地方显示）；
- `styles.css` 里只给这些用的规则，约 16 KB。

没动的：`?people=comic/ink/native` 画风试验、`blender/`、`public/models/`，它们属于角色模型那条线。要找回旧代码，看 git 里 12-03 之前的提交。

---

## 6. 三个身份的一天（`story.stage` 依次推进）

状态机里的阶段：`morning | pull | checkpoint | post | stroll | office | afternoon | gate | volley | after | photo`。

### 周德生（人力车夫，`day.ts`）
1. **早上**：在南边人行道找到来回踱步的陈良，按 E 对话，他雇你的车。
2. **拉车**（`pull`）：往东拉，走北侧往东的车道，避开电车和对面来的车。
3. **中午的检查站**（x>16）：有锡克巡捕在搜车，你选：藏起传单 / 交出去 / 拐进弄堂。
4. **下午**：下午卡片之后到捕房门口，有演讲和人群。27 秒后陈良走向大门。
5. **门口**：听到"停"，9 秒内选：留下 / 逃走（时间到默认留下）。
6. **留下**：44 声枪响，镜头震动，人群往东跑，陈良倒在门柱边。然后选：背他走 / 留在原地。街道变灰，渐黑，进照片。
7. **逃走**：黑屏，字幕"From Chekiang Road, you hear the firing"，远处传来枪声，进照片。

### Bhag Singh（锡克巡捕，`?as=bhag`，`bhag.ts`）
1. **早上在岗位上**，不能走动，只能看。周德生拉的车（NPC）过来，你选：搜车 / 挥手放行 / 问名字。
2. **下午站进枪队**，从队列里往街上看。
3. **门口**：收到命令后选：开枪 / 把枪放低。没有倒计时，也没有瞄准。
4. **齐射**，只有声音；你开了枪，镜头震得更厉害。
5. **晚上**：一份别人替你用英文写好的声明，你选：签 / 拒绝。

### Edward Lyle（英国商人，`?as=lyle`，`lyle.ts`；11-28 由另一个会话完成，提交 `43413f3`）
1. **早上散步**，经过各处时有内心独白。到吴老板的店按 E：日本纱厂工潮，店里没生意，他买不起你的布。他卷帘门上贴着一张中文传单，你在上海住了 13 年，一个字也看不懂。
2. **中午在办公室**：一张反对工部局新章程的传单，你选：让陈先生翻译 / 留着 / 交给警察（传单上有印刷商的名字，Rowe 会去查）。
3. **下午**：陈先生跟着你。到门口找 Rowe 警长，选：请他让你把陈良带回家（他是你职员的弟弟）/ 告诉他学生只是在演讲 / 请他放你穿过人群。不管选哪个，回答都是 "Not now, sir"。然后你被领进大门，站到枪队后面，不能动。
4. **齐射**，你没有选择。
5. **晚上**：写信给报纸 / 写给工部局 / 发电报。如果中午翻译了传单，内容会不同。

⚠️ Lyle 这一天提交时**只做了类型检查，没有经过独立审查，也没人实际玩过**，需要补。

### 结尾（`#/record`，`pages/Record.tsx` + `record/records.ts`）
- **你的记忆**：按身份显示你自己的版本。
  - 周德生："没有，他不会写字"。
  - Bhag："别人替他写的英文声明"。
  - Lyle："印出来的信 / 存档 / 一封棉花电报"。
- **三份综合记录**：
  - 警察档案（SMP Louza Report of Occurrence）；
  - 外文报（虚构的 *The Settlement Times*）；
  - 中文报（虚构的《滬聲日報》，附注释）。
  
  内容都会随你的选择变化。页面上说明了没有引用任何真实报纸的原文。
- **12-03 简化**（Jenny 嫌信息太多）：页面顺序现在是
  1. 标题 + 一行"Or play the same afternoon as someone else ↓"（滚到换人面板）；
  2. 你的选择按钮 + 你的记忆；
  3. 三份记录（全文保留）+ 免责声明；
  4. "Follow one person through all three records"：**折叠**，打开后才高亮、才出对照条；
  5. **换人面板**（深色底，另外两个身份的大卡片：头像、身份、一句话、"Play this life →"），链接用 `LIVES`；下面一个小链接"Play this day again"；
  6. **Who gets to write history?**：标题 + "This game is a record too…"，6 张史料卡片**折叠**在"The real records behind these three"里；
  7. **1943**：问题 + A11 条约卡片 + 底部再放一次另外两条命和 Sources。
- **12-03 再减一轮**：导语只留两句；选择按钮下面的提示删了（Lyle 只留"只有你能改变报纸写什么"一句）；"Who gets to write history?"下的导语段、1943 节的 `body[0]` 段都不显示了。`pages.ending.body` 随后整个删了。
- `pages.ending` 原来的第三段（"This project does not claim… decolonisation itself"）**已删**，页面和 JSON 里都没有了。另外两段 12-03 也按 Jenny 的要求删了，`pages.ending` 现在只有 `question`。

---

## 7. 史实依据（`docs/research/`）

- **`may30-facts.md`**：每条说法按可信度分级（CONFIRMED / LIKELY / CONFLICTING）。关键数字：
  - **时间**：开枪是下午 3 点 37 分（警方时间），游戏里写"约 3 点 40 分"。
  - **过程**：从警告到开枪约 10 秒，共 44 发。
  - **人数**：枪队是 11 名锡克巡捕和 12 名华人巡捕，游戏里简化成 8 人。
  - **死者**：当场死 4 人，总数各方说法从 9 到 13 不等，游戏里写"九到十三人"。
  - **13 个名字**：11 个经过核实，陳興發和徐落逢只出现在后来的名单里。
  - **地点**：老闸捕房大门在南京路北侧，在贵州路和浙江路之间，正对 Lloyd Road。
  - **主要来源**：Rigby 的 *The May 30 Movement*（ANU 1980，可免费下载）、《東方雜誌》五卅临时增刊（1925 年 7 月）、*North China Herald*、FRUS 1925。
- **`architecture-1925.md`**：建筑参考，内容包括先施、永安、新新的位置和开业年份，老闸捕房，石库门，外滩，电车（1925 年有 216 辆）。一些细节：1926 年才有霓虹灯；旗子是五色旗；各种制服的样子。不确定的地方标了 [uncertain]。
- **`refs/_sources.jsonl`**：25 张 Wikimedia Commons 图片。22 张是公有领域；3 张石库门照片是 CC BY-SA 3.0，**用的话要署名**。`adong-strike` 那张虽然标了公有领域，但图上印着"严禁复制"，只做参考，没放进游戏。
- 游戏里实际用到的图（都是公有领域）：`public/images/may30-louza-gate.jpg`，以及三张开场照片。

### 还没核对的（提交前必须做）
- 开枪时间、10 秒、44 发、死者人数和 13 个名字的写法。
- 一些制度和年份：锡克巡捕队从 1884 年开始；1928 年起才有华人董事；会审公廨的领事时期是 1911–27 年；"International Settlement"这个名字从 1899 年开始用。
- 6 月 2 日纳税人会议，据说人数不够没开成。
- 车夫在 1930 年代以前是否需要个人执照（游戏里只把 "licence No. 4127" 当成车牌号）。
- 建筑上的不确定项：路面材料、捕房塔楼在 1925 年是否已经存在、先施的塔楼、电车涂装、黄包车颜色等。
- 一个可能的门牌号矛盾：照片说明写东昌在南京路 604 号，现代门牌是 766–772 号，可能是新旧门牌不同。

---

## 8. 叙事与设计原则（`docs/design-v2.md` + `design-v2-review.md`）

- **主线是"一个学生，三条命"**。三个身份在同一天都会遇到陈良（19 岁，上海大学学生，陈先生的弟弟）。陈良在每条线里都受伤但活了下来；中文报写了他的名字，工部局的报告里没有。
- **每条命的结构**：自由的早上 → 一个由法律身份决定的中午选择 → 亲身经历的下午（14:45–15:40）→ 事后的记录。
- **审查时砍掉的东西**：
  - Lyle 中午"打电话叫人逮捕""替人担保"，不符合史实，因为被捕的华人要送会审公廨；
  - "教训他一下"这类残忍选项；
  - Bhag 的准星和扳机；
  - 倒下的身体（12-03 Jenny 要求恢复，见 A.16）；
  - 罚周德生"违反执照"，因为当时执照是发给车、不是发给人的。
- **基调**：
  - 没有倒计时显示，除了门口那 9 秒；
  - 开场就说清楚："你改变不了 5 月 30 日，只能改变它让你付出什么、以及什么被写下来"；
  - 早期每句话都标了史实 / 诠释 / 虚构，后来按 Jenny 的要求从开场和字幕里**去掉了标签**。
- **美术**：
  - 真实比例的街道，老闸到外滩约 1.2 公里压缩成约 250 米（要说明）；
  - 阴天、有雾的光线；
  - 繁体中文招牌从右往左读；
  - 先施、永安当地标。
- **当前画面**：早上路人很多，下午人群聚到门口，枪击只有声音，之后是照片和死者名单。

---

## 9. 美术资产管线（`blender/`）

### 9.1 街道
- `street_textures.py`（系统 python3）生成贴图和招牌图集，放进 `assets-src/street/`。
- `street_louza.py`（Blender）用这些贴图建出 `public/models/louza_section.glb`（2.4 MB，9.8 万个三角面）。
- **对照照片匹配**：用 11 个手标的点解出 1925 年那张照片的相机位置（水平视角 68°，眼高 1.26 米，平均误差 0.9%），再按这个相机建几何。详见 `louza-v2-notes.md`。
- `photo_fit.py` / `photo_compare.py`：照片对齐和对比。对比要用游戏截图，截图脚本已经丢了。
- **只有老闸捕房那 60 米是照老照片建的**。其余街段是 `World.tsx` 里的程序化占位房子。

### 9.2 电车
`tram_textures.py` 加 `tram.py`，输出 `public/models/tram.glb`（46 KB）。

### 9.3 陈良（游戏里现在用的版本）
- 流程：`textures_prep.py` 加 `chen.py`，用 MPFB 生成，输出 `public/models/chen.glb`，动画有 Idle、Walk、Talk；设 `NOCAP=1` 输出不戴帽子的 `chen_nocap.glb`。
- 穿学生装、戴帽子。Jenny 对这张脸的意见：鼻子太矮，有人偶感。

### 9.4 路人（13 个模型，`public/models/people/*.glb`）
- `people_build.py` 是主入口，调用 `people_lib.py`、`people_anim.py`、`people_face.py`。
- 13 个变体：jacket_a/b、gown_a/b、western_a/b、woman_a/b、xu（小贩老徐）、sikh、constable、puller_a/b。
- **走路和跑步来自 CMU 动作捕捉**（`assets-src/mocap/cmu/`，可以用 `people_mocap.py fetch` 重新下载），重新映射到骨骼上，并修正了脚步滑动。
  - 曾经踩过的坑：动画按 30fps 做，却按 24fps 导出，结果全部慢了 20%。
- 长衫和裙子用骨骼摆动模拟，没有用布料模拟。
- 动画名：Idle、IdleB、Walk、WalkB、Run、Sit、Pull、PullWalk、PullIdle、Serve、AtEase、Watch。**`Story.tsx` 依赖这些名字，不能改。**
- 每个模型 2.3–2.7 万个三角面，另有约 5 千面的 LOD1，存在同一个 GLB 里。最忙的画面是 141 次绘制调用、81 万个三角面。
- 导出后运行 `sh scripts/compress-models.sh` 做 meshopt 压缩。
- 已知问题：没有起步、停下、转身的动画；同一模型换颜色的人脸长得一样；13 张图集大约占 110 MB 显存。

### 9.5 人物的脸：方向还没定（最大的未决问题）
Jenny 觉得 MPFB 做的脸"像人偶"，而且大家长得一样。试过四条路：
1. **MetaHuman**：把 MetaHuman 的头换到现有身体上（`docs/metahuman-setup.md`，`blender/people_ue_export.py`）。需要她装 Unreal 5.6 以上和约 100 GB 空间。**没开始**，Blender 这一侧的 `people_metahead.py` 也从来没写过。
2. **画风化**：另一个会话做了漫画、水墨、丰子恺风三种试验（`PEOPLE_STYLE=comic|ink|manhua`，未提交，见第 13 节），用 `?people=comic` 或 `?people=ink` 可以看。它自己指出的问题：线条不够干净，衣服没有褶子，人物和写实的街景不搭。如果走这条路，下午的人群、巡捕、陈良和街景都要统一改。manhua 版只做了 7 个模型，没接进游戏，也没压缩。
3. **纯 Blender 原生写实人物**（陈良）：完全不用 MPFB 或任何插件，用 SDF 软组织建模。灰模已经到第 11 版，正面比较自然了。详见**附录 A**。**等 Jenny 决定**：A 是开始做眼睛、头发、皮肤（推荐），B 是继续改灰模。服装选学生装还是长衫，也等她定。
4. 继续改进 MPFB 的脸（`people_face.py`），当作过渡方案。

**建议**：离交作业只剩 12 天，先保留现在的写实路人，优先部署和试玩，画风改动等交作业以后再做。原生陈良完成后，替换 `chen.glb` 就行。

### 9.6 从零重建所有资产的顺序
1. `python3 blender/street_textures.py`，然后用 Blender 跑 `street_louza.py -- public/models <预览目录>`。
2. `python3 blender/tram_textures.py`，然后用 Blender 跑 `tram.py -- public/models <预览目录>`。
3. `python3 blender/textures_prep.py`，然后用 Blender 跑 `chen.py -- public/models docs/screens/v2`；再设 `NOCAP=1` 跑一遍。
4. 用 Blender 跑 `people_build.py -- <变体>`，每个变体一个进程最快。
5. `sh scripts/compress-models.sh`。

### 9.7 `assets-src/`
| 文件夹 | 大小 | 在 git 里吗 | 用途 |
|---|---|---|---|
| `mh/` | 57 MB | ✓ | MakeHuman CC0 素材，陈良和路人都要用 |
| `mh_proc/` | 10 MB | ✓ | 陈良的贴图。有几张图找不到生成它的脚本，**不要删** |
| `mocap/cmu/` | 7 MB | ✓ | 10 个 BVH 动作文件 |
| `street/` | 9 MB | ✓ | 街道和电车贴图、招牌图集、`signs.json`（游戏运行时也要读） |
| `mh_download/` | 268 MB | 忽略 | 原始压缩包 |
| `people_tmp/` | 166 MB | 没跟踪 | 临时文件和预览图，可以重新生成，**应该加进 .gitignore** |
| `native_human/` | 空 | — | 原生陈良最终的 .blend 打算放这里 |

---

## 10. 已知 bug 与问题（11-28 读代码确认）

1. ~~**下午的太阳一直是早上的**~~（**12-03 已修**：WalkPage 按 stage 设 phase，`afternoon/gate/volley/after/photo` 为下午，电车也随之停到 x=−6）：WalkPage 只调用了 `setPhase('morning')`，从来没有切到 `'afternoon'`。所以除非加 `?sun=afternoon`，下午的光照和早上一样；TramCar 里"下午停在 x=−6"的逻辑也从来不会触发。
2. ~~**人群走到位后一直在原地走路**~~（**12-03 已修**：到位后切回 Idle）：`Story.tsx` 第 441 行，`else { a.mode = 'stand'; play(a, 'Idle', …) }` 被写在了 `//` 注释后面，永远不会执行。走到目标位置的人会一直放 Walk 动画（这是从代码推断的，还没实际看过）。
3. ~~**新流程从不标记"完成"**~~（12-03：用到"完成"的 Compare、Ending、Filed 印章都删了，不再是问题）。
4. ~~**1943 年的收尾问题**只在锁住的旧 `#/ending` 里~~（**12-03 已修**：`#/record` 末尾新增 1943 一节，用 `pages.ending` 的问题和第一段，加 A11 条约卡片和 Bickers 出处；第三段 decolonisation 那句按 Jenny 要求删了）。
5. **Sources、About 的内容还是旧版**。比如 About 里还写着"stylised diorama"。
6. **没有 AI 使用说明**（见第 1 节）。
7. ~~`#/face` 在正式版里也能打开~~（12-03 已修）。
8. ~~TramCar 停车时发出的提示在 `/walk` 页面上没有地方显示~~（12-03 删了这条提示）。
9. 老闸段的三角面超出预算；南边那排房子还是旧的占位模型。
10. Lyle 这一天还没经过审查，也没人实际玩过。
11. 注释不一致：`Story.tsx` 第 495 行说门柱底座是"west gate pier"，`day.ts` 里 `GATEPOST` 说是"east pier"。

---

## 11. 剩下的工作（按优先级，离 12 月 10 日还有 12 天）

| # | 任务 | 估时 | 说明 |
|---|---|---|---|
| 1 | 推到 GitHub，部署到 Vercel | 0.5 天 | `npm run build` 生成 `dist/`，vite 的 base 已经是 `./`；`.gitignore` 里已经有 `.vercel`。部署后在普通笔记本上测加载时间（目标约 1 分钟） |
| 2 | 修第 10 节的 1–3 号 bug，审查并实际玩一遍 Lyle | 1 天 | |
| 3 | 1943 年的收尾放进 `#/record` 末尾 | 0.5 天 | 可以搬旧 Ending 的文字 |
| 4 | Sources、About 按新流程重写，加 AI 使用说明、图片署名、"人物是综合虚构的""街道距离有压缩"的说明 | 1 天 | overnight 分支有一版写好的 Sources，见第 12 节 |
| 5 | 史实核对（第 7 节清单） | 1 天 | **需要 Jenny 本人确认** |
| 6 | 试玩：2–3 个不了解这段历史的人 | 1–2 天 | 看他们能不能讲清楚什么是治外法权 |
| 7 | 画风定方向 | Jenny 决定 | 见 9.5 节 |
| 8 | 街道其余部分（先施、永安、弄堂口、外滩方向） | 有时间再做 | 只交老闸这一段也可以 |
| 9 | 原生陈良：眼睛、头发、皮肤，接上身体和骨骼，导出替换 `chen.glb` | 长期 | 见附录 A |

---

## 12. 分叉：`~/Developer/overnight-1110/whose-shanghai`（`overnight-1110` 分支）

- 这是 11 月 10 日夜里自动跑出来的一个**独立副本**。它从 `d4ea4d6`（Bhag 审查修复）分出来，**一直没有合并回主仓库**。主仓库后来另外做了一版 Lyle，所以两边的 Lyle 是**两个不同的实现**。
- 它有而主仓库没有的东西：
  - 另一版 Lyle 的一天：陈先生的请求、南边人行道、齐射、晚上的信；
  - 三个身份都能和街上的 NPC 对话；
  - 锁定的选项会写明原因；
  - **街道一直延伸到外滩**（招牌、弄堂、汇中饭店、黄浦江），但没有对照照片校准；
  - 尾声的课程概念卡片；
  - **一版更完整的 Sources 页**：标签图例、综合人物说明、原始史料、课程阅读材料各用在哪里、图片署名；
  - 截图在 `docs/overnight-screens/`；
  - 报告在 `~/Developer/overnight-1110/REPORT-whose-shanghai.md`。
- **建议**：不要整个合并，两边的 Lyle 会冲突。把它的 Sources 页、外滩方向的街道、NPC 对话挑出来，用 cherry-pick 或手动移植过来。用哪版 Lyle 请 Jenny 决定，主仓库这版更新。

---

## 13. 工作区里还没提交的改动（11-28）

都是另一个会话的画风试验（"Street people"），**不是坏代码，但它们是一个整体，必须一起提交或一起丢弃**：
- `src/walk/WalkPage.tsx`：引入了 `InkEdges`（只有 3 行）。**它依赖还没跟踪的 `PopulationInk.tsx`，只提交 WalkPage 会导致构建失败。**
- `src/walk/PopulationCast.tsx`：读取 `?people=comic|ink`，换成对应风格的模型目录。
- `src/walk/Population.tsx`：卡通材质和描边。
- `src/walk/PopulationInk.tsx`（新文件）。
- `blender/people_face.py`、`people_lib.py`：`PEOPLE_STYLE` 控制的三种画风的脸。
- `blender/people_inkdraw.py`（新文件）：用 Freestyle 渲染水墨预览图。
- `public/models/people_comic/`、`people_ink/`（各 13 个 GLB，已压缩）、`people_manhua/`（7 个，没压缩，没接进游戏）。

不该提交的：`.DS_Store`、`docs/.~ose_Shanghai_Proposal.docx`（Word 的临时锁文件）、`__pycache__/`、`assets-src/people_tmp/`、`.claude/`。

`tsc` 在包含这些改动的工作区上能通过。

---

## 14. 文档索引

| 文件 | 内容 | 现在还有用吗 |
|---|---|---|
| `docs/HANDOFF.md` | 本文档 | ✓ |
| `docs/design-v2.md` / `design-v2-review.md` | 现在的设计，以及审查时必须修的项（M1–M12） | ✓ |
| `docs/research/may30-facts.md` | 五卅事件的史实，按可信度分级 | ✓ |
| `docs/research/architecture-1925.md` | 1925 年的建筑参考 | ✓ |
| `docs/research/refs/` | 参考图和 `_sources.jsonl`（授权信息） | ✓ |
| `docs/people-notes.md` | 路人：动作捕捉、预算、已知问题 | ✓ |
| `docs/louza-v2-notes.md` | 老闸段怎么对照照片建的 | ✓ |
| `docs/metahuman-setup.md` | MetaHuman 路线 | 搁置 |
| `docs/Whose_Shanghai_Proposal.docx` | 课程 proposal | ✓（用来对照评分标准） |
| `docs/Shanghai_Concessions_PRD.md` | 最早的 2D 地图版 PRD v0.1 | 过时 |
| `docs/opt-v1-*.md`、`phase1-slice-review.md` | 旧俯瞰版的优化记录，以及第一版陈良的审查 | 过时，只有历史参考价值 |
| `README.md` | **描述的还是旧的俯瞰版**（`#/street` 上按 E 和 NPC 对话、Scenario 01） | 需要按本文档重写 |


---

## 附录 A：纯 Blender 原生写实人物（陈良的新模型）

这是"人物的脸"这个问题（9.5 节第 3 条）的一条技术路线，代码在 `blender/native/`，提交 `9999761` 和 `e0fd39d`。它是整个项目的一部分，最终目的是替换游戏里的 `public/models/chen.glb`，以后也可能推广到路人。

- 运行环境：Blender 5.2，自带 openvdb 和 numpy；用 Apple Metal GPU 渲染 Cycles。
- 体积中间文件很大，`build_body.py` 已经不再保存中间网格。
- 渲染出来的图放在 `docs/screens/native/`，这个目录被 gitignore 了，只在本机。

### A.1 任务是什么

只用 Blender 原生的建模、材质、骨骼绑定和渲染功能，做一个自然、真实的 3D 人物。

- **禁止使用**：MakeHuman、MPFB、第三方插件、预制人体模型。
- **允许使用**：真实照片和解剖图作为视觉参考。
- **人物设定**：陈良，19 岁，1925 年上海大学的中国男学生，就是游戏《Nanking Road, 30 May 1925》里的那个学生。
- **最终交付**：
  - 可编辑的 `.blend` 文件：对象分进命名清楚的集合，材质、几何、骨骼都能编辑；
  - 多角度渲染：脸部特写和全身；
  - 之后再整合进游戏。

#### 用户（Jenny）明确提过的要求

1. **不能有恐怖谷效应。** 脚本跑通、面数高、骨骼检查通过，都**不算**达标。唯一的标准是看起来像不像真人。每轮渲染完都要**亲自看图**，找出问题再改。
2. **先只做头部灰模（clay）。** 依次渲染正面、45 度、侧面、背面。灰模本身看起来自然之后，才能进入皮肤、眼睛、眉毛、头发阶段；脸达标之后，才整合身体、服装和骨骼。不要改一个五官就把整条流程重跑一遍。
3. **不准只靠局部参数微调**（缩鼻子、挪眼睛）来修补，要从方法上解决问题。
4. **几何**：五官之间的曲率要连续，不能有 U 形下巴线和拼接痕迹，不能用椭球、圆柱堆出五官。
5. **灯光**：中性灰背景，柔和的侧向主光，适量补光，曝光正常，85–105mm 焦距。之前的渲染过曝，被批评过。
6. **皮肤**：要有物理合理的次表面散射、毛孔、粗糙度变化和局部色差，不能有蜡像、塑料感，也不能靠材质掩盖几何问题。
7. **头发**：深黑色，符合 1920 年代学生发型，发际线不规则、有碎发，不能像头盔。眉毛要有生长方向和左右不对称，睫毛要细。
8. **参考图**：用户给过一张 Alamy 图库照片（`J45FRY`，现代演员穿长衫、戴圆框眼镜，3/4 侧面）。
   - **只能借鉴特征**：瘦长脸、窄下颌、高直鼻梁、薄上唇、单眼皮、后梳侧分短发。**不能复刻这个人的脸**。项目的原则是所有角色都是合成人物。
   - 这张照片有版权，**不能放进仓库**。只在 scratchpad 里本地对照过，`docs/screens/` 已经被 gitignore。

---

### A.2 方法（第二版：软组织加连续起伏）

第一版用椭球、圆柱叠出五官，被用户否定了，问题是恐怖谷、"五官像贴上去的"、U 形下巴线。现在的方法在 `blender/native/face.py`，分四层：

1. **放样体 `loft()`**：用测量好的横截面放样，每个高度一个超椭圆，前后两半分开定义。
   - 参数表是 `LEVELS`，列为：z、正中线前缘 y、后缘 y、最宽处 y、半宽、前方方度、后方方度。
   - 高度之间用 PCHIP（单调三次插值）插值。注意：之前用 Catmull-Rom 时，因为节点间距不均匀，出过横向条纹。
   - 比例按东亚青年男性：发际到鼻根约 60mm，鼻根到鼻下点约 50mm，鼻下点到下巴约 70mm。
   - 头顶用椭球 smooth union 补成圆顶，消除封顶处的小凹点。
2. **面部起伏 `h(x, z)`**：皮肤往前凸出多少，是若干平滑函数的和，所以曲率处处连续。
   - `brows_and_cheeks()`：眉弓、颧部、颧骨、颧下凹陷、额结节、颞窝、下颌角。
   - `nose()`：鼻背用高度剖面 `_NOSE_H` 乘以宽度 `_NOSE_W`，再加鼻尖、鼻翼、鼻翼沟。
   - `lips()`：人中、唇峰、唇红边界、闭合线、口角、颏唇沟、下巴。
3. **眼睛 `eye_surface()` / `eye_blend()`**：
   - 眼睑表面等于眼球表面加上眼睑厚度。厚度从睑缘开始单调增加，上睑是一整片平滑的单眼皮，没有中间鼓包。
   - 睑裂内侧退到眼球后方 0.8mm，让眼球露出来。
   - 睑裂边界用 log-sum-exp 平滑取最小值，内外眼角不会出现棱角。
   - 另外做了泪阜和内眦褶。
   - 贴合眼球的范围只限于眼球本身（`near` 椭圆），超出这个范围就会出现一圈环形凹陷。
4. **只能用 SDF 做的部分**：鼻孔（椭球减去）、耳朵 `ear()`、脖子 `neck()`、下颌下方的软组织椭球。
5. **合成 `head(P)`**：`d = loft_distance - (y_front - Y) * 0.92 * facing^0.5`，把放样体的前表面移到目标面 `Y` 上。

#### 生成网格

`sdf.py` 的工作方式：

- **SDF 本身**：用 numpy 在近表面的块里稀疏采样。每个 `Part` 都有包围球，用来裁剪远处的块。
- **包围球必须足够大**：太小会在接缝处出现条纹。目前的值是 head 0.155、neck 0.125、torso 0.40。
- **写成网格**：采样结果写成 OpenVDB 文件，网格名 `density`、值为 -sdf，再由 Blender 原生的 Volume to Mesh 转成网格，阈值 0。

头部灰模用 0.6mm 体素，大约 110 万顶点，每轮约 1.5–2.5 分钟。

---

### A.3 文件

| 文件 | 作用 | 状态 |
|---|---|---|
| `blender/native/sdf.py` | SDF 基本形状、平滑并集（smin、smax）、`Part`、写 VDB | 稳定 |
| `blender/native/face.py` | **新的头部**（A.2 节） | **当前工作重点**，第 11 版 |
| `blender/native/head_clay.py` | 头部灰模迭代脚本：网格、灰色眼球（虹膜和瞳孔用不同的灰）、灰背景、主光加补光加背光、100mm 焦距 | 稳定 |
| `blender/native/anatomy.py` | 全身：关节 `joints()`、躯干、手臂、手（手指链 `finger_chains()`）、腿、脚、`body_parts()`；里面还保留着**旧的头部函数** `head()`、`neck()`、`head_loft` | 身体可用。**`body_parts()` 现在用的仍是旧头部，需要换成 `face.head` 和 `face.neck`** |
| `blender/native/lib.py` | 公共函数：`mesh_from_sdf`、集合、Cycles（Metal、AgX）、相机、`orbit` | 稳定 |
| `blender/native/build_body.py` | 第 1 阶段：全身 2.6mm 体素，Voxel Remesh（必须先做，否则 QuadriFlow 会拒绝非流形输入），QuadriFlow 约 52k 四边面，按头 0.7mm、身体 1.4mm 采样细节，加两级 Multires，最后 `multires_reshape`（来源是加了 Shrinkwrap 的细分副本） | 跑通过，约 3 分钟 |
| `blender/native/look.py` | 第 2 阶段：分区顶点色 `tint`，记录红、唇、暗区、油光；SSS 皮肤节点（随机游走皮肤）；分层眼睛（巩膜、虹膜纤维、瞳孔、角膜）；Hair Curves 做眉毛、睫毛、头发（贴表面生长，加成簇） | 跑通过，但**眼睛位置、遮罩坐标对应的还是旧头部** |
| `blender/native/rig.py` | 第 3 阶段：57 根骨骼的骨架、自动权重、腿部 IK、自然站姿（左腿承重）、眼睛和毛发父级挂在 head 骨骼上 | 跑通过；平滑修正修改器已删除（它和 Multires 冲突，导致胯部出现褶皱） |
| `blender/native/cloth.py` | 第 4 阶段：学生装上衣、立领、五粒铜扣、裤子、布鞋；布料模拟（从 A 姿态动画到最终姿态，带碰撞和自碰撞）；厚度用 Solidify | **从未运行过** |
| `blender/native/studio.py` | 全身和脸的渲染：无缝背景，灯光跟着相机转 | 灯光已调暗 |
| `blender/native/head_test.py` | 第一版头部的测试脚本 | 已过时 |

#### 常用命令

```bash
cd ~/Developer/whose-shanghai/blender/native
S=/private/tmp/…/scratchpad   # 用当前会话自己的 scratchpad
/opt/homebrew/bin/blender -b --factory-startup --python head_clay.py -- $S/c12 0.6
# 输出：ref.png（-24°，对照参考照片的角度）、front、45、side、back、features（近景），以及 head_clay.blend
```

数值检查（不需要 Blender）：用 `python3` 导入 `face`，调用 `face.loft()` 和 `face.face_target()`，检查轮廓和距离梯度。这一招曾经抓出一个 bug：头部内部的距离全是 0，导致等高线一样的阶梯纹。

---

### A.4 当前状态（灰模第 11 版，提交 `e0fd39d`）

**做到了**：
- 正面第一次有了自然真人的观感：细长平静的单眼皮，瘦长脸型，没有拼接痕迹，没有贴上去的五官，没有 U 形线；
- 侧面比例正常；
- 鼻子比例经过数值核对：鼻尖比鼻下点突出约 13mm，鼻翼约 29mm。

**还没达标**：
1. 45 度和侧面还偏"人台"，表面太完美光滑。
   - 用正弦波做几何起伏会出现规则网格纹，已经撤掉。
   - 打算在皮肤阶段用**不规则噪声凹凸**来做。几何上如果要做，应该用非周期的方法。
2. 下颌下缘还有一点生硬。
   - 第 12 版加了底部层级、放大了颏下椭球，结果更差（出现折痕和小黑点），已经撤回。
3. 眼周的近景里还有很淡的弧形过渡。
4. 目前是光头，没有眉毛和睫毛，这会放大人台感。
5. 左右不对称做得很少（`ASYM`），可以再加一些。

**等用户决定**：

- **A**：认可第 11 版作为底子，只针对头部进入眼睛、眉毛、睫毛、头发、皮肤阶段，我推荐这个。
- **B**：继续只改灰模。

---

### A.5 下一步（如果选方案 A）

只做头部，每一步都要看图：

1. **眼睛**：`look.py` 里有 `eye_material()` 和角膜。改用 `face.eye_center()` 和 `face.EYE_R`，把这部分移植进 `head_clay.py` 的"带材质"模式。
2. **眉毛、睫毛**：
   - 眉毛：直眉，有生长方向和左右不对称，深色。
   - 睫毛：沿 `face.APERTURE` 的上下睑缘生成；`look.py` 里已经有 `lashes()`，要改成用新的眼位和睑裂参数。
3. **头发**：两侧短，顶部长，往后梳并侧分。发际线要不规则，有碎发和成簇的发束。
   - `look.py` 里的 `scalp_hair()` 已经有贴表面生长和成簇，可以用；要修改发际线函数，并加长顶部、往后梳。
   - 头发颜色：黑色素 melanin 1.0，红色素 melanin redness 约 0.1。
4. **胡茬（可选）**：参考照片里有淡胡茬，可以用短 Hair Curves 或者材质里的色斑来做。19 岁的话要很淡。
5. **皮肤**：
   - SSS 的半径约 (1, 0.42, 0.24)，尺度 0.0032m；
   - 毛孔用 Voronoi 加细皱纹凹凸；
   - 分区色差：脸颊、鼻翼、耳朵、眼周、嘴唇；
   - **注意**：`write_masks()` 里的坐标对应旧头部，要按 `face.py` 重算。
6. **灯光**：保持 `head_clay.py` 的设置（灰背景、侧主光、四分之一强度的补光），不要过曝。
7. 脸达标之后：
   - 把 `anatomy.body_parts()` 的头部换成 `face.head` 和 `face.neck`；
   - 依次重跑 `build_body.py`、`look.py`、`rig.py`、`cloth.py`、`studio.py`；
   - 背面视角要用"灯光和背景跟着相机转"，否则会拍到背景墙，一片黑。
8. **服装**：`cloth.py` 是学生装。参考照片里是长衫加盘扣，两种都符合那个年代，**要问用户选哪种**。圆框眼镜可以作为配件。
9. **游戏整合**（后期）：游戏里的陈良目前是 `public/models/chen.glb`（MPFB 做的）。新模型要减面到约 30k 三角面，烘焙贴图，导出 glb 并用 meshopt 压缩。动画片段名必须保持 Idle、Walk、Talk、Sit，`ChenActor.tsx` 依赖这些名字。

---

### A.6 走过的弯路（不要重复）

- **椭球堆五官**：像漫画、像老人、像贴上去的。整个方法被否定，不是调参能解决的。
- **只缩鼻子**：用户两次说"太大"之后，明确要求换方法。根本问题是鼻子用球拼出来，太圆、太鼓，不只是尺寸。
- **放样封顶公式**：内部距离被算成 0，导致全头阶梯纹。现在 `dz = max(Z0 - z, z - Z1)`，在高度范围内为负。
- **`np.sign(0)` 判断左右**：x=0 那一列落在左右判断之外，额头正中出现竖线。改用平滑权重 `ss(s*x, ...)`。
- **太阳穴凹陷**：平滑范围 k 大于半径时，减法会变成大坑。
- **眼眶凹陷项、眼睑贴合范围过大**：分别导致护目镜一样的环和环形凹陷。
- **正弦波皮肤起伏**：出现规则网格纹。
- **QuadriFlow 直接吃体积网格**：因为是非流形，它静默失败，留下 46 万面，导致 Multires 内存爆掉、程序退出。必须先做 Voxel Remesh，并检查面数。
- **Principled 的输入名**：`Subsurface IOR` 要先把 subsurface method 设成 Random Walk Skin；`SeparateColor` 没有 Alpha 输出（要用 Attribute 节点的 Alpha）。改材质前先用一个只建材质的 dry-run 脚本试一遍。

### A.7 灰模续作（2026-12-02，优先于 A.4 的旧判断）

Jenny 已明确选择继续打磨灰模。当前仍只做头部，不进入材质、毛发、身体或游戏替换。

本轮修改在 `blender/native/face.py`：

- 大轮廓改用自然三次样条，并对 1.532–1.671m 的手填截面做非均匀高度加权的曲率平滑。只换 C2 插值并不能消掉原截面带来的横带；平滑后颧部转折有所减弱。头顶/下巴封口节点固定，但全局样条导数仍会传播少量变化。
- 消融预览去掉眉弓/面颊组后，前额横杠消失。眉弓改为左右独立的弧形起伏，去掉横向常量基幅和窄的水平隆起。
- 旧眼球固定中心 y=-0.0681，与当前头部不匹配。现在从不含眼部混合的脸面求支撑位置，将眼球前极放在当地表面前方 2mm；左右中心约前移 5mm。
- 眼球只决定睑缘与实际开口，外围眼周保留脸部支撑包络，避免整圈皮肤跟随球体赤道向后陷。
- 配准后暴露了原睑厚度过大的问题，当前上下睑改为薄层并连续衔接；只约束开口的球体投影范围，不改外围混合范围。

本地迭代图均在已忽略的 `docs/screens/native/`：

| 目录 | 结果 |
|---|---|
| `clay_c2/` | 仅改自然样条，数学正确但视觉改善不足 |
| `clay_fair/` | 截面平滑基准；有源码快照 `face_source.py` 和 `head_clay.blend` |
| `clay_lids/` | **拒绝**。Gaussian 睑裂距离混合 + 球投影重塑整圈，眼角沟、台阶更重。保留本地源码与图作反例 |
| `relief_probe/` | 直接顶点变形的消融预览，只用于定位，不是最终 SDF 结果 |
| `clay_support_preview/` | 支撑包络减轻眼圈，但眼裂被封平成切口，不通过 |
| `clay_fit/` | 完整 SDF 重建。额横杠、整圈眼眶凹陷改善，但上下睑鼓包、眼角黑口仍不通过 |
| `clay_membrane/` | 当前薄层眼睑候选，完整 SDF 重建与六面渲染；本目录保存当前源码快照 |

重跑当前候选：

```bash
/opt/homebrew/bin/blender -b --factory-startup --python blender/native/head_clay.py -- docs/screens/native/clay_membrane_next 0.6
```

注意：对旧灰模直接变形的预览不能正确增删开口拓扑，预览通过后必须完整 SDF 重建再看图。数值有限、曲率连续、眼球配准正确，都不能代替自然真人的视觉标准。此轮尚未将头部灰模宣布达标。

本轮最终检查：`clay_membrane/` 六图已亲看并经独立审查，可保留为新灰模检查点，未发现相对 `clay_fit/` 必须回滚的明显回归。额横杠、整圈凹眼眶与下睑大包减轻；**内眦深黑孔、眼裂切口感、上睑小隆起仍未解决，不能算自然真人达标**。后续应优先建立共享的三维睑缘/眦部边界，不继续只靠减薄眼睑遮盖问题。下颌下缘与颏唇沟也还需处理。

当前可编辑文件：`docs/screens/native/clay_membrane/head_clay.blend`，集合 `ChenLiang_Clay/{Head,Eyes,Studio}`，头部和左右眼已命名。`comparison.png` 上排为旧 `clay_fair`、下排为当前检查点；`review.md` 是独立审查记录。所有渲染与大体积中间产物继续留本机，不提交；本轮未替换游戏 GLB。

### A.8 完整造型：学生装全身（2026-12-02，接 A.7）

在灰模检查点基础上，做出了完整的全身造型：黑色立领学生装、五粒铜扣、直筒裤、布鞋、侧分后梳的黑短发、眉毛和睫毛，57 根骨骼的站姿。全部用原生 Blender 生成，没有用任何人体插件。

**可编辑文件**：`assets-src/native_human/chen_liang_look.blend`（约 47 MB，在 git 里没跟踪）。
- 身体本身（`Body`）不参与渲染，只用来提供权重，露出来的只有 `Hands`。
- 衣服、头发、眼睛都绑在骨架上：纽扣和门襟跟随 `chest` 骨，头发、眉毛、睫毛、眼睛跟随 `head` 骨。

**最新渲染**：`docs/screens/native/chen_look/v20/`（六个角度），对比总览图是 `chen_look/final_sheet.jpg`，下排是旧的 v6。这些都只在本机。

**完整重建**（顺序以 `build_character.py` 为准）：
1. `head_clay.py --no-render`
2. `look.py`
3. `assemble_character.py`
4. `rig.py`
5. `finish_character.py --head <头部 blend>`
6. `studio.py`
7. `validate_character.py`

`build_character.py --body-cache <stage1.blend>` 会依次跑完这几步。

**这一轮修掉的问题**（v6 → v20）：
- **肩膀鼓包、手肘鼓起**：原因是袖子按双臂张开的姿势做，再转 36° 放下来。现在 `finish_character.py` 会按手臂最终下垂的位置（换算到 chest 骨的静止坐标系）重新生成上衣，袖子跟着 chest 骨走。**限制**：袖子只对这一个站姿正确，换姿势或做动画时，要改回逐骨骼权重或者重做衣服。
- **袖子和衣身黏在一起**：smooth union 的混合范围只留在肩部和腋下（`k` 随高度变化）。
- **下摆、袖口毛边**：原因是先切边再减面，减面把直边弄成了锯齿。现在先减面，再用平面切，最后合并切边上的碎边。下摆放长到 z=0.765，盖住裤裆。
- **衣身侧面起皱、出现浅色破口**：两个原因。一是切袖口时误删了衣身侧面，二是衣身侧面被当成袖子分到了 chest 权重。现在只有在衣身之外、靠近袖轴的顶点才算袖子。
- **后脑露出一条头皮**：分缝只保留在前半部分，后脑的头发往中间、往下梳。头皮皮肤单独加深（顶点色属性 `scalp`）。头发的红色素降到 0.05。
- **小臂往身后弯**：改为往前微屈。上臂"略往前"的旋转方向原来写反了，也已改正。
- **手**：手指改成往中指收拢，每根手指都按中指的弯曲轴弯曲；拇指收到食指侧面。
- **领口**：领子按变细的脖子重新收窄；领子改为平滑着色；删除旧对象时连旧网格一起删掉，避免出现 `.001` 重名。
- **背景墙上的亮斜光**：给 Rim 灯加了 spread 收窄光束。

**校验**（`v20/validation.json`）：
- 所有部件都没有零权重的顶点。
- 上衣最大拉伸 1.55 倍；裤子可见部分 4.98 倍，刚好低于 5 倍的上限，出现在下摆线附近。
- 被上衣盖住的裤腰和裤裆单独统计，最大 5.9 倍，不计入失败判定。这是这一轮对校验脚本的唯一放宽，报告里会单独列出。

**还没达标**（按严重程度排，来自独立审查和亲自看图）：
1. **脸还是人台感**：没有下颌角，下脸像个圆兜，侧面很平，下巴后缩；整个头相对宽肩显得小。
2. **手**：还是偏僵、像爪子，离大腿有距离。
3. **头发**：头顶光滑反光，像头盔；后颈的发际线是一条硬直线。
4. **衣服**：袖子是直筒，上衣是方块，没有收腰；裤腿也是直筒，鞋面上没有堆褶。
5. **站姿**：偏僵，几乎左右对称。
6. **校验脚本的局限**：它不会把文件强制切到 POSE 状态，不查压缩起皱，也不查袖子和手臂是否对齐、手有没有穿出袖口。

**下一步建议**：先修脸的下半部分（下颌角、颏下、侧面轮廓），这是最出戏的地方；然后做手的姿态，最后才是衣服版型。这个模型还**没有**替换游戏里的 `chen.glb`。

### A.9 下半张脸（2026-12-03，接 A.8）

改动都在 `face.py` 的 `head()` 和 `neck()` 里，外加 `cloth.py` 的领子。

**改了什么**：
- **下颌骨下缘切面**：去掉了原来下巴下面的软组织椭球，因为它和放样体底部一起，在下巴下面挂出一个"肉兜"。换成一个斜面：从下巴底部（menton，y=-0.090，z=1.502）斜向上到耳垂前下方的下颌角（y=0，z=1.537）。
  - 斜面两侧随 x² 抬高，做出下颌内侧的凹陷，所以下巴底面不再是一整块平面。
  - 这个切面只作用在乳突前方（y 从 0.018 到 0.052 逐渐淡出）。淡出是淡出切削效果本身，不是把切面平移开。审查发现，平移切面会在下颌角处留下一个小缺口。
- **下颌角**：每侧加一个小椭球作骨性体积，让下颌线的后端往上转进下颌支。
- **后颈**：把后脑下部加饱满（`LEVELS` 里 1.566、1.578、1.592 三层的 y_back），再用一个从后颈斜向枕骨的切面切掉下方，这样后脑会悬在后颈之上，不再一路圆滑地连进脖子。
- **脖子上段**：收细到 0.0465 × 1.04，让下颌角在正面和侧面都能露出来。领子按新脖子重新收窄，领座加宽，和上衣的领口重叠。

**灰模**：`docs/screens/native/chen_look/head_jaw/`（head_clay.blend 和六个角度）。

**穿衣版**：`chen_look/v23/`，校验通过。前后对比图是 `chen_look/jaw_before_after.jpg`，上排 v20，下排 v23。

**还没解决**：
- 耳垂后下方还有一个很淡的软包；
- 侧面轮廓偏平，鼻子不够挺（之前按你的要求缩小过，这一轮没有动）；
- 脸整体还是光滑的人台感；
- 后脑头顶的头发像头盔，反光太均匀。

### A.10 脸部皮肤细节（2026-12-03，接 A.9）

改动都在 `look.py`：`write_masks()` 和 `skin_material()`。全部用程序生成，没有用贴图，也没有改几何。

**分区遮罩**：新增一个顶点色属性 `detail`，四个通道分别是：
- R：额头纹路区；
- G：眼下和外眼角细纹区；
- B：胡茬区，包括上唇、下巴、下颌和下巴底下；
- A：毛孔大小，鼻子和脸颊大，额头小。

胡茬和毛孔都不覆盖嘴唇。各区域的边界都是平滑过渡，不是硬切。

**材质里加了什么**：
- **凹凸**：
  - 毛孔（Voronoi 凹点，间距约 0.6 毫米）；
  - 毛孔之间的细小皮纹；
  - 很淡的额纹：间距约 8 毫米，沿长度方向时有时无；
  - 眼下细纹。
- **颜色**：
  - 毫米级的肤色斑驳；
  - 胡茬区的毛囊小点，加上一层很淡的冷色阴影（相乘叠加）；
  - 零星几颗小痣，避开眼周。
- **粗糙度**：毛孔里略粗糙一点。
- **头皮**：哑光、弱高光，不让头皮透过头发反光。

另外，头发的红色素降到 0.02。分缝小侧那一片（他的左额角）改成长发，往耳朵方向梳。

**审查**：独立审查确认材质节点的连接正确，不存在名称相同却连错插口的情况。它指出的几个问题都已经改掉：额纹太密像等高线、胡茬阴影看着像脏、有一颗痣长在眼角、胡茬区边界是硬切。

**效果**：近景能看到毛孔、皮纹和肤色变化。正常人像距离下和修改前差别不大，皮肤仍然偏光滑、偏均匀，对一个 19 岁的人来说可以接受。

**图**：`chen_look/skin_before_after.jpg`，上排 v23，中排 s5，下排近景。近景原图在 `chen_look/skin_close/`。

**还没解决**：
- 正面看，他左额角的头发下还透着粉色。原因是那里的发丝稀薄，盖在额角皮肤上，而那块皮肤在头皮遮罩之外。要和头发一起处理。
- 长发和短发之间的分界（z=1.650，y=0.03）是硬切，可能看得出发长突然变化。

### A.11 脸型轮廓和学生帽（2026-12-03，接 A.10）

**脸型更顺**（`face.py`）：Jenny 反馈"脸型不够流畅"。原因是正面轮廓在颧骨下方凹进去，到下颌角又被顶出来，再急收到下巴。改了这几处：
- `LEVELS` 里 1.606 到 1.5035 这几层的半宽改成凸的、单调收窄的曲线，从颧骨到下巴越收越快；
- 减弱侧缘的几处起伏：颧下凹陷、咬肌、下颌角；
- 把下颌角的小椭球移到轮廓线以内；
- 下颌切面的平滑范围从 0.006 加到 0.010。

**独立数值审查的结论**：
- 正面从 z=1.63 到 1.545，轮廓全程是凸的；
- 剩下两处很小的转折：z≈1.541（下颌角小椭球还稍微露出来一点）和 z≈1.531（下颌和颈部交接的转角，比原来减了一半）；
- 代价是下颌角变软，下脸偏长 V 形。如果想找回一点下颌感，应该在 z 1.54–1.535 处加一点宽度，不要恢复那几个起伏项。

Jenny 说头部"差不多了"，所以先停在这里。

**学生帽**（新文件 `cap.py`，在 `finish_character.py` 里调用；不想要帽子就加 `--no-cap`）：
- **款式**：黑呢帽箍加软帽身，平顶微拱；黑漆帽檐向下压约 22°；正面一枚铜帽徽。
- **贴合方式**：帽箍按 `face.head` 的 SDF 在一个前高后低的斜面上取半径，前沿 z=1.662，后沿 z=1.640，再加 3mm 余量，然后平滑。
- **头发**：帽子盖住的头发不生成（`look.HAIR_SKIP = cap.under`），只长出帽子下面露得出来的两侧和后面的短发。
- **绑定**：帽子的各部分建在头部坐标系里，再挂到 head 骨骼上。帽徽有它自己的放置位置，所以要用 `head.matrix_world @ ob.matrix_world`，不能直接覆盖成头部的变换；第一版就是这样把帽徽弄丢的。

**图**：`chen_look/c3/`（六个角度，校验通过），总览图是 `chen_look/cap_sheet.jpg`。

### A.12 手和站姿（2026-12-03，接 A.11）

改动在 `rig.py` 的 `pose()`，以及 `tailored.py`。

**手臂**：不再按角度一步步转，而是给手肘和手腕定目标位置（新的 `aim()` 函数），让手垂在大腿外侧、刚好避开上衣。
- 目标在前后、上下两个方向跟随肩膀的位移，左右方向用固定的绝对值。如果左右也跟着肩膀走，胯部一推，手就会扎进上衣。
- 前臂绕自身轴扭转，让拇指一侧朝前、掌心朝着大腿。
- 右臂（不承重那一侧）稍微靠前。
- 试过只沿肘关节的转轴弯曲，结果手腕够不到身体外侧，左手扎进了大腿，所以前臂还是直接对准手腕目标。这里弯曲只有约 11°，偏离关节轴的那一点看不出来。

**手指**：弯曲减轻，每根手指都按中指的弯曲轴弯曲，并往中指方向收拢。

**拇指**：
- 不再直接扳转拇指根部，否则虎口会折出皱褶；
- 改成先绕手掌长轴转向前方（对掌），再往手的方向收 30%，两节各微弯 5°、7°；
- `soften_thumb_web()` 会对拇指根部的权重做局部平滑，但审查确认那道皱褶主要来自几何上的自穿插，不是权重的问题，平滑基本没有效果。

**重心**：
- 胯部往承重腿（他的左腿）平移 0.046、侧倾 −6°；胸腔反向倾斜 3.6°；脊柱下段 2.8°。
- 胯部再多推几毫米（0.050）就会出问题：上衣跟着骨盆撞上左手，裤裆拉伸跳到 27 倍。

**版型**（`tailored.py`）：
- 上衣下摆、臀部收窄到 0.182 / 0.176；
- 裤子大腿上端半径 0.076；
- 裤裆权重的过渡带加宽。

**校验**：`chen_look/p14/validation.json` 通过。裤子可见部分最大拉伸 4.85 倍，上衣 3.5 倍（出现在左肘旁的衣身侧面）。

**图**：总览图是 `chen_look/pose_before_after.jpg`，上排是 c3，中排是 p14，下排是手的近景。

**剩余问题**：
- 拇指虎口近看还有一道小折痕，原因是几何自穿插；
- 左手指尖刚好碰到上衣下摆边缘；
- 头还没完全落到承重脚上方（头 x≈0.03，承重脚 x≈0.105）；
- 上衣下摆右前方有一个小台阶，c3 版就已经有了；
- 袖子只适用于这一个站姿。

### A.13 参数化、批量生成路人（2026-12-03，接 A.12）

**目标**：Jenny 要求把原生流程参数化，批量生成不同的路人。这一批先做展示样本，暂不放进游戏。

**怎么用**：
- 每个人是一个 JSON 设定文件，放在 `blender/native/crowd/<id>.json`，`persona.py` 负责读取。
- 不设 `NATIVE_PERSONA` 环境变量时，生成的就是原来的陈良。脸、裤子的 SDF 都经过数值核对，和改之前完全一致；上衣只有袖口被切掉的那一段有差别，看不出来。
- 批量命令：

```bash
python3 blender/native/build_crowd.py                 # 全部
python3 blender/native/build_crowd.py woman_a --from rig --jobs 2
```

- 每个人在单独的 Blender 进程里依次跑：头部、组装、绑定、穿衣、渲染、校验。两个人并行时，一个人大约 5–6 分钟。
- 输出：可编辑文件在 `assets-src/native_human/crowd/<id>.blend`（已加进 .gitignore，8 个约 370MB）；渲染图和日志在 `docs/screens/native/crowd/<id>/`；总览图是 `docs/screens/native/crowd/crowd_sheet.jpg`。

**参数**：完整列表见 `persona.py` 的 `DEFAULT`。
- **脸**：脸宽、颧骨宽、下颌宽、下半脸前突、下巴、鼻子的突出度和宽度、鼻根高度、嘴唇宽度和厚度、眼睛大小和开合、眼距、双眼皮褶、眉骨、颧部、年龄纹（法令纹、双下巴、眼袋）、左右不对称（按 seed 随机）。
- **皮肤和眼睛**：肤色、红晕、胡茬；虹膜颜色有深棕、蓝、灰、淡褐四种。
- **头发**：发型有 student、crop、shaved、parted_west、bob、bun 六种；还有发色、白发比例（按发丝随机分出白发）、眉色。
- **服装**：student、duanhe、gown、western、ao_skirt、ao_trousers 六种，定义在 `tailored.OUTFITS`；可设上衣和下装颜色、扣子样式、帽子、鞋（布鞋或皮鞋）。
- **身体**：整体身高缩放、承重腿（L 或 R）。所有人共用同一具身体（`docs/screens/native/chen_look/body_stage1.blend`），因为身体被衣服盖住，体形差别靠衣服版型来体现。

**服装细节**：
- 短褂、长衫、短袄用盘扣，长衫和短袄是斜襟（大襟）；
- 西装的 V 领在 SDF 里直接刻出来，配白衬衫和领带。审查发现，在网格上切 V 领会把大块三角面一起删掉；
- 女式长裙到小腿中部，下面露出穿袜子的小腿；
- 长衫下摆和长裙整片跟着骨盆走。在两条腿之间混合权重，会把布拧成麻花。

**站姿**：
- 承重腿设成 R 时，整个姿势沿 x 轴镜像；
- 路人承重腿那一侧的手跟着胯部一起平移，因为衣服跟着胯部移过去了；自由腿那一侧的手不动，否则会扎进衣身。陈良的手保持原样。

**8 个人**：laborer_a/b（短褂）、gown_a（长衫账房，花白头发）、gown_b（长衫青年）、western_a/b（西装，棕发和金发、蓝眼和灰眼）、woman_a（女学生）、woman_b（女工，发髻）。全部通过校验，衣服最大拉伸 ≤ 4.4 倍。

**已知不足**：
- 中国男性几个人都是同一个头部底座调出来的，看起来像兄弟；
- 女性的脸仍偏硬朗，因为底座按男性测量；
- 女工的发髻单薄；
- 西装没有真正的翻领，衬衫领是借用学生装的立领；
- 拇指虎口近看有小折痕；
- 这些都是静态展示模型，还不能进游戏：没有动画，没有减面和烘焙，袖子只适用于这一个站姿。

### A.14 原生路人进游戏（2026-12-03，接 A.13）
原生路人现在可以在游戏里看：开发模式下打开 `/?people=native#/walk`，8 个普通路人换成原生版本。老徐、两个巡捕、车夫不变，陈良也还是 MPFB 版。默认仍是原来的 MPFB 模型。

**命令**（先用 `build_crowd.py` 生成 `assets-src/native_human/crowd/<id>.blend`）：
```
python3 blender/native/build_game.py              # 8 个人依次导出并做 meshopt 压缩，约 25 分钟
python3 blender/native/build_game.py woman_a      # 只导一个
blender -b --factory-startup --python blender/native/game_check.py -- out.png a.glb b.glb   # 渲染 Idle + 一个走路周期（只能读未压缩的 GLB）
```
- 输出到 `public/models/people_native/<variant>.glb`：laborer_a→jacket_a，laborer_b→jacket_b，gown_a/b、western_a/b、woman_a/b 同名。日志在 `docs/screens/native/crowd/<id>/game.log`。
- **一次只跑一个**。两个 GPU 烘焙同时跑，每个从 2.6 分钟变成 28 分钟。

**`game_export.py` 做了什么**：
1. **减面**：每个可见部件按工作室渲染里的放松站姿取出，逐件减面。头从 120 万面减到 7200 面，全身约 2.4–2.6 万面，和 MPFB 路人相当；LOD1 是全身的 20%。长衫和裤子减面前先做 Laplacian 平滑，否则 SDF 壳上的细波纹会被减面放大成竖条纹。
2. **头发**：较长的发型（发梢离头皮 p75 > 12 mm）用发丝点云做一个 2.5 mm 体素的发壳；寸头和光头直接烘焙在头皮上。
3. **权重**：每个部件按距离取自己原模型的权重。脖子下段渐变到身体的权重。上衣袖子原来只跟着胸骨走（只适合一个姿势），现在用 `tailored` 的袖子判定，改成取手臂皮肤的权重。长衫下摆和女式长裙用 8 片两段的裙片骨骼（`skirt_k`、`skirt_k_lo`），和 MPFB 的做法一样；裙片的摆动动画来自源模型。
4. **贴图**：只烘焙一张 2048 的反照率图集，方法是把所有材质临时改成发光后烘焙。Cycles 不能用 Hair Curves 作烘焙源，所以头发、眉毛、睫毛先用几何节点转成细管。法线贴图和粗糙度试过，都去掉了：街上的距离下，毛孔和布纹只会变成摩尔纹，薄壳还会翻面。`_slot` 换色槽的底色取烘焙结果的中位数。
5. **骨骼**：摆好的姿势直接当绑定姿势（衣服本来就是按这个姿势做的）。去掉 IK 辅助骨，骨骼改用街上模型的名字（`thigh_l`、`calf_l`、`foot_l`、`ball_l`、`head`、`spine_01..03` 等），`PopulationFeet` 的脚锁可以直接用。
6. **动画**：从对应的 MPFB GLB 取 Idle、IdleB、Walk、WalkB、Run、Sit，按骨骼方向重定向。两套骨骼在各自的中性 rest 姿势下对齐，所以陈良式的站姿和胯部转动不会带进走路。骨盆位移按髋高比例缩放（例如 0.887 / 0.838），extras 里的 `walks` 速度也按同样比例缩放，接触标记不变。手指保持绑定时的放松弯曲：MPFB 的手形套上来像爪子。

**独立审查后修的问题**：
- 减面时拷贝出来的网格带着原模型的旧权重，导致袖子只跟手臂走一半、长衫膝下一半钉在骨盆上。现在先清空再重建权重。
- 长衫袖口沾了裙片权重。
- 下巴和下唇按高度混进了脖子的权重。现在脸前部全部跟头走。
- 坐姿的骨盆被髋高比例放大，woman_b（比例 1.22）会浮在车座上方约 10 cm。现在坐姿时髋关节对齐源模型。
- 黑发烘焙成了红棕色。
- `game_check.py` 在第二个模型以后渲染的是第一个人的动画。
- `build_game.py` 失败时会留下不完整的 GLB。

**游戏这边**：
- `PopulationCast.tsx`：新增 `NATIVE_PEOPLE` 和 `NATIVE_MODELS`。渲染仍走 'real' 路线，所以不会触发水墨描边。
- `ChenActor.tsx`：陈良坐车用的 Sit 动画固定读 MPFB 的 `people/jacket_a.glb`，因为原生模型的绑定姿势和陈良的骨骼不同。
- 另一个会话的 `vite.config.js` 在正式构建时会删掉 `people_native`，所以**部署版里没有原生路人**。要换成默认，需要改那里，并把 `modelUrl` 的默认值改掉。

**看过的场景**：
- 早上的人行道：走路、绕行、长衫下摆摆动，腿不穿出；
- 车上坐着的西洋乘客（Sit）；
- 店门口站着的人（IdleB，双手交握）；
- 下午 Louza 门口的人群（换色正常）。

下午人群场景 174 次绘制调用、85 万面。

**已知不足**：
- 脸在近处偏暗、偏平：没有法线贴图，皮肤只有反照率；
- UV 用的是 Smart UV，碎块多，脸的分辨率大约 500 像素；
- CAST 的 `who` 描述里有瓜皮帽、毡帽、草帽、马甲，原生路人都没有；
- 陈良本人还没导出（`chen.glb` 要 Idle、Walk、Talk，还有眼睛骨骼和下巴形变，比路人多一步）。

### A.15 原生路人设为默认，陈良保持 MPFB（2026-12-03，接 A.14）

- 八个路人默认加载 `public/models/people_native/`（`PopulationCast.tsx` 的 `NATIVE_PEOPLE`）。开发模式下用 `?people=mpfb` 可以切回 MPFB 路人。老许、锡克巡捕、巡捕和车夫仍然是 MPFB。
- `vite.config.js` 发布时不再删除 `people_native`，所以线上也能看到原生路人。
- 陈良继续用 MPFB 的 `public/models/chen.glb`。试过把原生陈良导出进游戏，加了眼睛骨骼、下巴形变和眼睑罩式眨眼，Jenny 看了说"越做越奇怪"，已撤回，不要再换。Jenny 认为 MPFB 这版陈良（高帽、金扣、灰眼睛）是目前最好的。
- **同日更正**：Jenny 看过预览后要求路人换回原来的 MPFB 模型。默认又是 MPFB 路人，原生路人只在开发模式下用 `?people=native` 才加载；`vite.config.js` 发布时重新删掉 `people_native`。原生路人的模型和导出脚本都保留在库里。
- **陈良的脸**：Jenny 选定 `docs/screens/v2/chen-face-34.png`（10 月 23 日）那一版。`blender/chen.py` 里鼻子的参数恢复到加高鼻梁（`12d73ff`）之前的值，胸口压平的修改保留。重新生成的 `chen.glb` 和 `chen_nocap.glb` 和那张图逐像素对比，脸完全一致。重新生成用：`SHEETS=0 blender --background --factory-startup --python blender/chen.py -- OUT PREV`，再用 meshopt 压缩到 `public/models/`。

### A.16 枪响后有人倒下（2026-12-03）

- Jenny 要求把齐射后倒下的人做出来，推翻了 design v2 里"不展示死者"的决定（design-v2-review M8）。三个视角都有。
- `Story.tsx`：齐射时离大门最近的 4 个路人（避开东门柱 `GATEPOST` 3.2 米以内，陈良和 Lyle 那天的陈先生都在那里）在 0.1–1.7 秒内先后倒下，其余照旧往东跑。没有倒地动画，用每个模型自己的 Idle 和 Sit 第一帧混出一个 `Lie` 姿势（膝盖、髋部微弯），根节点侧倒再转成几乎脸朝下，约 1 秒；倒地后不再更新 mixer，一动不动。不流血，镜头不动。
- 倒的方向先检查整条身体：不进警察线、不横跨路缘、不压在别的尸体上、不砸到玩家（周德生）；两边都不行就换下一个人。身体占三个碰撞圆，玩家和逃跑的人都会绕开。
- 从 Lyle 站的位置（警察线后面）只能从巡捕腿缝里隐约看见，文本就写"just make out"。
- 文本：三个视角里"This game does not show them"那句都改了。现在是一句 fiction（"people lying where they fell"）加一句 fact："About four people were killed here, on the spot, and many more were wounded."
- 改过的旁白已经用 `python3 scripts/voice_lines.py` 重新配音（新的 mp3 和 `voices.json` 一起提交）。
- 同一天按 Jenny 要求去掉了路面上的三个铸铁井盖（`street_louza.py`，近乎黑色，看上去像洞），`louza_section.glb` 重新生成并压缩，只有 `Louza_iron` 少了 180 个三角面。
- 截图在 side-session notes 的 `volley-fallen-shots/`。
- **陈良的领口**（2026-12-04）：用原生陈良的立领做法（`blender/native/cloth.py` 的 `collar`），放到 MPFB 陈良身上。上衣停在领口线，不再顺着脖子往上长（那样正面开口很宽、边缘是锯齿）。领子单独做一圈：三层，领脚往外撑 12 mm 压住上衣领口，中间贴着脖子留约 5 mm 余量，上口往里收 3 mm；正面留一道窄口，布厚 2.2 mm，细分一次。领脚一半跟胸口骨骼、一半跟脖子骨骼，转头时接缝不会裂开。`chen.py` 里的 `collar()` 原本写了但没调用，现在接回主流程。脸部和 `chen-face-34.png` 逐像素一致。
