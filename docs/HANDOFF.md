# Whose Shanghai? 完整交接文档

写于 2026-11-28，对应 `master` 上的提交 `5c4e70e`。
仓库位置：`~/Developer/whose-shanghai`。
读法：新接手的人（或新的 AI 会话）先读第 0、2、3 节，就能开工；其余各节是参考资料。

本文档之外，还有三份专题文档：
- 纯 Blender 写实人物（陈良的新头部）：[native-human-handoff.md](native-human-handoff.md)
- 街上的路人：[people-notes.md](people-notes.md)
- 老闸捕房那段街景是怎么对照老照片建的：[louza-v2-notes.md](louza-v2-notes.md)

---

## 0. 一页速览

| | |
|---|---|
| **是什么** | 在浏览器里运行的第一人称 3D 历史叙事作品。时间地点是 1925 年 5 月 30 日、上海公共租界南京路老闸捕房门口，也就是五卅惨案那天。玩家用三种身份各过一遍同一天：人力车夫周德生、锡克巡捕 Bhag Singh、英国商人 Edward Lyle。贯穿三条线的是虚构的 19 岁大学生陈良。结尾把同一个下午留下的三份互相矛盾的"记录"放在一起，问：**Who gets to write history?** |
| **标题** | *Whose Shanghai? One City. Different Laws. Unequal Worlds.* |
| **用途** | Jenny 的个人项目，也是 Colonizations III（Prof. Bell）的期末作业。**12 月 10 日交一个能在线打开的网址。** |
| **技术** | React 19 + TypeScript + Vite 8 + React Three Fiber 9 + three r186 + drei + postprocessing + zustand。3D 资产全部用 Blender 5.2 的 Python 脚本生成（`blender/`）。 |
| **进度** | 约 70–75%。三个角色的一天都能从头玩到尾，结尾三份记录也做好了。**还没做**：部署、试玩测试、Sources 页按新流程整理、1943 年的收尾、AI 使用说明、人物脸的画风定方向、街道其余部分。 |
| **最要紧的事** | ① 推到 GitHub（目前**没有任何远程仓库**），部署到 Vercel ② 找 2–3 个人试玩 ③ 史实和图片授权核对，写 Sources 和 AI 说明 ④ 修第 10 节列的已知 bug ⑤ 画风定方向 |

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
5. **枪击要克制**：不准星、不瞄准；只有声音和镜头震动；不出现倒下的身体；之后切到 1925 年的真实照片，再列出有名有姓的死者。
6. **判断画面好坏要实际看图**，不能拿"脚本跑通了""面数够了"当标准。她对"像人偶""恐怖谷"非常敏感。
7. **有版权的参考图**（比如她给的 Alamy 图库照片）只能在本地对照，不能进仓库。
8. 她不喜欢"数字博物馆"的感觉，要的是故事和冲突。她明确砍掉过："a small curated digital archive 就不用做了"。

---

## 3. 换地方开发：迁移步骤

### 3.1 现状
- **没有配置 git remote**。所有历史只在本机的 `.git` 里：115 MB，33 个提交，分支 `master`。
- **仓库里没有超过 20 MB 的文件**，历史里也没有，可以直接推到 GitHub。
- `node_modules` 是一个指向 `node_modules.nosync` 的符号链接。这是以前放在 iCloud 时为了防止文件被清掉做的；`vite.config.js` 里也因此设了 `preserveSymlinks: true`。
- 旧副本 `~/Desktop/Projects/whose-shanghai` 已经过时，里面很多文件被 iCloud 清空了，**不要用**。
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
6. **要改的写死路径**：
   - `blender/people_ue_export.py` 第 17 行和 `docs/metahuman-setup.md`，都还指向旧的 `~/Desktop/Projects/whose-shanghai`。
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
旧的预览配置（`~/Desktop/.claude/launch.json` 里的 "whose-shanghai"）用的是 5183 端口和旧路径，已经过时。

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
| `?signs=en` | 招牌和电车牌改用英文贴图 |
| `?sun=morning` / `?sun=afternoon` | 强制太阳位置 |
| `#/face` 页：`?shade=a\|b\|c`、`?view=`、`?sweep=1`、`?cap=0` | 陈良头部测试 |

### 开发模式下的调试钩子（只在 `import.meta.env.DEV` 时存在）
- `window.__walk`：step、state、goto、look、faceChen、drawCalls、talk、hold/release、fp、chen、keys。
- `window.__story`：story、startPull、startAfternoon、go、choose、advance、beat、line。
- `window.__crowd`：下午的人群模拟。
- `window.__pop`：路人，包括 agents、footLock、probe、place。
- `window.__ws`：只在旧的俯瞰版 `#/diorama` 里有。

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
| `#/record` | `pages/Record` | **结尾** |
| `#/select` | 选身份 | 在用。可玩：C1 Lyle、C2 Zhou、C3 Bhag；锁定的占位：C4 买办、C5 越南巡捕、C6 犹太难民 |
| `#/sources` `#/essay` `#/about` `#/compare` | 内容页 | 在导航栏里，但**内容还是旧版本**，要按现在的流程更新 |
| `#/ending` | 旧结尾，内容是 1943 年的问题 | 旧版，不在导航栏，而且要"完成两个身份"才解锁，但新流程从来不会标记完成，所以它**永远锁着** |
| `#/diorama` | 旧的俯瞰版游戏 | 旧版 |
| `#/lineup` | 人物排排站 | 只在开发模式可用 |
| `#/face` | 陈良头部测试 | 开发工具，但**正式版也能打开**，部署前应该加开发模式限制 |

### 5.2 第一人称部分（`src/walk/`）
| 文件 | 作用 |
|---|---|
| `WalkPage.tsx` | 页面总控：Canvas、字幕和选项、各种覆盖层（开场、目标面板、操作说明框、新手引导、招牌翻译、Bhag 的声明、Lyle 的传单和信、下午卡片、黑场、街道变灰、Aftermath）、计时器 `later()`、开发钩子。`BEATS` 把所有剧情节点合在一起；`beatOf()` 生成随选择变化的节点。 |
| `day.ts` | 共用的 `story` 状态机，加上周德生的剧本和关键坐标 |
| `bhag.ts` / `lyle.ts` | Bhag 和 Lyle 的剧本 |
| `scene.ts` | 每帧共享的状态（`fp`、`chen`、`crowd`）、街道边界、周德生雇车那段对话 `SCRIPT` |
| `Story.tsx` | 当天的 3D 部分：推进 `story.t`，生成黄包车、Rowe 警长、陈先生、吴老板、下午 26 人的人群、门口 8 人的枪队（步枪用实例化渲染）、Bhag 的第一人称步枪、Lyle 的手杖、46 张传单、散落的帽子鞋子、门柱底座 |
| `FirstPerson.tsx` | 鼠标锁定视角加 WASD。走 2.1 m/s，按住 Shift 3.8 m/s；`lockMove` 时能看不能走；处理碰撞 |
| `ChenActor.tsx` | 陈良，加载 `/models/chen.glb`。**动画名必须是 `Idle`、`Walk`、`Talk`**；`Sit` 是从路人 `jacket_a` 借来重新映射的。眨眼用形变 `blink_L/R`，可选 `jaw`；骨骼要有 `eye_L/R`、`head`、`pelvis` |
| `Population*.tsx` | 早上街上的路人（行走的人、站着的人、4 辆黄包车），带脚部锁定 |
| `Intro.tsx` | 开场三屏（上海历史、1925 年 5 月、你是谁），配三张老照片 |
| `SignReader.tsx` | 点招牌看翻译：射线打到招牌材质，用 UV 查 `assets-src/street/signs.json` |
| `LouzaSection.tsx` | 老闸捕房那 60 米（x −32 到 28），`/models/louza_section.glb` |
| `TramCar.tsx` | 电车 |
| `Atmosphere.tsx` | 太阳、环境光、雾、调色 |
| `sound.ts` | 全部用 Web Audio 实时合成：人群嘈杂声 `murmur`、齐射 `volley`。没有音频文件 |
| `dead.ts` | 1925 年的照片、说明文字、13 位有名有姓的死者、出处 |

`src/game/World.tsx` 虽然在旧文件夹里，但**还在用**：老闸段以外的街道都是它画的占位房子。

### 5.3 旧代码
旧的俯瞰版游戏只能通过 `#/diorama`、`#/ending`、`#/lineup` 进入，包括：
- `src/game/` 下除了 World、geo、textures 以外的文件；
- `src/ui/` 下的 Hud、Dialogue、ScenarioView、Archive；
- `src/content/npcs.json`、`scenario.json`。

`content/characters.json`、`pages.json`、`artifacts.json`、`places.json`、`compare.json` 还被 Select、Landing、Essay、About、Sources、Compare 这些页面用着。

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
- 可以点"跟着某个人看"的标签，对照这个人在各份记录里的样子。
- 最后是 **Who gets to write history?**：6 张真实史料卡片，结尾一句 "This game is a record too…"，以及去玩另外两条命的链接。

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
  - 倒下的身体；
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
3. **纯 Blender 原生写实人物**（陈良）：完全不用 MPFB 或任何插件，用 SDF 软组织建模。灰模已经到第 11 版，正面比较自然了。详见 [native-human-handoff.md](native-human-handoff.md)。**等 Jenny 决定**：A 是开始做眼睛、头发、皮肤（推荐），B 是继续改灰模。服装选学生装还是长衫，也等她定。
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

1. **下午的太阳一直是早上的**：WalkPage 只调用了 `setPhase('morning')`，从来没有切到 `'afternoon'`。所以除非加 `?sun=afternoon`，下午的光照和早上一样；TramCar 里"下午停在 x=−6"的逻辑也从来不会触发。
2. **人群走到位后一直在原地走路**：`Story.tsx` 第 441 行，`else { a.mode = 'stand'; play(a, 'Idle', …) }` 被写在了 `//` 注释后面，永远不会执行。走到目标位置的人会一直放 Walk 动画（这是从代码推断的，还没实际看过）。
3. **新流程从不标记"完成"**：只有旧的 ScenarioView 会调用 `complete()`。所以 Select 页的"Filed"印章不会出现，`#/compare` 是空的，`#/ending` 永远锁着。
4. **1943 年的收尾问题**只在锁住的旧 `#/ending` 里，新的结尾 `#/record` 里没有。proposal 要求有。
5. **Sources、About、Essay、Compare 的内容还是旧版**。比如 About 里还写着"stylised diorama"。
6. **没有 AI 使用说明**（见第 1 节）。
7. `#/face` 在正式版里也能打开。
8. TramCar 停车时发出的提示在 `/walk` 页面上没有地方显示。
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
| 9 | 原生陈良：眼睛、头发、皮肤，接上身体和骨骼，导出替换 `chen.glb` | 长期 | 见 native-human-handoff |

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
| `docs/native-human-handoff.md` | 纯 Blender 写实陈良 | ✓ |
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
