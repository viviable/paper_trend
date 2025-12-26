# arxiv_client.py

from __future__ import annotations

from datetime import datetime
from typing import Optional

import requests
import xml.etree.ElementTree as ET

from config import ARXIV_API_URL, DEFAULT_TIMEOUT


def _parse_arxiv_datetime(dt_str: str) -> Optional[datetime]:
    """
    arXiv 的时间格式通常是 'YYYY-MM-DDTHH:MM:SSZ'
    """
    if not dt_str:
        return None
    try:
        return datetime.strptime(dt_str, "%Y-%m-%dT%H:%M:%SZ")
    except Exception:
        return None


def fetch_arxiv_first_version_date(arxiv_id: str) -> Optional[datetime]:
    """
    通过 arXiv API 查询某个 arXiv 论文的第一版 (published) 时间。
    """
    if not arxiv_id:
        return None

    # 官方推荐用 GET 参数 id_list 或 search_query
    params = {
        "search_query": f"id:{arxiv_id}",
        "start": 0,
        "max_results": 1,
    }

    resp = requests.get(ARXIV_API_URL, params=params, timeout=DEFAULT_TIMEOUT)
    resp.raise_for_status()
    text = resp.text

    # 解析 Atom XML
    root = ET.fromstring(text)

    # Atom + arXiv 命名空间
    ns = {
        "atom": "http://www.w3.org/2005/Atom",
        "arxiv": "http://arxiv.org/schemas/atom",
    }

    entry = root.find("atom:entry", ns)
    if entry is None:
        return None

    published_el = entry.find("atom:published", ns)
    if published_el is None or not published_el.text:
        return None

    return _parse_arxiv_datetime(published_el.text)
