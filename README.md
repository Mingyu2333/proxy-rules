# proxy-rules

多上游域名规则统一去重，生成 sing-box SRS 和 Mihomo domain MRS。验证后的产物由 Actions 发布到 `main`；不要提交订阅和节点配置。

## 规则与来源

`muse-ai` 合并 [MetaCubeX meta-ai.srs](https://github.com/MetaCubeX/meta-rules-dat/blob/sing/geo/geosite/meta-ai.srs) 和 [VPSDance meta-ai.json](https://github.com/VPSDance/ai-proxy-rules/blob/main/rules/sing-box/meta-ai.json)，本地额外加入 `auth.meta.com`、`meta.graph.meta.com` 两个精确域名。原规则归各上游维护；对外分发前请核对上游许可。无 IP 或 ASN 规则。

- `rules/<name>.json`：复制现有定义来新增规则，文件名与 `name` 一致。公共 GitHub Contents API 文件不超过 1 MiB；格式为 `srs` 或 sing-box `source`，仅支持简单 ASCII 域名与后缀，不支持逻辑组合、正则或前导点。
- 先取所有来源与 `include` 的并集，再按类型扣除 `exclude` 中相同的条目，最后去重并移除被父后缀覆盖的项。排除精确项不会在父后缀中挖洞。后缀包含根域与子域，Mihomo 写作 `+.example.org`。
- `scripts/sync.py` 下载并比较 SHA-256；`scripts/build.py` 合并、编译、反解比对两个二进制，并检查 `tests.match` / `tests.reject`。失败时不更新成功基线。`.work/` 只放临时材料，`.cache/` 不入库。
- `sing-box/<name>.srs`、`mihomo/<name>.mrs` 是发布目录。Muse AI 订阅：[sing-box SRS](https://raw.githubusercontent.com/Mingyu2333/proxy-rules/main/sing-box/muse-ai.srs) · [Mihomo MRS](https://raw.githubusercontent.com/Mingyu2333/proxy-rules/main/mihomo/muse-ai.mrs)。

## 本地使用

在仓库根目录运行，需要 Python 3.10+、`sing-box`、`mihomo`。已有兼容内核时可跳过工具安装。可选的 Linux x86-64 安装命令依赖 Bash、curl、jq、tar、gzip、sha256sum、install，按 `config/versions.json` 校验并装入本地缓存，不改系统。

```bash
# 可选，与 CI 使用同一工具版本
bash scripts/tools.sh
export PATH="$PWD/.cache/bin:$PATH"

# 首次、手动改定义或更新编译器后
python3 -B scripts/sync.py --force

# 日常同步：仅构建上游变化或本地产物缺失的规则
python3 -B scripts/sync.py
```

## GitHub Actions

每天 UTC 20:17（北京时间次日 04:17）和 `main` 的工作流文件变动时检查上游。普通代码、文档和规则产物提交不触发。新规则、上游文件内容变化、产物缺失或缓存丢失时自动构建；手动修改规则定义或编译器后，在 Actions → Build proxy rules → Run workflow 选择 `main`，勾选 `force`。

验证通过后保留 30 天的完整二进制 Artifact，比较 Git 暂存区与当前提交。只提交内容变化的 `sing-box/*.srs` 和 `mihomo/*.mrs`，即使强制编译也不产生空提交。无 Release，不强推；远端有并发提交时推送可能被拒绝，请在最新 `main` 重新运行。成功后才保存上游哈希缓存。
