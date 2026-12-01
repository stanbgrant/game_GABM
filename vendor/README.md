# vendor/llle：ABM 科研仓库的最小只读快照

**来源**：`D:\AAresearch\ABM\llle`（tech-washing ABM 科研仓库，约 70 GB，不进 Git）
**快照日期**：2026-12-01
**用途**：让台式机 `git clone` 本项目后即可运行 notebook，无需拷贝整个科研仓库。

## 包含内容（notebook 的全部外部依赖，约 1 MB）

| 路径 | 内容 |
|---|---|
| `llle/2_ABM/code/` | M0 引擎（`minimal_abm.py`）与路径配置 |
| `llle/2_ABM/configs/` | TW-ABM 配置文件 |
| `llle/2_ABM/task6_m2_heterogeneous_core/code/` | **M2 主模型**（`model.py`）及其实验脚本 |
| `llle/2_ABM/task13_empirical_parameterization/part2/processed/cost_population_train.csv` | 实证校准的企业成本池 |

## 规则

- **只读**：这里的一切不许改；要改模型去科研仓库改。
- **同步**：若科研仓库的引擎有更新，重新执行一次快照复制（覆盖本目录），并更新上面的快照日期。
- **Mesa 不在快照里**：台式机上 `pip install -r requirements.txt` 安装（mesa / numpy / pandas）。
- 路径解析顺序（notebook 第一格）：环境变量 `ABM_ROOT` → 本机科研仓库默认路径 → 本快照。笔记本上跑用真仓库，台式机上自动落到快照。
