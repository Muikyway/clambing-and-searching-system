#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
信息检索系统Web应用
提供基于Flask的搜索界面
"""

from flask import Flask, render_template, request, jsonify
import json
import os
import logging
from datetime import datetime

from models.vsm_model import VectorSpaceModel
from models.bm25_model import BM25Model
from search.indexer import InvertedIndexer


class IRSearchApp:
    """信息检索搜索应用"""

    def __init__(self):
        """初始化应用"""
        self.app = Flask(__name__,
                        template_folder='templates',
                        static_folder='static')

        # 配置
        self.app.config['SECRET_KEY'] = 'ir-system-secret-key'
        self.app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

        # 初始化模型
        self.vsm_model = None
        self.bm25_model = None
        self.indexer = None
        self.documents = []

        # 配置日志
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)

        # 注册路由
        self._register_routes()

    def load_data(self, data_file: str = None):
        """加载数据并初始化模型"""
        try:
            # 查找最新的合并数据文件
            if not data_file:
                processed_dir = 'data/processed'
                if os.path.exists(processed_dir):
                    json_files = [f for f in os.listdir(processed_dir) if f.endswith('.json')]
                    if json_files:
                        # 按时间排序，使用最新的文件
                        latest_file = sorted(json_files)[-1]
                        data_file = os.path.join(processed_dir, latest_file)
                        self.logger.info(f"使用最新数据文件: {data_file}")

            if data_file and os.path.exists(data_file):
                with open(data_file, 'r', encoding='utf-8') as f:
                    self.documents = json.load(f)
                self.logger.info(f"成功加载 {len(self.documents)} 篇文档")
            else:
                self.logger.warning("未找到数据文件，使用空文档列表")
                self.documents = []

            # 初始化模型
            self._initialize_models()

        except Exception as e:
            self.logger.error(f"加载数据失败: {e}")
            self.documents = []

    def _initialize_models(self):
        """初始化检索模型"""
        if not self.documents:
            return

        try:
            # 准备文档内容
            doc_contents = [doc.get('content', '') for doc in self.documents]

            # 初始化VSM模型
            self.logger.info("初始化VSM模型...")
            self.vsm_model = VectorSpaceModel()
            self.vsm_model.build_index(doc_contents)

            # 初始化BM25模型
            self.logger.info("初始化BM25模型...")
            self.bm25_model = BM25Model()
            self.bm25_model.build_index(doc_contents)

            # 初始化倒排索引
            self.logger.info("初始化倒排索引...")
            self.indexer = InvertedIndexer()
            self.indexer.add_documents(self.documents)

            self.logger.info("所有模型初始化完成")

        except Exception as e:
            self.logger.error(f"模型初始化失败: {e}")

    def _resolve_doc_id(self, doc_id):
        """将 doc_id（int 或 str）解析为列表索引，兼容各模型的不同返回格式。

        VSM/BM25 返回整数索引；
        倒排索引返回字符串 ID（如 'doc_0' 或文档自身的 id 字段）。
        """
        if isinstance(doc_id, int):
            if 0 <= doc_id < len(self.documents):
                return doc_id
        elif isinstance(doc_id, str):
            if doc_id.startswith('doc_'):
                try:
                    idx = int(doc_id.split('_', 1)[1])
                    if 0 <= idx < len(self.documents):
                        return idx
                except (ValueError, IndexError):
                    pass
            for i, doc in enumerate(self.documents):
                if isinstance(doc, dict) and doc.get('id') == doc_id:
                    return i
        return None

    def _register_routes(self):
        """注册Flask路由"""

        @self.app.route('/')
        def index():
            """主页"""
            return render_template('index.html',
                                 total_docs=len(self.documents))

        @self.app.route('/search')
        def search():
            """搜索页面"""
            query = request.args.get('q', '').strip()
            model_type = request.args.get('model', 'vsm')
            page = int(request.args.get('page', 1))
            per_page = int(request.args.get('per_page', 10))

            results = []
            total_results = 0

            if query:
                try:
                    if model_type == 'vsm' and self.vsm_model:
                        search_results = self.vsm_model.search(query, top_k=100)
                    elif model_type == 'bm25' and self.bm25_model:
                        search_results = self.bm25_model.search(query, top_k=100)
                    elif model_type == 'index' and self.indexer:
                        search_results = self.indexer.search_with_snippet(query)
                    else:
                        search_results = []

                    # 分页处理
                    total_results = len(search_results)
                    start_idx = (page - 1) * per_page
                    end_idx = start_idx + per_page
                    paginated_results = search_results[start_idx:end_idx]

                    # 格式化结果
                    for result in paginated_results:
                        doc_id = result.get('doc_id')
                        idx = self._resolve_doc_id(doc_id)
                        if idx is not None:
                            doc = self.documents[idx]
                            results.append({
                                'id': idx,
                                'title': doc.get('title', '无标题'),
                                'content': doc.get('content', ''),
                                'url': doc.get('url', ''),
                                'author': doc.get('author', '未知'),
                                'publish_time': doc.get('publish_time', ''),
                                'source': doc.get('source', '未知'),
                                'score': result.get('score', 0),
                                'snippet': result.get('snippet', '')
                            })

                except Exception as e:
                    self.logger.error(f"搜索执行失败: {e}")

            return render_template('search.html',
                                 query=query,
                                 results=results,
                                 total_results=total_results,
                                 current_page=page,
                                 per_page=per_page,
                                 model_type=model_type,
                                 total_docs=len(self.documents))

        @self.app.route('/document/<int:doc_id>')
        def document(doc_id):
            """文档详情页面"""
            if 0 <= doc_id < len(self.documents):
                doc = self.documents[doc_id]
                return render_template('document.html',
                                     doc=doc,
                                     doc_id=doc_id)
            else:
                return "文档不存在", 404

        @self.app.route('/api/search')
        def api_search():
            """搜索API接口"""
            query = request.args.get('q', '').strip()
            model_type = request.args.get('model', 'vsm')
            limit = int(request.args.get('limit', 10))

            results = []
            if query:
                try:
                    if model_type == 'vsm' and self.vsm_model:
                        search_results = self.vsm_model.search(query, top_k=limit)
                    elif model_type == 'bm25' and self.bm25_model:
                        search_results = self.bm25_model.search(query, top_k=limit)
                    else:
                        search_results = []

                    # 格式化API结果
                    for result in search_results:
                        doc_id = result.get('doc_id')
                        idx = self._resolve_doc_id(doc_id)
                        if idx is not None:
                            doc = self.documents[idx]
                            results.append({
                                'id': idx,
                                'title': doc.get('title', '无标题'),
                                'url': doc.get('url', ''),
                                'author': doc.get('author', '未知'),
                                'publish_time': doc.get('publish_time', ''),
                                'source': doc.get('source', '未知'),
                                'score': result.get('score', 0),
                                'snippet': result.get('content', '')[:200] + "..."
                            })

                except Exception as e:
                    self.logger.error(f"API搜索失败: {e}")

            return jsonify({
                'query': query,
                'results': results,
                'total': len(results),
                'timestamp': datetime.now().isoformat()
            })

        @self.app.route('/api/stats')
        def api_stats():
            """系统统计信息API"""
            stats = {
                'total_documents': len(self.documents),
                'models_available': {
                    'vsm': self.vsm_model is not None,
                    'bm25': self.bm25_model is not None,
                    'indexer': self.indexer is not None
                },
                'timestamp': datetime.now().isoformat()
            }

            if self.indexer:
                index_stats = self.indexer.get_index_stats()
                stats['index_stats'] = index_stats

            return jsonify(stats)

    def run(self, host='127.0.0.1', port=5000, debug=True):
        """运行应用"""
        self.logger.info(f"启动信息检索系统，访问地址: http://{host}:{port}")
        self.app.run(host=host, port=port, debug=debug)


def create_app():
    """创建应用实例"""
    app = IRSearchApp()
    app.load_data()
    return app


if __name__ == '__main__':
    # 直接运行
    app = create_app()
    app.run()