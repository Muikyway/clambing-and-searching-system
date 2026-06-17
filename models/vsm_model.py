#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
向量空间模型（Vector Space Model）实现
基于TF-IDF和余弦相似度的文档检索
"""

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from typing import List, Dict, Tuple, Union
import logging

from processor.chinese_processor import ChineseProcessor


class VectorSpaceModel:
    """向量空间模型"""

    def __init__(self, max_features: int = 5000, min_df: int = 1,
                 max_df: float = 0.95, ngram_range: Tuple[int, int] = (1, 2)):
        """初始化VSM模型"""
        self.max_features = max_features
        self.min_df = min_df
        self.max_df = max_df
        self.ngram_range = ngram_range

        # 初始化向量化器和处理器
        self.vectorizer = TfidfVectorizer(
            max_features=self.max_features,
            min_df=self.min_df,
            max_df=self.max_df,
            ngram_range=self.ngram_range,
            stop_words=None  # 使用自定义停用词处理
        )

        self.chinese_processor = ChineseProcessor()
        self.doc_vectors = None
        self.documents = []            # 分词后的字符串
        self.original_documents = []   # 原始 dict（含 title/url 等）或 str
        self.is_fitted = False

        # 配置日志
        self.logger = logging.getLogger(__name__)

    def preprocess_documents(self, documents: List[str]) -> List[str]:
        """预处理文档：分词和清理"""
        processed_docs = []

        for i, doc in enumerate(documents):
            try:
                # 分词处理
                words = self.chinese_processor.segment(doc, filter_stopwords=True)
                # 重新组合为字符串（用于TF-IDF）
                processed_doc = ' '.join(words)
                processed_docs.append(processed_doc)
            except Exception as e:
                self.logger.warning(f"处理文档 {i} 时出错: {e}")
                processed_docs.append("")

        return processed_docs

    def build_index(self, documents: List[Union[Dict, str]]) -> None:
        """构建文档向量索引

        :param documents: list[dict]（推荐，含元数据）或 list[str]（纯文本，兼容旧接口）
        """
        if not documents:
            raise ValueError("文档列表不能为空")

        self.logger.info(f"开始构建索引，共 {len(documents)} 篇文档")

        # 保存原始文档（用于结果展示）
        self.original_documents = list(documents)
        doc_contents = [
            d.get('content', '') if isinstance(d, dict) else d
            for d in documents
        ]

        # 预处理
        processed_docs = self.preprocess_documents(doc_contents)
        self.documents = processed_docs

        # 构建 TF-IDF 向量
        try:
            self.doc_vectors = self.vectorizer.fit_transform(processed_docs)
            self.is_fitted = True
            self.logger.info(f"索引构建完成，词汇表大小: {len(self.vectorizer.get_feature_names_out())}")
        except Exception as e:
            self.logger.error(f"构建索引失败: {e}")
            raise

    def search(self, query: str, top_k: int = 10) -> List[Dict]:
        """执行查询"""
        if not self.is_fitted:
            raise ValueError("模型尚未训练，请先调用 build_index 方法")

        if not query.strip():
            return []

        try:
            # 预处理查询
            processed_query = self.preprocess_documents([query])[0]

            # 转换为向量
            query_vector = self.vectorizer.transform([processed_query])

            # 计算余弦相似度
            similarities = cosine_similarity(query_vector, self.doc_vectors)

            # 获取得分最高的文档
            scores = similarities[0]
            top_indices = np.argsort(scores)[::-1][:top_k]

            results = []
            for idx in top_indices:
                score = float(scores[idx])
                if score <= 0:
                    continue
                results.append(self._format_result(int(idx), score))

            return results

        except Exception as e:
            self.logger.error(f"查询执行失败: {e}")
            return []

    def _format_result(self, doc_id: int, score: float) -> Dict:
        """组装返回结构，优先使用 dict 里的真实 metadata"""
        doc = self.original_documents[doc_id]
        if isinstance(doc, dict):
            content = doc.get('content', '')
            title = doc.get('title') or content[:50]
            return {
                'doc_id': doc_id,
                'score': score,
                'title': title,
                'content': content[:200] + ('...' if len(content) > 200 else ''),
                'url': doc.get('url', ''),
                'author': doc.get('author', ''),
                'publish_time': doc.get('publish_time', ''),
                'source': doc.get('source', ''),
            }
        text = doc
        return {
            'doc_id': doc_id,
            'score': score,
            'title': text[:50],
            'content': text[:200] + ('...' if len(text) > 200 else ''),
        }

    def get_feature_names(self) -> List[str]:
        """获取词汇表"""
        if not self.is_fitted:
            return []
        return self.vectorizer.get_feature_names_out().tolist()

    def get_document_vector(self, doc_id: int) -> np.ndarray:
        """获取指定文档的向量"""
        if not self.is_fitted or doc_id >= len(self.documents):
            return None
        return self.doc_vectors[doc_id].toarray()[0]

    def get_similarity_matrix(self) -> np.ndarray:
        """获取文档间的相似度矩阵"""
        if not self.is_fitted:
            return None
        return cosine_similarity(self.doc_vectors)

