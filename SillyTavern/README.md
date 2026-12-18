# 幻想乡浮生 · 夜樱绘卷｜SillyTavern 0.2.0 先行版

[下载 Fusheng-ST-0.2.0.zip](https://github.com/644-L/share-tavern-card/releases/download/st-v0.2.0/Fusheng-ST-0.2.0.zip) · [项目首页与创作声明](https://github.com/644-L/share-tavern-card#免责声明与创作说明) · [东方知识库](https://github.com/644-L/touhou-gensokyo--kb)

非官方东方同人，免费交流，大量使用 AI 制作。改编来源、美术与许可边界见[署名和说明](https://github.com/644-L/share-tavern-card/tree/main/NightSakura#署名和边界)及卡内作者说明。只安装你信任的扩展，JavaScript 扩展可以访问酒馆页面。压缩包包含 Preact 10.26.9 及其许可。

## 第一次玩

1. 下载上面的 ZIP，解压到空文件夹。请选发布附件，GitHub 自动生成的 Source code 是源码。
2. 关闭 ST。将包内的 `extensions/fusheng-night` 整个文件夹复制到 ST 的当前用户扩展目录。默认应能找到 `SillyTavern/data/default-user/extensions/fusheng-night/manifest.json`。多用户或自定义数据目录请换成实际路径。保留文件夹名。
3. 启动 ST，在角色管理中导入 `characters/幻想乡浮生·夜樱长卷 ST.png`。打开角色，允许本卡正则以显示立绘和对白。**已经安装 ST 0.1.0 的玩家只需替换扩展，保留原卡和聊天。**
4. 输入框上方看到「浮生录」和模式菜单就能开始。用开场的左右箭头挑选 20 种开局之一。需要配置模型时点「返回酒馆」。建议先用默认聊天补全预设和 32K 上下文。

**费用与隐私**　每轮通常有一次正文请求和一次后台结算请求。默认使用同一个连接。后台会把本轮输入、正文、角色状态和相关规则发给所选的模型服务。可在 ST 连接管理器保存另一个配置，并在输入框上方选择它。连接支持流式时可以勾选「流式」。遇到「补结算」时先检查连接，点一次只重试待处理的一轮，也会产生模型用量。

## 读正文还是看地图

- 夜樱绘卷默认展开地点、人物和正文。点小地图查看旅图，点人物查看关系，右栏还能查看行囊和手记。图上距离不代表可以直接通行。快捷行动只追加到草稿。
- 夜樱长卷保留酒馆导航和楼层插图。原生模式恢复酒馆布局，保留控制条、角色正则与状态更新。右上角「返回酒馆」直接回到原生模式。设置保存在当前浏览器。
- 窄屏点「此地」「人物」开抽屉，点外面关闭。角色、修行、家宅和势力等完整页面从「浮生录」进入。

## 常见问题

**只有正文，看不到地图或世界书？** 检查扩展目录有没有套两层，确认已启用扩展并强制刷新。523 条世界书随扩展的 `book.mjs` 加载，其中 511 条启用，保留 12 条原关闭项。它们不会出现在 ST 原生世界书编辑器。无需单独安装酒馆助手、提示词模板或 MVU 更新脚本，避免重复注入。

**原来的插件还在工作吗？** 绘卷会收起 RPG Companion 的部分浮窗。隐藏界面不会停掉插件自己的提示注入和请求。Siren 播放器可用顶部「♫」展开。遇到冲突可先在干净配置中对照，反馈时请勿附上密钥、聊天记录或存档。

**怎样停用？** 先切换其他角色并关闭 ST，移走扩展目录后重启。此包不含存档，不提供 DSH-T 存档转换。请保留原聊天。

## 测试范围

基于通用稿 0.16.17，适用于单角色聊天。0.2.0 在 ST 1.19.0 验证了 20 个开场的状态及 523 条条目渲染，模拟测试覆盖三种布局、全屏、390 像素窄屏、九页面板、流式请求、行囊写回、重抽切回、补结算和换卡卸载。截图来自隔离测试环境。

另测了酒馆助手 4.11.3、提示词模板 1.17.9、RPG Companion 3.7.4 与 Siren 2.3.1 同时加载。浮生回归通过，RPG Companion 仍有 JSON 解析和 `updateMessageBlock is not defined` 报错。尚未验证手机真机、千轮长档或全部玩法。模型可能记错账或漏掉物品。

![桌面三栏](gallery/spread.png)

<details><summary>查看窄屏行囊</summary>

![窄屏行囊](gallery/phone.png)

</details>

## 从源码构建

在本目录运行，需要 Python 3.12、Pillow、Node.js 24 和 npm。构建直接读取同仓库的 NightSakura 源稿和图包，不读本机聊天。请使用全新的输出目录。

```powershell
npm install --prefix out --ignore-scripts --no-audit --no-fund preact@10.26.9
python -B -X utf8 build.py out/pack out/node_modules/preact
node verify.mjs out/pack
```

可选的浏览器回归需要 Edge、Python Playwright、已安装依赖的 ST。将环境变量 `ST_ROOT` 设为 ST 程序目录，运行 `python -B -X utf8 smoke.py stream`。它会在 out 中建立新的测试数据目录，使用模拟模型回复。附加 `plugins rpg` 会从默认用户扩展目录复制上述四个插件到测试目录，供兼容性验证。测试目录不要分享。
