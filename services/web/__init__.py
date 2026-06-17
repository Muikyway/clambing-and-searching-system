#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Web服务模块 - 提供Flask Web界面和API接口
"""

from .app import IRSearchApp, create_app

__all__ = ['IRSearchApp', 'create_app']