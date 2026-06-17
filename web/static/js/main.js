// 信息检索系统JavaScript功能 - 增强版

// 全局变量
let searchTimeout = null;
let currentSuggestions = [];
let mouseX = 0;
let mouseY = 0;

// DOM加载完成后执行
document.addEventListener('DOMContentLoaded', function() {
    initializeEnhancedFeatures();
    initializeSearch();
    initializeKeyboardShortcuts();
    setupEventListeners();
    setupAdvancedInteractions();
});

// 初始化增强功能
function initializeEnhancedFeatures() {
    setupPageAnimations();
    setupMouseTracking();
    setupScrollEffects();
    setupParticleSystem();
    setupPerformanceMonitoring();
}

// 初始化搜索功能
function initializeSearch() {
    const searchInput = document.querySelector('input[name="q"]');
    if (searchInput) {
        // 实时搜索建议
        searchInput.addEventListener('input', function(e) {
            const query = e.target.value.trim();
            if (query.length > 1) {
                clearTimeout(searchTimeout);
                searchTimeout = setTimeout(() => {
                    fetchSuggestions(query);
                }, 300);
            }
        });

        // 回车搜索
        searchInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                e.preventDefault();
                performSearch();
            }
        });
    }
}

// 获取搜索建议
function fetchSuggestions(query) {
    // 简单的本地建议（可以根据需要扩展为API调用）
    const suggestions = [
        '信息检索', '搜索引擎', '机器学习', '数据挖掘',
        '自然语言处理', '文本分类', '聚类分析', '推荐系统',
        '深度学习', '神经网络', '特征提取', '相似度计算'
    ];

    const filtered = suggestions.filter(s =>
        s.toLowerCase().includes(query.toLowerCase())
    ).slice(0, 5);

    if (filtered.length > 0) {
        showSuggestions(filtered, query);
    }
}

// 显示搜索建议
function showSuggestions(suggestions, query) {
    let suggestionsContainer = document.getElementById('search-suggestions');
    if (!suggestionsContainer) {
        suggestionsContainer = document.createElement('div');
        suggestionsContainer.id = 'search-suggestions';
        suggestionsContainer.className = 'list-group position-absolute w-100 mt-1';
        suggestionsContainer.style.zIndex = '1000';
        suggestionsContainer.style.maxHeight = '200px';
        suggestionsContainer.style.overflowY = 'auto';

        const searchInput = document.querySelector('input[name="q"]');
        searchInput.parentNode.style.position = 'relative';
        searchInput.parentNode.appendChild(suggestionsContainer);
    }

    suggestionsContainer.innerHTML = suggestions.map(suggestion => `
        <a href="#" class="list-group-item list-group-item-action suggestion-item"
           onclick="selectSuggestion('${suggestion}')">
            <i class="fas fa-search text-muted me-2"></i>
            ${highlightText(suggestion, query)}
        </a>
    `).join('');

    suggestionsContainer.style.display = 'block';
}

// 选择建议
function selectSuggestion(suggestion) {
    const searchInput = document.querySelector('input[name="q"]');
    searchInput.value = suggestion;
    hideSuggestions();
    performSearch();
}

// 隐藏建议
function hideSuggestions() {
    const suggestionsContainer = document.getElementById('search-suggestions');
    if (suggestionsContainer) {
        suggestionsContainer.style.display = 'none';
    }
}

// 高亮文本
function highlightText(text, query) {
    const regex = new RegExp(`(${query})`, 'gi');
    return text.replace(regex, '<mark>$1</mark>');
}

// 执行搜索
function performSearch() {
    const searchForm = document.querySelector('form[action*="search"]');
    if (searchForm) {
        searchForm.submit();
    }
}

// 初始化键盘快捷键
function initializeKeyboardShortcuts() {
    document.addEventListener('keydown', function(e) {
        // Ctrl+K 聚焦搜索框
        if (e.ctrlKey && e.key === 'k') {
            e.preventDefault();
            const searchInput = document.querySelector('input[name="q"]');
            if (searchInput) {
                searchInput.focus();
            }
        }

        // Esc 隐藏建议
        if (e.key === 'Escape') {
            hideSuggestions();
        }

        // 在搜索结果页面支持键盘导航
        if (window.location.pathname.includes('search')) {
            // j/k 上下导航
            if (e.key === 'j' && !e.ctrlKey && !e.altKey) {
                e.preventDefault();
                navigateResults('next');
            } else if (e.key === 'k' && !e.ctrlKey && !e.altKey) {
                e.preventDefault();
                navigateResults('prev');
            }
        }
    });
}

// 导航搜索结果
function navigateResults(direction) {
    const results = document.querySelectorAll('.search-result');
    if (results.length === 0) return;

    let currentIndex = -1;
    results.forEach((result, index) => {
        if (result.classList.contains('active')) {
            currentIndex = index;
        }
    });

    if (direction === 'next') {
        currentIndex = (currentIndex + 1) % results.length;
    } else {
        currentIndex = (currentIndex - 1 + results.length) % results.length;
    }

    // 移除之前的高亮
    results.forEach(result => result.classList.remove('active'));

    // 高亮当前结果
    results[currentIndex].classList.add('active');
    results[currentIndex].scrollIntoView({ behavior: 'smooth', block: 'center' });

    // 聚焦标题链接
    const titleLink = results[currentIndex].querySelector('.card-title a');
    if (titleLink) {
        titleLink.focus();
    }
}

// 设置事件监听器
function setupEventListeners() {
    // 点击页面其他地方隐藏搜索建议
    document.addEventListener('click', function(e) {
        if (!e.target.closest('.search-form')) {
            hideSuggestions();
        }
    });

    // 窗口失焦时隐藏建议
    window.addEventListener('blur', hideSuggestions);

    // 搜索表单提交时隐藏建议
    const searchForm = document.querySelector('form[action*="search"]');
    if (searchForm) {
        searchForm.addEventListener('submit', hideSuggestions);
    }

    // 设置模型切换的即时预览
    const modelSelect = document.querySelector('select[name="model"]');
    if (modelSelect) {
        modelSelect.addEventListener('change', function() {
            const descriptions = {
                'vsm': '基于TF-IDF的向量空间模型，适合中文文档',
                'bm25': '考虑词频饱和的概率模型，效果通常更好',
                'index': '基于倒排索引的布尔检索，支持复杂查询'
            };

            let descContainer = document.getElementById('model-description');
            if (!descContainer) {
                descContainer = document.createElement('div');
                descContainer.id = 'model-description';
                descContainer.className = 'text-muted small mt-2';
                modelSelect.parentNode.appendChild(descContainer);
            }

            descContainer.innerHTML = `
                <i class="fas fa-info-circle"></i> ${descriptions[this.value] || ''}
            `;
        });

        // 触发一次change事件显示初始描述
        modelSelect.dispatchEvent(new Event('change'));
    }

    // 添加搜索历史功能
    setupSearchHistory();
}

// 设置搜索历史
function setupSearchHistory() {
    const searchInput = document.querySelector('input[name="q"]');
    if (!searchInput) return;

    // 从localStorage加载搜索历史
    const history = JSON.parse(localStorage.getItem('searchHistory') || '[]');

    // 显示历史按钮
    const historyBtn = document.createElement('button');
    historyBtn.type = 'button';
    historyBtn.className = 'btn btn-outline-secondary btn-sm ms-2';
    historyBtn.innerHTML = '<i class="fas fa-history"></i>';
    historyBtn.title = '搜索历史';

    const searchGroup = searchInput.closest('.input-group');
    if (searchGroup) {
        searchGroup.appendChild(historyBtn);
    }

    // 历史按钮点击事件
    historyBtn.addEventListener('click', function(e) {
        e.preventDefault();
        showSearchHistory(history);
    });

    // 保存搜索历史
    const searchForm = document.querySelector('form[action*="search"]');
    if (searchForm) {
        searchForm.addEventListener('submit', function() {
            const query = searchInput.value.trim();
            if (query && !history.includes(query)) {
                history.unshift(query);
                // 只保留最近10个搜索
                history.splice(10);
                localStorage.setItem('searchHistory', JSON.stringify(history));
            }
        });
    }
}

// 显示搜索历史
function showSearchHistory(history) {
    if (history.length === 0) {
        alert('暂无搜索历史');
        return;
    }

    const historyHtml = history.map((query, index) => `
        <a href="#" class="list-group-item list-group-item-action d-flex justify-content-between align-items-center"
           onclick="selectHistoryItem('${query}')">
            <span><i class="fas fa-clock text-muted me-2"></i>${query}</span>
            <button type="button" class="btn btn-sm btn-outline-danger"
                    onclick="event.stopPropagation(); removeHistoryItem(${index})">
                <i class="fas fa-times"></i>
            </button>
        </a>
    `).join('');

    const modal = document.createElement('div');
    modal.className = 'modal fade show';
    modal.style.display = 'block';
    modal.innerHTML = `
        <div class="modal-dialog">
            <div class="modal-content">
                <div class="modal-header">
                    <h5 class="modal-title">搜索历史</h5>
                    <button type="button" class="btn-close" onclick="closeHistoryModal()"></button>
                </div>
                <div class="modal-body p-0">
                    <div class="list-group list-group-flush">
                        ${historyHtml}
                    </div>
                </div>
                <div class="modal-footer">
                    <button type="button" class="btn btn-secondary" onclick="closeHistoryModal()">关闭</button>
                    <button type="button" class="btn btn-danger" onclick="clearSearchHistory()">清空历史</button>
                </div>
            </div>
        </div>
    </div>

    const backdrop = document.createElement('div');
    backdrop.className = 'modal-backdrop fade show';

    document.body.appendChild(backdrop);
    document.body.appendChild(modal);
    document.body.style.overflow = 'hidden';
}

// 选择历史项目
function selectHistoryItem(query) {
    const searchInput = document.querySelector('input[name="q"]');
    if (searchInput) {
        searchInput.value = query;
        closeHistoryModal();
        performSearch();
    }
}

// 移除历史项目
function removeHistoryItem(index) {
    const history = JSON.parse(localStorage.getItem('searchHistory') || '[]');
    history.splice(index, 1);
    localStorage.setItem('searchHistory', JSON.stringify(history));
    closeHistoryModal();
    showSearchHistory(history);
}

// 清空搜索历史
function clearSearchHistory() {
    localStorage.removeItem('searchHistory');
    closeHistoryModal();
}

// 关闭历史模态框
function closeHistoryModal() {
    const modal = document.querySelector('.modal.fade.show');
    const backdrop = document.querySelector('.modal-backdrop.fade.show');

    if (modal) modal.remove();
    if (backdrop) backdrop.remove();
    document.body.style.overflow = '';
}

// API相关功能
function fetchApiStats() {
    fetch('/api/stats')
        .then(response => response.json())
        .then(data => {
            updateStatsDisplay(data);
        })
        .catch(error => {
            console.error('获取统计信息失败:', error);
        });
}

function updateStatsDisplay(stats) {
    const statsContainer = document.getElementById('system-stats');
    if (!statsContainer) return;

    statsContainer.innerHTML = `
        <div class="row text-center">
            <div class="col-4">
                <div class="h4 text-primary">${stats.total_documents}</div>
                <div class="small text-muted">文档总数</div>
            </div>
            <div class="col-4">
                <div class="h4 text-success">${Object.values(stats.models_available).filter(Boolean).length}</div>
                <div class="small text-muted">可用模型</div>
            </div>
            <div class="col-4">
                <div class="h4 text-info">${stats.index_stats ? stats.index_stats.vocabulary_size : 0}</div>
                <div class="small text-muted">词汇量</div>
            </div>
        </div>
    `;
}

// 性能监控
function measureSearchPerformance() {
    if (window.performance) {
        const navigation = performance.getEntriesByType('navigation')[0];
        if (navigation) {
            console.log('页面加载时间:', navigation.loadEventEnd - navigation.loadEventStart, 'ms');
            console.log('DNS查询时间:', navigation.domainLookupEnd - navigation.domainLookupStart, 'ms');
            console.log('DOM内容加载时间:', navigation.domContentLoadedEventEnd - navigation.domContentLoadedEventStart, 'ms');
        }
    }
}

// 错误处理
window.addEventListener('error', function(e) {
    console.error('JavaScript错误:', e.error);
    // 可以在这里发送错误报告到服务器
});

// 页面卸载时清理
window.addEventListener('beforeunload', function() {
    clearTimeout(searchTimeout);
});

// === 增强交互功能 ===

// 页面动画设置
function setupPageAnimations() {
    // 渐进式加载动画
    const elements = document.querySelectorAll('.card, .feature-icon, .search-form');
    elements.forEach((element, index) => {
        element.style.opacity = '0';
        element.style.transform = 'translateY(30px)';
        element.style.transition = 'all 0.8s cubic-bezier(0.68, -0.55, 0.265, 1.55)';

        setTimeout(() => {
            element.style.opacity = '1';
            element.style.transform = 'translateY(0)';
        }, index * 100);
    });

    // 统计数字动画
    animateNumbers();
}

// 鼠标跟踪效果
function setupMouseTracking() {
    document.addEventListener('mousemove', (e) => {
        mouseX = e.clientX;
        mouseY = e.clientY;

        // 卡片3D效果
        const cards = document.querySelectorAll('.card-3d, .feature-icon');
        cards.forEach(card => {
            const rect = card.getBoundingClientRect();
            const centerX = rect.left + rect.width / 2;
            const centerY = rect.top + rect.height / 2;
            const rotateX = (mouseY - centerY) / 20;
            const rotateY = (mouseX - centerX) / 20;

            if (isElementInViewport(card)) {
                card.style.transform = `perspective(1000px) rotateX(${-rotateX}deg) rotateY(${rotateY}deg)`;
            }
        });
    });
}

// 滚动效果
function setupScrollEffects() {
    const observerOptions = {
        threshold: 0.1,
        rootMargin: '0px 0px -50px 0px'
    };

    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add('animate-in');
                entry.target.style.opacity = '1';
                entry.target.style.transform = 'translateY(0) scale(1)';
            }
        });
    }, observerOptions);

    // 观察所有需要动画的元素
    const animateElements = document.querySelectorAll('[data-animate]');
    animateElements.forEach(element => {
        element.style.opacity = '0';
        element.style.transform = 'translateY(50px) scale(0.95)';
        observer.observe(element);
    });
}

// 粒子系统
function setupParticleSystem() {
    const canvas = document.createElement('canvas');
    canvas.style.position = 'fixed';
    canvas.style.top = '0';
    canvas.style.left = '0';
    canvas.style.width = '100%';
    canvas.style.height = '100%';
    canvas.style.pointerEvents = 'none';
    canvas.style.zIndex = '-1';
    document.body.appendChild(canvas);

    const ctx = canvas.getContext('2d');
    canvas.width = window.innerWidth;
    canvas.height = window.innerHeight;

    const particles = [];
    const particleCount = 50;

    // 创建粒子
    for (let i = 0; i < particleCount; i++) {
        particles.push({
            x: Math.random() * canvas.width,
            y: Math.random() * canvas.height,
            vx: (Math.random() - 0.5) * 0.5,
            vy: (Math.random() - 0.5) * 0.5,
            size: Math.random() * 3 + 1,
            opacity: Math.random() * 0.5 + 0.2,
            color: `rgba(${Math.random() * 100 + 100}, ${Math.random() * 100 + 150}, 255, 0.6)`
        });
    }

    function animateParticles() {
        ctx.clearRect(0, 0, canvas.width, canvas.height);

        particles.forEach(particle => {
            particle.x += particle.vx;
            particle.y += particle.vy;

            // 边界检测
            if (particle.x < 0 || particle.x > canvas.width) particle.vx *= -1;
            if (particle.y < 0 || particle.y > canvas.height) particle.vy *= -1;

            // 鼠标交互
            const dx = mouseX - particle.x;
            const dy = mouseY - particle.y;
            const distance = Math.sqrt(dx * dx + dy * dy);

            if (distance < 100) {
                const force = (100 - distance) / 100;
                particle.vx += dx * force * 0.0001;
                particle.vy += dy * force * 0.0001;
            }

            // 绘制粒子
            ctx.beginPath();
            ctx.arc(particle.x, particle.y, particle.size, 0, Math.PI * 2);
            ctx.fillStyle = particle.color;
            ctx.globalAlpha = particle.opacity;
            ctx.fill();
        });

        requestAnimationFrame(animateParticles);
    }

    animateParticles();

    // 响应窗口大小变化
    window.addEventListener('resize', () => {
        canvas.width = window.innerWidth;
        canvas.height = window.innerHeight;
    });
}

// 数字动画
function animateNumbers() {
    const numberElements = document.querySelectorAll('.number-animate');
    numberElements.forEach(element => {
        const target = parseInt(element.textContent);
        let current = 0;
        const duration = 2000;
        const steps = 60;
        const increment = target / steps;

        const timer = setInterval(() => {
            current += increment;
            if (current >= target) {
                element.textContent = target;
                clearInterval(timer);
            } else {
                element.textContent = Math.floor(current);
            }
        }, duration / steps);
    });
}

// 高级交互设置
function setupAdvancedInteractions() {
    setupRippleEffects();
    setupHoverEffects();
    setupFormEnhancements();
    setupNavigationEffects();
}

// 波纹效果
function setupRippleEffects() {
    const clickableElements = document.querySelectorAll('.btn, .card, .feature-icon, .search-result');
    clickableElements.forEach(element => {
        element.addEventListener('click', function(e) {
            createRipple(e, this);
        });
    });
}

function createRipple(event, element) {
    const ripple = document.createElement('span');
    const rect = element.getBoundingClientRect();
    const size = Math.max(rect.width, rect.height);
    const x = event.clientX - rect.left - size / 2;
    const y = event.clientY - rect.top - size / 2;

    ripple.style.cssText = `
        position: absolute;
        width: ${size}px;
        height: ${size}px;
        left: ${x}px;
        top: ${y}px;
        background: radial-gradient(circle, rgba(255,255,255,0.8) 0%, transparent 70%);
        border-radius: 50%;
        transform: scale(0);
        animation: rippleEffect 0.6s ease-out;
        pointer-events: none;
    `;

    element.style.position = 'relative';
    element.style.overflow = 'hidden';
    element.appendChild(ripple);

    setTimeout(() => ripple.remove(), 600);
}

// 悬停效果
function setupHoverEffects() {
    const cards = document.querySelectorAll('.card');
    cards.forEach(card => {
        card.addEventListener('mouseenter', function() {
            this.style.transform = 'translateY(-10px) scale(1.02)';
            this.style.boxShadow = '0 20px 40px rgba(0,0,0,0.15)';
        });

        card.addEventListener('mouseleave', function() {
            this.style.transform = 'translateY(0) scale(1)';
            this.style.boxShadow = '0 5px 15px rgba(0,0,0,0.1)';
        });
    });
}

// 表单增强
function setupFormEnhancements() {
    const inputs = document.querySelectorAll('input, select, textarea');
    inputs.forEach(input => {
        input.addEventListener('focus', function() {
            this.parentElement.classList.add('focused');
            this.style.transform = 'scale(1.02)';
        });

        input.addEventListener('blur', function() {
            this.parentElement.classList.remove('focused');
            this.style.transform = 'scale(1)';
        });
    });
}

// 导航效果
function setupNavigationEffects() {
    const navLinks = document.querySelectorAll('.nav-link');
    navLinks.forEach(link => {
        link.addEventListener('mouseenter', function() {
            this.style.transform = 'translateY(-2px)';
            this.style.textShadow = '0 5px 15px rgba(255,255,255,0.5)';
        });

        link.addEventListener('mouseleave', function() {
            this.style.transform = 'translateY(0)';
            this.style.textShadow = 'none';
        });
    });
}

// 性能监控
function setupPerformanceMonitoring() {
    if ('performance' in window) {
        window.addEventListener('load', function() {
            setTimeout(() => {
                const perfData = performance.getEntriesByType('navigation')[0];
                console.log('页面性能指标:', {
                    '加载时间': perfData.loadEventEnd - perfData.loadEventStart + 'ms',
                    'DOM解析时间': perfData.domContentLoadedEventEnd - perfData.domContentLoadedEventStart + 'ms',
                    '重定向时间': perfData.redirectEnd - perfData.redirectStart + 'ms'
                });
            }, 0);
        });
    }
}

// 工具函数
function isElementInViewport(element) {
    const rect = element.getBoundingClientRect();
    return (
        rect.top >= 0 &&
        rect.left >= 0 &&
        rect.bottom <= (window.innerHeight || document.documentElement.clientHeight) &&
        rect.right <= (window.innerWidth || document.documentElement.clientWidth)
    );
}

// 添加CSS动画样式
const enhancedStyles = document.createElement('style');
enhancedStyles.textContent = `
    @keyframes rippleEffect {
        to {
            transform: scale(4);
            opacity: 0;
        }
    }

    .focused {
        transform: scale(1.02);
        transition: all 0.3s ease;
    }

    [data-animate] {
        transition: all 0.8s cubic-bezier(0.68, -0.55, 0.265, 1.55);
    }

    .animate-in {
        animation: slideInUp 0.8s ease-out;
    }

    @keyframes slideInUp {
        from {
            opacity: 0;
            transform: translateY(50px);
        }
        to {
            opacity: 1;
            transform: translateY(0);
        }
    }

    .card {
        transition: all 0.4s cubic-bezier(0.68, -0.55, 0.265, 1.55) !important;
    }

    .search-result {
        transition: all 0.5s cubic-bezier(0.68, -0.55, 0.265, 1.55) !important;
    }
`;
document.head.appendChild(enhancedStyles);

// 导出全局函数
window.selectSuggestion = selectSuggestion;
window.selectHistoryItem = selectHistoryItem;
window.removeHistoryItem = removeHistoryItem;
window.clearSearchHistory = clearSearchHistory;
window.closeHistoryModal = closeHistoryModal;
window.performSearch = performSearch;