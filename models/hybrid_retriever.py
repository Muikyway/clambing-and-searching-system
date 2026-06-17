#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Hybrid Retriever：用 Reciprocal Rank Fusion (RRF) 融合 BM25 与 Dense 的结果

RRF 不依赖原始得分，只看每个模型给出的排名 ——
对每个文档，融合得分 = Σ_i  1 / (k + rank_i)
其中 k 通常取 60（学界惯例），rank 从 1 开始计数。

优点：
- 不受不同模型得分量纲差异影响（BM25 是无界正数，cosine 是 [-1,1]）
- 实现极简，工业界经常使用
"""

from typing import List, Dict
import logging


class HybridRetriever:
    """BM25 + Dense 的 RRF 融合"""

    def __init__(self, bm25_model, dense_model, k: int = 60):
        """
        :param bm25_model: 已 build_index 的 BM25Model 实例
        :param dense_model: 已 build_index 的 DenseRetriever 实例
        :param k: RRF 平滑参数，默认 60
        """
        self.bm25 = bm25_model
        self.dense = dense_model
        self.k = k
        self.logger = logging.getLogger(__name__)

    def search(self, query: str, top_k: int = 10, candidate_k: int = 50) -> List[Dict]:
        """
        :param query: 查询字符串
        :param top_k: 返回的结果数
        :param candidate_k: 每个子模型召回的候选数（默认 50，比 top_k 大一些以保证融合空间）
        """
        if not query.strip():
            return []

        bm25_results = self.bm25.search(query, top_k=candidate_k)
        dense_results = self.dense.search(query, top_k=candidate_k)

        # RRF 累加
        fused = {}  # doc_id -> {'score': float, 'result': dict}
        for rank, r in enumerate(bm25_results, start=1):
            doc_id = r['doc_id']
            fused.setdefault(doc_id, {'score': 0.0, 'result': r, 'sources': []})
            fused[doc_id]['score'] += 1.0 / (self.k + rank)
            fused[doc_id]['sources'].append(f'bm25@{rank}')

        for rank, r in enumerate(dense_results, start=1):
            doc_id = r['doc_id']
            # 优先用 dense 的 result（dense 通常有完整 metadata 且更对齐语义）
            if doc_id not in fused:
                fused[doc_id] = {'score': 0.0, 'result': r, 'sources': []}
            fused[doc_id]['score'] += 1.0 / (self.k + rank)
            fused[doc_id]['sources'].append(f'dense@{rank}')

        # 按融合得分排序
        ordered = sorted(fused.items(), key=lambda kv: kv[1]['score'], reverse=True)

        # 组装结果
        results = []
        for doc_id, info in ordered[:top_k]:
            out = dict(info['result'])
            out['score'] = float(info['score'])
            out['hybrid_sources'] = info['sources']  # 调试用：标注命中来源
            results.append(out)
        return results


if __name__ == '__main__':
    # 简单冒烟测试需要先有 BM25 + Dense 实例
    import logging
    logging.basicConfig(level=logging.INFO)

    from models.bm25_model import BM25Model
    from models.dense_retriever import DenseRetriever

    docs = [
        {'title': '信息检索导论', 'content': '信息检索是计算机科学中的重要领域，涉及文档搜索与排序'},
        {'title': '搜索引擎架构', 'content': '搜索引擎使用倒排索引提高检索效率，BM25 用于结果排序'},
        {'title': 'BM25 概率检索', 'content': 'BM25 是一种基于概率论的常用排序算法'},
        {'title': '深度学习', 'content': '神经网络在图像识别和自然语言处理中表现出色'},
    ]

    bm25 = BM25Model()
    bm25.build_index(docs)
    dense = DenseRetriever()
    dense.build_index(docs)

    hybrid = HybridRetriever(bm25, dense)
    for q in ['排序算法', '神经网络识别图片']:
        print(f"\n=== Hybrid query: {q}")
        for r in hybrid.search(q, top_k=3):
            print(f"  [{r['score']:.4f}] {r['title']}  sources={r['hybrid_sources']}")
