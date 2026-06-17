#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
BM25算法实现
改进的概率检索模型，考虑词频饱和和文档长度归一化
"""

import numpy as np
import math
from typing import List, Dict, Set
import logging

from processor.chinese_processor import ChineseProcessor


class BM25Model:
    """BM25检索模型"""

    def __init__(self, k1: float = 1.5, b: float = 0.75):
        """初始化BM25模型"""
        self.k1 = k1  # 词频饱和参数
        self.b = b    # 文档长度归一化参数

        self.documents = []  # 存储分词后的文档
        self.original_documents = []  # 存储原始文档
        self.avg_doc_len = 0  # 平均文档长度
        self.doc_freq = {}  # 文档频率（DF）
        self.inverted_index = {}  # 倒排索引
        self.is_fitted = False

        # 初始化中文处理器
        self.chinese_processor = ChineseProcessor()

        # 配置日志
        self.logger = logging.getLogger(__name__)

    def preprocess_documents(self, documents: List[str]) -> List[List[str]]:
        """预处理文档：分词和清理"""
        processed_docs = []

        for i, doc in enumerate(documents):
            try:
                # 分词处理
                words = self.chinese_processor.segment(doc, filter_stopwords=True)
                processed_docs.append(words)
            except Exception as e:
                self.logger.warning(f"处理文档 {i} 时出错: {e}")
                processed_docs.append([])

        return processed_docs

    def build_index(self, documents: List[str]) -> None:
        """构建BM25索引"""
        if not documents:
            raise ValueError("文档列表不能为空")

        self.logger.info(f"开始构建BM25索引，共 {len(documents)} 篇文档")

        # 保存原始文档
        self.original_documents = documents.copy()

        # 预处理文档
        self.documents = self.preprocess_documents(documents)

        # 计算平均文档长度
        total_length = sum(len(doc) for doc in self.documents)
        self.avg_doc_len = total_length / len(self.documents) if self.documents else 0

        # 构建倒排索引和计算文档频率
        self._build_inverted_index()

        self.is_fitted = True
        self.logger.info(f"BM25索引构建完成，平均文档长度: {self.avg_doc_len:.2f}")

    def _build_inverted_index(self) -> None:
        """构建倒排索引"""
        self.inverted_index = {}
        self.doc_freq = {}

        for doc_id, doc in enumerate(self.documents):
            # 使用集合去重，每个词在文档中只计算一次
            unique_words = set(doc)

            for term in unique_words:
                if term not in self.inverted_index:
                    self.inverted_index[term] = []
                self.inverted_index[term].append(doc_id)

        # 计算文档频率
        for term in self.inverted_index:
            self.doc_freq[term] = len(self.inverted_index[term])

    def _calculate_idf(self, term: str) -> float:
        """计算IDF值"""
        if term not in self.doc_freq:
            return 0

        df = self.doc_freq[term]
        # 使用标准的IDF公式
        idf = math.log((len(self.documents) - df + 0.5) / (df + 0.5))
        return max(idf, 0)  # 确保IDF非负

    def bm25_score(self, query: str, doc_id: int) -> float:
        """计算查询和文档的BM25得分"""
        if not self.is_fitted or doc_id >= len(self.documents):
            return 0

        # 预处理查询
        query_words = self.chinese_processor.segment(query, filter_stopwords=True)

        score = 0
        doc = self.documents[doc_id]
        doc_len = len(doc)

        for term in query_words:
            if term not in self.inverted_index:
                continue

            # 计算词频
            tf = doc.count(term)
            if tf == 0:
                continue

            # 计算IDF
            idf = self._calculate_idf(term)

            # BM25公式计算
            numerator = tf * (self.k1 + 1)
            denominator = tf + self.k1 * (1 - self.b + self.b * doc_len / self.avg_doc_len)

            score += idf * numerator / denominator

        return score

    def search(self, query: str, top_k: int = 10) -> List[Dict]:
        """执行BM25查询"""
        if not self.is_fitted:
            raise ValueError("模型尚未训练，请先调用 build_index 方法")

        if not query.strip():
            return []

        try:
            # 计算所有文档的得分
            scores = []
            for doc_id in range(len(self.documents)):
                score = self.bm25_score(query, doc_id)
                if score > 0:  # 只保留有相关性的文档
                    scores.append((doc_id, score))

            # 按得分排序
            scores.sort(key=lambda x: x[1], reverse=True)

            # 返回前top_k个结果
            results = []
            for doc_id, score in scores[:top_k]:
                results.append({
                    'doc_id': doc_id,
                    'score': float(score),
                    'content': self.original_documents[doc_id][:200] + "..." if len(self.original_documents[doc_id]) > 200 else self.original_documents[doc_id],
                    'title': self.original_documents[doc_id].split('\n')[0][:50] if '\n' in self.original_documents[doc_id] else self.original_documents[doc_id][:50]
                })

            return results

        except Exception as e:
            self.logger.error(f"BM25查询执行失败: {e}")
            return []

    def get_inverted_index(self) -> Dict[str, List[int]]:
        """获取倒排索引"""
        return self.inverted_index

    def get_document_frequency(self) -> Dict[str, int]:
        """获取文档频率"""
        return self.doc_freq

    def get_term_frequency(self, term: str, doc_id: int) -> int:
        """获取指定文档中词的频率"""
        if not self.is_fitted or doc_id >= len(self.documents):
            return 0
        return self.documents[doc_id].count(term)


def test_bm25_model():
    """测试BM25模型"""
    # 测试文档
    test_docs = [
        "信息检索是计算机科学中的重要领域",
        "搜索引擎使用倒排索引来提高检索效率",
        "BM25算法是一种常用的排序算法",
        "机器学习在信息检索中有广泛应用",
        "深度学习技术正在改变搜索引擎的架构"
    ]

    # 创建BM25模型
    bm25 = BM25Model(k1=1.5, b=0.75)
    bm25.build_index(test_docs)

    # 执行查询
    query = "信息检索 算法"
    results = bm25.search(query, top_k=3)

    print(f"查询: {query}")
    print("结果:")
    for i, result in enumerate(results, 1):
        print(f"{i}. 得分: {result['score']:.4f}")
        print(f"   内容: {result['content']}")
        print()


if __name__ == '__main__':
    test_bm25_model()