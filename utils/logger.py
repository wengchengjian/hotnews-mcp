import logging
import os
from datetime import datetime


# 默认日志目录：项目根目录下的 logs/
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_DEFAULT_LOG_DIR = os.path.join(_PROJECT_ROOT, "logs")

def get_logger(name: str, log_dir: str = None) -> logging.Logger:
    """获取模块专属 logger，同时输出到控制台和文件"""
    if log_dir is None:
        log_dir = _DEFAULT_LOG_DIR
    os.makedirs(log_dir, exist_ok=True)
    
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger
    
    logger.setLevel(logging.DEBUG)
    
    # 控制台 handler
    ch = logging.StreamHandler()
    ch.setLevel(logging.INFO)
    ch.setFormatter(logging.Formatter(
        "[%(asctime)s] %(levelname)s [%(name)s] %(message)s",
        datefmt="%H:%M:%S"
    ))
    logger.addHandler(ch)
    
    # 文件 handler（按日期分文件）
    today = datetime.now().strftime("%Y-%m-%d")
    fh = logging.FileHandler(
        os.path.join(log_dir, f"{name}_{today}.log"),
        encoding="utf-8"
    )
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(logging.Formatter(
        "%(asctime)s %(levelname)s [%(name)s] %(message)s"
    ))
    logger.addHandler(fh)
    
    return logger
