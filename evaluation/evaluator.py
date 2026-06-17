#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
人工评价模块 - 检索结果准确率评价
支持相关度标注、P@K、AP、MAP、NDCG 等指标计算
"""

import json
import os
import math
from datetime import datetime
from typing import List, Dict, Tuple, Optional


class RelevanceEvaluator:
    """检索结果人工评价器"""

    def __init__(self, data_dir: str = "data/evaluations"):
        self.data_dir = data_dir
        os.makedirs(self.data_dir, exist_ok=True)

    def save_judgments(self, query: str, model_type: str, results: List[Dict],
                       judgments: List[int]) -> str:
        """保存一次查询的人工评价

        Args:
            query: 查询字符串
            model_type: 使用的检索模型 (vsm/bm25/index)
            results: 检索结果列表
            judgments: 相关性标注列表，1=相关，0=不相关，与 results 一一对应

        Returns:
            保存的文件路径
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"eval_{timestamp}.json"
        filepath = os.path.join(self.data_dir, filename)

        # 只保存用于评价的关键字段
        records = []
        for i, (r, j) in enumerate(zip(results, judgments)):
            records.append({
                "rank": i + 1,
                "doc_id": r.get("doc_id", r.get("id", i)),
                "title": r.get("title", ""),
                "url": r.get("url", ""),
                "score": r.get("score", 0),
                "relevant": bool(j)
            })

        data = {
            "query": query,
            "model_type": model_type,
            "timestamp": datetime.now().isoformat(),
            "total_results": len(results),
            "relevant_count": sum(judgments),
            "records": records
        }

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        return filepath

    def load_all_evaluations(self) -> List[Dict]:
        """加载所有历史评价数据"""
        evaluations = []
        if not os.path.exists(self.data_dir):
            return evaluations

        for filename in sorted(os.listdir(self.data_dir)):
            if filename.endswith(".json"):
                filepath = os.path.join(self.data_dir, filename)
                try:
                    with open(filepath, "r", encoding="utf-8") as f:
                        evaluations.append(json.load(f))
                except Exception:
                    continue

        return evaluations

    def calculate_precision_at_k(self, judgments: List[int], k: int) -> float:
        """计算 P@K (前K个结果的准确率)"""
        if k <= 0 or not judgments:
            return 0.0
        top_k = judgments[:k]
        return sum(top_k) / len(top_k) if top_k else 0.0

    def calculate_average_precision(self, judgments: List[int]) -> float:
        """计算 Average Precision (AP)

        AP = (所有相关文档位置上的准确率之和) / (相关文档总数)
        """
        if not judgments or sum(judgments) == 0:
            return 0.0

        precision_sum = 0.0
        relevant_seen = 0

        for i, j in enumerate(judgments):
            if j == 1:
                relevant_seen += 1
                precision_at_i = relevant_seen / (i + 1)
                precision_sum += precision_at_i

        return precision_sum / sum(judgments)

    def calculate_recall(self, judgments: List[int], total_relevant: int) -> float:
        """计算 Recall (召回率)"""
        if total_relevant <= 0:
            return 0.0
        return sum(judgments) / total_relevant

    def calculate_ndcg(self, judgments: List[int], k: int = None) -> float:
        """计算 NDCG@K

        使用二值相关度 (0/1)，DCG = Σ (2^rel_i - 1) / log2(i+2)
        """
        if not judgments:
            return 0.0

        if k is not None:
            judgments = judgments[:k]

        dcg = 0.0
        for i, rel in enumerate(judgments):
            gain = 2 ** rel - 1  # 二值: rel=1 → gain=1, rel=0 → gain=0
            dcg += gain / math.log2(i + 2)  # i+2 因为 i 从 0 开始

        # IDCG: 理想排序（所有相关文档排在前面）
        ideal = sorted(judgments, reverse=True)
        idcg = 0.0
        for i, rel in enumerate(ideal):
            gain = 2 ** rel - 1
            idcg += gain / math.log2(i + 2)

        return dcg / idcg if idcg > 0 else 0.0

    def evaluate_query(self, results: List[Dict],
                       judgments: List[int],
                       total_relevant: Optional[int] = None) -> Dict:
        """计算单次查询的全部评价指标

        Returns:
            包含 P@1/3/5/10、AP、NDCG、Recall 的字典
        """
        if total_relevant is None:
            total_relevant = sum(judgments)

        metrics = {
            "total_results": len(results),
            "relevant_found": sum(judgments),
            "total_relevant": total_relevant,
            "P@1": round(self.calculate_precision_at_k(judgments, 1), 4),
            "P@3": round(self.calculate_precision_at_k(judgments, 3), 4),
            "P@5": round(self.calculate_precision_at_k(judgments, 5), 4),
            "P@10": round(self.calculate_precision_at_k(judgments, 10), 4),
            "P@20": round(self.calculate_precision_at_k(judgments, 20), 4),
            "AP": round(self.calculate_average_precision(judgments), 4),
            "NDCG@10": round(self.calculate_ndcg(judgments, 10), 4),
            "Recall": round(self.calculate_recall(judgments, total_relevant), 4),
        }

        return metrics

    def generate_report(self) -> Dict:
        """生成综合评价报告

        汇总所有历史评价，按模型类型和查询分别统计
        """
        evaluations = self.load_all_evaluations()

        if not evaluations:
            return {
                "total_queries": 0,
                "message": "暂无评价数据，请先进行检索结果评价"
            }

        # 按模型类型分组
        by_model = {}
        for ev in evaluations:
            model = ev.get("model_type", "unknown")
            if model not in by_model:
                by_model[model] = []

            judgments = [1 if r["relevant"] else 0 for r in ev["records"]]
            metrics = self.evaluate_query(ev["records"], judgments)
            metrics["query"] = ev["query"]
            metrics["timestamp"] = ev["timestamp"]
            by_model[model].append(metrics)

        # 计算每个模型的 MAP 和平均指标
        report = {
            "total_queries": len(evaluations),
            "generated_at": datetime.now().isoformat(),
            "models": {}
        }

        model_names = {
            "vsm": "向量空间模型 (VSM)",
            "bm25": "BM25 算法",
            "index": "倒排索引"
        }

        for model, metrics_list in by_model.items():
            if not metrics_list:
                continue

            n = len(metrics_list)
            avg_metrics = {
                "query_count": n,
                "queries": metrics_list,
                "MAP": round(sum(m["AP"] for m in metrics_list) / n, 4),
                "Mean_P@5": round(sum(m["P@5"] for m in metrics_list) / n, 4),
                "Mean_P@10": round(sum(m["P@10"] for m in metrics_list) / n, 4),
                "Mean_NDCG@10": round(sum(m["NDCG@10"] for m in metrics_list) / n, 4),
                "Mean_Recall": round(sum(m["Recall"] for m in metrics_list) / n, 4),
            }

            report["models"][model] = {
                "name": model_names.get(model, model),
                "metrics": avg_metrics
            }

        # 全局平均值
        all_ap = [m["AP"] for v in by_model.values() for m in v]
        all_p5 = [m["P@5"] for v in by_model.values() for m in v]
        report["overall"] = {
            "MAP": round(sum(all_ap) / len(all_ap), 4) if all_ap else 0,
            "Mean_P@5": round(sum(all_p5) / len(all_p5), 4) if all_p5 else 0,
        }

        return report

    def clear_evaluations(self) -> int:
        """清空所有评价数据，返回删除的数量"""
        count = 0
        if os.path.exists(self.data_dir):
            for filename in os.listdir(self.data_dir):
                if filename.endswith(".json"):
                    os.remove(os.path.join(self.data_dir, filename))
                    count += 1
        return count


def test_evaluator():
    """测试评价模块"""
    evaluator = RelevanceEvaluator()

    # 模拟检索结果和人工标注
    results = [
        {"doc_id": 0, "title": "信息检索基础", "url": "http://a.com/1", "score": 0.95},
        {"doc_id": 1, "title": "深度学习简介", "url": "http://a.com/2", "score": 0.82},
        {"doc_id": 2, "title": "倒排索引详解", "url": "http://a.com/3", "score": 0.71},
        {"doc_id": 3, "title": "机器学习应用", "url": "http://a.com/4", "score": 0.55},
        {"doc_id": 4, "title": "数据库原理", "url": "http://a.com/5", "score": 0.30},
    ]

    # 标注: doc0=相关, doc1=不相关, doc2=相关, doc3=相关, doc4=不相关
    judgments = [1, 0, 1, 1, 0]

    # 计算指标
    metrics = evaluator.evaluate_query(results, judgments)
    print("评价指标:")
    for k, v in metrics.items():
        print(f"  {k}: {v}")

    # 保存评价
    filepath = evaluator.save_judgments("信息检索", "vsm", results, judgments)
    print(f"\n评价已保存: {filepath}")

    # 生成报告
    report = evaluator.generate_report()
    print(f"\n综合评价报告:")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    test_evaluator()
