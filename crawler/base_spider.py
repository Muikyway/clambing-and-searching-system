# crawler/base_spider.py
"""
基础爬虫类
提供通用的爬虫功能和工具方法
"""

import requests
import time
import random
import logging
from urllib.parse import urljoin, urlparse
from typing import List, Dict, Optional
import json
from datetime import datetime

class BaseSpider:
    """基础爬虫类"""

    def __init__(self, delay_range=(1, 3), timeout=10, max_retries=3):
        """
        初始化爬虫

        Args:
            delay_range: 爬取延迟范围（秒）
            timeout: 请求超时时间
            max_retries: 最大重试次数
        """
        self.delay_range = delay_range
        self.timeout = timeout
        self.max_retries = max_retries

        # 创建会话
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })

        # 配置日志
        self.logger = self.setup_logger()

        # 存储结果
        self.collected_data = []

    def setup_logger(self):
        """设置日志"""
        logger = logging.getLogger(self.__class__.__name__)
        logger.setLevel(logging.INFO)

        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)

        return logger

    def make_request(self, url: str, method='GET', **kwargs) -> Optional[requests.Response]:
        """
        发送HTTP请求，包含重试机制

        Args:
            url: 请求URL
            method: 请求方法
            **kwargs: 其他请求参数

        Returns:
            Response对象或None
        """
        for attempt in range(self.max_retries):
            try:
                response = self.session.request(
                    method,
                    url,
                    timeout=self.timeout,
                    **kwargs
                )

                if response.status_code == 200:
                    return response
                else:
                    self.logger.warning(f"请求失败，状态码: {response.status_code}, URL: {url}")

            except requests.RequestException as e:
                self.logger.error(f"请求异常 (尝试 {attempt + 1}/{self.max_retries}): {e}")

            if attempt < self.max_retries - 1:
                time.sleep(random.uniform(1, 2))

        return None

    def random_delay(self):
        """随机延迟，避免被封"""
        delay = random.uniform(*self.delay_range)
        time.sleep(delay)

    def save_data(self, data: List[Dict], filename: str = None):
        """
        保存爬取的数据

        Args:
            data: 要保存的数据列表
            filename: 文件名，如果为None则使用默认名称
        """
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"data_{timestamp}.json"

        # 确保data目录存在
        import os
        os.makedirs("data/raw", exist_ok=True)

        filepath = f"data/raw/{filename}"

        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

            self.logger.info(f"数据已保存到: {filepath}")

        except Exception as e:
            self.logger.error(f"保存数据失败: {e}")

    def load_data(self, filename: str) -> List[Dict]:
        """
        加载之前保存的数据

        Args:
            filename: 文件名

        Returns:
            数据列表
        """
        try:
            with open(f"data/raw/{filename}", 'r', encoding='utf-8') as f:
                data = json.load(f)
            self.logger.info(f"从 {filename} 加载了 {len(data)} 条数据")
            return data

        except Exception as e:
            self.logger.error(f"加载数据失败: {e}")
            return []

    def clean_text(self, text: str) -> str:
        """
        清理文本内容

        Args:
            text: 原始文本

        Returns:
            清理后的文本
        """
        if not text:
            return ""

        # 移除多余空白字符
        text = ' '.join(text.split())

        # 移除特殊字符（保留中文、英文、数字和基本标点）
        import re
        text = re.sub(r'[^\u4e00-\u9fa5\w\s\.,;:!?\-()]', '', text)

        return text.strip()

    def validate_url(self, url: str) -> bool:
        """
        验证URL是否有效

        Args:
            url: 要验证的URL

        Returns:
            是否有效
        """
        try:
            result = urlparse(url)
            return all([result.scheme, result.netloc])
        except Exception:
            return False

    def extract_domain(self, url: str) -> str:
        """
        提取域名

        Args:
            url: URL

        Returns:
            域名
        """
        try:
            return urlparse(url).netloc
        except Exception:
            return ""

    def close(self):
        """关闭会话"""
        self.session.close()
        self.logger.info("爬虫会话已关闭")

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()