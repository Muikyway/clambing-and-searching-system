# crawler/people_spider.py
"""
人民网新闻爬虫
用于爬取人民网新闻内容
"""

import requests
from bs4 import BeautifulSoup
import time
import random
from urllib.parse import urljoin
from typing import List, Dict, Optional
import logging
from .base_spider import BaseSpider

class PeopleNewsSpider(BaseSpider):
    """人民网新闻爬虫"""

    def __init__(self):
        super().__init__(delay_range=(2, 5))  # 更长的延迟，避免被封
        self.base_url = "http://www.people.com.cn"
        self.logger.info("人民网新闻爬虫初始化完成")

    def get_news_list(self, page_url: str) -> List[Dict]:
        """
        获取新闻列表页面中的新闻链接

        Args:
            page_url: 新闻列表页面URL

        Returns:
            新闻列表，包含标题和链接
        """
        self.logger.info(f"正在获取新闻列表: {page_url}")

        response = self.make_request(page_url)
        if not response:
            return []

        try:
            # 人民网使用GBK编码
            response.encoding = 'gbk'
            soup = BeautifulSoup(response.text, 'lxml')

            news_list = []

            # 查找新闻列表项（根据实际页面结构调整选择器）
            news_items = soup.select('.ej_list_box li a, .list_16 li a, .news_list li a')

            for item in news_items[:30]:  # 限制每页抓取数量
                title = item.get_text().strip()
                link = item.get('href', '')

                if title and link:
                    # 处理相对链接
                    if link.startswith('/'):
                        link = urljoin(self.base_url, link)

                    # 过滤非新闻链接
                    if self.is_news_url(link):
                        news_list.append({
                            'title': title,
                            'url': link,
                            'source': 'people'
                        })

            self.logger.info(f"从页面获取到 {len(news_list)} 条新闻")
            return news_list

        except Exception as e:
            self.logger.error(f"解析新闻列表失败: {e}")
            return []

    def is_news_url(self, url: str) -> bool:
        """
        判断URL是否为新闻链接

        Args:
            url: 要判断的URL

        Returns:
            是否为新闻链接
        """
        # 简单的新闻URL判断规则
        news_indicators = ['news', 'article', 'politics', 'society', 'world']
        return any(indicator in url.lower() for indicator in news_indicators) and url.endswith('.html')

    def get_news_content(self, news_item: Dict) -> Optional[Dict]:
        """
        获取新闻详细内容

        Args:
            news_item: 新闻基本信息

        Returns:
            完整的新闻数据
        """
        url = news_item['url']
        self.logger.info(f"正在获取新闻内容: {news_item['title'][:30]}...")

        response = self.make_request(url)
        if not response:
            return None

        try:
            response.encoding = 'gbk'
            soup = BeautifulSoup(response.text, 'lxml')

            # 提取正文内容（根据实际页面结构调整选择器）
            content_selectors = ['.box_con', '.content', '.art_con', '#artbody', '#articleContent']
            content = ""

            for selector in content_selectors:
                content_div = soup.select_one(selector)
                if content_div:
                    # 移除不需要的元素
                    for unwanted in content_div.select('script, style, .ad, .share, .comment'):
                        unwanted.decompose()

                    content = content_div.get_text().strip()
                    content = self.clean_text(content)
                    break

            # 如果没找到正文，尝试其他方法
            if not content:
                # 尝试获取所有段落
                paragraphs = soup.select('p')
                content_parts = []
                for p in paragraphs:
                    text = p.get_text().strip()
                    if len(text) > 50:  # 过滤短文本
                        content_parts.append(text)

                content = ' '.join(content_parts)
                content = self.clean_text(content)

            # 提取发布时间
            time_selectors = ['.box01 .fl', '.time', '.date', '.publish-time']
            publish_time = ""

            for selector in time_selectors:
                time_elem = soup.select_one(selector)
                if time_elem:
                    publish_time = time_elem.get_text().strip()
                    break

            # 提取作者
            author_selectors = ['.author', '.writer', '.editor']
            author = ""

            for selector in author_selectors:
                author_elem = soup.select_one(selector)
                if author_elem:
                    author = author_elem.get_text().strip()
                    break

            # 构建完整新闻数据
            news_data = {
                'title': news_item['title'],
                'url': url,
                'content': content,
                'publish_time': publish_time,
                'author': author,
                'source': 'people',
                'domain': self.extract_domain(url),
                'crawl_time': time.strftime('%Y-%m-%d %H:%M:%S'),
                'word_count': len(content)
            }

            # 验证数据完整性
            if content and len(content) > 100:  # 内容长度检查
                return news_data
            else:
                self.logger.warning(f"新闻内容过短或为空: {url}")
                return None

        except Exception as e:
            self.logger.error(f"解析新闻内容失败 {url}: {e}")
            return None

    def crawl_news(self, max_pages: int = 5, news_per_page: int = 20) -> List[Dict]:
        """
        主爬虫函数

        Args:
            max_pages: 最大爬取页数
            news_per_page: 每页爬取新闻数量

        Returns:
            爬取的新闻数据列表
        """
        self.logger.info(f"开始爬取人民网新闻，计划爬取 {max_pages} 页")

        all_news = []

        for page in range(1, max_pages + 1):
            # 构造页面URL（根据实际网站结构调整）
            if page == 1:
                page_url = f"{self.base_url}/GB/59476/index.html"
            else:
                page_url = f"{self.base_url}/GB/59476/index{page}.html"

            self.logger.info(f"正在爬取第 {page} 页: {page_url}")

            # 获取新闻列表
            news_list = self.get_news_list(page_url)

            # 限制每页爬取数量
            news_list = news_list[:news_per_page]

            # 爬取每条新闻的详细内容
            for i, news_item in enumerate(news_list):
                try:
                    news_data = self.get_news_content(news_item)
                    if news_data:
                        all_news.append(news_data)
                        self.logger.info(f"成功爬取: {news_data['title'][:30]}... ({i+1}/{len(news_list)})")
                    else:
                        self.logger.warning(f"爬取失败: {news_item['title']}")

                    # 随机延迟，避免被封
                    if i < len(news_list) - 1:  # 最后一条不需要延迟
                        self.random_delay()

                except Exception as e:
                    self.logger.error(f"处理新闻时出错 {news_item['url']}: {e}")
                    continue

            # 页面间延迟
            if page < max_pages:  # 最后一页不需要延迟
                page_delay = random.uniform(3, 8)
                self.logger.info(f"页面爬取完成，等待 {page_delay:.1f} 秒...")
                time.sleep(page_delay)

        self.logger.info(f"爬取完成，共收集 {len(all_news)} 篇新闻")
        return all_news

    def crawl_by_category(self, category: str, max_pages: int = 3) -> List[Dict]:
        """
        按分类爬取新闻

        Args:
            category: 新闻分类
            max_pages: 最大页数

        Returns:
            新闻数据列表
        """
        category_urls = {
            'politics': 'http://politics.people.com.cn',
            'society': 'http://society.people.com.cn',
            'world': 'http://world.people.com.cn',
            'technology': 'http://it.people.com.cn',
            'military': 'http://military.people.com.cn'
        }

        if category not in category_urls:
            self.logger.error(f"不支持的分类: {category}")
            return []

        self.base_url = category_urls[category]
        return self.crawl_news(max_pages)


def main():
    """测试爬虫"""
    spider = PeopleNewsSpider()

    try:
        # 爬取综合新闻
        news_data = spider.crawl_news(max_pages=2, news_per_page=10)

        # 保存数据
        if news_data:
            spider.save_data(news_data, f"people_news_{time.strftime('%Y%m%d_%H%M%S')}.json")

            # 打印统计信息
            print(f"\n爬取统计:")
            print(f"总新闻数: {len(news_data)}")
            print(f"平均字数: {sum(news['word_count'] for news in news_data) / len(news_data):.0f}")

            # 显示前3条新闻标题
            print(f"\n前3条新闻:")
            for i, news in enumerate(news_data[:3]):
                print(f"{i+1}. {news['title']}")

    except Exception as e:
        spider.logger.error(f"爬虫运行失败: {e}")

    finally:
        spider.close()


if __name__ == "__main__":
    main()