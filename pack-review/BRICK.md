# pack-review 积木 v1.0 — 白名单打包 + 最终 zip 本体 secret scan

一句话：打包发审只走这一个入口——白名单组装、扫的一定是最终 zip 本体、每个秘密值先过阳性对照，三条纪律写进代码，不靠执行者自觉。

出处：2026-10-25 AIDROP v3.3.1 泄漏事故立规（AGENTS 同日条目）；2026-12-02 积木化队列第 2 件落地。

## 用法

```bash
# 打包+扫描一体
python3 ~/workspace/bricks/pack-review/pack_review.py pack \
  --src <staging目录> --out <交付.zip> \
  --allow "*.md" --allow "src/*.py" \
  --secret-file <含密钥的源文件，如 config.json/.env> --patterns \
  [--report report.json]

# 只扫一个现成 zip
python3 ~/workspace/bricks/pack-review/pack_review.py scan --zip <交付.zip> \
  --secret-file <源文件> --patterns
```

- 秘密值来源：`--secret-file`（按敏感键名 KEY/TOKEN/SECRET/PASSWORD/AUTH 等提取 `KEY=value` 行的值）、`--secret-literal-file`（一行一个字面值）、`--secret-env`（环境变量名）。**值永不打印**，命中报告只给标签与成员文件名。
- `--patterns`：额外扫通用形状（私钥块、ghp_、sk-、AKIA、带 key 的 RPC URL、Ankr 带 key 路径）。
- 退出码：0 干净 / 2 参数或输入缺失 / 3 阳性对照失败（扫描不可信，整轮作废）/ 4 最终 zip 里查到秘密（**不许发**，zip 留置供检查）/ 5 白名单没匹配到任何文件。

## 纪律（编码进脚本）

1. 白名单组装：只有 `--allow` 命中的文件进包，`__pycache__/.git` 硬排除；打包后先列成员清单再扫描。
2. 扫最终 zip 本体：逐成员读 zip 内字节流比对，不扫 staging 目录。
3. 阳性对照（双层）：每个秘密值必须先在它自己的源文件里以字节级找到（自源对照，防提取写错字段）；给了 `--control-file` 时还必须在对照文件（如 staging 里的源配置）里找到（交叉对照，防值清单本身拿错），任一不过即 exit 3——扫描不可信，整轮作废。
4. 失败响亮：任一步失败都是非 0 退出码 + stderr 明示，不存在「链短路了还报通过」。

## 验收

见同目录 SMOKE.md：干净包 PASS、植入秘密的包必须 FAIL(exit 4)、坏对照必须 exit 3，三件缺一不算验过。
