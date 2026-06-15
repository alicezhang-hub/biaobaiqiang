"""
安全配置管理模块
从环境变量或 .env 文件读取敏感配置
"""

import os
from pathlib import Path
from typing import Optional


def load_env_file(env_path: Optional[str] = None) -> dict:
    """
    安全加载 .env 文件
    优先使用环境变量，其次使用 .env 文件
    """
    config = {}

    if env_path is None:
        env_path = Path(__file__).parent / '.env'
    else:
        env_path = Path(env_path)

    if env_path.exists():
        with open(env_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    key = key.strip()
                    value = value.strip()
                    config[key] = value

    return config


class Config:
    """全局配置类 - 单例模式"""
    _instance = None
    _config = {}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialize()
        return cls._instance

    def _initialize(self):
        """初始化配置（只执行一次）"""
        self._config = load_env_file()

    def get(self, key: str, default: str = "") -> str:
        """
        安全获取配置值
        优先级：环境变量 > .env 文件 > 默认值
        """
        env_value = os.environ.get(key)
        if env_value:
            return env_value

        file_value = self._config.get(key)
        if file_value:
            return file_value

        return default

    def get_int(self, key: str, default: int = 0) -> int:
        """获取整数配置"""
        value = self.get(key, str(default))
        try:
            return int(value)
        except ValueError:
            return default

    @property
    def llm_api_key(self) -> str:
        """获取 LLM API Key（已脱敏）"""
        api_key = self.get("LLM_API_KEY", "")
        if not api_key:
            raise ValueError(
                "LLM_API_KEY 未配置！\n"
                "请在 .env 文件中设置 LLM_API_KEY，\n"
                "或设置环境变量：export LLM_API_KEY=your-key"
            )
        return api_key

    @property
    def llm_api_base_url(self) -> str:
        """获取 API Base URL"""
        return self.get("LLM_API_BASE_URL", "https://api.openai.com/v1")

    @property
    def llm_model(self) -> str:
        """获取模型名称"""
        return self.get("LLM_MODEL", "gpt-3.5-turbo")

    @property
    def llm_timeout(self) -> int:
        """获取超时时间（秒）"""
        return self.get_int("LLM_TIMEOUT", 30)

    @property
    def llm_max_retries(self) -> int:
        """获取最大重试次数"""
        return self.get_int("LLM_MAX_RETRIES", 3)

    def validate_llm_config(self) -> bool:
        """验证 LLM 配置是否完整"""
        required_keys = ["LLM_API_KEY"]
        missing_keys = []

        for key in required_keys:
            if not self.get(key):
                missing_keys.append(key)

        if missing_keys:
            print(f"[ERROR] 缺少必要配置: {', '.join(missing_keys)}")
            print("[INFO] 请在 .env 文件中配置以上参数")
            return False

        return True


# 全局配置实例
config = Config()


if __name__ == "__main__":
    # 测试配置加载
    print("=" * 50)
    print("配置测试")
    print("=" * 50)

    try:
        print(f"[OK] API Base URL: {config.llm_api_base_url}")
        print(f"[OK] Model: {config.llm_model}")
        print(f"[OK] Timeout: {config.llm_timeout}s")
        print(f"[OK] Max Retries: {config.llm_max_retries}")

        # 显示部分API Key（脱敏）
        api_key = config.llm_api_key
        masked_key = api_key[:8] + "..." + api_key[-4:] if len(api_key) > 12 else "***"
        print(f"[OK] API Key: {masked_key}")

        print("\n[SUCCESS] 配置验证通过！")
    except Exception as e:
        print(f"\n[ERROR] 配置错误: {e}")