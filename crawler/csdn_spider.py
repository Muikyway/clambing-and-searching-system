# crawler/csdn_spider.py
"""
CSDN博客爬虫
用于爬取CSDN技术博客内容
"""

import requests
from bs4 import BeautifulSoup
import time
import random
from urllib.parse import urljoin, urlencode
from typing import List, Dict, Optional
import logging
import re
from .base_spider import BaseSpider

class CSDNBlogSpider(BaseSpider):
    """CSDN博客爬虫"""

    def __init__(self):
        super().__init__(delay_range=(1, 3))
        self.base_url = "https://blog.csdn.net"
        self.search_url = "https://so.csdn.net/so/search/s.do"
        self.logger.info("CSDN博客爬虫初始化完成")

    def search_blogs(self, keyword: str, pages: int = 3, sort_by: str = "time") -> List[Dict]:
        """
        搜索特定关键词的博客

        Args:
            keyword: 搜索关键词
            pages: 搜索页数
            sort_by: 排序方式 (time, relevance)

        Returns:
            博客搜索结果列表
        """
        self.logger.info(f"开始搜索关键词 '{keyword}'，共 {pages} 页")

        all_blogs = []

        for page in range(1, pages + 1):
            self.logger.info(f"正在搜索第 {page} 页")

            # 构造搜索参数
            params = {
                'p': page,
                'q': keyword,
                't': 'blog',
                'u': '',
                's': sort_by
            }

            try:
                response = self.make_request(
                    self.search_url,
                    params=params
                )

                if not response:
                    continue

                page_blogs = self.parse_search_results(response.text)
                all_blogs.extend(page_blogs)

                self.logger.info(f"第 {page} 页获取到 {len(page_blogs)} 篇博客")

                # 页面间延迟
                if page < pages:
                    self.random_delay()

            except Exception as e:
                self.logger.error(f"搜索第 {page} 页失败: {e}")
                continue

        self.logger.info(f"搜索完成，共获取 {len(all_blogs)} 篇博客")
        return all_blogs

    def parse_search_results(self, html_content: str) -> List[Dict]:
        """
        解析搜索结果页面

        Args:
            html_content: 页面HTML内容

        Returns:
            博客信息列表
        """
        try:
            soup = BeautifulSoup(html_content, 'lxml')
            blog_items = soup.select('.search-list .search-item')

            blogs = []
            for item in blog_items:
                blog_info = self.extract_blog_info(item)
                if blog_info:
                    blogs.append(blog_info)

            return blogs

        except Exception as e:
            self.logger.error(f"解析搜索结果失败: {e}")
            return []

    def extract_blog_info(self, item) -> Optional[Dict]:
        """
        从搜索结果项中提取博客信息

        Args:
            item: BeautifulSoup元素

        Returns:
            博客基本信息
        """
        try:
            # 提取标题和链接
            title_elem = item.select_one('.search-title a')
            if not title_elem:
                return None

            title = title_elem.get_text().strip()
            url = title_elem.get('href', '')

            # 处理相对链接
            if url.startswith('/'):
                url = urljoin(self.base_url, url)

            # 提取摘要
            summary_elem = item.select_one('.search-detail')
            summary = summary_elem.get_text().strip() if summary_elem else ""

            # 提取作者信息
            author_elem = item.select_one('.author-time a')
            author = author_elem.get_text().strip() if author_elem else ""

            # 提取时间
            time_elem = item.select_one('.author-time span')
            publish_time = time_elem.get_text().strip() if time_elem else ""

            return {
                'title': title,
                'url': url,
                'summary': summary,
                'author': author,
                'publish_time': publish_time,
                'source': 'csdn'
            }

        except Exception as e:
            self.logger.error(f"提取博客信息失败: {e}")
            return None

    def get_blog_content(self, blog_info: Dict) -> Optional[Dict]:
        """
        获取博客详细内容

        Args:
            blog_info: 博客基本信息

        Returns:
            完整的博客数据
        """
        url = blog_info['url']
        self.logger.info(f"正在获取博客内容: {blog_info['title'][:30]}...")

        response = self.make_request(url)
        if not response:
            return None

        try:
            soup = BeautifulSoup(response.text, 'lxml')

            # 提取正文内容
            content = self.extract_blog_content(soup)

            # 提取标签
            tags = self.extract_tags(soup)

            # 提取阅读量、点赞数等统计信息
            stats = self.extract_blog_stats(soup)

            # 构建完整博客数据
            blog_data = {
                'title': blog_info['title'],
                'url': url,
                'content': content,
                'summary': blog_info['summary'],
                'author': blog_info['author'],
                'publish_time': blog_info['publish_time'],
                'tags': tags,
                'source': 'csdn',
                'domain': self.extract_domain(url),
                'crawl_time': time.strftime('%Y-%m-%d %H:%M:%S'),
                'word_count': len(content),
                'reading_count': stats.get('reading_count', 0),
                'like_count': stats.get('like_count', 0),
                'comment_count': stats.get('comment_count', 0)
            }

            # 验证数据完整性
            if content and len(content) > 50:
                return blog_data
            else:
                self.logger.warning(f"博客内容过短或为空: {url}")
                return None

        except Exception as e:
            self.logger.error(f"解析博客内容失败 {url}: {e}")
            return None

    def extract_blog_content(self, soup) -> str:
        """
        提取博客正文内容

        Args:
            soup: BeautifulSoup对象

        Returns:
            正文内容
        """
        content_selectors = [
            '#content_views',  # 主要选择器
            '.article-content',
            '.markdown-body',
            '.blog-content'
        ]

        for selector in content_selectors:
            content_div = soup.select_one(selector)
            if content_div:
                # 移除不需要的元素
                for unwanted in content_div.select('pre, code, .ads, .recommend, script, style'):
                    unwanted.decompose()

                content = content_div.get_text().strip()
                return self.clean_text(content)

        # 如果主要选择器没找到，尝试其他方法
        return self.fallback_content_extraction(soup)

    def fallback_content_extraction(self, soup) -> str:
        """
        备用的内容提取方法

        Args:
            soup: BeautifulSoup对象

        Returns:
            提取的内容
        """
        # 尝试获取所有段落
        paragraphs = soup.select('p')
        content_parts = []

        for p in paragraphs:
            text = p.get_text().strip()
            # 过滤广告、导航等短文本
            if len(text) > 30 and not any(keyword in text.lower() for keyword in ['广告', '推荐', '关注', '微信']):
                content_parts.append(text)

        content = ' '.join(content_parts)
        return self.clean_text(content)

    def extract_tags(self, soup) -> List[str]:
        """
        提取博客标签

        Args:
            soup: BeautifulSoup对象

        Returns:
            标签列表
        """
        tags = []

        tag_selectors = [
            '.tags a',
            '.tag-link',
            '.blog_tags a'
        ]

        for selector in tag_selectors:
            tag_elements = soup.select(selector)
            for tag_elem in tag_elements:
                tag_text = tag_elem.get_text().strip()
                if tag_text and len(tag_text) < 20:  # 过滤过长的"标签"
                    tags.append(tag_text)

        return list(set(tags))  # 去重

    def extract_blog_stats(self, soup) -> Dict:
        """
        提取博客统计信息

        Args:
            soup: BeautifulSoup对象

        Returns:
            统计信息字典
        """
        stats = {
            'reading_count': 0,
            'like_count': 0,
            'comment_count': 0
        }

        try:
            # 提取阅读量
            read_selectors = ['.read-count', '.num', '.view-count']
            for selector in read_selectors:
                read_elem = soup.select_one(selector)
                if read_elem:
                    text = read_elem.get_text().strip()
                    count = self.extract_number(text)
                    if count > 0:
                        stats['reading_count'] = count
                        break

            # 提取点赞数
            like_selectors = ['.like-count', '.diggit .diggnum']
            for selector in like_selectors:
                like_elem = soup.select_one(selector)
                if like_elem:
                    text = like_elem.get_text().strip()
                    count = self.extract_number(text)
                    if count > 0:
                        stats['like_count'] = count
                        break

            # 提取评论数
            comment_selectors = ['.comment-count', '.comment-num']
            for selector in comment_selectors:
                comment_elem = soup.select_one(selector)
                if comment_elem:
                    text = comment_elem.get_text().strip()
                    count = self.extract_number(text)
                    if count > 0:
                        stats['comment_count'] = count
                        break

        except Exception as e:
            self.logger.warning(f"提取统计信息失败: {e}")

        return stats

    def extract_number(self, text: str) -> int:
        """
        从文本中提取数字

        Args:
            text: 包含数字的文本

        Returns:
            提取的数字
        """
        try:
            # 匹配数字（包括带单位的）
            match = re.search(r'(\d+(?:\.\d+)?)(?:万|k|千)?', text, re.IGNORECASE)
            if match:
                number = float(match.group(1))

                # 处理单位
                if '万' in text or 'k' in text.lower():
                    number *= 10000 if '万' in text else 1000

                return int(number)

        except Exception:
            pass

        return 0

    def crawl_by_keyword(self, keyword: str, max_blogs: int = 50) -> List[Dict]:
        """
        根据关键词爬取博客

        Args:
            keyword: 搜索关键词
            max_blogs: 最大博客数量

        Returns:
            博客数据列表
        """
        # 先搜索获取博客列表
        search_results = self.search_blogs(keyword, pages=5)

        if not search_results:
            return []

        # 限制数量
        search_results = search_results[:max_blogs]

        all_blogs = []
        for i, blog_info in enumerate(search_results):
            try:
                blog_data = self.get_blog_content(blog_info)
                if blog_data:
                    all_blogs.append(blog_data)
                    self.logger.info(f"成功爬取: {blog_data['title'][:30]}... ({i+1}/{len(search_results)})")
                else:
                    self.logger.warning(f"爬取失败: {blog_info['title']}")

                # 随机延迟
                if i < len(search_results) - 1:
                    self.random_delay()

            except Exception as e:
                self.logger.error(f"处理博客时出错 {blog_info['url']}: {e}")
                continue

        self.logger.info(f"爬取完成，共收集 {len(all_blogs)} 篇博客")
        return all_blogs

    def crawl_popular_blogs(self, category: str = "programming", max_blogs: int = 30) -> List[Dict]:
        """
        爬取热门博客

        Args:
            category: 博客分类
            max_blogs: 最大数量

        Returns:
            博客数据列表
        """
        # 热门博客通常按浏览量排序
        keywords = {
            'programming': 'Python编程',
            'ai': '人工智能',
            'web': 'Web开发',
            'mobile': '移动开发',
            'database': '数据库'
        }

        keyword = keywords.get(category, '编程')
        return self.crawl_by_keyword(keyword, max_blogs)


def main():
    """测试CSDN爬虫"""
    spider = CSDNBlogSpider()

    try:
        # 测试搜索功能
        print("测试1: 搜索关键词")
        search_results = spider.search_blogs("Python", pages=1)
        print(f"搜索结果: {len(search_results)} 篇博客")

        # 测试爬取功能
        print("\n测试2: 爬取博客内容")
        blog_data = spider.crawl_by_keyword("人工智能", max_blogs=5)

        if blog_data:
            # 保存数据
            spider.save_data(blog_data, f"csdn_blogs_{time.strftime('%Y%m%d_%H%M%S')}.json")

            # 打印统计信息
            print(f"\n爬取统计:")
            print(f"总博客数: {len(blog_data)}")
            print(f"平均字数: {sum(blog['word_count'] for blog in blog_data) / len(blog_data):.0f}")
            print(f"平均阅读量: {sum(blog['reading_count'] for blog in blog_data) / len(blog_data):.0f}")

            # 显示前3篇博客信息
            print(f"\n前3篇博客:")
            for i, blog in enumerate(blog_data[:3]):
                print(f"{i+1}. {blog['title'][:50]}...")
                print(f"   作者: {blog['author']}")
                print(f"   阅读量: {blog['reading_count']}")
                print(f"   标签: {', '.join(blog['tags'][:3])}")
                print()

    except Exception as e:
        spider.logger.error(f"爬虫运行失败: {e}")

    finally:
        spider.close()


if __name__ == "__main__":
    main()