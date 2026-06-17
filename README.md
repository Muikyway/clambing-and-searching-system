# 信息检索系统 — 实验二

完整的信息检索系统，涵盖数据采集、中文文本处理、多种检索模型（VSM / BM25 / 倒排索引 / Dense / Hybrid）及 Web 搜索界面，支持中英文混合文档。

## 项目结构

```
clambe/
├── crawler/                    # 爬虫模块
├── processor/                  # 文本处理 (jieba 分词 / 停用词 / TF-IDF)
├── models/                     # 检索模型 (VSM / BM25 / Dense / Hybrid)
├── search/                     # 倒排索引 / 片段生成
├── evaluation/                 # 评价模块
├── web/                        # Flask Web 界面
│   ├── app.py
│   ├── templates/
│   └── static/
├── data/
│   ├── raw/                    # 原始爬取数据
│   ├── processed/              # 合并后的 JSON 数据集
│   └── index/                  # 索引 / Embedding 缓存
├── main.py                     # 爬虫入口
├── run_ir_system.py            # 检索系统入口
└── requirements.txt
```

## 环境准备

### 1. 激活虚拟环境

项目已自带 `ir_system_env/` 虚拟环境，根据你的终端选择对应命令：

**Git Bash / MSYS2：**
```bash
source ir_system_env/Scripts/activate
```

**Windows CMD：**
```cmd
ir_system_env\Scripts\activate
```

**Windows PowerShell：**
```powershell
.\ir_system_env\Scripts\Activate.ps1
```

激活成功后，命令行前会显示 `(ir_system_env)` 标识。

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 验证环境

```bash
python -c "import jieba, flask, sklearn, numpy; print('环境就绪')"
```

> `sentence-transformers`（Dense/Hybrid 模型依赖）首次运行时会下载 BGE 中文模型（约 100 MB）。不需要 Dense/Hybrid 检索可跳过，其余模型不受影响。

## 启动 Web 界面

```bash
python run_ir_system.py --web
```

启动后浏览器访问 **http://127.0.0.1:5000**，功能包括：

- 多模型搜索切换（VSM / BM25 / 倒排索引 / Dense / Hybrid）
- 文档详情页
- 人工评价标注页面（`/evaluate`）
- 评价报告（`/evaluation/report`）

> 端口 5000 被占用时，可编辑 `run_ir_system.py` 第 300 行 `app.run(host='127.0.0.1', port=5000, debug=True)` 改为其他端口。

## 其他启动方式

### 测试模式

```bash
python run_ir_system.py --test
```

初始化所有模型并执行示例查询，验证各模块是否正常。

### 交互式搜索

```bash
python run_ir_system.py --interactive
```

支持命令：
```
ir_system> search 信息检索 vsm
ir_system> search machine learning bm25
ir_system> search 神经网络 dense
ir_system> search 深度学习 hybrid
ir_system> stats
ir_system> quit
```

## 检索模型

| 模型 | 原理 | 特点 |
|------|------|------|
| **VSM** | TF-IDF + 余弦相似度 | 通用检索，中英文均可 |
| **BM25** | 概率模型，词频饱和 + 长度归一化 | 英文精度高 |
| **倒排索引** | 布尔检索 + 片段生成 | 精确匹配，响应快 |
| **Dense** | BGE-small-zh 双塔语义编码 | 语义匹配，同义词泛化 |
| **Hybrid** | BM25 + Dense RRF 融合 | 兼顾关键词与语义 |

## API 接口

```
GET /api/search?q=信息检索&model=vsm&limit=10
GET /api/stats
GET /api/evaluate/search?q=...&model=...
POST /api/evaluate/submit
GET /api/evaluation/report
```

## 爬取数据（可选）

```bash
python main.py                  # 全量爬取
python main.py --source arxiv   # 仅某个来源
python main.py --max 30         # 控制数量
```

## 常见问题

**Q: 端口被占用？** 编辑 `run_ir_system.py` 第 300 行，将 `port=5000` 改为其他端口号。

**Q: 搜索无结果？** 检查 `data/processed/` 目录下是否有 JSON 数据文件。

**Q: 虚拟环境无法激活（PowerShell）？** 以管理员身份运行 `Set-ExecutionPolicy RemoteSigned`，然后重新激活。
