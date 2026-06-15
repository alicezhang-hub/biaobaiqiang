@echo off
chcp 65001 >nul
REM =====================================================
REM  校园表白墙 - 一键推送到 GitHub
REM  用法：双击此文件运行
REM =====================================================

setlocal

cd /d "%~dp0"

echo === 检查仓库状态 ===
git --no-pager log --oneline -2
echo.
echo === 当前 remote ===
git --no-pager remote -v
echo.

REM ----- 1. 提示用户填 token -----
echo ============================================================
echo  第一步：去 GitHub 创建 Personal Access Token（已完成可跳过）
echo  https://github.com/settings/tokens?type=beta
echo.
echo  - Token name:    biaobaiqiang-push
echo  - Expiration:    你自己定（建议 30/90 天）
echo  - Repository:    Public Repositories (read-only) +
echo                   Only select repositories:
echo                     alicezhang-hub/biaobaiqiang
echo  - Permissions:   Repository permissions - Contents: Read and write
echo.
echo  如果你已保存过 token（保存在 %USERPROFILE%\.git-credentials），
echo  可直接按 Enter 跳过。
echo ============================================================
echo.

set "TOKEN="
set /p TOKEN="请粘贴 GitHub Token（已存过可回车跳过）: "
if not "%TOKEN%"=="" (
    REM 写入全局 git credentials
    echo https://alicezhang-hub:%TOKEN%@github.com > "%USERPROFILE%\.git-credentials"
    echo ✅ Token 已保存
)

echo.
echo === 检查 vs origin ===
git --no-pager rev-list --left-right --count main...origin/main
echo.

echo === 2. 推送到 GitHub ===
echo.
git push origin main
if errorlevel 1 (
    echo.
    echo ❌ Push 失败，常见原因：
    echo    1) Token 无效或过期 — 重新去 https://github.com/settings/tokens 生成
    echo    2) 网络问题 — 试着访问 https://github.com
    echo    3) 权限不足 — token 需要勾选 "Contents: Read and write"
    pause
    exit /b 1
)

echo.
echo ✅ 推送成功！
echo.
echo 下一步：
echo   - EdgeOne 会自动重新部署（约 1 分钟）
echo   - 访问 https://github.com/alicezhang-hub/biaobaiqiang 确认
echo.

pause
endlocal
