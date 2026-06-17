#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
BM25算法实现
改进的概率检索模型，考虑词频饱和和文档长度归一化
"""

import math
from typing import List, Dict, Union
import logging

from processor.chinese_processor import ChineseProcessor


class BM25Model:
    """BM25 检索模型 —— 用倒排索引剪枝，预先缓存词频"""

    def __init__(self, k1: float = 1.5, b: float = 0.75):
        self.k1 = k1                       # 词频饱和参数
        self.b = b                         # 文档长度归一化参数

        # 文档存储
        self.documents = []                # 分词后的 list[list[str]]
        self.original_documents = []       # 原始 dict（含 title/url/...）或 str
        self.doc_lengths = []              # 每篇文档的长度
        self.avg_doc_len = 0.0

        # 索引结构
        self.inverted_index = {}           # term -> sorted list[doc_id]
        self.doc_freq = {}                 # term -> df
        self.term_freq = []                # doc_id -> {term: count}
        self.is_fitted = False

        self.chinese_processor = ChineseProcessor()
        self.logger = logging.getLogger(__name__)

    # ---------------------------------------------------------------- #
    # 索引构建
    # ---------------------------------------------------------------- #

    def build_index(self, documents: List[Union[Dict, str]]) -> None:
        """构建 BM25 索引

        :param documents: 支持两种格式
            - list[dict]：完整文档对象（含 title/url 等元数据）
            - list[str]：纯文本（兼容旧调用，会丢失元数据）
        """
        if not documents:
            raise ValueError("文档列表不能为空")

        self.logger.info(f"开始构建 BM25 索引，共 {len(documents)} 篇文档")

        self.original_documents = list(documents)
        self.documents = []
        self.doc_lengths = []
        self.term_freq = []
        self.inverted_index = {}
        self.doc_freq = {}

        # 一次性分词、统计词频、建倒排索引
        for doc_id, doc in enumerate(documents):
            content = doc.get('content', '') if isinstance(doc, dict) else doc
            try:
                words = self.chinese_processor.segment(content, filter_stopwords=True)
            except Exception as e:
                self.logger.warning(f"处理文档 {doc_id} 时出错: {e}")
                words = []

            self.documents.append(words)
            self.doc_lengths.append(len(words))

            # 词频统计 + 倒排表追加（每个词在该 doc 只追加一次）
            tf_map = {}
            for w in words:
                tf_map[w] = tf_map.get(w, 0) + 1
            self.term_freq.append(tf_map)

            for term in tf_map:
                if term not in self.inverted_index:
                    self.inverted_index[term] = []
                    self.doc_freq[term] = 0
                self.inverted_index[term].append(doc_id)
                self.doc_freq[term] += 1

        n = len(self.documents)
        self.avg_doc_len = sum(self.doc_lengths) / n if n else 0
        self.is_fitted = True
        self.logger.info(f"BM25 索引构建完成，平均文档长度: {self.avg_doc_len:.2f}")

    # ---------------------------------------------------------------- #
    # 评分
    # ---------------------------------------------------------------- #

    def _calculate_idf(self, term: str) -> float:
        """Robertson-Sparck Jones IDF"""
        df = self.doc_freq.get(term, 0)
        if df == 0:
            return 0.0
        n = len(self.documents)
        return max(math.log((n - df + 0.5) / (df + 0.5)), 0.0)

    def _bm25_score_for_doc(self, doc_id: int, query_terms: List[str]) -> float:
        """对单篇文档计算 BM25 得分，词频从缓存读"""
        score = 0.0
        tf_map = self.term_freq[doc_id]
        dl = self.doc_lengths[doc_id]
        denom_norm = self.k1 * (1 - self.b + self.b * dl / self.avg_doc_len) if self.avg_doc_len else self.k1

        for term in query_terms:
            tf = tf_map.get(term, 0)
            if tf == 0:
                continue
            idf = self._calculate_idf(term)
            score += idf * tf * (self.k1 + 1) / (tf + denom_norm)
        return score

    # ---------------------------------------------------------------- #
    # 查询
    # ---------------------------------------------------------------- #

    def search(self, query: str, top_k: int = 10) -> List[Dict]:
        """执行 BM25 查询：用倒排索引剪枝，只对候选文档算分"""
        if not self.is_fitted:
            raise ValueError("模型尚未训练，请先调用 build_index 方法")
        if not query.strip():
            return []

        try:
            # 查询词去重，避免重复查倒排
            query_terms = list(dict.fromkeys(
                self.chinese_processor.segment(query, filter_stopwords=True)
            ))
            if not query_terms:
                return []

            # 候选文档 = ⋃ inverted_index[term]
            candidates = set()
            for term in query_terms:
                candidates.update(self.inverted_index.get(term, []))

            # 评分
            scored = []
            for doc_id in candidates:
                score = self._bm25_score_for_doc(doc_id, query_terms)
                if score > 0:
                    scored.append((doc_id, score))

            scored.sort(key=lambda x: x[1], reverse=True)
            return [self._format_result(doc_id, score) for doc_id, score in scored[:top_k]]

        except Exception as e:
            self.logger.error(f"BM25 查询执行失败: {e}")
            return []

    def _format_result(self, doc_id: int, score: float) -> Dict:
        """组装返回结构。优先使用原始 dict 里的真实 title/url/source"""
        doc = self.original_documents[doc_id]
        if isinstance(doc, dict):
            content = doc.get('content', '')
            title = doc.get('title') or content[:50]
            return {
                'doc_id': doc_id,
                'score': float(score),
                'title': title,
                'content': content[:200] + ('...' if len(content) > 200 else ''),
                'url': doc.get('url', ''),
                'author': doc.get('author', ''),
                'publish_time': doc.get('publish_time', ''),
                'source': doc.get('source', ''),
            }
        # 兼容纯字符串输入
        text = doc
        return {
            'doc_id': doc_id,
            'score': float(score),
            'title': text[:50],
            'content': text[:200] + ('...' if len(text) > 200 else ''),
        }

    # ---------------------------------------------------------------- #
    # 兼容旧接口
    # ---------------------------------------------------------------- #

    def bm25_score(self, query: str, doc_id: int) -> float:
        """对外保留的单文档评分接口"""
        if not self.is_fitted or doc_id >= len(self.documents):
            return 0.0
        query_terms = list(dict.fromkeys(
            self.chinese_processor.segment(query, filter_stopwords=True)
        ))
        return self._bm25_score_for_doc(doc_id, query_terms)

    def get_inverted_index(self) -> Dict[str, List[int]]:
        return self.inverted_index

    def get_document_frequency(self) -> Dict[str, int]:
        return self.doc_freq

    def get_term_frequency(self, term: str, doc_id: int) -> int:
        if not self.is_fitted or doc_id >= len(self.documents):
            return 0
        return self.term_freq[doc_id].get(term, 0)


def test_bm25_model():
    """测试 BM25 模型"""
    test_docs = [
        {"title": "信息检索导论", "content": "信息检索是计算机科学中的重要领域"},
        {"title": "搜索引擎架构", "content": "搜索引擎使用倒排索引来提高检索效率"},
        {"title": "BM25 算法",     "content": "BM25 算法是一种常用的排序算法"},
        {"title": "机器学习应用", "content": "机器学习在信息检索中有广泛应用"},
        {"title": "深度学习与搜索","content": "深度学习技术正在改变搜索引擎的架构"},
    ]

    bm25 = BM25Model(k1=1.5, b=0.75)
    bm25.build_index(test_docs)

    query = "信息检索 算法"
    results = bm25.search(query, top_k=3)

    print(f"查询: {query}\n")
    for i, r in enumerate(results, 1):
        print(f"{i}. [{r['score']:.4f}] {r['title']}")
        print(f"   {r['content']}\n")


if __name__ == '__main__':
    test_bm25_model()
