#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
爬虫主程序 - 统一调度三个爬虫，汇总数据
用法:
    python main.py                        # 运行全部爬虫（arxiv 默认 500 篇，其它各 20 篇）
    python main.py --source arxiv         # 只运行 arXiv
    python main.py --source people        # 只运行人民网
    python main.py --source cnblogs       # 只运行博客园
    python main.py --max 30               # 人民网/博客园上限
    python main.py --arxiv-max 1000       # arXiv 上限（每个关键词分页拉取）
"""

import argparse
import json
import os
import sys
import time
import logging

# 将 crawler 目录加入路径
sys.path.insert(0, os.path.dirname(__file__))

from arxiv_spider import ArxivSpider
from people_spider import PeopleNewsSpider
from cnblogs_spider import CnblogsSpider

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(name)s] %(levelname)s - %(message)s'
)
logger = logging.getLogger('MainRunner')

# ------------------------------------------------------------------ #
# 关键词配置（信息检索实验相关）
# ------------------------------------------------------------------ #
ARXIV_KEYWORDS = [
    "information retrieval",
    "BM25 ranking",
    "TF-IDF text classification",
    "inverted index search",
    "Chinese NLP",
    "neural information retrieval",
    "learning to rank",
    "dense retrieval",
    "text embedding search",
    "search relevance ranking",
]

# 多分类联合检索：cs.IR 信息检索 / cs.CL 计算语言学 / cs.AI 人工智能
ARXIV_CATEGORIES = ["cs.IR", "cs.CL", "cs.AI"]

CNBLOGS_KEYWORDS = [
    # IR / NLP 核心词
    "信息检索", "搜索引擎", "TF-IDF", "BM25", "倒排索引",
    "文本分类", "文本挖掘", "中文分词", "NLP", "自然语言处理",
    "Elasticsearch", "向量检索", "语义检索",
    # 放宽词：博客园首页常见技术话题，命中率更高
    "Python", "机器学习", "深度学习", "爬虫", "数据挖掘", "搜索",
]


def run_arxiv(max_articles: int) -> list[dict]:
    logger.info("=" * 50)
    logger.info(f"▶ 启动 arXiv 爬虫（官方 API，目标 {max_articles} 篇）")
    logger.info("=" * 50)
    spider = ArxivSpider()
    # 每个关键词分配的篇数（至少 20 篇，保证小总量时也能覆盖每个关键词）
    per_keyword = max(20, max_articles // len(ARXIV_KEYWORDS) + 5)
    papers = spider.search(
        keywords=ARXIV_KEYWORDS,
        max_results=per_keyword,
        category=ARXIV_CATEGORIES,
    )
    if papers:
        spider.save_json(papers, "data/raw/arxiv_papers_new.json")
    return papers


def run_people(max_articles: int) -> list[dict]:
    logger.info("=" * 50)
    logger.info("▶ 启动人民网爬虫")
    logger.info("=" * 50)
    spider = PeopleNewsSpider()
    news = spider.crawl(max_articles=max_articles)
    if news:
        spider.save_json(news, "data/raw/people_news.json")
    return news


def run_cnblogs(max_articles: int) -> list[dict]:
    logger.info("=" * 50)
    logger.info("▶ 启动博客园爬虫")
    logger.info("=" * 50)
    spider = CnblogsSpider()

    # 先抓首页大量文章，再本地按关键词过滤
    blogs = spider.crawl(keywords=None, max_articles=max_articles * 3)

    filtered = [
        b for b in blogs
        if any(kw in b['title'] + b['content'] for kw in CNBLOGS_KEYWORDS)
    ]
    logger.info(f"关键词过滤后剩余 {len(filtered)} 篇（原 {len(blogs)} 篇）")

    result = filtered[:max_articles]
    if result:
        spider.save_json(result, "data/raw/cnblogs_blogs.json")
    return result


def merge_and_save(all_data: list[dict]):
    """汇总所有来源的数据，保存为统一格式"""
    os.makedirs("data/processed", exist_ok=True)
    filepath = f"data/processed/merged_{time.strftime('%Y%m%d_%H%M%S')}.json"

    # 统一格式：确保每条文档都有 title / content / url / source 字段
    normalized = []
    for doc in all_data:
        normalized.append({
            'title':        doc.get('title', ''),
            'content':      doc.get('content') or doc.get('abstract', ''),
            'url':          doc.get('url', ''),
            'author':       doc.get('author') or ', '.join(doc.get('authors', [])),
            'publish_time': doc.get('published') or doc.get('publish_time', ''),
            'source':       doc.get('site') or doc.get('source', ''),
            'word_count':   doc.get('word_count', 0),
            'crawl_time':   doc.get('crawl_time', ''),
        })

    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(normalized, f, ensure_ascii=False, indent=2)

    logger.info(f"汇总数据已保存: {filepath}")
    return normalized, filepath


def print_summary(all_data: list[dict]):
    """打印爬取统计"""
    print("\n" + "=" * 55)
    print("  爬取统计报告")
    print("=" * 55)

    # 按来源分组统计
    from collections import defaultdict
    by_source = defaultdict(list)
    for doc in all_data:
        src = doc.get('site') or doc.get('source', '未知')
        by_source[src].append(doc)

    total_words = 0
    for src, docs in by_source.items():
        words = sum(d.get('word_count', 0) for d in docs)
        total_words += words
        print(f"  {src:<25} {len(docs):>4} 篇  {words:>8,} 字")

    print("-" * 55)
    print(f"  {'合计':<25} {len(all_data):>4} 篇  {total_words:>8,} 字")

    if all_data:
        avg = total_words / len(all_data)
        print(f"  平均每篇字数: {avg:.0f}")
    print("=" * 55)


# ------------------------------------------------------------------ #
# 入口
# ------------------------------------------------------------------ #

def main():
    parser = argparse.ArgumentParser(description='信息检索实验 - 爬虫主程序')
    parser.add_argument('--source', choices=['arxiv', 'people', 'cnblogs', 'all'],
                        default='all', help='选择爬取来源')
    parser.add_argument('--max', type=int, default=20,
                        help='人民网/博客园每个来源最多爬取篇数（默认 20）')
    parser.add_argument('--arxiv-max', type=int, default=500,
                        help='arXiv 总共爬取篇数（每个关键词分页拉取，默认 500）')
    args = parser.parse_args()

    all_data = []

    if args.source in ('all', 'arxiv'):
        data = run_arxiv(args.arxiv_max)
        all_data.extend(data)

    if args.source in ('all', 'people'):
        data = run_people(args.max)
        all_data.extend(data)

    if args.source in ('all', 'cnblogs'):
        data = run_cnblogs(args.max)
        all_data.extend(data)

    if all_data:
        normalized, filepath = merge_and_save(all_data)
        print_summary(all_data)
        print(f"\n[OK] 汇总文件: {filepath}")
    else:
        print("\n[WARNING] 未获取到任何数据，请检查网络连接或目标网站可用性")


if __name__ == '__main__':
    main()