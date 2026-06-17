#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
服务管理器 - 统一管理所有服务组件
"""

import os
import sys
import logging
from typing import Dict, Any

class ServiceManager:
    """服务管理器"""

    def __init__(self):
        """初始化服务管理器"""
        self.services = {}
        self.logger = logging.getLogger(__name__)

    def register_service(self, name: str, service_instance: Any):
        """注册服务"""
        self.services[name] = service_instance
        self.logger.info(f"服务 '{name}' 已注册")

    def get_service(self, name: str) -> Any:
        """获取服务实例"""
        return self.services.get(name)

    def start_all(self):
        """启动所有服务"""
        self.logger.info("启动所有服务...")
        for name, service in self.services.items():
            try:
                if hasattr(service, 'start'):
                    service.start()
                self.logger.info(f"服务 '{name}' 启动成功")
            except Exception as e:
                self.logger.error(f"服务 '{name}' 启动失败: {e}")

    def stop_all(self):
        """停止所有服务"""
        self.logger.info("停止所有服务...")
        for name, service in self.services.items():
            try:
                if hasattr(service, 'stop'):
                    service.stop()
                self.logger.info(f"服务 '{name}' 已停止")
            except Exception as e:
                self.logger.error(f"服务 '{name}' 停止失败: {e}")

# 全局服务管理器实例
service_manager = ServiceManager()