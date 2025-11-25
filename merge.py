"""
merge.py

將大型遊戲紀錄與使用者資料合併為單一 CSV 的工具。

用法範例:
  python merge.py \
	--log "analytics_game_player_log（使用者進行答題遊戲及魔王賽事的答題與遊戲成果）.csv" \
	--meta merged_data.csv \
	--out merged_full.csv \
	--key player_id \
	--how left

特性:
- 支援對大型日誌檔案以 chunksize 分塊讀取以節省記憶體
- 自動檢查可用欄位並提示常見合併鍵
"""

import argparse
import os
import sys
from typing import List

try:
	import pandas as pd
except Exception as e:
	print("請先安裝 pandas：pip install pandas")
	raise


def read_header(path: str, encoding: str = "utf-8") -> List[str]:
	with open(path, "r", encoding=encoding, errors="replace") as f:
		first = f.readline()
	# naive CSV header split (保留完整欄位名稱，不解析逗號內引號)
	return [c.strip().strip('"') for c in first.strip().split(",")]


def main():
	p = argparse.ArgumentParser(description="Merge large analytics log with metadata CSV using a key")
	p.add_argument("--log", required=True, help="遊戲日誌 CSV 檔案路徑 (可能很大)")
	p.add_argument("--meta", required=True, help="小型的使用者資料 CSV（例如 merged_data.csv）")
	p.add_argument("--out", default="merged_full.csv", help="輸出合併後的 CSV 檔案路徑")
	p.add_argument("--key", default="player_id", help="要用來合併的欄位名稱，可用逗號分隔多欄 (預設: player_id)")
	p.add_argument("--how", choices=["left", "right", "inner", "outer"], default="left", help="pandas.merge 的 how 參數 (預設: left)")
	p.add_argument("--chunksize", type=int, default=20000, help="讀取日誌的 chunksize (預設: 20000)")
	args = p.parse_args()

	log_path = args.log
	meta_path = args.meta
	out_path = args.out
	keys = [k.strip() for k in args.key.split(",") if k.strip()]

	if not os.path.exists(log_path):
		print(f"找不到日誌檔案: {log_path}")
		sys.exit(1)
	if not os.path.exists(meta_path):
		print(f"找不到使用者資料檔案: {meta_path}")
		sys.exit(1)

	print("讀取使用者資料（meta）到記憶體...")
	meta = pd.read_csv(meta_path, dtype=str, encoding="utf-8", keep_default_na=False)

	# 讀 header
	log_header = read_header(log_path)

	# 可用欄位
	common = set(meta.columns) & set(log_header)
	if not keys:
		print("未指定合併鍵，偵測到的共同欄位:", ",".join(sorted(common)))
		sys.exit(1)

	missing_in_meta = [k for k in keys if k not in meta.columns]
	missing_in_log = [k for k in keys if k not in log_header]
	if missing_in_meta or missing_in_log:
		print("合併鍵欄位缺失:")
		if missing_in_meta:
			print("  在 meta 中找不到:", missing_in_meta)
		if missing_in_log:
			print("  在 log header 中找不到:", missing_in_log)
		print("可用共同欄位：", ",".join(sorted(common)))
		sys.exit(1)

	# 使用 chunksize 讀取日誌並合併
	first_write = True
	total_rows = 0
	print(f"開始以 chunksize={args.chunksize} 讀取並使用 keys={keys} 做 {args.how} 合併...")

	for i, chunk in enumerate(pd.read_csv(log_path, dtype=str, encoding="utf-8", chunksize=args.chunksize, keep_default_na=False)):
		merged = pd.merge(chunk, meta, on=keys, how=args.how, suffixes=("", ".meta"))
		if first_write:
			merged.to_csv(out_path, index=False, encoding="utf-8")
			first_write = False
		else:
			merged.to_csv(out_path, index=False, header=False, mode="a", encoding="utf-8")
		total_rows += len(merged)
		print(f"  已處理 chunk #{i+1}，輸出 {len(merged)} 列，累計 {total_rows} 列")

	print("合併完成 ->", out_path)


if __name__ == "__main__":
	main()

