# 换成 MetaHuman 脸：需要你做的几步

为什么：MetaHuman 是很多大作做人脸的方法。它基于真人扫描，有几十种不同种族、年龄的预设可以混合，皮肤、眼睛、眉毛的质量远高于 MakeHuman。
2025 年 6 月起（Unreal 5.6+），MetaHuman 归入标准 Unreal EULA：年收入 100 万美元以下免费，可以用在其他引擎和软件里。

做法：只换头。
- 把 MetaHuman 的头（脸、眼、眉、睫毛，低 LOD）接到我们现有的身体上。
- 衣服、动作、走路（另一个 session 在做）、碰撞都不变。
- 领子盖住接缝，身体和手的肤色按脸的贴图重新调。

## 0. 先腾出磁盘（必须）

- **空间：** 现在系统盘只剩约 13 GB。Unreal 加 MetaHuman 至少要留出约 100 GB：安装约 40–60 GB，过程中还有临时文件。
- **iCloud：** 磁盘太满时，iCloud "优化 Mac 储存空间"会把桌面上的项目文件清成云端占位（`dataless`），Blender 读到的就是空文件。今天已经因此坏过两次构建。建议任选其一：
  - 把项目移出 iCloud 桌面，比如移到 `~/Projects/whose-shanghai`，移动后告诉我新路径；
  - 或者在 系统设置 › Apple ID › iCloud › iCloud 云盘 里关掉"优化 Mac 储存空间"，同时腾出空间。

## 1. 安装 Unreal Engine（约 1–2 小时，主要是下载）

1. 下载并安装 Epic Games Launcher：<https://store.epicgames.com/download>。用你的 Epic 账号登录，MetaHuman 的自动绑骨需要联网登录。
2. Launcher 里依次点 Unreal Engine › 库 › "+"，选最新的 5.x（5.6 或以上）。
3. 点"选项"，只保留 **Core Components**，其余（Starter Content、Templates and Feature Packs、Android、iOS、Linux、Editor symbols for debugging）都不勾。

## 2. 建项目、开插件

1. 打开 Unreal，新建 **Games › Blank**，不要 Starter Content。项目名随意，比如 `crowd_heads`，放在桌面以外。
2. 打开 Edit › Plugins，搜 **MetaHuman**，勾上 MetaHuman Creator 和 MetaHuman Core Tech，然后重启编辑器。
3. Edit › Plugins 里确认 **Python Editor Script Plugin** 已启用（一般默认开着）。

## 3. 做 13 张脸（每张 5–10 分钟）

在内容浏览器里右键 › MetaHuman › **MetaHuman Character**。**资产名必须和下表的 id 一样**，导出脚本靠名字对应。

打开后：
- **Presets：** 选 2–3 个接近的预设混合，然后微调，不要拉成夸张脸。
- **Skin：** 按表里写的调肤色和年龄感。
- **Hair：** 选很短的平头或光头即可；帽子、头发壳由我们这边做。锡克巡捕选一个满脸胡须（full beard）。
- **Auto-Rig：** 点 Auto-Rig（Joints and Blendshapes），需要联网。
- **Assemble：** 选 **Optimized / Medium**，贴图 2k 就够。

| id | 谁（全部是虚构的合成人物） | 建议 |
|---|---|---|
| jacket_a | 车夫/苦力，30 岁上下，中国男性 | 偏瘦，颧骨明显，晒黑，平头 |
| jacket_b | 店伙计，45 岁，中国男性 | 圆脸，和气，皮肤略黄 |
| gown_a | 店员，55 岁，中国男性 | 瘦长脸，眼袋，略严肃 |
| gown_b | 学生，20 岁，中国男性 | 清秀，略书生气 |
| western_a | 英国侨民，30 岁 | 窄脸，晒红的白皮肤 |
| western_b | 西方商人，55 岁 | 发福，红润，双下巴 |
| woman_a | 女学生，18 岁，中国女性 | 素颜，自然 |
| woman_b | 中年妇女，45 岁，中国女性 | 圆脸，朴素 |
| puller_a | 人力车夫，35 岁，中国男性 | 风吹日晒、瘦、皮肤粗糙 |
| puller_b | 人力车夫，25 岁，中国男性 | 年轻、晒黑 |
| xu | 老徐（小贩），65 岁，中国男性 | 皱纹深、和善，见 npcs.json N1 |
| sikh | 锡克巡捕，40 岁，旁遮普男性 | 浓眉，满脸胡须，端正 |
| constable | 华捕，30 岁，中国男性 | 方脸，精神 |

不要做成任何族群的刻板印象：每张脸都是一个普通人。

## 4. 导出（一次搞定）

在 Unreal 里点 Tools › **Execute Python Script…**，选
`~/Desktop/Projects/whose-shanghai/blender/people_ue_export.py`。

它会把每个人的脸、眼、牙、眉毛和睫毛网格，连同贴图，一起导出到 `assets-src/metahuman/<id>/`，并写一份 `manifest.json`。
跑完后告诉我。如果 Output Log 里出现红字，把它复制给我。

## 5. 我这边接着做

`blender/people_metahead.py` 会依次做这些：
1. 导入每张脸，取约 8–12k 三角面的低 LOD。
2. 按眼睛和下巴的位置对齐、缩放到现有身体上，蒙皮到 head/neck 和眼睛骨骼。
3. 把脸、眼、眉的贴图合进单材质图集（仍然是一人一次 draw call）。
4. 身体和手的肤色对齐到脸。
5. 保留眨眼。
6. 在游戏里截 1.5 m 和 6 m 的对比给你看。
