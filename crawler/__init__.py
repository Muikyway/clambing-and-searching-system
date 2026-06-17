# crawler/__init__.py
"""
信息检索系统爬虫模块
包含各种网站的爬虫实现
"""

from .base_spider import BaseSpider
from .people_spider import PeopleNewsSpider
from .csdn_spider import CSDNBlogSpider

__all__ = ['BaseSpider', 'PeopleNewsSpider', 'CSDNBlogSpider']