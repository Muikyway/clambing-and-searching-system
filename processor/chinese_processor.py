#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
中文文本处理器
提供中文分词、停用词过滤、关键词提取等功能
"""

import jieba
import jieba.analyse
import re
import os
from typing import List, Set, Tuple


class ChineseProcessor:
    """中文文本处理器"""

    def __init__(self, stop_words_file: str = None):
        """初始化处理器"""
        self.stop_words = self._load_stop_words(stop_words_file)

        # 添加自定义词典（可选）
        # jieba.load_userdict("custom_dict.txt")

        # 配置jieba
        jieba.initialize()

    def _load_stop_words(self, stop_words_file: str = None) -> Set[str]:
        """加载停用词表"""
        stop_words = set()

        # 尝试加载外部停用词文件
        if stop_words_file and os.path.exists(stop_words_file):
            try:
                with open(stop_words_file, 'r', encoding='utf-8') as f:
                    for line in f:
                        word = line.strip()
                        if word:
                            stop_words.add(word)
            except Exception as e:
                print(f"Warning: Failed to load stop words file {stop_words_file}: {e}")

        # 添加默认中文停用词
        default_stop_words = {
            '的', '了', '和', '是', '就', '都', '而', '及', '与', '着', '或',
            '一个', '我们', '你们', '他们', '这个', '那个', '一些', '什么',
            '怎么', '如何', '为什么', '可以', '可能', '会', '要', '能',
            '在', '有', '没有', '不', '很', '最', '更', '比较', '非常',
            '啊', '呀', '吧', '呢', '吗', '啦', '哦', '嗯', '哈',
            '这', '那', '哪', '谁', '啥', '咋', '嘛', '喂', '唉',
            '上', '下', '左', '右', '前', '后', '里', '外', '中', '间',
            '个', '只', '条', '张', '本', '件', '次', '种', '样', '类',
            '年', '月', '日', '时', '分', '秒', '点', '钟', '天', '周',
            '表示', '认为', '觉得', '知道', '看到', '听到', '说到', '想到',
            '进行', '开始', '结束', '完成', '实现', '达到', '获得', '取得',
            '问题', '事情', '情况', '事情', '内容', '信息', '数据', '结果'
        }

        stop_words.update(default_stop_words)
        return stop_words

    def clean_text(self, text: str) -> str:
        """清理文本：去除特殊字符、多余空格等"""
        if not text:
            return ""

        # 去除HTML标签
        text = re.sub(r'<[^>]+>', '', text)

        # 去除URL
        text = re.sub(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\(\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', '', text)

        # 去除邮箱地址
        text = re.sub(r'\S+@\S+', '', text)

        # 去除多余空格和换行
        text = re.sub(r'\s+', ' ', text)

        # 去除特殊字符，保留中文、英文、数字和基本标点
        text = re.sub(r'[^一-龥a-zA-Z0-9\s\.,;:!?\-]', '', text)

        return text.strip()

    def segment(self, text: str, filter_stopwords: bool = True) -> List[str]:
        """中文分词处理"""
        if not text:
            return []

        # 清理文本
        cleaned_text = self.clean_text(text)

        # 精确模式分词
        words = jieba.cut(cleaned_text, cut_all=False)

        # 过滤处理
        filtered_words = []
        for word in words:
            word = word.strip()

            if not word or word.isspace():
                continue
            if len(word) <= 1:  # 长度必须大于 1
                continue
            if re.match(r'^\d+$', word):  # 排除纯数字
                continue
            if not re.search(r'[一-龥a-zA-Z]', word):  # 必须含中文或英文
                continue
            if filter_stopwords and word in self.stop_words:
                continue
            filtered_words.append(word)

        return filtered_words

    def segment_texts(self, texts: List[str], filter_stopwords: bool = True) -> List[List[str]]:
        """批量处理文本分词"""
        return [self.segment(text, filter_stopwords) for text in texts]

    def extract_keywords(self, text: str, top_k: int = 10,
                        allow_pos: Tuple[str] = ('n', 'v', 'a', 'ns', 'nr')) -> List[Tuple[str, float]]:
        """提取关键词"""
        if not text:
            return []

        cleaned_text = self.clean_text(text)

        try:
            keywords = jieba.analyse.extract_tags(
                cleaned_text,
                topK=top_k,
                withWeight=True,
                allowPOS=allow_pos
            )
            return keywords
        except Exception as e:
            print(f"Warning: Failed to extract keywords: {e}")
            return []

    def calculate_tf(self, words: List[str]) -> dict:
        """计算词频"""
        tf = {}
        total_words = len(words)

        if total_words == 0:
            return tf

        for word in words:
            tf[word] = tf.get(word, 0) + 1

        # 归一化
        for word in tf:
            tf[word] = tf[word] / total_words

        return tf

    def calculate_df(self, documents: List[List[str]]) -> dict:
        """计算文档频率"""
        df = {}

        for doc_words in documents:
            # 使用集合去重，每个词在文档中只计算一次
            unique_words = set(doc_words)
            for word in unique_words:
                df[word] = df.get(word, 0) + 1

        return df

    def calculate_idf(self, df: dict, total_docs: int) -> dict:
        """计算逆文档频率"""
        import math

        idf = {}
        for word, freq in df.items():
            idf[word] = math.log(total_docs / freq)

        return idf

    def calculate_tf_idf(self, words: List[str], idf: dict) -> dict:
        """计算TF-IDF值"""
        tf = self.calculate_tf(words)
        tf_idf = {}

        for word, tf_val in tf.items():
            if word in idf:
                tf_idf[word] = tf_val * idf[word]
            else:
                # 对于IDF词典中没有的词，使用默认IDF值
                tf_idf[word] = tf_val * 1.0

        return tf_idf


def test_chinese_processor():
    """测试中文处理器"""
    processor = ChineseProcessor()

    # 测试文本
    test_text = "信息检索是计算机科学中的一个重要领域，它涉及文档的搜索、排序和相关性评估。"

    print("测试文本:", test_text)
    print("分词结果:", processor.segment(test_text))
    print("关键词提取:", processor.extract_keywords(test_text, top_k=5))

    # 测试清理功能
    html_text = "<p>这是一个包含HTML标签的文本，网址是https://example.com，邮箱是test@example.com</p>"
    print("HTML清理前:", html_text)
    print("HTML清理后:", processor.clean_text(html_text))


if __name__ == '__main__':
    test_chinese_processor()