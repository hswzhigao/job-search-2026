"""Run synthetic resume evidence retrieval. From server: python -m scripts.evaluate_resume_retrieval."""

import json
import re
from argparse import ArgumentParser
from statistics import mean

from app.evidence_retrieval import rank_resume

SECTIONS = [
    ("CACHE", "负责 Redis 缓存与缓存击穿治理，设计热点预热和互斥回源。"),
    ("QUEUE", "通过 Kafka 做订单事件投递，处理消息幂等和消费失败重试。"),
    ("INTERFACE", "使用 Vue 3 开发审核页面，通过 Playwright 校验交互。"),
    ("INDEX", "优化 MySQL 联合索引和游标分页，根据 EXPLAIN 定位慢查询。"),
]

CASES = [
    ("招聘具备 Redis 缓存击穿治理的人", "CACHE"),
    ("负责 Kafka 消息投递与消费重试", "QUEUE"),
    ("需要有 Vue 3 和自动化交互测试经验", "INTERFACE"),
    ("优化 MySQL 查询，擅长联合索引和分页", "INDEX"),
]


def main():
    args = ArgumentParser()
    args.add_argument("-k", type=int, choices=range(1, 9), default=3)
    k = args.parse_args().k
    # Give each synthetic topic a separate passage with no real applicant data.
    text = "\n\n".join(f"{label}\n" + (description * 10)[:340] for label, description in SECTIONS)
    ranks = []
    for query, label in CASES:
        sources = rank_resume(query, text, k)
        ranks.append(next((i for i, item in enumerate(sources, 1)
                           if re.search(rf"(?m)^{label}$", item["text"])), None))
    print(json.dumps({"cases": len(ranks), "k": k, "hit_at_k": mean(rank is not None for rank in ranks),
                      "mrr_at_k": mean(1 / rank if rank else 0 for rank in ranks), "ranks": ranks}))


if __name__ == "__main__":
    main()
