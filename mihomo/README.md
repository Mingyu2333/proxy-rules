# Mihomo

`main` 下的 `<name>.mrs` 为 domain 规则集。

```yaml
rule-providers:
  muse-ai:
    type: http
    behavior: domain
    format: mrs
    url: https://raw.githubusercontent.com/Mingyu2333/proxy-rules/main/mihomo/muse-ai.mrs
    path: ./ruleset/muse-ai.mrs
    interval: 86400
```
