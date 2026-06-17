#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
爬虫服务模块 - 提供数据爬取和管理功能
"""

from .main import main as run_crawler
from .spider_manager import SpiderManager
from .base_spider import BaseSpider
from .people_spider import PeopleNewsSpider
from .csdn_spider import CSDNBlogSpider

__all__ = ['run_crawler', 'SpiderManager', 'BaseSpider', 'PeopleNewsSpider', 'CSDNBlogSpider']