#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
信息检索系统主运行程序
集成所有组件，提供完整的检索功能
"""

import os
import sys
import json
import logging
from logging.handlers import RotatingFileHandler
import argparse
from typing import List, Dict

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from models.vsm_model import VectorSpaceModel
from models.bm25_model import BM25Model
from search.indexer import InvertedIndexer
from processor.chinese_processor import ChineseProcessor

# Dense / Hybrid 是可选依赖，未装 sentence-transformers 时降级
try:
    from models.dense_retriever import DenseRetriever
    from models.hybrid_retriever import HybridRetriever
    _DENSE_AVAILABLE = True
except ImportError:
    _DENSE_AVAILABLE = False

def setup_logging():
    """配置日志：控制台 + 滚动文件，避免日志无限膨胀"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s [%(levelname)s] %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout),
            RotatingFileHandler(
                'ir_system.log',
                maxBytes=10 * 1024 * 1024,
                backupCount=5,
                encoding='utf-8',
            ),
        ]
    )
    return logging.getLogger(__name__)

def load_documents(data_file: str = None) -> List[Dict]:
    """加载文档数据"""
    logger = logging.getLogger(__name__)
    data_file = r"D:\program\clambe\data\processed\merged_20260516_233009.json"
    if not data_file:
        # 查找最新的合并数据文件
        processed_dir = 'data/processed'
        if os.path.exists(processed_dir):
            json_files = [f for f in os.listdir(processed_dir) if f.endswith('.json')]
            if json_files:
                latest_file = sorted(json_files, key=lambda f: os.path.getmtime(os.path.join(processed_dir, f)))[-1]
                data_file = os.path.join(processed_dir, latest_file)
                logger.info(f"使用最新数据文件: {data_file}")

    if data_file and os.path.exists(data_file):
        try:
            with open(data_file, 'r', encoding='utf-8') as f:
                documents = json.load(f)
            logger.info(f"成功加载 {len(documents)} 篇文档")
            return documents
        except Exception as e:
            logger.error(f"加载数据文件失败: {e}")
            return []
    else:
        logger.warning("未找到数据文件，使用示例文档")
        return [
            {
                'title': '信息检索简介',
                'content': '信息检索是计算机科学中的重要领域，涉及文档的搜索、排序和相关性评估。现代搜索引擎使用复杂的算法来处理海量数据。',
                'author': '张三',
                'source': '示例'
            },
            {
                'title': '机器学习在检索中的应用',
                'content': '机器学习技术正在改变信息检索的方式，包括排序学习、查询理解和个性化推荐等应用。',
                'author': '李四',
                'source': '示例'
            }
        ]

def test_models(documents: List[Dict]):
    """测试所有模型"""
    logger = logging.getLogger(__name__)

    if not documents:
        logger.warning("没有文档可用于测试")
        return

    # 测试中文处理器
    logger.info("测试中文处理器...")
    processor = ChineseProcessor()
    test_text = "信息检索是计算机科学中的重要领域"
    words = processor.segment(test_text)
    logger.info(f"分词结果: {words}")

    # 测试VSM模型
    logger.info("测试VSM模型...")
    try:
        vsm = VectorSpaceModel()
        vsm.build_index(documents)

        query = "信息检索"
        vsm_results = vsm.search(query, top_k=5)
        logger.info(f"VSM查询 '{query}' 结果数: {len(vsm_results)}")

        for i, result in enumerate(vsm_results[:3], 1):
            logger.info(f"  {i}. 得分: {result['score']:.4f}, 标题: {result['title'][:30]}...")

    except Exception as e:
        logger.error(f"VSM模型测试失败: {e}")

    # 测试BM25模型
    logger.info("测试BM25模型...")
    try:
        bm25 = BM25Model()
        bm25.build_index(documents)

        bm25_results = bm25.search(query, top_k=5)
        logger.info(f"BM25查询 '{query}' 结果数: {len(bm25_results)}")

        for i, result in enumerate(bm25_results[:3], 1):
            logger.info(f"  {i}. 得分: {result['score']:.4f}, 标题: {result['title'][:30]}...")

    except Exception as e:
        logger.error(f"BM25模型测试失败: {e}")

    # 测试倒排索引
    logger.info("测试倒排索引...")
    try:
        indexer = InvertedIndexer()
        indexer.add_documents(documents)

        index_results = indexer.search_with_snippet(query)
        logger.info(f"倒排索引查询 '{query}' 结果数: {len(index_results)}")

        for i, result in enumerate(index_results[:3], 1):
            logger.info(f"  {i}. 得分: {result['score']:.4f}, 标题: {result['title'][:30]}...")

        # 显示索引统计
        stats = indexer.get_index_stats()
        logger.info(f"索引统计: {stats}")

    except Exception as e:
        logger.error(f"倒排索引测试失败: {e}")

def interactive_search(documents: List[Dict]):
    """交互式搜索"""
    logger = logging.getLogger(__name__)

    if not documents:
        logger.error("没有文档可用于搜索")
        return

    # 初始化模型
    logger.info("初始化检索模型...")

    try:
        vsm = VectorSpaceModel()
        vsm.build_index(documents)
        logger.info("VSM模型初始化完成")
    except Exception as e:
        logger.error(f"VSM模型初始化失败: {e}")
        vsm = None

    try:
        bm25 = BM25Model()
        bm25.build_index(documents)
        logger.info("BM25模型初始化完成")
    except Exception as e:
        logger.error(f"BM25模型初始化失败: {e}")
        bm25 = None

    try:
        indexer = InvertedIndexer()
        indexer.add_documents(documents)
        logger.info("倒排索引初始化完成")
    except Exception as e:
        logger.error(f"倒排索引初始化失败: {e}")
        indexer = None

    dense = None
    hybrid = None
    if _DENSE_AVAILABLE:
        try:
            dense = DenseRetriever()
            dense.build_index(documents, show_progress_bar=False)
            logger.info("Dense Retriever 初始化完成")
            if bm25 is not None:
                hybrid = HybridRetriever(bm25, dense)
                logger.info("Hybrid Retriever 初始化完成")
        except Exception as e:
            logger.warning(f"Dense/Hybrid 初始化失败（不影响其它模型）: {e}")

    # 交互式搜索循环
    print("\n" + "="*60)
    print("信息检索系统 - 交互式搜索")
    print("="*60)
    print("可用命令:")
    print("  search <query> [model] - 搜索 (model: vsm/bm25/index/dense/hybrid)")
    print("  stats - 显示统计信息")
    print("  quit/exit - 退出")
    print("="*60)

    while True:
        try:
            command = input("\nir_system> ").strip()

            if not command:
                continue

            if command.lower() in ['quit', 'exit', 'q']:
                print("再见！")
                break

            elif command.lower() == 'stats':
                print(f"\n文档总数: {len(documents)}")
                if indexer:
                    stats = indexer.get_index_stats()
                    print(f"词汇表大小: {stats['vocabulary_size']}")
                    print(f"平均文档长度: {stats['average_doc_length']:.2f}")

            elif command.lower().startswith('search '):
                parts = command.split(' ', 2)
                if len(parts) < 2:
                    print("用法: search <query> [model]")
                    continue

                query = parts[1]
                model_type = parts[2] if len(parts) > 2 else 'vsm'

                print(f"\n搜索: '{query}' (使用 {model_type.upper()})")
                print("-" * 50)

                if model_type == 'vsm' and vsm:
                    results = vsm.search(query, top_k=5)
                elif model_type == 'bm25' and bm25:
                    results = bm25.search(query, top_k=5)
                elif model_type == 'index' and indexer:
                    results = indexer.search_with_snippet(query)[:5]
                elif model_type == 'dense' and dense:
                    results = dense.search(query, top_k=5)
                elif model_type == 'hybrid' and hybrid:
                    results = hybrid.search(query, top_k=5)
                else:
                    print(f"不支持的模型类型: {model_type}")
                    continue

                if results:
                    for i, result in enumerate(results, 1):
                        print(f"{i}. [{result['score']:.4f}] {result.get('title', '无标题')}")
                        content = result.get('snippet', result.get('content', ''))
                        print(f"   {content[:100]}...")
                        print()
                else:
                    print("未找到相关结果")

            else:
                print("未知命令。可用命令: search, stats, quit")

        except KeyboardInterrupt:
            print("\n使用 'quit' 命令退出")
        except Exception as e:
            logger.error(f"命令执行错误: {e}")
            print(f"错误: {e}")

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='信息检索系统')
    parser.add_argument('--data', '-d', help='数据文件路径')
    parser.add_argument('--test', '-t', action='store_true', help='仅测试模型')
    parser.add_argument('--web', '-w', action='store_true', help='启动Web界面')
    parser.add_argument('--interactive', '-i', action='store_true', help='交互式搜索')

    args = parser.parse_args()

    # 设置日志
    logger = setup_logging()

    # 加载文档
    documents = load_documents(args.data)

    if args.test:
        # 仅测试模型
        test_models(documents)

    elif args.web:
        # 启动Web界面
        try:
            from web.app import create_app
            app = create_app()
            logger.info("启动Web界面...")
            app.run(host='127.0.0.1', port=5000, debug=True)
        except ImportError as e:
            logger.error(f"启动Web界面失败，请确保已安装Flask: {e}")
            print("请先安装Flask: pip install flask")

    elif args.interactive:
        # 交互式搜索
        interactive_search(documents)

    else:
        # 默认：测试模型
        test_models(documents)

if __name__ == '__main__':
    main()