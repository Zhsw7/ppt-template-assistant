# PPT 模板助手

把一篇文章/资料，用 AI 填进**固定的精品 PPT 模板**——选模板、出大纲、按版式逐页填好，保留模板原美术、只换文字，最后导出 `.pptx`。

> 思路来自官方 pptx skill，但把「现场看懂模板」那一步**前移到开发时冻结**：每个模板配一份手写语义层，运行时本地小模型照着填即可，无需在回路里放强模型。

后端 FastAPI + 前端 Vue 3，无数据库，数据都是本地文件。可打包成单文件安装包，双击即用、系统托盘常驻。

---

## 特性

- **文章一键成稿（向导）**：贴文章 → AI 选模板 + 出大纲 + 反问补充 → 你改大纲 → AI 按版式逐页写 → 预览导出。
- **专家模式**：手动选模板的页 → AI 或手填每个字段 → 导出。
- **手工语义层**：每个模板配 `semantics.json`，写死「每个槽位该填什么、哪些字段成组并列、哪些保持原风格」，让运行时小模型不看图也能填对版式。
- **历史记录**：每次生成存档（文章 / 大纲 / 最终每页内容），可预览、下载、删除、**载回继续改**、**逐页重写**。
- **草稿自动保存**：填到一半刷新/关掉也能恢复。
- **可切换主题**：冷静极简 / 明亮创意 / 深色控制台 / 黑灰科技，运行时换肤。
- **内置 4 套模板**：学术报告、通用商务、生息演算、莱茵生命。

## 技术栈

| 层 | 选型 |
|---|---|
| 后端 | FastAPI · `python-pptx`（逐 run 替换文字、保留字体格式） |
| 前端 | Vue 3 · Vite · Element Plus · Pinia |
| AI | DeepSeek（OpenAI 兼容）；规划用推理模型、填字段用快模型，分流防截断 |
| 预览 | WPS / Office 的 COM（`pywin32`）渲染缩略图——需本机装 WPS 或 Office |
| 打包 | PyInstaller（one-dir）+ Inno Setup，托盘 `pystray` |

---

## 快速开始（开发）

需要 Python 3.10+、Node 18+。

```bash
# 1) 后端（默认 http://127.0.0.1:2002）
cd backend
pip install -r requirements.txt
python main.py

# 2) 前端（默认 http://127.0.0.1:3722）
cd frontend
npm install
npm run dev
```

首次使用在界面左下「⚙ 设置」填入 DeepSeek API Key。

> 预览缩略图依赖本机 WPS / Office；没装也能正常生成和下载 `.pptx`，只是看不到预览图。

## 使用流程

**向导模式（推荐）**

```
贴文章  →  AI 规划(选模板+大纲+反问)  →  评审/改大纲  →  生成  →  预览(可逐页重写)  →  下载
```

**专家模式**

```
模板库  →  勾选要用的页  →  AI/手动填字段  →  生成  →  预览  →  下载
```

左侧边栏常驻「新建 / 模板库 / 历史」，历史里任一条都能**载回继续编辑**或**重写某一页**。

---

## 配置 / API Key

- 运行时配置：`data-external/config/settings.yaml`（**已 gitignore，不入库**）。
- 模型分流（可改）：

  ```yaml
  active_provider: deepseek
  providers:
    deepseek:
      api_key: sk-xxxxxxxx
      model: deepseek-v4-pro          # 规划：需要推理
      write_model: deepseek-v4-flash  # 填字段：非推理快模型，便宜且不易截断
  ```

> ⚠️ 内置 key 的种子文件 `backend/data-seed/config/settings.yaml` **已被 gitignore**，不会上传。格式见同目录 `settings.example.yaml`。

## 打包分发

```bash
pip install -r requirements-build.txt          # pyinstaller / pystray / pillow
# 出安装包需 Inno Setup：winget install JRSoftware.InnoSetup

python packaging/build.py                       # 带 key 版  → output/ppt-app-setup.exe
python packaging/build.py --no-key              # 不带 key 版 → output/ppt-app-nokey-setup.exe
python packaging/build.py --no-installer        # 只出 exe（dist/ppt-app/），跳过 Inno Setup
```

- **带 key 版**：开箱即用，适合自己或信任的人。
- **不带 key 版**：发给别人，首启让对方在「设置」里填自己的 key。
- 双击后本机起服务、自动开浏览器、托盘常驻（右键退出）。首启自动从 `data-seed` 释放模板库与配置到 exe 同级 `data-external/`。

## 数据目录约定

代码与用户数据**物理分离**：

```
ppt/
├── backend/  frontend/  packaging/  tools/   ← 代码（入 git）
├── backend/data-seed/                         ← 随包种子：模板库 + 配置范例（入 git）
└── data-external/                             ← ⭐ 用户数据（NOT 入 git）
    ├── config/settings.yaml   ← API key / 模型
    ├── templates/             ← 模板库（首启从 seed 复制，可改不被覆盖）
    ├── output/  cache/  history/   ← 成品 pptx / 预览图 / 历史存档
```

- **首启**：`data-external/` 不存在 → 从 `backend/data-seed/` **逐个模板补种**（缺的补、已有的不覆盖）。
- **升级**：直接装新版即可——程序文件被覆盖，`data-external/`（含 key、历史、你改过的模板）原样保留；包里**新增的模板会自动补进库**。
- **换机器**：把 `data-external/` 整个目录拷到新机同位置即可。
- **自定义位置**：环境变量 `PPT_DATA_HOME` 覆盖默认路径。

## 新增模板

模板 = 一份 `.pptx` + 一份手写 `semantics.json`。参考 `tools/make_academic_template.py`：

1. 用 `python-pptx` 逐形状构图设计 `.pptx`（每个可填槽位放占位文字）。
2. `get_catalog(rebuild=True)` 抽字段、拿到每个 `shape_id`。
3. 按 id 手写 `semantics.json`：给每页标 `block_type/purpose/groups`、给字段标 `role/intent/style_locked`。
4. 渲染缩略图。
5. `.pptx` + `semantics.json` **同时放** `data-external/templates/<名>/` 和 `backend/data-seed/templates/<名>/`（后者随包发布）。

> 小技巧：跨页重复的页脚会被自动判为「装饰」、不当可填字段；图片占位文字以「建议放…」开头会被判为「提示」、导出时自动删除。

## 项目结构

```
backend/
├── api.py            ← FastAPI 装配 + 启动调 bootstrap（首启 seed）
├── main.py           ← dev 入口（uvicorn 热重载）
├── app_launcher.py   ← 打包入口（托盘 + 自动开浏览器）
├── settings.py       ← 路径/端口常量
├── core/
│   ├── bootstrap.py  ← 逐模板补种 + 种子配置
│   ├── catalog.py    ← 抽字段 + 合并 semantics 语义层
│   ├── ai_client.py  ← DeepSeek 调用（规划/写内容，模型分流）
│   ├── pptx_fill.py  ← 逐 run 填字 / 复制页 / 组卷导出
│   ├── render.py     ← WPS/Office COM 渲染缩略图
│   └── history.py    ← 历史 manifest（存/列/删/单页重生）
├── routers/          ← templates / generate / history / config
└── data-seed/        ← 随包模板库 + 配置范例

frontend/src/
├── api/index.js      ← 所有后端调用
├── stores/ppt.js     ← Pinia：视图路由 / 历史 / 草稿
├── theme/            ← 4 套可切换主题（CSS 变量）
└── components/       ← AppRail / HomeCreate / WizardReview / PreviewPane / ...

tools/                ← 模板生成脚本（python-pptx）
packaging/            ← build.py / ppt.spec / installer.iss / make_icon.py
```
