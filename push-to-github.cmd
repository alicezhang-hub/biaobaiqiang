@echo off
chcp 65001 >nul
REM =====================================================
REM  校园表白墙 - 推送到 GitHub 助手
REM  用法：把这个文件放到项目根目录双击运行
REM =====================================================

setlocal

cd /d "%~dp0"

echo === 检查仓库状态 ===
git --no-pager log --oneline -1
echo.
echo === 当前 remote ===
git --no-pager remote -v
echo.

REM ----- 1. 提示用户填 token -----
echo ============================================================
echo  第一步：去 GitHub 创建 Personal Access Token
echo  https://github.com/settings/tokens?type=beta
echo.
echo  - Token name:    biaobaiqiang-push
echo  - Expiration:    你自己定（建议 30/90 天）
echo  - Repository:    Public Repositories (read-only) +
echo                   Only select repositories:
echo                     alicezhang-hub/biaobaiqiang
echo  - Permissions:   Repository permissions - Contents: Read and write
echo.
echo  点 "Generate token" 后，**马上复制**（关掉就再也看不到了）
echo ============================================================
echo.

set /p TOKEN="请粘贴你的 Token（按回车继续）："
if "%TOKEN%"=="" (
    echo 错误：Token 不能为空
    pause
    exit /b 1
)

echo.
echo === 第二步：测试连接 ===
set GIT_TERMINAL_PROMPT=0
git -c credential.helper= -c "credential.helper=!cmd /c echo username=alicezhang-hub %%=%%password=%TOKEN% & echo." fetch origin 2>&1
echo.

echo === 第三步：推送代码 ===
git push -u origin main 2>&1
set RC=%ERRORLEVEL%

if %RC% NEQ 0 (
    echo.
    echo 推送失败，错误码 %RC%
    echo 常见原因：
    echo  1) Token 没勾 Contents 写权限
    echo  2) Token 没限定到 alicezhang-hub/biaobaiqiang 这个仓库
    echo  3) Token 已过期
    echo  4) 仓库不在 alicezhang-hub 名下
    pause
    exit /b %RC%
)

echo.
echo ============================================================
echo  推送成功！
echo  访问 https://github.com/alicezhang-hub/biaobaiqiang 验证
echo ============================================================
echo.
echo === 第四步：去 EdgeOne Pages 部署 ===
echo  1. 打开 EdgeOne 控制台 ^> Pages
echo  2. 新建项目 ^> 从 GitHub 导入
echo  3. 选 alicezhang-hub/biaobaiqiang
echo  4. 构建命令：留空
echo     输出目录：项目实现/frontend
echo  5. 点部署
echo.
echo  注意：EdgeOne 只能托管前端静态文件。
echo  Python 后端要单独部署到 Railway / Render / 云主机。
echo  改 auth.js 顶部的 API_BASE 指向后端公网地址。
echo.
pause
