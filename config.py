# config.py

OPENALEX_BASE_URL = "https://api.openalex.org/works"
ARXIV_API_URL = "http://export.arxiv.org/api/query"

# 默认参数，可在 main.py 中用 argparse 覆盖
DEFAULT_START_YEAR = 2020
DEFAULT_END_YEAR = 2025
DEFAULT_MIN_CITATIONS = 1000
DEFAULT_MAX_PAGES = 20  # 每页最多200篇，20页就是最多4000篇结果
DEFAULT_PER_PAGE = 200
DEFAULT_TIMEOUT = 20  # HTTP 请求超时时间（秒）
