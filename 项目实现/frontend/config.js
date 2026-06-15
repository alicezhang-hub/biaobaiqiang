/*
 * config.js - 前端运行时配置
 * 作用: 统一管理 API_BASE，让前端能在「本机 / EdgeOne / 小程序」三套环境间无缝切换
 *
 * 优先级:
 *   1. localStorage.xxbq_api_base        （用户手动覆盖，最高优先级）
 *   2. localStorage.xxbq_railway_api     （部署后填入的 Railway 域名）
 *   3. window.RUNTIME_CONFIG.apiBase     （构建时注入）
 *   4. 自动探测: 本机 → 127.0.0.1:8001 / 公网 → 同源 / EdgeOne → localStorage
 *
 * 用法:
 *   <script src="/config.js"></script>     ← 必须在所有业务 js 之前
 *   <script>fetch(API_BASE + '/posts')</script>
 */

(function () {
    'use strict';

    // ===== 默认配置 =====
    var DEFAULT_LOCAL = 'http://127.0.0.1:8001/v1';

    function detectApiBase() {
        // 1. 用户手动 override
        try {
            var manual = localStorage.getItem('xxbq_api_base');
            if (manual && /^https?:\/\//.test(manual)) return manual;
        } catch (e) {}

        // 2. 用户填的 Railway 域名
        try {
            var railway = localStorage.getItem('xxbq_railway_api');
            if (railway && /^https?:\/\/\S+\.up\.railway\.app/.test(railway)) {
                return railway + '/v1';
            }
        } catch (e) {}

        // 3. 构建时注入
        if (window.RUNTIME_CONFIG && window.RUNTIME_CONFIG.apiBase) {
            return window.RUNTIME_CONFIG.apiBase;
        }

        // 4. 自动探测
        var host = location.hostname;
        if (host === '127.0.0.1' || host === 'localhost' || host === '') {
            return DEFAULT_LOCAL;
        }
        if (host.endsWith('.edgeone.app') || host.endsWith('.edgeone.cool') ||
            host.indexOf('edgeone') >= 0) {
            // 部署在 EdgeOne 上：必须走独立后端（Railway）
            return '';   // 空字符串 = 提示用户去配置
        }
        // 局域网 / 同源 / 其他
        return location.origin + '/v1';
    }

    var API_BASE = detectApiBase();

    // 暴露成全局变量（兼容老的 const API_BASE = '...' 风格）
    // 注意: html 里如果用了 const/let 声明会 TDZ，所以让用户改用 var 或直接读 window.API_BASE
    window.API_BASE = API_BASE;
    window.RUNTIME_CONFIG = window.RUNTIME_CONFIG || {};
    window.RUNTIME_CONFIG.apiBase = API_BASE;

    // ===== 配置面板（首次访问 EdgeOne 公网时弹窗） =====
    function showConfigModal() {
        if (document.getElementById('xxbq-config-modal')) return;
        var modal = document.createElement('div');
        modal.id = 'xxbq-config-modal';
        modal.style.cssText = 'position:fixed;inset:0;background:rgba(0,0,0,.55);z-index:99999;display:flex;align-items:center;justify-content:center;font-family:Microsoft YaHei,sans-serif;';
        modal.innerHTML =
            '<div style="background:#fff;border-radius:12px;padding:30px 24px;width:90%;max-width:480px;box-shadow:0 8px 32px rgba(0,0,0,.2)">' +
            '  <h2 style="margin:0 0 8px 0;font-size:20px;color:#333">🔧 配置后端地址</h2>' +
            '  <p style="margin:0 0 18px 0;font-size:13px;color:#666">前端部署在 EdgeOne 公网，请填写后端 API 域名（例如 https://xxx.up.railway.app）</p>' +
            '  <input id="xxbq-railway-input" type="text" placeholder="https://xxx.up.railway.app" style="width:100%;padding:10px 12px;border:1px solid #ddd;border-radius:6px;font-size:14px;box-sizing:border-box;margin-bottom:14px"/>' +
            '  <div style="display:flex;gap:10px;justify-content:flex-end">' +
            '    <button id="xxbq-config-cancel" style="padding:8px 16px;border:1px solid #ddd;background:#fff;border-radius:6px;cursor:pointer;font-size:14px">跳过</button>' +
            '    <button id="xxbq-config-ok" style="padding:8px 16px;border:none;background:#4a90e2;color:#fff;border-radius:6px;cursor:pointer;font-size:14px">保存并刷新</button>' +
            '  </div>' +
            '  <p style="margin:14px 0 0 0;font-size:12px;color:#999">此信息存于浏览器 localStorage，仅本机有效</p>' +
            '</div>';
        document.body.appendChild(modal);

        document.getElementById('xxbq-config-ok').onclick = function () {
            var v = document.getElementById('xxbq-railway-input').value.trim();
            if (v) {
                v = v.replace(/\/+$/, '').replace(/\/v1$/, '');
                localStorage.setItem('xxbq_railway_api', v);
                location.reload();
            }
        };
        document.getElementById('xxbq-config-cancel').onclick = function () {
            modal.remove();
        };
    }

    // EdgeOne 公网访问时，引导用户配置
    if (!API_BASE) {
        if (document.readyState === 'loading') {
            document.addEventListener('DOMContentLoaded', showConfigModal);
        } else {
            showConfigModal();
        }
    }

    // 提供一个调试 API
    window.RUNTIME_CONFIG.setApiBase = function (url) {
        localStorage.setItem('xxbq_railway_api', url.replace(/\/+$/, '').replace(/\/v1$/, ''));
        location.reload();
    };
    window.RUNTIME_CONFIG.resetApiBase = function () {
        localStorage.removeItem('xxbq_railway_api');
        localStorage.removeItem('xxbq_api_base');
        location.reload();
    };
})();
