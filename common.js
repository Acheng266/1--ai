/**
 * ================================================================
 * Agent Boss 公共脚本
 * 所有页面共用的工具函数、通知系统、导航高亮
 * ================================================================
 */

(function () {
    'use strict';

    // ================================================================
    // 页面文件名映射（统一约定）
    // ================================================================
    const PAGE_MAP = {
        'index.html': '首页',
        'dashboard.html': '总控中心',
        'agent.html': '智能体',
        'knowledge.html': '知识库',
        'workflow.html': '工作流',
        'project.html': '项目中心',
        'auth.html': '权限中心'
    };

    // ================================================================
    // Toast 通知系统
    // ================================================================
    window.Toast = {
        _container: null,

        _ensure_container() {
            if (!this._container) {
                this._container = document.createElement('div');
                this._container.style.cssText = 'position:fixed;top:20px;right:20px;z-index:99999;display:flex;flex-direction:column;gap:8px;';
                document.body.appendChild(this._container);
            }
        },

        show(message, type = 'success', duration = 3000) {
            this._ensure_container();

            const colors = {
                success: { bg: 'rgba(0,208,132,0.15)', border: '#00d084', icon: '✅' },
                error: { bg: 'rgba(239,68,68,0.15)', border: '#ef4444', icon: '❌' },
                warning: { bg: 'rgba(251,191,36,0.15)', border: '#fbbf24', icon: '⚠️' },
                info: { bg: 'rgba(59,130,246,0.15)', border: '#3b82f6', icon: 'ℹ️' }
            };
            const c = colors[type] || colors.info;

            const el = document.createElement('div');
            el.style.cssText = `
                background:${c.bg};border:1px solid ${c.border};border-radius:10px;
                padding:12px 18px;color:#e2e8f0;font-size:13px;font-weight:500;
                backdrop-filter:blur(12px);display:flex;align-items:center;gap:8px;
                animation:fadeIn 0.3s ease-out;max-width:360px;
                box-shadow:0 8px 25px rgba(0,0,0,0.3);
            `;
            el.innerHTML = `<span>${c.icon}</span><span>${message}</span>`;

            this._container.appendChild(el);

            setTimeout(() => {
                el.style.opacity = '0';
                el.style.transform = 'translateX(100px)';
                el.style.transition = 'all 0.3s';
                setTimeout(() => el.remove(), 300);
            }, duration);
        },

        success(msg) { this.show(msg, 'success'); },
        error(msg) { this.show(msg, 'error'); },
        warning(msg) { this.show(msg, 'warning'); },
        info(msg) { this.show(msg, 'info'); }
    };

    // ================================================================
    // 确认对话框（美化版）
    // ================================================================
    window.Confirm = function (message) {
        return new Promise((resolve) => {
            // 简单版本，直接用原生confirm
            resolve(confirm(message));
        });
    };

    // ================================================================
    // 导航高亮
    // ================================================================
    function highlight_nav() {
        const current = window.location.pathname.split('/').pop() || 'index.html';
        document.querySelectorAll('a[href]').forEach(a => {
            const href = a.getAttribute('href');
            if (href === current) {
                a.classList.add('active');
            }
        });
    }

    // ================================================================
    // 移动端侧边栏切换
    // ================================================================
    window.toggleSidebar = function () {
        const sidebar = document.getElementById('sidebar');
        if (sidebar) {
            sidebar.classList.toggle('show');
        }
    };

    // ================================================================
    // 格式化工具
    // ================================================================
    window.FormatUtil = {
        /** 文件大小 */
        fileSize(bytes) {
            if (!bytes || bytes === 0) return '0 B';
            const units = ['B', 'KB', 'MB', 'GB'];
            const i = Math.floor(Math.log(bytes) / Math.log(1024));
            return (bytes / Math.pow(1024, i)).toFixed(1) + ' ' + units[i];
        },

        /** 相对时间 */
        timeAgo(dateStr) {
            const now = new Date();
            const date = new Date(dateStr);
            const diff = Math.floor((now - date) / 1000);
            if (diff < 60) return '刚刚';
            if (diff < 3600) return Math.floor(diff / 60) + '分钟前';
            if (diff < 86400) return Math.floor(diff / 3600) + '小时前';
            if (diff < 604800) return Math.floor(diff / 86400) + '天前';
            return date.toLocaleDateString('zh-CN');
        },

        /** 首字母 */
        initials(name) {
            return name ? name.charAt(0).toUpperCase() : '?';
        }
    };

    // ================================================================
    // 页面加载完成
    // ================================================================
    document.addEventListener('DOMContentLoaded', () => {
        highlight_nav();

        // 注入fadeIn动画（如果common.css未加载）
        if (!document.querySelector('style[data-common]')) {
            const style = document.createElement('style');
            style.dataset.common = '1';
            style.textContent = '@keyframes fadeIn{from{opacity:0;transform:translateY(10px);}to{opacity:1;transform:translateY(0);}}';
            document.head.appendChild(style);
        }
    });

})();