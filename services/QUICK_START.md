# 快速开始指南

## 环境准备

确保已安装所需的依赖：

```bash
pip install flask jieba numpy
```

## 快速启动

### 1. 数据爬取

```bash
# 爬取所有数据源
python services/service_runner.py crawler

# 只爬取arXiv论文
python services/service_runner.py crawler --source arxiv --max 20

# 只爬取人民网新闻
python services/service_runner.py crawler --source people --max 20

# 只爬取博客园文章
python services/service_runner.py crawler --source cnblogs --max 20
```

### 2. 启动搜索系统

```bash
# 交互式搜索模式
python services/service_runner.py search --interactive

# 仅测试模型
python services/service_runner.py search --no-interactive --no-test
```

### 3. 启动Web界面

```bash
# 启动Web服务（默认端口5000）
python services/service_runner.py web

# 自定义端口和主机
python services/service_runner.py web --host 0.0.0.0 --port 8080
```

## 常用命令

| 命令 | 说明 |
|------|------|
| `python services/service_runner.py list` | 列出所有服务 |
| `python services/service_runner.py web` | 启动Web服务 |
| `python services/service_runner.py crawler` | 启动爬虫服务 |
| `python services/service_runner.py search` | 启动搜索服务 |

## 目录结构

```
services/
├── service_runner.py     # 服务运行器（主要入口）
├── config.py            # 配置文件
├── web/                 # Web界面服务
├── crawler/             # 数据爬取服务
├── search/              # 搜索服务
├── models/              # 检索模型
└── processor/           # 文本处理
```

## 配置文件说明

主要配置项（可通过环境变量覆盖）：

```bash
# Web服务配置
export IR_WEB_HOST=127.0.0.1
export IR_WEB_PORT=5000
export IR_WEB_DEBUG=True

# 爬虫配置
export IR_CRAWLER_SOURCE=all    # arxiv/people/cnblogs/all
export IR_CRAWLER_MAX=30

# 搜索配置
export IR_SEARCH_MODEL=vsm      # vsm/bm25
export IR_SEARCH_TOP_K=10
```

## 示例工作流

### 完整流程

1. **爬取数据**
   ```bash
   python services/service_runner.py crawler --max 50
   ```

2. **测试检索模型**
   ```bash
   python services/service_runner.py search --no-interactive
   ```

3. **启动Web界面**
   ```bash
   python services/service_runner.py web --port 5000
   ```

4. **访问Web界面**
   打开浏览器访问: http://127.0.0.1:5000

### 开发模式

```bash
# 启动Web服务（调试模式）
python services/service_runner.py web --host 0.0.0.0 --port 5000

# 在另一个终端启动交互式搜索
python services/service_runner.py search --interactive
```

## 故障排除

### 问题1：模块导入错误
**症状：** `ImportError: No module named 'services.xxx'`

**解决：** 确保从项目根目录运行命令
```bash
# 正确
cd /path/to/project
python services/service_runner.py web

# 错误
cd /path/to/project/services
python service_runner.py web
```

### 问题2：Flask未安装
**症状：** `ImportError: No module named 'flask'`

**解决：** 安装Flask
```bash
pip install flask
```

### 问题3：端口被占用
**症状：** `Address already in use`

**解决：** 更换端口
```bash
python services/service_runner.py web --port 8080
```

## 获取帮助

查看服务说明：
```bash
python services/service_runner.py list
```

查看详细帮助：
```bash
python services/service_runner.py --help
```