# 信息服务系统 - 服务模块

本项目将信息检索系统的各个组件组织为独立的服务模块，便于管理和维护。

## 服务架构

```
services/
├── __init__.py              # 服务模块初始化
├── config.py                # 统一配置文件
├── service_runner.py        # 服务运行器
├── core/
│   └── service_manager.py   # 服务管理器
├── web/                     # Web服务
├── crawler/                 # 爬虫服务
├── search/                  # 搜索服务
├── models/                  # 模型服务
└── processor/               # 处理服务
```

## 服务说明

### 1. Web服务 (web/)
提供基于Flask的Web界面和RESTful API接口。

**主要功能：**
- 搜索界面
- 文档浏览
- API接口
- 系统统计

**启动命令：**
```bash
python services/service_runner.py web
```

### 2. 爬虫服务 (crawler/)
提供多源数据爬取和管理功能。

**主要功能：**
- arXiv论文爬取
- 人民网新闻爬取
- 博客园文章爬取
- 数据合并和格式化

**启动命令：**
```bash
python services/service_runner.py crawler --source all --max 30
```

### 3. 搜索服务 (search/)
提供信息检索核心功能。

**主要功能：**
- VSM向量空间模型
- BM25排序算法
- 倒排索引
- 交互式搜索

**启动命令：**
```bash
python services/service_runner.py search --interactive
```

### 4. 模型服务 (models/)
提供各种检索算法模型。

**包含模型：**
- VectorSpaceModel (VSM)
- BM25Model

### 5. 处理服务 (processor/)
提供文本处理功能。

**主要功能：**
- 中文分词
- 停用词过滤
- 文本预处理

## 配置管理

所有服务共享统一的配置文件 `config.py`，支持环境变量配置：

```bash
# Web服务配置
export IR_WEB_HOST=0.0.0.0
export IR_WEB_PORT=8080
export IR_WEB_DEBUG=False

# 爬虫服务配置
export IR_CRAWLER_SOURCE=arxiv
export IR_CRAWLER_MAX=50

# 搜索服务配置
export IR_SEARCH_MODEL=bm25
export IR_SEARCH_TOP_K=20
```

## 使用示例

### 启动所有服务

1. **启动爬虫服务获取数据：**
   ```bash
   python services/service_runner.py crawler
   ```

2. **启动搜索服务进行检索：**
   ```bash
   python services/service_runner.py search
   ```

3. **启动Web服务提供界面：**
   ```bash
   python services/service_runner.py web
   ```

### 编程调用

```python
from services.web import create_app
from services.crawler import run_crawler
from services.search import run_search_system

# 启动Web应用
app = create_app()
app.run()

# 运行爬虫
run_crawler()

# 运行搜索系统
run_search_system()
```

## 依赖关系

- **Web服务** 依赖 **模型服务** 和 **搜索服务**
- **搜索服务** 依赖 **模型服务** 和 **处理服务**
- **爬虫服务** 独立运行，为其他服务提供数据

## 开发指南

### 添加新服务

1. 在 `services/` 目录下创建新的服务文件夹
2. 实现服务功能
3. 创建 `__init__.py` 文件导出接口
4. 在 `service_runner.py` 中添加启动逻辑
5. 在 `config.py` 中添加配置项

### 服务接口规范

每个服务应提供以下接口：
- `start()` - 启动服务
- `stop()` - 停止服务
- `status()` - 获取服务状态（可选）

## 注意事项

1. 服务之间可能存在依赖关系，请按正确顺序启动
2. 配置文件和环境变量优先级：环境变量 > 配置文件 > 默认值
3. 日志文件位于 `services/services.log`
4. 数据文件保持原有目录结构