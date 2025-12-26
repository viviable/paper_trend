"""
Flask web UI for exploring research trends with simple visualizations.
"""
from __future__ import annotations

import json
from typing import List, Dict, Any

from flask import Flask, render_template, request

from arxiv_client import fetch_arxiv_first_version_date
from config import (
    DEFAULT_END_YEAR,
    DEFAULT_MAX_PAGES,
    DEFAULT_MIN_CITATIONS,
    DEFAULT_START_YEAR,
)
from models import Paper
from openalex_client import search_openalex_works

app = Flask(__name__)


def enrich_with_arxiv_dates(papers: List[Paper]) -> None:
    """Update papers in place with arXiv first version dates when available."""
    for p in papers:
        if not p.arxiv_id:
            continue
        try:
            first_date = fetch_arxiv_first_version_date(p.arxiv_id)
            if first_date:
                p.first_version_date = first_date
        except Exception:
            # Quietly skip failures so the UI stays responsive
            continue


def safe_int(value: str | None, default: int) -> int:
    try:
        return int(value) if value is not None else default
    except Exception:
        return default


def serialize_paper(p: Paper) -> Dict[str, Any]:
    return {
        "title": p.title,
        "cited_by_count": p.cited_by_count,
        "publication_date": p.publication_date.date().isoformat()
        if p.publication_date
        else "",
        "first_version_date": p.first_version_date.date().isoformat()
        if p.first_version_date
        else "",
        "openalex_id": p.openalex_id,
        "doi": p.doi or "",
        "arxiv_id": p.arxiv_id or "",
        "url": p.url or "",
    }


def build_charts(papers: List[Paper]) -> Dict[str, Any]:
    year_counts: Dict[str, int] = {}
    scatter_points = []

    for p in papers:
        # Year timeline counts
        year = None
        if p.first_version_date:
            year = p.first_version_date.year
        elif p.publication_date:
            year = p.publication_date.year
        if year:
            year_str = str(year)
            year_counts[year_str] = year_counts.get(year_str, 0) + 1

        # Scatter points for publication date vs citations
        if p.publication_date:
            scatter_points.append(
                {
                    "x": p.publication_date.date().isoformat(),
                    "y": p.cited_by_count,
                    "label": p.title,
                }
            )

    timeline = [
        {"label": year, "count": count}
        for year, count in sorted(year_counts.items(), key=lambda kv: kv[0])
    ]

    top_cited = sorted(papers, key=lambda x: x.cited_by_count, reverse=True)[:15]
    top_citations = [
        {"label": p.title, "value": p.cited_by_count} for p in top_cited
    ]

    return {
        "timeline": timeline,
        "top_citations": top_citations,
        "scatter": scatter_points,
    }


@app.route("/", methods=["GET", "POST"])
def index():
    form_values = {
        "keywords": "",
        "start_year": DEFAULT_START_YEAR,
        "end_year": DEFAULT_END_YEAR,
        "min_citations": DEFAULT_MIN_CITATIONS,
        "max_pages": DEFAULT_MAX_PAGES,
        "use_arxiv_first_version": False,
    }

    papers: List[Paper] = []
    charts: Dict[str, Any] = {"timeline": [], "top_citations": [], "scatter": []}
    error = ""

    if request.method == "POST":
        form_values["keywords"] = request.form.get("keywords", "").strip()
        form_values["start_year"] = safe_int(
            request.form.get("start_year"), DEFAULT_START_YEAR
        )
        form_values["end_year"] = safe_int(
            request.form.get("end_year"), DEFAULT_END_YEAR
        )
        form_values["min_citations"] = safe_int(
            request.form.get("min_citations"), DEFAULT_MIN_CITATIONS
        )
        form_values["max_pages"] = safe_int(
            request.form.get("max_pages"), DEFAULT_MAX_PAGES
        )
        form_values["use_arxiv_first_version"] = (
            request.form.get("use_arxiv_first_version") == "on"
        )

        keywords_str = form_values["keywords"]

        if not keywords_str:
            error = "请输入关键词"
        else:
            try:
                papers = search_openalex_works(
                    keywords=keywords_str,
                    start_year=form_values["start_year"],
                    end_year=form_values["end_year"],
                    min_citations=form_values["min_citations"],
                    max_pages=form_values["max_pages"],
                )

                if form_values["use_arxiv_first_version"]:
                    enrich_with_arxiv_dates(papers)

                papers.sort(key=lambda p: p.sort_key())
                charts = build_charts(papers)
            except Exception as exc:  # noqa: BLE001
                error = f"搜索失败: {exc}"

    papers_for_view = [serialize_paper(p) for p in papers]

    return render_template(
        "index.html",
        form_values=form_values,
        papers=papers_for_view,
        charts_json=json.dumps(charts, ensure_ascii=False),
        error=error,
    )


if __name__ == "__main__":
    app.run(debug=True, port=5000)
