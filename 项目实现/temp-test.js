
        const API_BASE = 'http://localhost:8000/v1';
        let currentTab = 'all';
        let postsData = [];
        let currentUser = null;
        let currentCommentPostId = null;

        // 页面加载
        document.addEventListener('DOMContentLoaded', () => {
            loadPosts();
            loadCurrentUser();
        });

        // 加载当前用户
        function loadCurrentUser() {
            // 模拟登录获取用户信息
            fetch(`${API_BASE}/user/login`, {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({code: 'demo_' + Date.now()})
            })
            .then(res => res.json())
            .then(data => {
                if (data.user) {
                    currentUser = data.user;
                    console.log('当前用户:', currentUser);
                }
            })
            .catch((err) => {
                console.error('加载用户失败:', err);
            });
        }

        // 加载帖子列表
        async function loadPosts(keyword = '') {
            try {
                const url = keyword
                    ? `${API_BASE}/posts?keyword=${encodeURIComponent(keyword)}`
                    : `${API_BASE}/posts`;

                const response = await fetch(url);
                const data = await response.json();

                if (data.code === 0) {
                    postsData = data.data.list || [];
                    renderPosts(currentTab);
                } else {
                    throw new Error(data.message);
                }
            } catch (error) {
                console.error('加载失败:', error);
                document.getElementById('posts-list').innerHTML = `
                    <div class="empty-state">
                        加载失败，请检查服务器
                        <div class="empty-state-text">请稍后重试或联系管理员</div>
                    </div>
                `;
            }
        }

        // 渲染帖子
        function renderPosts(filter) {
            const container = document.getElementById('posts-list');
            const filteredPosts = filter === 'all'
                ? postsData
                : postsData.filter(p => p.type === filter);

            if (filteredPosts.length === 0) {
                container.innerHTML = `
                    <div class="empty-state">
                        暂无相关内容
                        <div class="empty-state-text">试试切换其他分类或发布新内容</div>
                    </div>
                `;
                return;
            }

            container.innerHTML = filteredPosts.map(post => `
                <div class="post-card" onclick="openPostDetail('${post.id}')">
                    <div class="post-header">
                        <div class="avatar">${(post.author?.nickname || '匿')[0]}</div>
                        <div class="author-info">
                            <div class="author-name">${post.author?.nickname || '匿名用户'}</div>
                            <div class="post-time">${formatTime(post.created_at)}</div>
                        </div>
                        <span class="post-type-badge type-${post.type}">${getTypeLabel(post.type)}</span>
                    </div>
                    ${post.media_urls && post.media_urls.length > 0 ? `
                        <div class="post-images">
                            ${post.media_urls.map((media, idx) => `
                                <img src="${media.url}" alt="帖子图片${idx + 1}" class="post-image" loading="lazy">
                            `).join('')}
                        </div>
                    ` : ''}
                    <div class="post-content">${escapeHtml(post.content)}</div>
                    ${post.tags && post.tags.length > 0 ? `
                        <div class="post-tags">
                            ${post.tags.map(tag => `<span class="tag">#${tag}</span>`).join('')}
                        </div>
                    ` : ''}
                    <div class="post-actions" onclick="event.stopPropagation()">
                        <button class="action-btn ${post.is_liked ? 'liked' : ''}" onclick="likePost('${post.id}', this)">
                            ❤️ ${post.like_count || 0}
                        </button>
                        <button class="action-btn" onclick="openPostDetail('${post.id}')">
                            💬 ${(post.comments || []).length}
                        </button>
                        <button class="action-btn" onclick="sharePost('${post.id}')">
                            📤 分享
                        </button>
                        ${post.author?.id === (currentUser?.id || 'demo_user') ? `
                            <button class="action-btn delete-post-btn" onclick="deletePost('${post.id}')">
                                🗑️
                            </button>
                        ` : ''}
                    </div>
                </div>
            `).join('');
        }

        // 切换Tab
        function switchTab(tab, element) {
            currentTab = tab;

            document.querySelectorAll('.tab-item').forEach(item => item.classList.remove('active'));
            element.classList.add('active');

            renderPosts(tab);
        }

        // 切换页面
        function switchPage(page) {
            document.querySelectorAll('.nav-item').forEach(item => item.classList.remove('active'));
            event.currentTarget.classList.add('active');

            if (page === 'home') {
                switchTab('all', document.querySelector('.tab-item'));
            }
        }

        // 打开发帖弹窗
        function openPublishModal() {
            document.getElementById('publish-modal-overlay').classList.add('show');
            setTimeout(() => {
                document.getElementById('publish-modal').classList.add('show');
            }, 10);
        }

        // 关闭发帖弹窗
        function closePublishModal() {
            document.getElementById('publish-modal').classList.remove('show');
            setTimeout(() => {
                document.getElementById('publish-modal-overlay').classList.remove('show');
            }, 300);
        }

        // 提交发帖
        async function submitPost() {
            const content = document.getElementById('post-content-input').value.trim();
            const type = document.getElementById('post-type-select').value;
            const tagsStr = document.getElementById('post-tags-input').value.trim();
            const isAnonymous = document.getElementById('anonymous-checkbox').checked;

            if (!content) {
                showToast('请输入内容');
                return;
            }

            const tags = tagsStr ? tagsStr.split(',').map(t => t.trim()).filter(t => t) : [];

            // 提取图片数据
            const mediaUrls = mediaFiles
                .filter(m => m.type === 'image')
                .map(m => ({
                    type: 'image',
                    url: m.src
                }));

            try {
                const response = await fetch(`${API_BASE}/posts`, {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({
                        author_id: currentUser?.id || 'demo_user',
                        content: content,
                        type: type,
                        tags: tags,
                        is_anonymous: isAnonymous,
                        media_urls: mediaUrls
                    })
                });

                const data = await response.json();

                if (data.code === 0) {
                    showToast('发布成功！');
                    closePublishModal();
                    document.getElementById('post-content-input').value = '';
                    document.getElementById('post-tags-input').value = '';
                    // 清空媒体预览
                    mediaFiles = [];
                    document.getElementById('media-preview').innerHTML = '';
                    loadPosts();
                } else {
                    throw new Error(data.message);
                }
            } catch (error) {
                showToast('发布失败：' + error.message);
            }
        }

        // 打开AI助手弹窗
        function openAIModal() {
            document.getElementById('ai-modal-overlay').classList.add('show');
            setTimeout(() => {
                document.getElementById('ai-modal').classList.add('show');
            }, 10);
        }

        // 关闭AI助手弹窗
        function closeAIModal() {
            document.getElementById('ai-modal').classList.remove('show');
            setTimeout(() => {
                document.getElementById('ai-modal-overlay').classList.remove('show');
            }, 300);
        }

        // 发送AI查询
        async function sendQuery(query) {
            if (!query) {
                query = document.getElementById('ai-input').value.trim();
            } else {
                document.getElementById('ai-input').value = query;
            }

            if (!query) return;

            const resultContainer = document.getElementById('ai-result');

            resultContainer.innerHTML = `
                <div style="text-align:center;padding:30px;">
                    <div class="loading-spinner"></div>
                    <p style="margin-top:15px;color:#666;">AI正在思考...</p>
                </div>
            `;

            try {
                const response = await fetch(
                    `${API_BASE}/ai/workflow?query=${encodeURIComponent(query)}`
                );
                const data = await response.json();

                if (data.code === 0) {
                    renderAIResult(data.data, resultContainer);

                    if (data.data.posts && data.data.posts.length > 0) {
                        postsData = data.data.posts;
                        renderPosts(currentTab);
                        closeAIModal();
                        showToast(`找到 ${data.data.posts.length} 条相关结果`);
                    }
                } else {
                    throw new Error(data.message);
                }
            } catch (error) {
                resultContainer.innerHTML = `
                    <div style="color:#e91e63;padding:20px;text-align:center;">
                        ❌ 执行失败<br><br>${error.message}
                    </div>
                `;
            }
        }

        // 渲染AI结果
        function renderAIResult(data, container) {
            const intent = data.intent || {};
            const log = data.execution_log || [];

            let html = '';

            html += `
                <div class="workflow-step" style="border-left-color:#4caf50;">
                    <div class="step-label">👤 用户输入</div>
                    <div class="step-content"><strong>"${data.query}"</strong></div>
                </div>
            `;

            if (intent.intent_type) {
                html += `
                    <div class="workflow-step" style="border-left-color:#4caf50;">
                        <div class="step-label">[H] LLM 理解意图 ✅</div>
                        <div class="step-content">
                            <strong>意图：</strong>${getIntentLabel(intent.intent_type)}<br>
                            <strong>关键词：</strong>${(intent.entities?.keywords||[]).join(', ') || '-'}<br>
                            <strong>置信度：</strong>${((intent.confidence||0)*100).toFixed(0)}%
                        </div>
                    </div>
                `;
            }

            const iNode = log.find(l => l.node === 'I');
            if (iNode) {
                html += `
                    <div class="workflow-step" style="border-left-color:#2196f3;">
                        <div class="step-label">[I] LLM 生成代码 ✅</div>
                        <div class="step-content">
                            <code style="background:#f5f5f5;padding:5px;border-radius:4px;display:block;word-break:break-all;font-size:12px;">
                                ${escapeHtml(iNode.output?.code_snippet || '')}
                            </code>
                        </div>
                    </div>
                `;
            }

            if (data.optimizations && data.optimizations.length > 0) {
                html += `
                    <div class="workflow-step" style="border-left-color:#ff9800;">
                        <div class="step-label">[J] LLM 优化代码 ✅</div>
                        <div class="step-content">
                            <ul style="margin:5px 0 5px 18px;font-size:12px;">
                                ${data.optimizations.map(opt => `<li>${opt}</li>`).join('')}
                            </ul>
                        </div>
                    </div>
                `;
            }

            if (data.posts && data.posts.length > 0) {
                html += `
                    <div class="workflow-step" style="border-left-color:#9c27b0;">
                        <div class="step-label">[Tool] 数据库查询 ✅</div>
                        <div class="step-content">
                            <strong>返回 ${data.posts.length} 条结果</strong>
                        </div>
                    </div>
                `;
            }

            container.innerHTML = html;
        }

        // 点赞/取消点赞
        async function likePost(postId, btn) {
            try {
                const isCurrentlyLiked = btn.classList.contains('liked');
                const method = isCurrentlyLiked ? 'DELETE' : 'POST';
                const url = `${API_BASE}/posts/${postId}/like?user_id=${currentUser?.id || 'demo_user'}`;

                const response = await fetch(url, {
                    method: method,
                    headers: {'Content-Type': 'application/json'}
                });
                const data = await response.json();

                if (data.code === 0) {
                    btn.classList.toggle('liked');
                    btn.innerHTML = `❤️ ${data.data.like_count}`;
                    showToast(isCurrentlyLiked ? '已取消点赞' : '点赞成功');

                    // 更新本地数据中的is_liked状态
                    const postIndex = postsData.findIndex(p => p.id === postId);
                    if (postIndex !== -1) {
                        postsData[postIndex].is_liked = !isCurrentlyLiked;
                        postsData[postIndex].like_count = data.data.like_count;
                    }
                } else {
                    showToast(data.message || '操作失败');
                }
            } catch (error) {
                console.error('点赞操作失败:', error);
                showToast('网络错误，请重试');
            }
        }

        // 显示评论弹窗
        function showComments(postId) {
            const post = postsData.find(p => p.id === postId);
            if (!post) return;

            currentCommentPostId = postId;
            const comments = post.comments || [];

            const modalHtml = `
                <div class="comment-modal-overlay" id="comment-modal-overlay" onclick="closeCommentModal(event)">
                    <div class="comment-modal" onclick="event.stopPropagation()">
                        <div class="comment-header">
                            <h3>💬 评论 (${comments.length})</h3>
                            <button class="close-btn" onclick="closeCommentModal()">&times;</button>
                        </div>
                        <div class="comment-list" id="comment-list">
                            ${comments.length > 0 ? comments.map(comment => `
                                <div class="comment-item">
                                    <div class="comment-avatar">${(comment.nickname || '匿名用户').charAt(0)}</div>
                                    <div class="comment-content">
                                        <div class="comment-author">${escapeHtml(comment.nickname || '匿名用户')}</div>
                                        <div class="comment-text">${escapeHtml(comment.content)}</div>
                                        <div class="comment-time">${formatTime(comment.created_at)}</div>
                                    </div>
                                </div>
                            `).join('') : '<div class="no-comments">暂无评论，快来抢沙发吧~</div>'}
                        </div>
                        <div class="comment-input-area">
                            <textarea id="comment-input" placeholder="写下你的评论..." rows="3"></textarea>
                            <button class="submit-comment-btn" onclick="submitComment()">发送</button>
                        </div>
                    </div>
                </div>
            `;

            document.body.insertAdjacentHTML('beforeend', modalHtml);
            setTimeout(() => {
                document.getElementById('comment-modal-overlay').classList.add('show');
            }, 10);
        }

        // 关闭评论弹窗
        function closeCommentModal(event) {
            if (event && event.target !== event.currentTarget) return;
            const overlay = document.getElementById('comment-modal-overlay');
            if (overlay) {
                overlay.classList.remove('show');
                setTimeout(() => overlay.remove(), 300);
            }
        }

        // 提交评论
        async function submitComment() {
            const input = document.getElementById('comment-input');
            const content = input.value.trim();

            if (!content) {
                showToast('请输入评论内容');
                return;
            }

            if (!currentCommentPostId) {
                showToast('帖子信息丢失');
                return;
            }

            try {
                const response = await fetch(`${API_BASE}/posts/${currentCommentPostId}/comments`, {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({
                        user_id: currentUser?.id || 'demo_user',
                        content: content
                    })
                });
                const data = await response.json();

                if (data.code === 0) {
                    showToast('评论成功！');
                    input.value = '';

                    // 更新本地数据
                    const postIndex = postsData.findIndex(p => p.id === currentCommentPostId);
                    if (postIndex !== -1) {
                        if (!postsData[postIndex].comments) {
                            postsData[postIndex].comments = [];
                        }
                        postsData[postIndex].comments.push(data.data);

                        // 刷新评论列表显示
                        renderComments(currentCommentPostId);

                        // 刷新主列表的评论数
                        renderPosts(currentTab);
                    }
                } else {
                    showToast(data.message || '评论失败');
                }
            } catch (error) {
                console.error('评论失败:', error);
                showToast('网络错误，请重试');
            }
        }

        // 渲染评论列表（用于更新）
        function renderComments(postId) {
            const post = postsData.find(p => p.id === postId);
            if (!post) return;

            const comments = post.comments || [];
            const commentList = document.getElementById('comment-list');

            if (commentList) {
                commentList.innerHTML = comments.length > 0 ? comments.map(comment => `
                    <div class="comment-item">
                        <div class="comment-avatar">${(comment.nickname || '匿名用户').charAt(0)}</div>
                        <div class="comment-content">
                            <div class="comment-author">${escapeHtml(comment.nickname || '匿名用户')}</div>
                            <div class="comment-text">${escapeHtml(comment.content)}</div>
                            <div class="comment-time">${formatTime(comment.created_at)}</div>
                        </div>
                    </div>
                `).join('') : '<div class="no-comments">暂无评论，快来抢沙发吧~</div>';
            }
        }

        // 打开帖子详情页
        function openPostDetail(postId) {
            const post = postsData.find(p => p.id === postId);
            if (!post) return;

            currentCommentPostId = postId;
            const comments = post.comments || [];

            const detailHtml = `
                <div class="post-detail-overlay" id="post-detail-overlay" onclick="closePostDetail(event)">
                    <div class="post-detail-container" onclick="event.stopPropagation()">
                        <div class="detail-header">
                            <button class="detail-close-btn" onclick="closePostDetail()">← 返回</button>
                            <div class="detail-title">帖子详情</div>
                            <div style="width: 60px;"></div>
                        </div>
                        <div class="detail-body" id="detail-body">
                            <div class="detail-post-info">
                                <div class="detail-post-header">
                                    <div class="detail-avatar">${(post.author?.nickname || '匿')[0]}</div>
                                    <div class="detail-author-info">
                                        <div class="detail-author-name">${escapeHtml(post.author?.nickname || '匿名用户')}</div>
                                        <div class="detail-post-time">${formatTime(post.created_at)}</div>
                                    </div>
                                    <span class="detail-type-badge type-${post.type}">${getTypeLabel(post.type)}</span>
                                </div>
                                <div class="detail-post-content">${escapeHtml(post.content)}</div>
                                ${post.media_urls && post.media_urls.length > 0 ? `
                                    <div class="detail-images">
                                        ${post.media_urls.map((media, idx) => `
                                            <img src="${media.url}" alt="帖子图片${idx + 1}" class="detail-image">
                                        `).join('')}
                                    </div>
                                ` : ''}
                                ${post.tags && post.tags.length > 0 ? `
                                    <div class="detail-tags">
                                        ${post.tags.map(tag => `<span class="detail-tag">#${tag}</span>`).join('')}
                                    </div>
                                ` : ''}
                                <div class="detail-actions">
                                    <div class="detail-action-item ${post.is_liked ? 'liked' : ''}" onclick="detailLikePost('${post.id}', this)" id="detail-like-btn">
                                        ❤️ <span id="detail-like-count">${post.like_count || 0}</span>
                                    </div>
                                    <div class="detail-action-item">
                                        💬 <span>${comments.length}</span>
                                    </div>
                                    <div class="detail-action-item" onclick="sharePost('${post.id}')">
                                        📤 分享
                                    </div>
                                    ${post.author?.id === (currentUser?.id || 'demo_user') ? `
                                        <div class="detail-action-item delete-btn" onclick="deletePost('${post.id}')">
                                            🗑️ 删除
                                        </div>
                                    ` : ''}
                                </div>
                            </div>

                            <div class="detail-comments-section">
                                <div class="detail-comments-header">💬 评论 (${comments.length})</div>
                                <div class="detail-comment-list" id="detail-comment-list">
                                    ${comments.length > 0 ? comments.map(comment => `
                                        <div class="detail-comment-item">
                                            <div class="detail-comment-avatar">${(comment.nickname || '匿名用户').charAt(0)}</div>
                                            <div class="detail-comment-content">
                                                <div class="detail-comment-author">${escapeHtml(comment.nickname || '匿名用户')}</div>
                                                <div class="detail-comment-text">${escapeHtml(comment.content)}</div>
                                                <div class="detail-comment-time">${formatTime(comment.created_at)}</div>
                                            </div>
                                        </div>
                                    `).join('') : '<div class="no-comments-text">暂无评论，快来抢沙发吧~</div>'}
                                </div>
                            </div>
                        </div>
                        <div class="detail-input-area">
                            <textarea id="detail-comment-input" placeholder="写下你的评论..." rows="2"></textarea>
                            <button class="detail-send-btn" onclick="detailSubmitComment()">发送</button>
                        </div>
                    </div>
                </div>
            `;

            document.body.insertAdjacentHTML('beforeend', detailHtml);
            setTimeout(() => {
                document.getElementById('post-detail-overlay').classList.add('show');
            }, 10);
        }

        // 关闭帖子详情页
        function closePostDetail(event) {
            if (event && event.target !== event.currentTarget) return;
            const overlay = document.getElementById('post-detail-overlay');
            if (overlay) {
                overlay.classList.remove('show');
                setTimeout(() => overlay.remove(), 300);
            }
        }

        // 删除帖子
        async function deletePost(postId) {
            if (!confirm('确定要删除这个帖子吗？此操作不可恢复！')) {
                return;
            }

            try {
                const response = await fetch(`${API_BASE}/posts/${postId}?user_id=${currentUser?.id || 'demo_user}`, {
                    method: 'DELETE',
                    headers: {'Content-Type': 'application/json'}
                });

                const data = await response.json();

                if (data.code === 0) {
                    showToast('删除成功！');
                    closePostDetail();
                    // 从本地数据中移除
                    postsData = postsData.filter(p => p.id !== postId);
                    renderPosts(currentTab);
                } else {
                    throw new Error(data.detail || data.message);
                }
            } catch (error) {
                console.error('删除失败:', error);
                showToast(error.message === '只能删除自己的帖子' ? '只能删除自己的帖子' : '删除失败，请重试');
            }
        }

        // 详情页点赞
        async function detailLikePost(postId, btnElement) {
            try {
                const isCurrentlyLiked = btnElement.classList.contains('liked');
                const method = isCurrentlyLiked ? 'DELETE' : 'POST';
                const url = `${API_BASE}/posts/${postId}/like?user_id=${currentUser?.id || 'demo_user'}`;

                const response = await fetch(url, {
                    method: method,
                    headers: {'Content-Type': 'application/json'}
                });
                const data = await response.json();

                if (data.code === 0) {
                    btnElement.classList.toggle('liked');
                    document.getElementById('detail-like-count').textContent = data.data.like_count;
                    showToast(isCurrentlyLiked ? '已取消点赞' : '点赞成功');

                    const postIndex = postsData.findIndex(p => p.id === postId);
                    if (postIndex !== -1) {
                        postsData[postIndex].is_liked = !isCurrentlyLiked;
                        postsData[postIndex].like_count = data.data.like_count;
                    }

                    renderPosts(currentTab);
                } else {
                    showToast(data.message || '操作失败');
                }
            } catch (error) {
                console.error('点赞操作失败:', error);
                showToast('网络错误，请重试');
            }
        }

        // 详情页发送评论
        async function detailSubmitComment() {
            const input = document.getElementById('detail-comment-input');
            const content = input.value.trim();

            if (!content) {
                showToast('请输入评论内容');
                return;
            }

            if (!currentCommentPostId) {
                showToast('帖子信息丢失');
                return;
            }

            try {
                const response = await fetch(`${API_BASE}/posts/${currentCommentPostId}/comments`, {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({
                        user_id: currentUser?.id || 'demo_user',
                        content: content
                    })
                });
                const data = await response.json();

                if (data.code === 0) {
                    showToast('评论成功！');
                    input.value = '';

                    const postIndex = postsData.findIndex(p => p.id === currentCommentPostId);
                    if (postIndex !== -1) {
                        if (!postsData[postIndex].comments) {
                            postsData[postIndex].comments = [];
                        }
                        postsData[postIndex].comments.push(data.data);

                        const commentList = document.getElementById('detail-comment-list');
                        if (commentList) {
                            const newCommentHtml = `
                                <div class="detail-comment-item">
                                    <div class="detail-comment-avatar">${(data.data.nickname || '匿名用户').charAt(0)}</div>
                                    <div class="detail-comment-content">
                                        <div class="detail-comment-author">${escapeHtml(data.data.nickname || '匿名用户')}</div>
                                        <div class="detail-comment-text">${escapeHtml(data.data.content)}</div>
                                        <div class="detail-comment-time">${formatTime(data.data.created_at)}</div>
                                    </div>
                                </div>
                            `;
                            if (commentList.querySelector('.no-comments-text')) {
                                commentList.innerHTML = newCommentHtml;
                            } else {
                                commentList.insertAdjacentHTML('beforeend', newCommentHtml);
                            }
                        }

                        renderPosts(currentTab);
                    }
                } else {
                    showToast(data.message || '评论失败');
                }
            } catch (error) {
                console.error('评论失败:', error);
                showToast('网络错误，请重试');
            }
        }

        // 分享
        function sharePost(postId) {
            showToast('已复制链接到剪贴板');
        }

        // 打开聊天列表
        function openChatList() {
            showToast('消息功能演示');
        }

        // 打开用户中心
        function openUserCenter() {
            showToast(currentUser ? `欢迎，${currentUser.nickname}` : '用户中心演示');
        }

        // Toast提示
        function showToast(message) {
            const toast = document.getElementById('toast');
            toast.textContent = message;
            toast.classList.add('show');
            setTimeout(() => toast.classList.remove('show'), 2000);
        }

        // 辅助函数
        function formatTime(timeStr) {
            if (!timeStr) return '';
            const date = new Date(timeStr);
            return date.toLocaleString('zh-CN', {
                month: 'numeric',
                day: 'numeric',
                hour: '2-digit',
                minute: '2-digit'
            });
        }

        function getTypeLabel(type) {
            const labels = {
                share: '分享',
                confession: '表白',
                activity: '活动',
                lost: '寻物',
                rant: '吐槽'
            };
            return labels[type] || type;
        }

        function getIntentLabel(type) {
            const labels = {
                query_post: '查询帖子',
                create_post: '发布帖子',
                interactive: '交互操作',
                chat: '私信聊天'
            };
            return labels[type] || type;
        }

        function escapeHtml(text) {
            const div = document.createElement('div');
            div.textContent = text;
            return div.innerHTML;
        }

        function handleKeyPress(event) {
            if (event.key === 'Enter') sendQuery();
        }

        // 媒体文件存储
        let mediaFiles = [];
        let cameraStream = null;

        // 处理媒体上传
        function handleMediaUpload(input, type) {
            const files = input.files;
            const previewContainer = document.getElementById('media-preview');

            for (let file of files) {
                if (type === 'image' && file.type.startsWith('image/')) {
                    const reader = new FileReader();
                    reader.onload = (e) => {
                        addMediaPreview(e.target.result, 'image', file);
                    };
                    reader.readAsDataURL(file);
                } else if (type === 'video' && file.type.startsWith('video/')) {
                    const reader = new FileReader();
                    reader.onload = (e) => {
                        addMediaPreview(e.target.result, 'video', file);
                    };
                    reader.readAsDataURL(file);
                }
            }

            input.value = '';
        }

        // 添加媒体预览
        function addMediaPreview(src, type, file) {
            const previewContainer = document.getElementById('media-preview');
            const item = document.createElement('div');
            item.className = 'media-preview-item';

            if (type === 'image') {
                item.innerHTML = `
                    <img src="${src}" alt="预览图片">
                    <button class="remove-media" onclick="removeMedia(this, '${src}')">×</button>
                `;
            } else if (type === 'video') {
                item.innerHTML = `
                    <video src="${src}" controls></video>
                    <button class="remove-media" onclick="removeMedia(this, '${src}')">×</button>
                `;
            }

            previewContainer.appendChild(item);
            mediaFiles.push({ src, type, file });
        }

        // 移除媒体
        function removeMedia(button, src) {
            const item = button.parentElement;
            item.remove();
            mediaFiles = mediaFiles.filter(m => m.src !== src);
        }

        // 打开摄像头
        async function openCamera() {
            try {
                cameraStream = await navigator.mediaDevices.getUserMedia({
                    video: { facingMode: 'environment' },
                    audio: false
                });

                const videoElement = document.getElementById('camera-video');
                videoElement.srcObject = cameraStream;

                document.getElementById('camera-preview').style.display = 'block';
                document.getElementById('camera-controls').style.display = 'flex';
            } catch (error) {
                console.error('无法访问摄像头:', error);
                showToast('无法访问摄像头，请检查权限设置');
            }
        }

        // 拍照
        function capturePhoto() {
            const videoElement = document.getElementById('camera-video');
            const canvas = document.createElement('canvas');
            canvas.width = videoElement.videoWidth;
            canvas.height = videoElement.videoHeight;

            const ctx = canvas.getContext('2d');
            ctx.drawImage(videoElement, 0, 0);

            const imageDataUrl = canvas.toDataURL('image/jpeg', 0.8);
            addMediaPreview(imageDataUrl, 'image', null);

            closeCamera();
            showToast('照片已添加');
        }

        // 关闭摄像头
        function closeCamera() {
            if (cameraStream) {
                cameraStream.getTracks().forEach(track => track.stop());
                cameraStream = null;
            }

            document.getElementById('camera-preview').style.display = 'none';
            document.getElementById('camera-controls').style.display = 'none';
        }

        // 关闭发帖弹窗时清理资源
        const originalClosePublishModal = closePublishModal;
        closePublishModal = function() {
            closeCamera();
            document.getElementById('media-preview').innerHTML = '';
            mediaFiles = [];
            originalClosePublishModal();
        };
    