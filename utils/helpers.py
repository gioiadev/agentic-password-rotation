import requests
from pathlib import Path
import shutil

def check_host_connection(url: str, timeout: float = 3.0) -> bool:
    """
    Helper function to check if the host is reachable.

    Args:
        url: the url to check
        timeout: the timeout for the request

    Returns:
        bool: True if the host is reachable, False otherwise
    """
    try:
        
        resp = requests.head(url, allow_redirects=True, timeout=timeout, verify=False)
        if resp.status_code in (405, 501):  
            resp = requests.get(url, allow_redirects=True, timeout=timeout)
        return resp.status_code < 500
    except requests.exceptions.RequestException as e:
        print(f"Failure - Unable to establish connection: {e}")
        return False

def cleanup_webdriver_cache() -> None:
    """Clean up webdriver cache directories."""
    cache_paths = [
        Path.home() / ".wdm",
        Path.home() / ".cache" / "selenium",
        Path.home() / "Library" / "Caches" / "selenium",
    ]
    for path in cache_paths:
        if path.exists():
            print(f"Removing cache directory: {path}")
            shutil.rmtree(path, ignore_errors=True)