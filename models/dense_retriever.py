#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Dense Retriever（基于 sentence-transformers / BGE 中文嵌入）

使用 BAAI/bge-small-zh-v1.5（512 维，约 100MB）做语义检索：
1. build_index 将所有 doc.content 编码成 normalized embedding 矩阵 (N, D)
2. search 将 query 编码后做内积排序（等价于余弦相似度，因为已归一化）

支持把 embedding 矩阵缓存到磁盘，避免 web 每次启动都重新编码。
"""

import os
# 国内访问 HuggingFace 不稳定，默认走 hf-mirror.com 镜像
# 用户如果已设置 HF_ENDPOINT，则尊重用户设置
os.environ.setdefault('HF_ENDPOINT', 'https://hf-mirror.com')

import logging
from typing import List, Dict, Union, Optional

import numpy as np


class DenseRetriever:
    """基于 BGE 中文嵌入的稠密检索器"""

    def __init__(self,
                 model_name: str = 'BAAI/bge-small-zh-v1.5',
                 device: str = 'cpu',
                 cache_dir: Optional[str] = None):
        self.model_name = model_name
        self.device = device
        self.cache_dir = cache_dir

        self._model = None                # 懒加载，避免 import 时拉模型
        self.original_documents = []
        self.embeddings: Optional[np.ndarray] = None  # (N, D) float32, L2 归一化
        self.is_fitted = False

        self.logger = logging.getLogger(__name__)

    # ---------------------------------------------------------------- #
    # 模型加载
    # ---------------------------------------------------------------- #

    def _load_model(self):
        if self._model is not None:
            return
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as e:
            raise ImportError(
                "缺少 sentence-transformers，请先 `pip install sentence-transformers`"
            ) from e

        self.logger.info(f"加载模型 {self.model_name}（首次会下载到 HuggingFace 缓存目录）...")
        self._model = SentenceTransformer(
            self.model_name,
            device=self.device,
            cache_folder=self.cache_dir,
        )

    # ---------------------------------------------------------------- #
    # 索引构建
    # ---------------------------------------------------------------- #

    def build_index(self,
                    documents: List[Union[Dict, str]],
                    batch_size: int = 32,
                    show_progress_bar: bool = True) -> None:
        if not documents:
            raise ValueError("文档列表不能为空")

        self._load_model()
        self.original_documents = list(documents)
        contents = [
            d.get('content', '') if isinstance(d, dict) else d
            for d in documents
        ]

        self.logger.info(f"编码 {len(contents)} 篇文档...")
        # normalize_embeddings=True -> 内积 == cosine 相似度
        self.embeddings = self._model.encode(
            contents,
            batch_size=batch_size,
            normalize_embeddings=True,
            show_progress_bar=show_progress_bar,
            convert_to_numpy=True,
        ).astype(np.float32)
        self.is_fitted = True
        self.logger.info(f"Dense 索引构建完成: shape={self.embeddings.shape}")

    # ---------------------------------------------------------------- #
    # 查询
    # ---------------------------------------------------------------- #

    def search(self, query: str, top_k: int = 10) -> List[Dict]:
        if not self.is_fitted:
            raise ValueError("模型尚未训练，请先调用 build_index")
        if not query.strip():
            return []

        self._load_model()
        q_emb = self._model.encode(
            [query],
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        ).astype(np.float32)  # (1, D)

        scores = self.embeddings @ q_emb.T          # (N, 1)
        scores = scores.squeeze(-1)                 # (N,)
        # 取 top_k：argpartition 比 argsort 快，但 N 小直接 argsort 即可
        top_idx = np.argsort(scores)[::-1][:top_k]

        results = []
        for idx in top_idx:
            score = float(scores[idx])
            if score <= 0:
                continue
            results.append(self._format_result(int(idx), score))
        return results

    def _format_result(self, doc_id: int, score: float) -> Dict:
        doc = self.original_documents[doc_id]
        if isinstance(doc, dict):
            content = doc.get('content', '')
            return {
                'doc_id': doc_id,
                'score': score,
                'title': doc.get('title') or content[:50],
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

    # ---------------------------------------------------------------- #
    # 缓存：把已经编好的 embedding 存盘 / 从盘加载
    # ---------------------------------------------------------------- #

    def save_embeddings(self, path: str) -> None:
        if not self.is_fitted:
            raise ValueError("尚未构建索引")
        dir_path = os.path.dirname(path)
        if dir_path:
            os.makedirs(dir_path, exist_ok=True)
        np.save(path, self.embeddings)
        self.logger.info(f"Embedding 已保存: {path}（shape={self.embeddings.shape}）")

    def load_embeddings(self, path: str, documents: List[Union[Dict, str]]) -> bool:
        """加载已编码好的 embedding 矩阵。documents 必须与编码时一致"""
        if not os.path.exists(path):
            return False
        emb = np.load(path)
        if emb.shape[0] != len(documents):
            self.logger.warning(
                f"Embedding 行数 ({emb.shape[0]}) 与文档数 ({len(documents)}) 不匹配，跳过缓存"
            )
            return False
        self.embeddings = emb.astype(np.float32)
        self.original_documents = list(documents)
        self.is_fitted = True
        self.logger.info(f"Embedding 已从缓存加载: {path}")
        return True


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s')

    docs = [
        {'title': '信息检索导论', 'content': '信息检索是计算机科学中的重要领域，涉及文档搜索与排序'},
        {'title': '搜索引擎架构', 'content': '搜索引擎使用倒排索引来提高检索效率，BM25 算法用于结果排序'},
        {'title': 'BM25 概率检索', 'content': 'BM25 是一种基于概率论的常用排序算法'},
        {'title': '深度学习', 'content': '神经网络在图像识别和自然语言处理中表现出色'},
    ]

    r = DenseRetriever()
    r.build_index(docs)

    for q in ['怎么用算法给文档打分', '神经网络识别图片']:
        print(f"\n=== Query: {q}")
        for r_ in r.search(q, top_k=3):
            print(f"  [{r_['score']:.4f}] {r_['title']}")
