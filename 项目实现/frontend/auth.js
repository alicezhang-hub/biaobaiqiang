// 共享的登录态管理 + 未登录拦截
// 用法：在 index.html/profile.html 等页面 <script src="auth.js"></script>
//       并在需要登录的操作前调用 requireAuth() / requireAuthModal()

(function () {
    const KEY = 'xxbq_auth';

    function getAuth() {
        try {
            const raw = localStorage.getItem(KEY);
            if (!raw) return null;
            const a = JSON.parse(raw);
            if (!a || !a.token || !a.expires_at) return null;
            return a;
        } catch { return null; }
    }
    function setAuth(a) {
        localStorage.setItem(KEY, JSON.stringify(a));
    }
    function clearAuth() {
        localStorage.removeItem(KEY);
        try { sessionStorage.removeItem('xxbq_login_warned'); } catch {}
    }
    function isExpired(a) {
        if (!a || !a.expires_at) return true;
        return new Date(a.expires_at).getTime() <= Date.now();
    }
    function daysLeft(a) {
        if (!a || !a.expires_at) return 0;
        return Math.max(0, (new Date(a.expires_at).getTime() - Date.now()) / 86400000);
    }

    // 远端校验（异步）
    async function checkRemote() {
        const a = getAuth();
        if (!a) return { ok: false, reason: 'no_token' };
        try {
            const r = await fetch(API_BASE_FOR_AUTH() + '/v1/auth/check', {
                headers: { 'Authorization': 'Bearer ' + a.token }
            });
            if (r.status === 200) {
                const j = await r.json();
                if (j.logged_in) return { ok: true, auth: a };
            }
            // token 失效 → 清理
            clearAuth();
            return { ok: false, reason: 'expired' };
        } catch (e) {
            // 网络错误，本地有效就认为有效
            if (!isExpired(a)) return { ok: true, auth: a };
            return { ok: false, reason: 'network' };
        }
    }

    function API_BASE_FOR_AUTH() {
        if (typeof API_BASE === 'string' && API_BASE) return API_BASE;
        return (location.hostname === '127.0.0.1' || location.hostname === 'localhost')
            ? 'http://127.0.0.1:8001' : `${location.protocol}//${location.hostname}:8001`;
    }

    // ===== 公开接口 =====
    window.Auth = {
        get: getAuth,
        set: setAuth,
        clear: clearAuth,
        isExpired,
        daysLeft,
        checkRemote,

        /** 需要登录才能进行 — 直接跳到登录页 */
        requireAuth(returnUrl) {
            const a = getAuth();
            if (a && !isExpired(a)) return a;
            const ret = encodeURIComponent(returnUrl || location.pathname + location.search);
            location.href = 'login.html?return=' + ret;
            return null;
        },

        /** 需要登录才能进行 — 弹模态浮层，不跳转 */
        requireAuthModal(cb) {
            const a = getAuth();
            if (a && !isExpired(a)) { cb && cb(a); return a; }
            showLoginModal(() => {
                // 用户完成登录后回调
                const a2 = getAuth();
                if (a2 && !isExpired(a2)) cb && cb(a2);
            });
            return null;
        },

        /** 退出登录 */
        async logout() {
            const a = getAuth();
            if (a && a.token) {
                try {
                    await fetch(API_BASE_FOR_AUTH() + '/v1/auth/logout', {
                        method: 'POST',
                        headers: { 'Authorization': 'Bearer ' + a.token }
                    });
                } catch {}
            }
            clearAuth();
        }
    };

    // ===== 登录浮层 =====
    function showLoginModal(onSuccess) {
        const overlay = document.createElement('div');
        overlay.id = 'auth-modal-overlay';
        overlay.style.cssText = 'position:fixed;inset:0;background:rgba(0,0,0,0.5);z-index:9999;display:flex;align-items:center;justify-content:center;padding:20px;';
        overlay.innerHTML = `
            <div style="background:white;border-radius:16px;max-width:380px;width:100%;padding:24px;position:relative;animation:popIn .2s ease">
                <button id="auth-modal-close" style="position:absolute;top:12px;right:12px;background:none;border:none;font-size:22px;color:#aaa;cursor:pointer;line-height:1">×</button>
                <div style="text-align:center;margin-bottom:18px">
                    <div style="font-size:40px;margin-bottom:6px">💌</div>
                    <div style="font-size:17px;font-weight:600;color:#2c3e50">登录后继续</div>
                    <div style="font-size:12px;color:#999;margin-top:4px">发帖、评论、点赞需要先登录</div>
                </div>
                <button id="auth-modal-go" style="width:100%;padding:12px 0;border:none;border-radius:10px;background:linear-gradient(135deg,#ff7e9d,#ff5b88);color:white;font-size:15px;font-weight:600;cursor:pointer">前往登录</button>
                <button id="auth-modal-guest" style="width:100%;padding:11px 0;margin-top:8px;border:1px solid #e0e6ed;border-radius:10px;background:white;color:#666;font-size:14px;cursor:pointer">先以游客身份看看</button>
            </div>
        `;
        document.body.appendChild(overlay);
        const close = () => { overlay.remove(); };
        overlay.querySelector('#auth-modal-close').onclick = close;
        overlay.addEventListener('click', e => { if (e.target === overlay) close(); });
        overlay.querySelector('#auth-modal-go').onclick = () => {
            close();
            const ret = encodeURIComponent(location.pathname + location.search);
            location.href = 'login.html?return=' + ret;
        };
        overlay.querySelector('#auth-modal-guest').onclick = async () => {
            close();
            try {
                const r = await fetch(API_BASE_FOR_AUTH() + '/v1/auth/guest', {
                    method: 'POST', headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({})
                });
                const j = await r.json();
                if (r.ok) {
                    setAuth({
                        token: j.token,
                        user: j.user,
                        expires_at: j.expires_at,
                        saved_at: Date.now()
                    });
                    onSuccess && onSuccess();
                } else {
                    alert('游客模式暂不可用：' + (j.detail || '未知错误'));
                }
            } catch (e) {
                alert('网络错误：' + e.message);
            }
        };
    }

    // ===== 临近过期提示 =====
    function checkRenewWarn() {
        const a = getAuth();
        if (!a) return;
        if (isExpired(a)) { clearAuth(); return; }
        const left = daysLeft(a);
        // 30 天免登录：剩 ≤ 10 天提示
        if (left <= 10 && !sessionStorage.getItem('xxbq_login_warned')) {
            sessionStorage.setItem('xxbq_login_warned', '1');
            setTimeout(() => {
                if (confirm(`登录即将过期（还剩 ${Math.ceil(left)} 天），是否续期？`)) {
                    location.href = 'login.html?return=' + encodeURIComponent(location.pathname + location.search);
                }
            }, 800);
        }
    }

    // 启动时检查一次
    checkRenewWarn();

    // 跨 tab 同步
    window.addEventListener('storage', e => {
        if (e.key === KEY) {
            if (!e.newValue) location.reload();
        }
    });
})();
