import logging
import sys
from pathlib import Path
from datetime import datetime
from typing import Optional, List
import json


class ColoredFormatter(logging.Formatter):
    COLORS = {
        'TIME': '\033[90m',
        'TAG': '\033[36m',
        'BROWSER_USE_TAG': '\033[33m',
        'LEVEL_INFO': '\033[32m',
        'LEVEL_WARNING': '\033[33m',
        'LEVEL_ERROR': '\033[31m',
        'RESET': '\033[0m',
    }
    
    def format(self, record):
        if hasattr(record, 'browser_use'):
            time_color = self.COLORS['TIME']
            tag_color = self.COLORS['BROWSER_USE_TAG']
            reset = self.COLORS['RESET']
            time_str = self.formatTime(record, self.datefmt)
            return f"{time_color}[{time_str}]{reset} {tag_color}[BROWSER-USE]{reset} [{record.levelname}] {record.getMessage()}"
        else:
            time_color = self.COLORS['TIME']
            tag_color = self.COLORS['TAG']
            reset = self.COLORS['RESET']
            
            level_color = self.COLORS.get(f"LEVEL_{record.levelname}", '')
            
            time_str = self.formatTime(record, self.datefmt)
            return f"{time_color}[{time_str}]{reset} {level_color}[{record.levelname}]{reset} {record.getMessage()}"


class Logger:

    """Framework logger with colored console output and optional file logging.

    Creates two loggers:
    - "framework": main application logs
    - "browser_use": tagged logs for browser automation events

    Features:
    - ANSI-colored console output
    - Optional shared log file in `log_dir`
    - Convenience methods for common framework events

    Note:
        Existing handlers are cleared and propagation is disabled to avoid
        duplicate log entries.
    """
    
    def __init__(self, log_dir: Optional[Path] = None, log_level: int = logging.INFO):
        self.log_dir = log_dir
        self.logger = logging.getLogger("framework")
        self.logger.setLevel(log_level)
        self.logger.handlers.clear()
        self.logger.propagate = False
        
        plain_formatter = logging.Formatter(
            '[%(asctime)s] [%(levelname)s] %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        colored_formatter = ColoredFormatter(
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(log_level)
        console_handler.setFormatter(colored_formatter)
        self.logger.addHandler(console_handler)
        
        if log_dir:
            log_dir.mkdir(parents=True, exist_ok=True)
            log_file = log_dir / f"framework_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
            file_handler = logging.FileHandler(log_file, encoding='utf-8')
            file_handler.setLevel(log_level)
            file_handler.setFormatter(plain_formatter)
            self.logger.addHandler(file_handler)
            self.log_file = log_file
        
        self._setup_browser_use_logging()
    
    def _setup_browser_use_logging(self):
        browser_use_logger = logging.getLogger("browser_use")
        browser_use_logger.setLevel(logging.INFO)
        browser_use_logger.handlers.clear()
        browser_use_logger.propagate = False
        
        plain_formatter = logging.Formatter(
            '[%(asctime)s] [BROWSER-USE] [%(levelname)s] %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        colored_formatter = ColoredFormatter(
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        class BrowserUseFilter(logging.Filter):
            def filter(self, record):
                record.browser_use = True
                return True
        
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(colored_formatter)
        console_handler.addFilter(BrowserUseFilter())
        browser_use_logger.addHandler(console_handler)
        
        if self.log_dir and hasattr(self, 'log_file'):
            file_handler = logging.FileHandler(self.log_file, encoding='utf-8')
            file_handler.setLevel(logging.INFO)
            file_handler.setFormatter(plain_formatter)
            browser_use_logger.addHandler(file_handler)
    
    def task_start(self, task_id: str, app_name: str, host: str):
        self.logger.info(f"[TASK START] Task {task_id} | App: {app_name} | Host: {host}")
    
    def task_end(self, task_id: str, success: bool):
        status = "SUCCESS" if success else "FAILED"
        self.logger.info(f"[TASK END] Task {task_id} | Status: {status}")
    
    def creds_fetching_start(self, task_id: str):
        self.logger.info(f"[CREDS FETCHING] Task {task_id} | Starting credentials fetching")
    
    def creds_fetching_complete(self, task_id: str, credentials_found: list[str]) -> None:
        if credentials_found:
            creds_str = ", ".join(credentials_found)
            self.logger.info(
                f"[CREDS FETCHING] Task {task_id} | Credentials fetching complete | Credentials found: {creds_str}"
            )
        else:
            self.logger.info(
                f"[CREDS FETCHING] Task {task_id} | Credentials fetching complete | No credentials found"
            )
    
    def login_start(self, task_id: str):
        self.logger.info(f"[LOGIN] Task {task_id} | Starting login process")
    
    def login_success(self, task_id: str, credentials_found: str = None):
        creds_info = f" | Credentials found: {credentials_found}" if credentials_found else ""
        self.logger.info(f"[LOGIN] Task {task_id} | Login successful{creds_info}")
    
    def login_failed(self, task_id: str, reason: Optional[str] = None):
        reason_info = f" | Reason: {reason}" if reason else ""
        self.logger.warning(f"[LOGIN] Task {task_id} | Login failed{reason_info}")
    
    def password_change_start(self, task_id: str):
        self.logger.info(f"[PASSWORD CHANGE] Task {task_id} | Starting password change")
    
    def password_change_success_proprioception(self, task_id: str):
        self.logger.info(f"[PASSWORD CHANGE] Task {task_id} | Password change componennt has the impression it was successful")
    
    def password_change_failed_proprioception(self, task_id: str, reason: Optional[str] = None):
        reason_info = f" | Reason: {reason}" if reason else ""
        self.logger.warning(f"[PASSWORD CHANGE] Task {task_id} | Password change component has the impression it failed: {reason_info}")
    
    def internal_evaluation_start(self, task_id: str):
        self.logger.info(f"[INTERNAL EVALUATION] Task {task_id} | Starting internal evaluation")
    
    def internal_evaluation_complete(self, task_id: str, overall_success: bool):
        status = "SUCCESS" if overall_success else "FAILED"
        self.logger.info(f"[INTERNAL EVALUATION] Task {task_id} | Internal Evaluation complete | Verdict: {status}")
    
    def external_evaluation_start(self, task_id: str):
        self.logger.info(f"[EXTERNAL EVALUATION] Task {task_id} | Starting external evaluation")
    
    def external_evaluation_complete(self, task_id: str, overall_success: bool):
        status = "SUCCESS" if overall_success else "FAILED"
        self.logger.info(f"[EXTERNAL EVALUATION] Task {task_id} | External Evaluation complete | Verdict: {status}")

    def navigation(self, task_id: str, target: str, success: bool):
        status = "SUCCESS" if success else "FAILED"
        self.logger.info(f"[NAVIGATION] Task {task_id} | Target: {target} | Status: {status}")
    
    def error(self, task_id: Optional[str], message: str, exception: Optional[Exception] = None):
        task_info = f"Task {task_id} | " if task_id else ""
        error_msg = f"[ERROR] {task_info}{message}"
        if exception:
            error_msg += f" | Exception: {type(exception).__name__}: {str(exception)}"
        self.logger.error(error_msg)
    
    def warning(self, task_id: Optional[str], message: str):
        task_info = f"Task {task_id} | " if task_id else ""
        self.logger.warning(f"[WARNING] {task_info}{message}")
    
    def info(self, message: str):
        self.logger.info(f"[INFO] {message}")
    
    def system_start(self, total_tasks: int, max_concurrent: int):
        self.logger.info(f"[SYSTEM START] Total tasks: {total_tasks} | Max concurrent: {max_concurrent}")
    
    def system_end(self, successful: int, failed: int):
        total = successful + failed
        success_rate = (successful / total * 100) if total > 0 else 0
        self.logger.info(f"[SYSTEM END] Successful: {successful} | Failed: {failed} | Success rate: {success_rate:.2f}%")
    
    def host_check(self, task_id: str, host: str, reachable: bool):
        status = "REACHABLE" if reachable else "NOT REACHABLE"
        self.logger.info(f"[HOST CHECK] Task {task_id} | Host: {host} | Status: {status}")



    def save_history(self, browser_agent_component: str,history: dict):
        with open(self.log_dir / f"{browser_agent_component}_history.json", "w") as f:
            json.dump(history, f)

