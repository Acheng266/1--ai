/**
 * ================================================================
 * Agent Boss - 统一前端 API 接口层 v2.1（修正版）
 * 修正：base_url 指向后端、_request 方法路由路径与 FastAPI 完全对齐
 * ================================================================
 */

const API = (function () {

    const CONFIG = {
        base_url: 'http://localhost:8000/api',  // ← 已改为后端地址
        timeout: 15000,
        storage_prefix: 'agentboss_',
        version: '2.1',
        debug: true,
        use_backend: true  // true=调后端，false=用localStorage
    };

    const KEYS = {
        AGENT_CATEGORIES: 'agent_categories', AGENTS: 'agents', MODELS: 'models',
        KNOWLEDGE_BASES: 'knowledge_bases', KB_CATEGORIES: 'kb_categories',
        KB_DOCUMENTS: 'kb_documents', WF_CATEGORIES: 'wf_categories',
        WORKFLOWS: 'workflows', PJ_CATEGORIES: 'pj_categories', PROJECTS: 'projects',
        ROLES: 'roles', USERS: 'users', OPERATION_LOGS: 'operation_logs',
        SETTINGS: 'settings', DASHBOARD_CACHE: 'dashboard_cache'
    };

    // ================================================================
    // 底层工具
    // ================================================================

    function _log(method, path, data) {
        if (CONFIG.debug) {
            console.log(`%c[API] %c${method} %c${path}`, 'color:#00d084;font-weight:bold;', 'color:#3b82f6;font-weight:bold;', 'color:#e2e8f0;', data !== undefined ? data : '');
        }
    }

    function _skey(key) { return CONFIG.storage_prefix + key; }
    function _sget(key) { try { const r = localStorage.getItem(_skey(key)); return r ? JSON.parse(r) : null; } catch(e) { return null; } }
    function _sset(key, data) { try { localStorage.setItem(_skey(key), JSON.stringify(data)); return true; } catch(e) { return false; } }

    function _gen_id() { return Date.now().toString(36) + Math.random().toString(36).substr(2, 8); }
    function _timestamp() { return new Date().toISOString(); }
    function _format_time() { return new Date().toLocaleString('zh-CN', { year:'numeric', month:'2-digit', day:'2-digit', hour:'2-digit', minute:'2-digit', second:'2-digit' }); }

    function _ok(data, message) { return { code: 200, success: true, data: data, message: message || 'ok', time: _timestamp() }; }
    function _err(message, code) { return { code: code || 500, success: false, data: null, message: message || 'error', time: _timestamp() }; }

    /**
     * 统一HTTP请求
     */
    async function _request(method, path, body) {
        _log(method, path, body);

        if (!CONFIG.use_backend || !CONFIG.base_url) {
            return null; // 降级到localStorage
        }

        try {
            const opts = {
                method: method,
                headers: { 'Content-Type': 'application/json' }
            };
            if (body && method !== 'GET') {
                opts.body = JSON.stringify(body);
            }

            const controller = new AbortController();
            const tid = setTimeout(() => controller.abort(), CONFIG.timeout);
            opts.signal = controller.signal;

            const url = CONFIG.base_url + path;
            const resp = await fetch(url, opts);
            clearTimeout(tid);

            const data = await resp.json();
            return data; // 后端已返回统一格式 {code, success, data, message}

        } catch (err) {
            if (err.name === 'AbortError') return _err('请求超时', 408);
            console.warn(`[API] 后端请求失败，降级到本地: ${err.message}`);
            return null; // 返回null表示降级
        }
    }

    /**
     * 智能请求：先请求后端，失败则降级localStorage
     */
    async function _smart(method, path, body, local_fn) {
        const result = await _request(method, path, body);
        if (result && result.code !== undefined) return result;
        // 降级到本地
        if (local_fn) return local_fn();
        return _err('请求失败');
    }

    // ================================================================
    // 通用本地CRUD
    // ================================================================

    function _local_crud(storage_key) {
        return {
            async get_all() { return _ok(_sget(storage_key) || []); },
            async get_by_id(id) { const list = _sget(storage_key) || []; const item = list.find(x => x.id === id); return item ? _ok(item) : _err('未找到', 404); },
            async create(data) { const list = _sget(storage_key) || []; const item = { id: data.id || _gen_id(), ...data, created_at: _timestamp(), updated_at: _timestamp() }; list.push(item); _sset(storage_key, list); return _ok(item, '创建成功'); },
            async update(id, data) { const list = _sget(storage_key) || []; const idx = list.findIndex(x => x.id === id); if (idx === -1) return _err('未找到', 404); list[idx] = { ...list[idx], ...data, updated_at: _timestamp() }; _sset(storage_key, list); return _ok(list[idx], '更新成功'); },
            async remove(id) { let list = _sget(storage_key) || []; const item = list.find(x => x.id === id); list = list.filter(x => x.id !== id); _sset(storage_key, list); return _ok(item, '删除成功'); },
            async batch_remove(ids) { let list = _sget(storage_key) || []; const set = new Set(ids); list = list.filter(x => !set.has(x.id)); _sset(storage_key, list); return _ok(null, '批量删除成功'); },
            async set_all(data) { _sset(storage_key, data); return _ok(data, '保存成功'); },
            async search(keyword, fields) { const list = _sget(storage_key) || []; if (!keyword) return _ok(list); const q = keyword.toLowerCase(); return _ok(list.filter(item => fields.some(f => item[f] && String(item[f]).toLowerCase().includes(q)))); }
        };
    }

    // ================================================================
    // 一、智能体模块
    // ================================================================

    const _la = _local_crud(KEYS.AGENTS);
    const _lac = _local_crud(KEYS.AGENT_CATEGORIES);

    const Agent = {
        category: {
            async get_all() { return _smart('GET', '/agents/categories', null, _lac.get_all); },
            async create(data) { return _smart('POST', '/agents/categories', data, () => _lac.create(data)); },
            async update(id, data) { return _smart('PUT', `/agents/categories/${id}`, data, () => _lac.update(id, data)); },
            async remove(id) { return _smart('DELETE', `/agents/categories/${id}`, null, () => _lac.remove(id)); },
            async set_all(data) { return _smart('PUT', '/agents/categories/all', data, () => _lac.set_all(data)); },
            async swap_order(from_id, to_id) { return _smart('PUT', '/agents/categories/swap', { from_id, to_id }); }
        },

        async get_all() { return _smart('GET', '/agents/', null, _la.get_all); },
        async get(id) { return _smart('GET', `/agents/${id}`, null, () => _la.get_by_id(id)); },
        async create(data) { return _smart('POST', '/agents/', data, () => _la.create(data)); },
        async update(id, data) { return _smart('PUT', `/agents/${id}`, data, () => _la.update(id, data)); },
        async remove(id) { return _smart('DELETE', `/agents/${id}`, null, () => _la.remove(id)); },
        async batch_remove(ids) { return _smart('POST', '/agents/batch_remove', { ids }, () => _la.batch_remove(ids)); },
        async set_all(data) { return _smart('PUT', '/agents/all', { data }, () => _la.set_all(data)); },
        async search(keyword) { return _smart('GET', `/agents/search?keyword=${encodeURIComponent(keyword)}`, null, () => _la.search(keyword, ['name', 'desc'])); },
        async batch_move_category(ids, category_id) { return _smart('POST', '/agents/batch_move', { ids, category_id }); },
        async toggle_status(id) { return _smart('PUT', `/agents/${id}/toggle_status`); },
        async save_prompt(id, prompt_text) { return _smart('PUT', `/agents/${id}/prompt`, { prompt_text }); },
        async bind_knowledge(id, kb_ids) { return _smart('PUT', `/agents/${id}/knowledge`, { kb_ids }); },
        async bind_model(id, model_id) { return _smart('PUT', `/agents/${id}/model`, { model_id }); },
        async add_corpus(id, question, answer) { return _smart('POST', `/agents/${id}/corpus`, { question, answer }); },
        async remove_corpus(agent_id, corpus_index) { return _smart('DELETE', `/agents/${agent_id}/corpus/${corpus_index}`); },
        async auto_train(id, train_type) { return _smart('POST', `/agents/${id}/train`, { train_type }); },
        async save_style(id, style) { return _smart('PUT', `/agents/${id}/style`, { style }); },
        async add_answer_log(id, question, answer) { return _smart('POST', `/agents/${id}/chat`, { message: question }); },
        async chat(id, message) { return _smart('POST', `/agents/${id}/chat`, { message }); }
    };

    // ================================================================
    // 二、模型管理
    // ================================================================

    const _lm = _local_crud(KEYS.MODELS);

    const Model = {
        async get_all() { return _smart('GET', '/models/', null, _lm.get_all); },
        async get(id) { return _smart('GET', `/models/${id}`, null, () => _lm.get_by_id(id)); },
        async create(data) { return _smart('POST', '/models/', data, () => _lm.create(data)); },
        async update(id, data) { return _smart('PUT', `/models/${id}`, data, () => _lm.update(id, data)); },
        async remove(id) { return _smart('DELETE', `/models/${id}`, null, () => _lm.remove(id)); },
        async set_all(data) { return _smart('PUT', '/models/all', { data }, () => _lm.set_all(data)); },
        async test_connection(id) { return _smart('POST', `/models/${id}/test`); },
        async test_all() { return _smart('POST', '/models/test_all'); }
    };

    // ================================================================
    // 三、知识库
    // ================================================================

    const _lkc = _local_crud(KEYS.KB_CATEGORIES);
    const _lkd = _local_crud(KEYS.KB_DOCUMENTS);

    const Knowledge = {
        category: {
            async get_all() { return _smart('GET', '/knowledge/categories', null, _lkc.get_all); },
            async create(data) { return _smart('POST', '/knowledge/categories', data, () => _lkc.create(data)); },
            async update(id, data) { return _smart('PUT', `/knowledge/categories/${id}`, data, () => _lkc.update(id, data)); },
            async remove(id) { return _smart('DELETE', `/knowledge/categories/${id}`, null, () => _lkc.remove(id)); },
            async set_all(data) { return _smart('PUT', '/knowledge/categories/all', data, () => _lkc.set_all(data)); }
        },
        async get_all() { return _smart('GET', '/knowledge/', null, _lkd.get_all); },
        async get(id) { return _smart('GET', `/knowledge/${id}`, null, () => _lkd.get_by_id(id)); },
        async create(data) { return _smart('POST', '/knowledge/', data, () => _lkd.create(data)); },
        async update(id, data) { return _smart('PUT', `/knowledge/${id}`, data, () => _lkd.update(id, data)); },
        async remove(id) { return _smart('DELETE', `/knowledge/${id}`, null, () => _lkd.remove(id)); },
        async batch_remove(ids) { return _smart('POST', '/knowledge/batch_remove', { ids }, () => _lkd.batch_remove(ids)); },
        async set_all(data) { return _smart('PUT', '/knowledge/all', { data }, () => _lkd.set_all(data)); },
        async search(keyword) { return _smart('GET', `/knowledge/search?keyword=${encodeURIComponent(keyword)}`, null, () => _lkd.search(keyword, ['name', 'content'])); },
        async get_by_category(cat_id) { return _smart('GET', `/knowledge/category/${cat_id}`); },
        async upload(file_data) { return _smart('POST', '/knowledge/upload', file_data); },
        async get_stats() { return _smart('GET', '/knowledge/stats'); }
    };

    // ================================================================
    // 四、工作流
    // ================================================================

    const _lwc = _local_crud(KEYS.WF_CATEGORIES);
    const _lw = _local_crud(KEYS.WORKFLOWS);

    const Workflow = {
        category: {
            async get_all() { return _smart('GET', '/workflows/categories', null, _lwc.get_all); },
            async create(data) { return _smart('POST', '/workflows/categories', data, () => _lwc.create(data)); },
            async update(id, data) { return _smart('PUT', `/workflows/categories/${id}`, data, () => _lwc.update(id, data)); },
            async remove(id) { return _smart('DELETE', `/workflows/categories/${id}`, null, () => _lwc.remove(id)); },
            async set_all(data) { return _smart('PUT', '/workflows/categories/all', data, () => _lwc.set_all(data)); }
        },
        async get_all() { return _smart('GET', '/workflows/', null, _lw.get_all); },
        async get(id) { return _smart('GET', `/workflows/${id}`, null, () => _lw.get_by_id(id)); },
        async create(data) { return _smart('POST', '/workflows/', data, () => _lw.create(data)); },
        async update(id, data) { return _smart('PUT', `/workflows/${id}`, data, () => _lw.update(id, data)); },
        async remove(id) { return _smart('DELETE', `/workflows/${id}`, null, () => _lw.remove(id)); },
        async set_all(data) { return _smart('PUT', '/workflows/all', { data }, () => _lw.set_all(data)); },
        async search(keyword) { return _smart('GET', `/workflows/?keyword=${encodeURIComponent(keyword)}`, null, () => _lw.search(keyword, ['name', 'description'])); },
        async toggle_status(id) { return _smart('PUT', `/workflows/${id}/toggle_status`); },
        async save_canvas(id, nodes, connections) { return _smart('PUT', `/workflows/${id}/canvas`, { nodes, connections }); },
        async add_node(wid, node_data) { return _smart('POST', `/workflows/${wid}/nodes`, node_data); },
        async remove_node(wid, nid) { return _smart('DELETE', `/workflows/${wid}/nodes/${nid}`); },
        async add_connection(wid, from_id, to_id) { return _smart('POST', `/workflows/${wid}/connections`, { from_id, to_id }); },
        async execute(id) { return _smart('POST', `/workflows/${id}/execute`); },
        async get_stats() { return _smart('GET', '/workflows/stats'); }
    };

    // ================================================================
    // 五、项目中心
    // ================================================================

    const _lpc = _local_crud(KEYS.PJ_CATEGORIES);
    const _lp = _local_crud(KEYS.PROJECTS);

    const Project = {
        category: {
            async get_all() { return _smart('GET', '/projects/categories', null, _lpc.get_all); },
            async create(data) { return _smart('POST', '/projects/categories', data, () => _lpc.create(data)); },
            async update(id, data) { return _smart('PUT', `/projects/categories/${id}`, data, () => _lpc.update(id, data)); },
            async remove(id) { return _smart('DELETE', `/projects/categories/${id}`, null, () => _lpc.remove(id)); },
            async set_all(data) { return _smart('PUT', '/projects/categories/all', data, () => _lpc.set_all(data)); }
        },
        async get_all() { return _smart('GET', '/projects/', null, _lp.get_all); },
        async get(id) { return _smart('GET', `/projects/${id}`, null, () => _lp.get_by_id(id)); },
        async create(data) { return _smart('POST', '/projects/', data, () => _lp.create(data)); },
        async update(id, data) { return _smart('PUT', `/projects/${id}`, data, () => _lp.update(id, data)); },
        async remove(id) { return _smart('DELETE', `/projects/${id}`, null, () => _lp.remove(id)); },
        async set_all(data) { return _smart('PUT', '/projects/all', { data }, () => _lp.set_all(data)); },
        async toggle_status(id) { return _smart('PUT', `/projects/${id}/toggle_status`); },
        async archive(id) { return _smart('PUT', `/projects/${id}/archive`); },
        async get_progress(id) { return _smart('GET', `/projects/${id}/progress`); },
        task: {
            async get_all(pid) { return _smart('GET', `/projects/${pid}/tasks`); },
            async create(pid, data) { return _smart('POST', `/projects/${pid}/tasks`, data); },
            async update(pid, tid, data) { return _smart('PUT', `/projects/${pid}/tasks/${tid}`, data); },
            async remove(pid, tid) { return _smart('DELETE', `/projects/${pid}/tasks/${tid}`); },
            async move(pid, tid, new_status) { return _smart('PUT', `/projects/${pid}/tasks/${tid}/move`, { new_status }); }
        },
        async get_stats() { return _smart('GET', '/projects/stats'); }
    };

    // ================================================================
    // 六、权限中心
    // ================================================================

    const _lr = _local_crud(KEYS.ROLES);
    const _lu = _local_crud(KEYS.USERS);
    const _ll = _local_crud(KEYS.OPERATION_LOGS);

    const Permission = {
        role: {
            async get_all() { return _smart('GET', '/permissions/roles', null, _lr.get_all); },
            async get(id) { return _smart('GET', `/permissions/roles/${id}`, null, () => _lr.get_by_id(id)); },
            async create(data) { return _smart('POST', '/permissions/roles', data, () => _lr.create(data)); },
            async update(id, data) { return _smart('PUT', `/permissions/roles/${id}`, data, () => _lr.update(id, data)); },
            async remove(id) { return _smart('DELETE', `/permissions/roles/${id}`, null, () => _lr.remove(id)); },
            async set_all(data) { return _smart('PUT', '/permissions/roles/all', data, () => _lr.set_all(data)); },
            async save_permissions(rid, permissions) { return _smart('PUT', `/permissions/roles/${rid}/permissions`, { permissions }); },
            async reset_permissions(rid) { return _smart('PUT', `/permissions/roles/${rid}/reset_permissions`); },
            async select_all_permissions(rid) { return _smart('PUT', `/permissions/roles/${rid}/select_all`); },
            async get_member_count(rid) { return _smart('GET', `/permissions/roles/${rid}/members`); }
        },
        user: {
            async get_all() { return _smart('GET', '/permissions/users', null, _lu.get_all); },
            async get(id) { return _smart('GET', `/permissions/users/${id}`, null, () => _lu.get_by_id(id)); },
            async create(data) { return _smart('POST', '/permissions/users', data, () => _lu.create(data)); },
            async update(id, data) { return _smart('PUT', `/permissions/users/${id}`, data, () => _lu.update(id, data)); },
            async remove(id) { return _smart('DELETE', `/permissions/users/${id}`, null, () => _lu.remove(id)); },
            async set_all(data) { return _smart('PUT', '/permissions/users/all', data, () => _lu.set_all(data)); },
            async search(keyword) { return _smart('GET', `/permissions/users/search?keyword=${encodeURIComponent(keyword)}`); },
            async toggle_status(id) { return _smart('PUT', `/permissions/users/${id}/toggle_status`); },
            async assign_roles(id, role_ids) { return _smart('PUT', `/permissions/users/${id}/roles`, { role_ids }); },
            async get_by_role(role_id) { return _smart('GET', `/permissions/users/role/${role_id}`); }
        },
        log: {
            async get_all() { return _smart('GET', '/permissions/logs', null, _ll.get_all); },
            async add(type, icon, title, detail, operator) { return _smart('POST', '/permissions/logs', { type, icon, title, detail, operator }); },
            async get_by_type(type) { return _smart('GET', `/permissions/logs/type/${type}`); },
            async search(keyword) { return _smart('GET', `/permissions/logs/search?keyword=${encodeURIComponent(keyword)}`); },
            async clear() { return _smart('DELETE', '/permissions/logs'); }
        },
        async get_stats() { return _smart('GET', '/permissions/stats'); }
    };

    // ================================================================
    // 七、系统设置
    // ================================================================

    const Settings = {
        async get_all() { return _smart('GET', '/settings'); },
        async save(settings) { return _smart('PUT', '/settings', settings); },
        async get(key) { return _smart('GET', `/settings/${key}`); },
        async set(key, value) { return _smart('PUT', `/settings/${key}`, { value }); }
    };

    // ================================================================
    // 八、仪表盘
    // ================================================================

    const Dashboard = {
        async get_overview() { return _smart('GET', '/dashboard/overview'); },
        async get_recent_activity(limit) { return _smart('GET', `/dashboard/activity?limit=${limit || 20}`); }
    };

    // ================================================================
    // 九、导入导出
    // ================================================================

    const DataIO = {
        async export_data(module) { return _smart('GET', `/data/export/${module}`); },
        async import_data(module, json_data) { return _smart('POST', `/data/import/${module}`, json_data); },
        download_json(data, filename) {
            const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url; a.download = filename || `agentboss_${Date.now()}.json`;
            document.body.appendChild(a); a.click(); document.body.removeChild(a);
            URL.revokeObjectURL(url);
        },
        read_json_file(file) {
            return new Promise((resolve, reject) => {
                const reader = new FileReader();
                reader.onload = (e) => { try { resolve(JSON.parse(e.target.result)); } catch(err) { reject(new Error('JSON解析失败')); } };
                reader.onerror = () => reject(new Error('文件读取失败'));
                reader.readAsText(file);
            });
        }
    };

    // ================================================================
    // 十、认证
    // ================================================================

    const Auth = {
        async login(username, password) { return _smart('POST', '/auth/login', { username, password }); },
        async logout() { return _smart('POST', '/auth/logout'); },
        async get_current_user() { return _smart('GET', '/auth/me'); },
        is_logged_in() { return !!_sget('auth_token'); }
    };

    // ================================================================

    function _init() {
        if (CONFIG.debug) {
            console.log('%c[Agent Boss API] %cv' + CONFIG.version + ' 已就绪', 'color:#00d084;font-weight:bold;font-size:14px;', 'color:#94a3b8;');
            console.log('%c模式: %c' + (CONFIG.use_backend ? '后端API (' + CONFIG.base_url + ')' : 'localStorage'), 'color:#64748b;', 'color:#fbbf24;font-weight:bold;');
        }
    }
    _init();

    return {
        CONFIG, KEYS,
        Agent, Model, Knowledge, Workflow, Project, Permission, Settings, Dashboard, DataIO, Auth,
        utils: { gen_id: _gen_id, timestamp: _timestamp, format_time: _format_time }
    };
})();

if (typeof window !== 'undefined') window.API = API;
if (typeof module !== 'undefined' && module.exports) module.exports = API;