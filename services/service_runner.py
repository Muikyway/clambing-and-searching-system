#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
服务运行器 - 统一启动和管理所有服务
"""

import os
import sys
import argparse
import logging
from typing import List

# 添加服务模块路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.service_manager import service_manager


def setup_logging():
    """配置日志"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s [%(levelname)s] %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler('services/services.log', encoding='utf-8')
        ]
    )
    return logging.getLogger(__name__)


def start_web_service(host='127.0.0.1', port=5000, debug=True):
    """启动Web服务"""
    logger = logging.getLogger(__name__)
    try:
        from web import create_app
        app = create_app()
        logger.info(f"启动Web服务: http://{host}:{port}")
        app.run(host=host, port=port, debug=debug)
    except ImportError as e:
        logger.error(f"启动Web服务失败: {e}")
        print("请先安装Flask: pip install flask")


def start_crawler_service(source='all', max_articles=30):
    """启动爬虫服务"""
    logger = logging.getLogger(__name__)
    try:
        from crawler import run_crawler
        logger.info(f"启动爬虫服务: source={source}, max_articles={max_articles}")

        # 模拟命令行参数
        import sys
        sys.argv = ['main.py', '--source', source, '--max', str(max_articles)]
        run_crawler()
    except ImportError as e:
        logger.error(f"启动爬虫服务失败: {e}")


def start_search_service(interactive=True, test_models=True):
    """启动搜索服务"""
    logger = logging.getLogger(__name__)
    try:
        from search import run_search_system
        logger.info("启动搜索服务")

        # 模拟命令行参数
        import sys
        if interactive:
            sys.argv = ['run_ir_system.py', '--interactive']
        elif test_models:
            sys.argv = ['run_ir_system.py', '--test']
        else:
            sys.argv = ['run_ir_system.py']

        run_search_system()
    except ImportError as e:
        logger.error(f"启动搜索服务失败: {e}")


def list_services():
    """列出所有可用服务"""
    services = {
        'web': 'Web界面服务 (Flask应用)',
        'crawler': '数据爬取服务',
        'search': '信息检索服务',
        'models': '检索模型服务',
        'processor': '文本处理服务'
    }

    print("\n可用服务:")
    print("=" * 50)
    for name, description in services.items():
        print(f"  {name:<12} - {description}")
    print("=" * 50)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='信息检索系统服务管理器')
    parser.add_argument('service', nargs='?', choices=['web', 'crawler', 'search', 'all', 'list'],
                       help='要启动的服务 (默认: list)')
    parser.add_argument('--host', default='127.0.0.1', help='Web服务主机地址')
    parser.add_argument('--port', type=int, default=5000, help='Web服务端口')
    parser.add_argument('--source', default='all', help='爬虫数据源')
    parser.add_argument('--max', type=int, default=30, help='最大爬取数量')
    parser.add_argument('--no-debug', action='store_true', help='禁用调试模式')
    parser.add_argument('--no-interactive', action='store_true', help='禁用交互模式')
    parser.add_argument('--no-test', action='store_true', help='禁用模型测试')

    args = parser.parse_args()

    # 设置日志
    logger = setup_logging()

    if not args.service or args.service == 'list':
        list_services()
        return

    if args.service == 'web':
        start_web_service(args.host, args.port, not args.no_debug)
    elif args.service == 'crawler':
        start_crawler_service(args.source, args.max)
    elif args.service == 'search':
        start_search_service(not args.no_interactive, not args.no_test)
    elif args.service == 'all':
        logger.info("启动所有服务...")
        # 注意: 由于服务可能冲突，这里仅作为示例
        print("注意: 同时启动所有服务可能需要额外的配置")
        print("建议分别启动各个服务")


if __name__ == '__main__':
    main()