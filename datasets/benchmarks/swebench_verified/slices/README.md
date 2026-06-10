# SWE-bench Verified 跑数名单（slices）

每次实验按 **slice 名单** 跑，避免 `first_50` / `mini_50` 搞混。

## 可用名单

| Slice ID | 名称 | 条数 | benchctl `ID_LIST` | 说明 |
|----------|------|------|-------------------|------|
| **`verified_mini`** | SWE-bench Verified-mini | 50 | `mini_50` | **默认**；与本地 50 个 Docker 镜像一致 |
| `verified_smoke` | smoke | 10 | `first_10` | 快速冒烟（astropy 10 条） |

清单文件：`slices/<slice_id>.json`（实例 ID 列表在 `ids/` 目录）。

## 用法

```bash
cd /data1/tools-bench
export BENCH_HOME=/data1/tools-bench

# 查看名单
python adapters/mini_swe_agent/bin/resolve-slice.py --list
python adapters/mini_swe_agent/bin/resolve-slice.py verified_mini

# 按默认名单跑 Repograph（Flash）
./scrpts/run_verified_deepseek_v4_flash_repograph.sh

# 换名单
SLICE=verified_smoke ./scrpts/run_verified_deepseek_v4_flash_repograph.sh
```

`scrpts/run_verified_*_repograph.sh` 默认 `SLICE=verified_mini`、`VARIANT=repograph`，自动设置 `ID_LIST` 与 `RUN_ID`。

## Verified-mini 实例构成

- django：25 条（`django__django-*`）
- sphinx-doc：25 条（`sphinx-doc__sphinx-*`）

完整 ID 列表：`../ids/verified_mini_50_ids.txt`

Docker 镜像列表：`../../../docker/manifests/swebench_verified__verified_mini_50_ids.images.txt`

## 新增名单

1. 在 `ids/` 写 `<name>_ids.txt`
2. 在 `slices/` 新增 `<slice_id>.json`（含 `benchctl_id_list`、`run_ids`）
3. 在 `adapters/registry/benchmarks/swebench_verified.json` 的 `id_lists` 注册 benchctl 键
4. 更新本 README 表格
