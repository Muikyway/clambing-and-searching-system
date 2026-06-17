#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
服务配置文件 - 统一管理所有服务的配置
"""

import os
from typing import Dict, Any

class ServiceConfig:
    """服务配置类"""

    def __init__(self):
        """初始化配置"""
        self.config = {
            'web': {
                'host': os.getenv('WEB_HOST', '127.0.0.1'),
                'port': int(os.getenv('WEB_PORT', '5000')),
                'debug': os.getenv('WEB_DEBUG', 'True').lower() == 'true',
                'secret_key': os.getenv('SECRET_KEY', 'ir-system-secret-key'),
                'max_content_length': 16 * 1024 * 1024  # 16MB
            },
            'crawler': {
                'default_source': os.getenv('CRAWLER_SOURCE', 'all'),
                'max_articles': int(os.getenv('CRAWLER_MAX', '30')),
                'data_dir': os.getenv('DATA_DIR', 'data'),
                'raw_data_dir': os.getenv('RAW_DATA_DIR', 'data/raw'),
                'processed_data_dir': os.getenv('PROCESSED_DATA_DIR', 'data/processed')
            },
            'search': {
                'default_model': os.getenv('SEARCH_MODEL', 'vsm'),
                'top_k': int(os.getenv('SEARCH_TOP_K', '10')),
                'interactive': os.getenv('SEARCH_INTERACTIVE', 'True').lower() == 'true'
            },
            'models': {
                'vsm_similarity_threshold': float(os.getenv('VSM_THRESHOLD', '0.1')),
                'bm25_k1': float(os.getenv('BM25_K1', '1.2')),
                'bm25_b': float(os.getenv('BM25_B', '0.75'))
            },
            'processor': {
                'stop_words_file': os.getenv('STOP_WORDS_FILE', ''),
                'jieba_dict_path': os.getenv('JIEBA_DICT_PATH', '')
            }
        }

    def get(self, service: str, key: str = None, default: Any = None) -> Any:
        """获取配置值"""
        if service not in self.config:
            return default

        if key is None:
            return self.config[service]

        return self.config[service].get(key, default)

    def set(self, service: str, key: str, value: Any):
        """设置配置值"""
        if service not in self.config:
            self.config[service] = {}
        self.config[service][key] = value

    def update_from_env(self, prefix: str = 'IR_'):
        """从环境变量更新配置"""
        for env_key, env_value in os.environ.items():
            if env_key.startswith(prefix):
                # 解析环境变量名: IR_SERVICE_KEY -> service.key
                parts = env_key[len(prefix):].lower().split('_')
                if len(parts) >= 2:
                    service = parts[0]
                    key = '_'.join(parts[1:])
                    self.set(service, key, env_value)

    def print_config(self):
        """打印当前配置"""
        import json
        print("当前服务配置:")
        print(json.dumps(self.config, indent=2, ensure_ascii=False))


# 全局配置实例
config = ServiceConfig()