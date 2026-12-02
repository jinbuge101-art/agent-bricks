# pack-review 冒烟记录 · 2026-12-02

执行：本聊（049f74ff）。样本在 /tmp/packsmoke/ 现造：staging 含 README.md、src/main.py 与复刻事故形态的 engine/config/indexer.json（内含假 Ankr key 值 FAKEKEYVALUE1234567890abcdef），秘密源 source.env 同值。

| # | 场景 | 期望 | 实测 |
|---|------|------|------|
| A | 白名单打包（只放行 md + src/*.py，json 不进包）+ patterns 扫描 | PASS exit 0 | PASS：2 成员，干净 |
| B | 白名单误放行 engine/config/*.json（复刻 AIDROP 泄漏形态） | FAIL exit 4 | FAIL：secret-value 命中（标签 source.env:ANKR_API_KEY）+ pattern ankr-keyed-rpc 命中，成员名 indexer.json |
| C | scan-only 扫 B 的脏包 | FAIL exit 4 | FAIL：同值命中 |
| D2 | 阳性对照交叉层：秘密值不在 --control-file（README）里 | exit 3 | exit 3，stderr 明示 control-file 对照失败 |
| D3 | 交叉对照通过（值确在 indexer.json 里）后扫干净包 | 扫描正常执行 exit 0 | PASS |
| E | 白名单零匹配 | exit 5 | exit 5 |
| — | --help | 正常输出 | PASS |

教训留痕：首版阳性对照只有自源层，冒烟 D 初版设计误判（字面值文件的值天然在自身文件里、自源对照恒过）——已补交叉对照层（--control-file）并重验 D2/D3 通过，A/B/C 回归不变。
三处同步（Drive/GitHub 验 sha）未做，总表标「待验」。
