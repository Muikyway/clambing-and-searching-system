# crawler/spider_manager.py
"""
爬虫管理器
统一管理所有爬虫，提供统一的接口
"""

import os
import json
import time
from typing import List, Dict, Optional
from datetime import datetime
from .people_spider import PeopleNewsSpider
from .csdn_spider import CSDNBlogSpider
import logging

class SpiderManager:
    """爬虫管理器"""

    def __init__(self):
        self.spiders = {
            'people': PeopleNewsSpider,
            'csdn': CSDNBlogSpider
        }
        self.logger = self.setup_logger()
        self.logger.info("爬虫管理器初始化完成")

    def setup_logger(self):
        """设置日志"""
        logger = logging.getLogger('SpiderManager')
        logger.setLevel(logging.INFO)

        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)

        return logger

    def crawl_news(self, source: str = 'people', **kwargs) -> List[Dict]:
        """
        爬取新闻

        Args:
            source: 新闻来源 ('people', 'csdn')
            **kwargs: 爬虫参数

        Returns:
            新闻数据列表
        """
        if source not in self.spiders:
            self.logger.error(f"不支持的新闻来源: {source}")
            return []

        spider_class = self.spiders[source]
        spider = spider_class()

        try:
            if source == 'people':
                # 人民网新闻爬虫参数
                max_pages = kwargs.get('max_pages', 3)
                news_per_page = kwargs.get('news_per_page', 15)
                category = kwargs.get('category')

                if category:
                    data = spider.crawl_by_category(category, max_pages)
                else:
                    data = spider.crawl_news(max_pages, news_per_page)

            elif source == 'csdn':
                # CSDN博客爬虫参数
                keyword = kwargs.get('keyword', '人工智能')
                max_blogs = kwargs.get('max_blogs', 30)

                data = spider.crawl_by_keyword(keyword, max_blogs)

            # 保存数据
            if data:
                filename = f"{source}_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
                spider.save_data(data, filename)
                self.logger.info(f"{source} 爬取完成，保存 {len(data)} 条数据")

            return data

        except Exception as e:
            self.logger.error(f"{source} 爬虫运行失败: {e}")
            return []

        finally:
            spider.close()

    def crawl_multiple_sources(self, sources_config: Dict) -> Dict[str, List[Dict]]:
        """
        同时爬取多个来源的数据

        Args:
            sources_config: 来源配置字典

        Returns:
            各来源的数据字典
        """
        results = {}

        for source, config in sources_config.items():
            self.logger.info(f"开始爬取 {source} 数据")

            try:
                data = self.crawl_news(source, **config)
                results[source] = data

                # 源之间延迟
                if source != list(sources_config.keys())[-1]:  # 不是最后一个
                    time.sleep(5)

            except Exception as e:
                self.logger.error(f"{source} 爬取失败: {e}")
                results[source] = []

        return results

    def get_crawl_statistics(self, data: Dict[str, List[Dict]]) -> Dict:
        """
        获取爬取统计信息

        Args:
            data: 爬取的数据

        Returns:
            统计信息
        """
        stats = {
            'total_documents': 0,
            'sources_count': len(data),
            'sources_stats': {},
            'average_word_count': 0,
            'crawl_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }

        total_words = 0
        total_docs = 0

        for source, docs in data.items():
            source_stats = {
                'document_count': len(docs),
                'average_word_count': 0,
                'total_word_count': 0
            }

            if docs:
                word_counts = [doc.get('word_count', 0) for doc in docs]
                source_stats['total_word_count'] = sum(word_counts)
                source_stats['average_word_count'] = source_stats['total_word_count'] / len(docs)

                total_words += source_stats['total_word_count']
                total_docs += len(docs)

            stats['sources_stats'][source] = source_stats

        stats['total_documents'] = total_docs
        if total_docs > 0:
            stats['average_word_count'] = total_words / total_docs

        return stats

    def save_combined_data(self, data: Dict[str, List[Dict]], filename: str = None):
        """
        保存合并的数据

        Args:
            data: 要保存的数据
            filename: 文件名
        """
        if not filename:
            filename = f"combined_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

        # 确保目录存在
        os.makedirs("data/raw", exist_ok=True)

        # 合并所有数据
        combined_data = []
        for source, docs in data.items():
            for doc in docs:
                doc['data_source'] = source  # 添加数据来源标记
                combined_data.append(doc)

        # 保存合并数据
        filepath = f"data/raw/{filename}"
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(combined_data, f, ensure_ascii=False, indent=2)

            self.logger.info(f"合并数据已保存到: {filepath}")

        except Exception as e:
            self.logger.error(f"保存合并数据失败: {e}")

        # 保存统计信息
        stats = self.get_crawl_statistics(data)
        stats_filepath = f"data/raw/crawl_stats_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

        try:
            with open(stats_filepath, 'w', encoding='utf-8') as f:
                json.dump(stats, f, ensure_ascii=False, indent=2)

            self.logger.info(f"统计信息已保存到: {stats_filepath}")

        except Exception as e:
            self.logger.error(f"保存统计信息失败: {e}")

    def validate_data_quality(self, data: List[Dict]) -> Dict:
        """
        验证数据质量

        Args:
            data: 要验证的数据

        Returns:
            质量报告
        """
        if not data:
            return {'error': '无数据可验证'}

        quality_report = {
            'total_documents': len(data),
            'valid_documents': 0,
            'invalid_documents': 0,
            'quality_issues': [],
            'quality_score': 0
        }

        valid_count = 0
        issues = []

        for i, doc in enumerate(data):
            doc_issues = []

            # 检查必要字段
            required_fields = ['title', 'content', 'url']
            for field in required_fields:
                if not doc.get(field):
                    doc_issues.append(f"缺少必要字段: {field}")

            # 检查内容长度
            content = doc.get('content', '')
            if len(content) < 50:
                doc_issues.append("内容过短")
            elif len(content) > 100000:
                doc_issues.append("内容过长")

            # 检查标题长度
            title = doc.get('title', '')
            if len(title) < 5:
                doc_issues.append("标题过短")
            elif len(title) > 200:
                doc_issues.append("标题过长")

            # 检查URL格式
            url = doc.get('url', '')
            if url and not url.startswith(('http://', 'https://')):
                doc_issues.append("URL格式不正确")

            if doc_issues:
                issues.extend([f"文档{i+1}: {issue}" for issue in doc_issues])
            else:
                valid_count += 1

        quality_report['valid_documents'] = valid_count
        quality_report['invalid_documents'] = len(data) - valid_count
        quality_report['quality_issues'] = issues

        # 计算质量分数
        if len(data) > 0:
            quality_report['quality_score'] = (valid_count / len(data)) * 100

        return quality_report


def main():
    """测试爬虫管理器"""
    manager = SpiderManager()

    # 配置多个爬虫
    sources_config = {
        'people': {
            'max_pages': 2,
            'news_per_page': 10
        },
        'csdn': {
            'keyword': '人工智能',
            'max_blogs': 15
        }
    }

    try:
        # 爬取多个来源的数据
        print("开始爬取多个来源的数据...")
        all_data = manager.crawl_multiple_sources(sources_config)

        # 显示统计信息
        stats = manager.get_crawl_statistics(all_data)
        print(f"\n爬取统计:")
        print(f"总文档数: {stats['total_documents']}")
        print(f"平均字数: {stats['average_word_count']:.0f}")
        print(f"来源数量: {stats['sources_count']}")

        for source, source_stats in stats['sources_stats'].items():
            print(f"\n{source} 统计:")
            print(f"  文档数: {source_stats['document_count']}")
            print(f"  平均字数: {source_stats['average_word_count']:.0f}")

        # 保存合并数据
        if any(all_data.values()):
            manager.save_combined_data(all_data)

            # 验证数据质量
            combined_data = []
            for docs in all_data.values():
                combined_data.extend(docs)

            quality_report = manager.validate_data_quality(combined_data)
            print(f"\n数据质量报告:")
            print(f"  质量分数: {quality_report['quality_score']:.1f}%")
            print(f"  有效文档: {quality_report['valid_documents']}")
            print(f"  无效文档: {quality_report['invalid_documents']}")

            if quality_report['quality_issues']:
                print(f"  发现 {len(quality_report['quality_issues'])} 个质量问题")

    except Exception as e:
        manager.logger.error(f"爬虫管理器运行失败: {e}")


if __name__ == "__main__":
    main()