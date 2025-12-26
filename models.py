# models.py

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class Paper:
    title: str
    publication_date: Optional[datetime]
    cited_by_count: int
    openalex_id: str
    doi: Optional[str] = None
    arxiv_id: Optional[str] = None
    first_version_date: Optional[datetime] = None
    url: Optional[str] = None

    def sort_key(self):
        """用于排序：优先用 first_version_date，其次 publication_date。"""
        if self.first_version_date:
            return self.first_version_date
        if self.publication_date:
            return self.publication_date
        # 没有日期的放到最后
        return datetime.max
