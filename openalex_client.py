# openalex_client.py

import time
from datetime import datetime
from typing import List, Dict, Any, Iterable

import requests

from config import (
    OPENALEX_BASE_URL,
    DEFAULT_PER_PAGE,
    DEFAULT_TIMEOUT,
)
from models import Paper


def _parse_date(date_str: str):
    if not date_str:
        return None
    try:
        # OpenAlex 通常是 YYYY-MM-DD
        return datetime.fromisoformat(date_str)
    except Exception:
        return None


def _extract_arxiv_id_from_ids(ids: Dict[str, Any]) -> str | None:
    # OpenAlex 的 ids 里可能有 'arxiv': 'https://arxiv.org/abs/xxxx.xxxxx'
    if not ids:
        return None
    arxiv_url = ids.get("arxiv")
    if not arxiv_url:
        return None
    return arxiv_url.rstrip("/").split("/")[-1]


def search_openalex_works(
    keywords: str,
    start_year: int,
    end_year: int,
    min_citations: int,
    max_pages: int = 20,
    per_page: int = DEFAULT_PER_PAGE,
    sleep_between_requests: float = 0.5,
) -> List[Paper]:
    """
    在 OpenAlex 中搜索给定时间范围 + 关键词 + 引用数阈值的论文。
    只返回基础信息（不含 arXiv v1 时间）。
    """
    filter_str = (
        f"from_publication_date:{start_year}-01-01,"
        f"to_publication_date:{end_year}-12-31,"
        f"cited_by_count:>{min_citations}"
    )

    papers: List[Paper] = []

    for page in range(1, max_pages + 1):
        params = {
            "filter": filter_str,
            "search": keywords,
            "sort": "publication_date:asc",
            "per-page": per_page,
            "page": page,
        }

        resp = requests.get(OPENALEX_BASE_URL, params=params, timeout=DEFAULT_TIMEOUT)
        resp.raise_for_status()
        data = resp.json()
        results: Iterable[Dict[str, Any]] = data.get("results", [])

        if not results:
            break

        for w in results:
            title = w.get("title") or ""
            publication_date = _parse_date(w.get("publication_date"))
            cited_by_count = int(w.get("cited_by_count") or 0)
            openalex_id = w.get("id") or ""
            doi = w.get("doi")
            ids = w.get("ids") or {}
            arxiv_id = _extract_arxiv_id_from_ids(ids)
            primary_location = w.get("primary_location") or {}
            url = primary_location.get("landing_page_url") or primary_location.get(
                "pdf_url"
            )

            paper = Paper(
                title=title,
                publication_date=publication_date,
                cited_by_count=cited_by_count,
                openalex_id=openalex_id,
                doi=doi,
                arxiv_id=arxiv_id,
                url=url,
            )
            papers.append(paper)

        # OpenAlex 官方也建议不要太频繁，稍微 sleep 一下
        time.sleep(sleep_between_requests)

    return papers
