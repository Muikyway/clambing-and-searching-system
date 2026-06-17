#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
倒排索引构建器
高效构建和管理文档倒排索引
"""

import json
import os
from collections import defaultdict
from typing import Dict, List, Set, Tuple
import logging

from processor.chinese_processor import ChineseProcessor


class InvertedIndexer:
    """倒排索引构建器"""

    def __init__(self):
        """初始化索引器"""
        self.inverted_index = defaultdict(list)  # 倒排索引：词项 -> [文档ID列表]
        self.documents = {}  # 文档存储：文档ID -> 文档内容
        self.doc_metadata = {}  # 文档元数据：文档ID -> 元数据
        self.word_doc_freq = defaultdict(int)  # 词项的文档频率
        self.term_freq = {}  # 词频缓存: doc_id -> {term: count}
        self.doc_length = {}  # 文档长度（分词后词数）
        self.total_docs = 0  # 总文档数

        # 初始化中文处理器
        self.chinese_processor = ChineseProcessor()

        # 配置日志
        self.logger = logging.getLogger(__name__)

    def add_document(self, doc_id: str, content: str, metadata: Dict = None) -> None:
        """添加单个文档到索引"""
        if not content or not content.strip():
            self.logger.warning(f"文档 {doc_id} 内容为空，跳过")
            return

        # 保存文档内容
        self.documents[doc_id] = content
        self.doc_metadata[doc_id] = metadata or {}

        # 分词处理
        words = self.chinese_processor.segment(content, filter_stopwords=True)
        self.doc_length[doc_id] = len(words)

        # 统计词频
        tf_in_doc = {}
        for word in words:
            tf_in_doc[word] = tf_in_doc.get(word, 0) + 1
        self.term_freq[doc_id] = tf_in_doc

        # 更新倒排索引（每个词只追加一次 doc_id）
        for word in tf_in_doc:
            self.inverted_index[word].append(doc_id)
            self.word_doc_freq[word] += 1

        self.total_docs += 1

    def add_documents(self, documents: List[Dict]) -> None:
        """批量添加文档"""
        for i, doc in enumerate(documents):
            doc_id = doc.get('id', f'doc_{i}')
            content = doc.get('content', '')
            metadata = {
                'title': doc.get('title', ''),
                'url': doc.get('url', ''),
                'author': doc.get('author', ''),
                'publish_time': doc.get('publish_time', ''),
                'source': doc.get('source', ''),
                'word_count': doc.get('word_count', 0)
            }
            self.add_document(doc_id, content, metadata)

        self.logger.info(f"成功添加 {len(documents)} 篇文档到索引")

    def build_from_json(self, json_file: str) -> None:
        """从JSON文件构建索引"""
        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                documents = json.load(f)

            if isinstance(documents, list):
                self.add_documents(documents)
            else:
                raise ValueError("JSON文件格式错误，应为文档列表")

            self.logger.info(f"从 {json_file} 成功构建索引，共 {len(documents)} 篇文档")

        except Exception as e:
            self.logger.error(f"从JSON文件构建索引失败: {e}")
            raise

    def search(self, query: str, operator: str = 'OR') -> List[Tuple[str, float]]:
        """执行布尔查询，按 TF-IDF 得分排序"""
        if not query.strip():
            return []

        # 分词查询并去重，避免同一词被算多次
        query_words = list(dict.fromkeys(
            self.chinese_processor.segment(query, filter_stopwords=True)
        ))
        if not query_words:
            return []

        # 候选文档集合
        if operator == 'AND':
            # AND：交集
            posting_lists = [
                set(self.inverted_index[w]) for w in query_words if w in self.inverted_index
            ]
            if len(posting_lists) != len(query_words):
                # 有查询词不存在于索引 → 交集为空
                return []
            candidates = set.intersection(*posting_lists) if posting_lists else set()
        else:
            # OR：并集
            candidates = set()
            for w in query_words:
                candidates.update(self.inverted_index.get(w, []))

        # 对每个候选文档算 TF-IDF
        scores = {}
        for doc_id in candidates:
            score = 0.0
            tf_map = self.term_freq.get(doc_id, {})
            for w in query_words:
                tf = tf_map.get(w, 0)
                if tf == 0:
                    continue
                score += tf * self._calculate_idf(w)
            if score > 0:
                scores[doc_id] = score

        return sorted(scores.items(), key=lambda x: x[1], reverse=True)

    def _calculate_idf(self, word: str) -> float:
        """计算词项的IDF值"""
        import math

        if word not in self.word_doc_freq or self.word_doc_freq[word] == 0:
            return 0

        df = self.word_doc_freq[word]
        idf = math.log(self.total_docs / df)
        return idf

    def _contains_all_words(self, doc_id: str, words: List[str]) -> bool:
        """检查文档是否包含所有查询词"""
        for word in words:
            if doc_id not in self.inverted_index.get(word, []):
                return False
        return True

    def get_documents_by_term(self, term: str) -> List[str]:
        """获取包含指定词项的文档列表"""
        return self.inverted_index.get(term, [])

    def get_document(self, doc_id: str) -> Dict:
        """获取指定文档的完整信息"""
        if doc_id not in self.documents:
            return None

        return {
            'id': doc_id,
            'content': self.documents[doc_id],
            'metadata': self.doc_metadata.get(doc_id, {})
        }

    def get_index_stats(self) -> Dict:
        """获取索引统计信息"""
        avg_len = sum(self.doc_length.values()) / max(self.total_docs, 1)
        return {
            'total_documents': self.total_docs,
            'vocabulary_size': len(self.inverted_index),
            'average_doc_length': avg_len
        }

    def save_index(self, filepath: str) -> None:
        """保存索引到文件"""
        try:
            index_data = {
                'inverted_index': dict(self.inverted_index),
                'documents': self.documents,
                'doc_metadata': self.doc_metadata,
                'word_doc_freq': dict(self.word_doc_freq),
                'term_freq': self.term_freq,
                'doc_length': self.doc_length,
                'total_docs': self.total_docs
            }

            dir_path = os.path.dirname(filepath)
            if dir_path:
                os.makedirs(dir_path, exist_ok=True)
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(index_data, f, ensure_ascii=False, indent=2)

            self.logger.info(f"索引已保存到 {filepath}")

        except Exception as e:
            self.logger.error(f"保存索引失败: {e}")
            raise

    def load_index(self, filepath: str) -> None:
        """从文件加载索引"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                index_data = json.load(f)

            self.inverted_index = defaultdict(list, index_data['inverted_index'])
            self.documents = index_data['documents']
            self.doc_metadata = index_data['doc_metadata']
            self.word_doc_freq = defaultdict(int, index_data['word_doc_freq'])
            self.total_docs = index_data['total_docs']

            # 向后兼容：旧索引文件没有 term_freq / doc_length，现场重算
            if 'term_freq' in index_data and 'doc_length' in index_data:
                self.term_freq = index_data['term_freq']
                self.doc_length = index_data['doc_length']
            else:
                self.logger.info("旧版索引文件缺少 term_freq/doc_length，正在重建...")
                self.term_freq = {}
                self.doc_length = {}
                for doc_id, content in self.documents.items():
                    words = self.chinese_processor.segment(content, filter_stopwords=True)
                    self.doc_length[doc_id] = len(words)
                    tf_map = {}
                    for w in words:
                        tf_map[w] = tf_map.get(w, 0) + 1
                    self.term_freq[doc_id] = tf_map

            self.logger.info(f"索引已从 {filepath} 加载，共 {self.total_docs} 篇文档")

        except Exception as e:
            self.logger.error(f"加载索引失败: {e}")
            raise

    def get_top_terms(self, top_k: int = 10) -> List[Tuple[str, int]]:
        """获取文档频率最高的词项"""
        sorted_terms = sorted(self.word_doc_freq.items(), key=lambda x: x[1], reverse=True)
        return sorted_terms[:top_k]

    def search_with_snippet(self, query: str, context_length: int = 100) -> List[Dict]:
        """搜索并返回包含上下文的片段"""
        results = self.search(query)

        formatted_results = []
        for doc_id, score in results:
            doc_info = self.get_document(doc_id)
            if doc_info:
                # 生成片段
                content = doc_info['content']
                snippet = self._generate_snippet(content, query, context_length)

                formatted_results.append({
                    'doc_id': doc_id,
                    'score': score,
                    'title': doc_info['metadata'].get('title', ''),
                    'url': doc_info['metadata'].get('url', ''),
                    'author': doc_info['metadata'].get('author', ''),
                    'publish_time': doc_info['metadata'].get('publish_time', ''),
                    'source': doc_info['metadata'].get('source', ''),
                    'snippet': snippet
                })

        return formatted_results

    def _generate_snippet(self, content: str, query: str, context_length: int) -> str:
        """生成包含查询词的文本片段"""
        # 分词查询
        query_words = self.chinese_processor.segment(query, filter_stopwords=False)

        # 查找查询词在内容中的位置
        positions = []
        for word in query_words:
            start = 0
            while True:
                pos = content.find(word, start)
                if pos == -1:
                    break
                positions.append(pos)
                start = pos + 1

        if not positions:
            # 如果没有找到查询词，返回开头部分
            return content[:context_length] + "..."

        # 选择中间的查询词位置作为片段中心
        center_pos = positions[len(positions) // 2]
        start = max(0, center_pos - context_length // 2)
        end = min(len(content), center_pos + context_length // 2)

        snippet = content[start:end]
        if start > 0:
            snippet = "..." + snippet
        if end < len(content):
            snippet = snippet + "..."

        return snippet


def test_inverted_indexer():
    """测试倒排索引器"""
    # 创建索引器
    indexer = InvertedIndexer()

    # 测试文档
    test_docs = [
        {
            'id': 'doc1',
            'title': '信息检索技术',
            'content': '信息检索是计算机科学中的重要领域，涉及文档搜索、排序和相关性评估。',
            'author': '张三',
            'source': 'test'
        },
        {
            'id': 'doc2',
            'title': '搜索引擎原理',
            'content': '搜索引擎使用倒排索引来提高检索效率，BM25算法用于结果排序。',
            'author': '李四',
            'source': 'test'
        },
        {
            'id': 'doc3',
            'title': '机器学习应用',
            'content': '机器学习在信息检索中有广泛应用，包括排序学习和查询理解。',
            'author': '王五',
            'source': 'test'
        }
    ]

    # 构建索引
    indexer.add_documents(test_docs)

    # 执行查询
    query = '信息检索'
    results = indexer.search_with_snippet(query)

    print(f"查询: {query}")
    print("结果:")
    for i, result in enumerate(results, 1):
        print(f"{i}. {result['title']} (得分: {result['score']:.4f})")
        print(f"   作者: {result['author']}")
        print(f"   片段: {result['snippet']}")
        print()

    # 显示统计信息
    stats = indexer.get_index_stats()
    print(f"索引统计: {stats}")


if __name__ == '__main__':
    test_inverted_indexer()