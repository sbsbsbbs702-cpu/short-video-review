#!/usr/bin/env python3
"""Summarize comparable historical view counts. No single-video prediction."""
import argparse
import json
from fractions import Fraction
from math import ceil


def summarize(views, *, target=None, multiple=None):
    if not views or any(type(v) is not int or v < 0 for v in views):
        raise ValueError("请提供同一时间窗的非负整数播放量。")
    if target is not None and multiple is not None:
        raise ValueError("固定播放目标和中位数倍数只能选一个。")
    ordered = sorted(views)
    n = len(ordered)
    median = Fraction(ordered[(n - 1) // 2] + ordered[n // 2], 2)
    if target is None:
        if median == 0:
            raise ValueError("中位数为零，无法使用相对门槛。请改用 --target 指定正整数播放目标。")
        ratio = Fraction("3" if multiple is None else str(multiple))
        if ratio <= 0:
            raise ValueError("倍数须大于零。")
        threshold = ceil(median * ratio)
    else:
        if type(target) is not int or target <= 0:
            raise ValueError("播放目标须为正整数。")
        threshold = target
    hits = sum(v >= threshold for v in ordered)
    return {
        "sample_size": n,
        "median_views": float(median),
        "threshold_views_inclusive": threshold,
        "hits": hits,
        "historical_hit_rate_percent": round(100 * hits / n, 2),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="仅统计历史命中率，不预测单条视频。")
    parser.add_argument("views", nargs="+", type=int, help="每条可比作品的同口径播放量")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--multiple", type=Fraction, help="历史中位数的倍数，默认 3")
    group.add_argument("--target", type=int, help="固定播放目标，含等于目标的作品")
    try:
        print(json.dumps(summarize(**vars(parser.parse_args())), ensure_ascii=False))
    except ValueError as error:
        parser.error(str(error))
