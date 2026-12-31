# proxy-rules

多上游域名规则统一去重，生成 sing-box SRS 和 Mihomo domain MRS。只维护定义和构建工具，不提交生成物、订阅或节点配置。

## 规则与来源

`muse-ai` 合并 [MetaCubeX meta-ai.srs](https://github.com/MetaCubeX/meta-rules-dat/blob/sing/geo/geosite/meta-ai.srs) 和 [VPSDance meta-ai.json](https://github.com/VPSDance/ai-proxy-rules/blob/main/rules/sing-box/meta-ai.json)，本地额外加入 `auth.meta.com`、`meta.graph.meta.com` 两个精确域名。原规则归各上游维护；对外分发前请核对上游许可。无 IP 或 ASN 规则。

- `rules/<name>.json`：复制现有定义来新增规则，文件名与 `name` 一致。公共 GitHub Contents API 文件不超过 1 MiB；格式为 `srs` 或 sing-box `source`，仅支持简单 ASCII 域名与后缀，不支持逻辑组合、正则或前导点。
- 先取所有来源与 `include` 的并集，再按类型扣除 `exclude` 中相同的条目，最后去重并移除被父后缀覆盖的项。排除精确项不会在父后缀中挖洞。后缀包含根域与子域，Mihomo 写作 `+.example.org`。
- `scripts/sync.py` 下载并比较 SHA-256；`scripts/build.py` 合并、编译、反解比对两个二进制，并检查 `tests.match` / `tests.reject`。失败时不更新成功基线。`.work/` 只放临时材料，`.cache/` 不入库。
- `sing-box/<name>.srs`、`mihomo/<name>.mrs` 是本地产物路径，不是 GitHub Raw 地址。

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

首次在 Actions → Build proxy rules → Run workflow 选择 `main`，勾选 `force`。此后每天 UTC 20:17（北京时间次日 04:17）检查上游，不监听 push。仅重编上游文件内容变化的规则，每套规则同时输出两种格式。手动改定义或工具后用 `force`，否则不会因为改文档或练习提交而重编。

工作流只读仓库，验证完将本次构建的两类文件按目录上传为 `proxy-rules` Artifact，保留 30 天；成功上传后才保存哈希缓存。没有变化不上传。缓存被清除后需手动 `force` 恢复基线；归档过期也可手动重建。没有 Release、自动提交或推送。Actions 运行和存储受账户配额限制。

在对应构建页面下载 Artifact，解压到仓库根目录。也可在已登录的 GitHub CLI 中执行以下命令，将 `RUN_ID` 换成有产物的成功运行编号（非跳过的检查）：

```bash
gh run download RUN_ID -n proxy-rules -D .
```

只包含本次变化的规则，完整快照请用 `force`。本地直接构建无需 GitHub CLI。
