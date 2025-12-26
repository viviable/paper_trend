# main.py

import argparse
import csv
from dataclasses import asdict
from typing import List

from models import Paper
from openalex_client import search_openalex_works
from arxiv_client import fetch_arxiv_first_version_date
from config import (
    DEFAULT_START_YEAR,
    DEFAULT_END_YEAR,
    DEFAULT_MIN_CITATIONS,
    DEFAULT_MAX_PAGES,
)


def enrich_with_arxiv_dates(papers: List[Paper]) -> None:
    """
    就地更新 Paper 列表，对有 arxiv_id 的论文补充 first_version_date。
    """
    for p in papers:
        if p.arxiv_id:
            try:
                first_date = fetch_arxiv_first_version_date(p.arxiv_id)
                if first_date:
                    p.first_version_date = first_date
            except Exception as e:
                # 出错就忽略该条，不要影响整体
                print(f"[warn] 获取 arXiv 时间失败 {p.arxiv_id}: {e}")


def print_papers(papers: List[Paper], limit: int | None = None):
    """
    简单打印结果到终端。
    """
    if limit is not None:
        papers = papers[:limit]

    for idx, p in enumerate(papers, start=1):
        print("=" * 80)
        print(f"[{idx}] {p.title}")
        print(f"  引用数: {p.cited_by_count}")
        if p.first_version_date:
            print(f"  第一版时间 (arXiv v1): {p.first_version_date.isoformat()}")
        if p.publication_date:
            print(f"  发表时间 / 收录时间: {p.publication_date.date().isoformat()}")
        if p.arxiv_id:
            print(f"  arXiv: https://arxiv.org/abs/{p.arxiv_id}")
        if p.doi:
            print(f"  DOI: {p.doi}")
        if p.url:
            print(f"  链接: {p.url}")
        print()


def save_to_csv(papers: List[Paper], path: str):
    """
    把结果写到 CSV 文件里。
    """
    fieldnames = [
        "title",
        "cited_by_count",
        "publication_date",
        "first_version_date",
        "openalex_id",
        "doi",
        "arxiv_id",
        "url",
    ]
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(fieldnames=fieldnames, f=f)
        writer.writeheader()
        for p in papers:
            d = asdict(p)
            d["publication_date"] = (
                p.publication_date.isoformat() if p.publication_date else ""
            )
            d["first_version_date"] = (
                p.first_version_date.isoformat() if p.first_version_date else ""
            )
            writer.writerow(d)
    print(f"[info] 已保存到 CSV: {path}")


def parse_args():
    parser = argparse.ArgumentParser(
        description=(
            "在给定年份范围 + 关键词中，搜索引用数超过阈值的论文，"
            "并按第一版时间/发表时间排序。"
        )
    )
    parser.add_argument(
        "-k",
        "--keywords",
        nargs="+",
        required=True,
        help="一组关键词，例如: -k agent reasoning llm",
    )
    parser.add_argument(
        "--start-year",
        type=int,
        default=DEFAULT_START_YEAR,
        help=f"起始年份 (默认 {DEFAULT_START_YEAR})",
    )
    parser.add_argument(
        "--end-year",
        type=int,
        default=DEFAULT_END_YEAR,
        help=f"结束年份 (默认 {DEFAULT_END_YEAR})",
    )
    parser.add_argument(
        "--min-citations",
        type=int,
        default=DEFAULT_MIN_CITATIONS,
        help=f"最小引用次数阈值 (默认 {DEFAULT_MIN_CITATIONS})",
    )
    parser.add_argument(
        "--max-pages",
        type=int,
        default=DEFAULT_MAX_PAGES,
        help=f"从 OpenAlex 最多拉取多少页 (默认 {DEFAULT_MAX_PAGES})",
    )
    parser.add_argument(
        "--use-arxiv-first-version",
        action="store_true",
        help="是否调用 arXiv API 获取第一版 (v1) 时间来排序",
    )
    parser.add_argument(
        "--output-csv",
        type=str,
        default="",
        help="如果指定路径，则把结果保存为 CSV 文件",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="终端打印的最大论文数量（默认全部打印）",
    )

    return parser.parse_args()


def main():
    args = parse_args()
    keywords_str = " ".join(args.keywords)

    print(
        f"[info] 搜索关键词: {keywords_str!r}, "
        f"年份: {args.start_year}-{args.end_year}, "
        f"引用数 >= {args.min_citations}"
    )

    # 1. 用 OpenAlex 搜索
    papers = search_openalex_works(
        keywords=keywords_str,
        start_year=args.start_year,
        end_year=args.end_year,
        min_citations=args.min_citations,
        max_pages=args.max_pages,
    )

    print(f"[info] 从 OpenAlex 得到 {len(papers)} 篇候选论文")

    # 2. 可选：用 arXiv API 补充 first_version_date
    if args.use_arxiv_first_version:
        print("[info] 正在调用 arXiv API 获取第一版时间...")
        enrich_with_arxiv_dates(papers)

    # 3. 按时间排序
    papers.sort(key=lambda p: p.sort_key())

    # 4. 打印结果
    print_papers(papers, limit=args.limit)

    # 5. 保存 CSV（如果需要）
    if args.output_csv:
        save_to_csv(papers, args.output_csv)


if __name__ == "__main__":
    main()
