#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ArXiv 论文爬虫 —— 使用 arXiv 官方 API
通过关键词 + 分类检索信息检索领域论文，返回统一格式的论文元数据。

用法:
    spider = ArxivSpider()
    papers = spider.search(
        keywords=["information retrieval", "BM25"],
        max_results=100,
        category=["cs.IR", "cs.CL"],
    )
    spider.save_json(papers, "data/raw/arxiv_papers.json")
"""

import json
import logging
import os
import time
import xml.etree.ElementTree as ET
from datetime import datetime
from typing import Dict, List, Optional, Union

import requests

logger = logging.getLogger(__name__)


class ArxivSpider:
    """ArXiv 论文爬虫（官方 Atom API）"""

    BASE_URL = "http://export.arxiv.org/api/query"

    def __init__(self, delay: float = 3.0):
        """
        Args:
            delay: 请求间隔（秒），arXiv 建议至少 3 秒
        """
        self.delay = delay
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": (
                "IR-Research-Experiment/1.0 "
                "(mailto:research@example.com)"
            ),
        })
        self._seen_ids: set = set()

    # ------------------------------------------------------------------ #
    # 公开 API
    # ------------------------------------------------------------------ #

    def search(
        self,
        keywords: Union[str, List[str]],
        max_results: int = 100,
        category: Optional[Union[str, List[str]]] = None,
    ) -> List[Dict]:
        """按关键词搜索 arXiv，去重并分页拉取。

        Args:
            keywords: 关键词（字符串或列表）。
            max_results: 每个关键词的最大返回数。
            category: arXiv 分类过滤，例如 ``"cs.IR"`` 或 ``["cs.IR", "cs.CL"]``。

        Returns:
            论文列表，每篇论文字段：
            paper_id, title, abstract, authors, categories,
            published, updated, url, pdf_url, source, keyword,
            word_count, crawl_time
        """
        if isinstance(keywords, str):
            keywords = [keywords]

        all_papers: List[Dict] = []

        for idx, kw in enumerate(keywords):
            logger.info("Searching arXiv: '%s' (max %d)", kw, max_results)

            query = self._build_query(kw, category)
            kw_papers = self._fetch_all(query, kw, max_results)
            all_papers.extend(kw_papers)

            # 关键词间延迟（最后一个不延迟）
            if idx < len(keywords) - 1:
                logger.debug("  sleeping %.1fs between keywords", self.delay)
                time.sleep(self.delay)

        logger.info("ArXiv search complete: %d unique papers", len(all_papers))
        return all_papers

    def save_json(self, data: List[Dict], filepath: str) -> None:
        """保存论文数据为 JSON 文件（自动创建父目录）。"""
        dirname = os.path.dirname(filepath)
        if dirname:
            os.makedirs(dirname, exist_ok=True)
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        logger.info("Saved %d papers to %s", len(data), filepath)

    # ------------------------------------------------------------------ #
    # 内部方法
    # ------------------------------------------------------------------ #

    def _build_query(
        self,
        keyword: str,
        category: Optional[Union[str, List[str]]] = None,
    ) -> str:
        """构造 arXiv API 搜索查询字符串。"""
        parts = [f'all:"{keyword}"']

        if category:
            if isinstance(category, (list, tuple)):
                cat_clauses = [f"cat:{c}" for c in category]
                parts.append(f'({" OR ".join(cat_clauses)})')
            else:
                parts.append(f"cat:{category}")

        return " AND ".join(parts)

    def _fetch_all(self, query: str, keyword: str, max_results: int) -> List[Dict]:
        """分页拉取某关键词的全部结果，含 429/503 指数退避。"""
        papers: List[Dict] = []
        batch_size = min(max_results, 100)  # arXiv 单次上限 ~100
        start = 0
        retries = 0
        max_retries = 4

        while len(papers) < max_results:
            params = {
                "search_query": query,
                "start": start,
                "max_results": batch_size,
                "sortBy": "relevance",
                "sortOrder": "descending",
            }

            try:
                resp = self.session.get(
                    self.BASE_URL, params=params, timeout=60,
                )

                # 429 / 503 → 指数退避后重试
                if resp.status_code in (429, 503):
                    retries += 1
                    if retries > max_retries:
                        logger.warning(
                            "arXiv API %d for '%s' — exceeded retries, aborting",
                            resp.status_code, keyword,
                        )
                        break
                    wait = self.delay * (2 ** retries)
                    logger.warning(
                        "arXiv API %d for '%s' — retry %d/%d after %.0fs",
                        resp.status_code, keyword, retries, max_retries, wait,
                    )
                    time.sleep(wait)
                    continue

                if resp.status_code != 200:
                    logger.warning(
                        "arXiv API status %d for '%s' (start=%d)",
                        resp.status_code, keyword, start,
                    )
                    break

                # 请求成功，重置重试计数
                retries = 0

                before = len(papers)
                new_papers = self._parse_atom(resp.text, keyword)
                papers.extend(new_papers)
                logger.info(
                    "  '%s': +%d results (total %d)",
                    keyword, len(new_papers), len(papers),
                )

                # 无更多结果
                if len(new_papers) < batch_size:
                    break

                # 本批全部与已有结果重复
                if len(papers) == before:
                    break

                start += batch_size
                time.sleep(self.delay)

            except requests.RequestException as e:
                logger.error("Request error for '%s': %s", keyword, e)
                retries += 1
                if retries > max_retries:
                    break
                time.sleep(self.delay * (2 ** retries))
            except ET.ParseError as e:
                logger.error("XML parse error for '%s': %s", keyword, e)
                break

        return papers

    def _parse_atom(self, xml_text: str, keyword: str) -> List[Dict]:
        """将 arXiv Atom XML 响应解析为论文字典列表。"""
        ns = {
            "atom": "http://www.w3.org/2005/Atom",
            "arxiv": "http://arxiv.org/schemas/atom",
        }
        root = ET.fromstring(xml_text)
        papers: List[Dict] = []
        crawl_ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        for entry in root.findall("atom:entry", ns):
            # --- 论文 ID（去重）---
            id_elem = entry.find("atom:id", ns)
            if id_elem is None:
                continue
            paper_id = id_elem.text.strip().split("/abs/")[-1]

            if paper_id in self._seen_ids:
                continue
            self._seen_ids.add(paper_id)

            # --- 标题 ---
            title_elem = entry.find("atom:title", ns)
            title = (
                title_elem.text.strip().replace("\n", " ")
                if title_elem is not None and title_elem.text
                else ""
            )

            # --- 摘要 ---
            summary_elem = entry.find("atom:summary", ns)
            abstract = (
                summary_elem.text.strip().replace("\n", " ")
                if summary_elem is not None and summary_elem.text
                else ""
            )

            # --- 作者 ---
            authors = []
            for author_elem in entry.findall("atom:author", ns):
                name_elem = author_elem.find("atom:name", ns)
                if name_elem is not None and name_elem.text:
                    authors.append(name_elem.text.strip())

            # --- 分类 ---
            categories = []
            for cat_elem in entry.findall("atom:category", ns):
                term = cat_elem.get("term")
                if term:
                    categories.append(term)

            # --- 日期 ---
            pub_elem = entry.find("atom:published", ns)
            published = pub_elem.text.strip() if pub_elem is not None else ""

            upd_elem = entry.find("atom:updated", ns)
            updated = upd_elem.text.strip() if upd_elem is not None else ""

            # --- URL ---
            abstract_url = (
                id_elem.text.strip() if id_elem is not None else ""
            )
            pdf_url = abstract_url.replace("/abs/", "/pdf/")

            # --- 字数 ---
            word_count = len(abstract.split()) if abstract else 0

            papers.append({
                "paper_id": paper_id,
                "title": title,
                "abstract": abstract,
                "authors": authors,
                "categories": categories,
                "published": published,
                "updated": updated,
                "url": abstract_url,
                "pdf_url": pdf_url,
                "source": "arxiv",
                "keyword": keyword,
                "word_count": word_count,
                "crawl_time": crawl_ts,
            })

        return papers


# ------------------------------------------------------------------ #
# 自测
# ------------------------------------------------------------------ #

if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(name)s] %(levelname)s - %(message)s",
    )

    spider = ArxivSpider()
    papers = spider.search(
        keywords=["information retrieval", "BM25 ranking"],
        max_results=5,
        category=["cs.IR", "cs.CL"],
    )

    print(f"\nCollected {len(papers)} papers:\n")
    for p in papers:
        authors = ", ".join(p["authors"][:3])
        if len(p["authors"]) > 3:
            authors += f" et al."
        print(f"  [{p['paper_id']}] {p['title'][:80]}...")
        print(f"    authors: {authors}")
        print(f"    keyword: {p['keyword']},  words: {p['word_count']}")
        print()
