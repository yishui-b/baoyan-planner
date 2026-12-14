# 保研导航 · Baoyan Planner

**从一份脱敏简历出发，找到值得投的院系，也指出哪些暂时不能下结论。**

[看一份完整报告](examples/report.md) · [直接读 Skill](skills/baoyan-planner/SKILL.md) · [数据格式](skills/baoyan-planner/references/data.md) · [定位算法](skills/baoyan-planner/references/evidence.md) · [MIT](LICENSE)

> “我做过道路标志图像分类，也写过测试。应该主攻视觉还是软件工程？哪些学校适合？如果没有可比录取数据，别硬给我算概率。”

这个 Skill 会把问题拆成三件事：**项目能证明什么、院系实际接收什么、同背景申请有哪些可核实的结果**。它不会因为简历里“软件”出现次数更多，就盖过一个有个人贡献和误差分析的视觉项目。

| 你会拿到 | 判断依据 |
|---|---|
| 主方向、相邻方向和转向成本 | 简历原句、个人工作、可验证的项目产出 |
| 院校 → 院系 → 专业 → 学位路径 | 当届接收细则、专业目录、时间与例外条款 |
| 冲 / 稳 / 保，或明确的待核项 | 先核门槛，再看有分母的可比往届申请汇总 |
| 准备路线 | 材料差异、导师检索词、面试追问、七天行动与复盘 |

## 使用方式 A · 给 AI 一份简历

把 [skills/baoyan-planner](skills/baoyan-planner) 整个目录放到支持 SKILL.md 的客户端所用技能目录。也可以在 DeepSeek 等普通对话中粘贴 [SKILL.md](skills/baoyan-planner/SKILL.md) 正文和[核查规则](skills/baoyan-planner/references/evidence.md)，再输入：

```text
请按 baoyan-planner 帮我规划推免。目标是 2028 级，优先华东，接受学硕和专硕，不考虑直博。
下面是脱敏简历：……
请先指出哪些方向有项目证据，再查院系接收通知，把历史参考与当年可投分开。
给出最值得我补的三项证据和本周行动。不要虚构样本或给个人录取承诺。
```

**普通聊天不会自动读取本地文件、联网或执行代码。** 没有联网能力时，请提供官方链接和正文；需要计算时在本地运行方式 B，再把去敏结果给 AI。模型的回答依赖实际可用的工具与证据，项目不捆绑大模型、密钥或全国录取库。

## 使用方式 B · 纯本地初筛

下载并解压仓库，在根目录运行。只用 Python 3.10+ 标准库，不联网，不安装依赖：

```bash
python3 skills/baoyan-planner/scripts/plan.py examples/resume.txt examples/demo.json --demo
```

演示采用**虚构院校、固定日期、合成样本**。下面这些数不是任何真实院校的数据：

| 同组拟录取 / 有效申请 | 输出 | 为什么 |
|---|---|---|
| 12 / 100 | 冲 · 挑战 | 区间上界低于 35% |
| 50 / 100 | 稳 · 主申 | 区间下界在 35% 到 65% 之间 |
| 88 / 100 | 保 · 相对备选 | 区间下界至少 65%，仍有风险 |
| 明确条件不符 | 暂不分档 | 历史数据不能覆盖硬条件 |

再运行一个真实的**历史通知**示例，查看 [北师大人工智能学院](https://ai.bnu.edu.cn/ggjxz/tzgg/df9187fe0a2b4ef4a98e9d0edf5d77b5.htm) 与 [陕西师大人工智能与计算机学院](https://ccs.snnu.edu.cn/info/1061/86851.htm) 的不同节点。只整理了 2027 级人工智能专硕部分信息，非在招名单；“计算机视觉”等是示例映射，不是官方研究方向承诺。

```bash
python3 skills/baoyan-planner/scripts/plan.py examples/resume.txt examples/official-history.json
```

换成自己的数据：在仓库外新建私有目录，参考 [历史示例](examples/official-history.json) 和[输入约定](skills/baoyan-planner/references/data.md) 填好条件、来源和时间。按需扩充关键词。不要从虚构演示复制样本。输出默认是 Markdown，追加 `--json` 可供其他系统读取。

```bash
python3 skills/baoyan-planner/scripts/plan.py ../private/resume.txt ../private/options.json
```

脚本只做关键词初筛和结构化检查；不会自动解析成绩、核验网页或决定个人资格。阈值是可复算的演示策略，并未用真实去向校准。只有上岸帖、过期通知或缺少可比样本时，保留待核，不预测最终去向。正式申请请以招生单位和研招网最新信息为准。

## 贡献与隐私

欢迎补充跨学科词表、特殊条款反例和匿名测试。只提交虚构学生信息；院校条目提供官方来源、年度、适用范围和核查日期。不要提交简历、私有数据、录取名单、联系人或 API 密钥，也不要在 Issue 中粘贴原始个人资料。使用云端模型前请自行核对发送内容。

```bash
python3 -m unittest discover -s tests -v
```

原创工作流，组织方式参考 [Anthropic Skills](https://github.com/anthropics/skills) 和 [Superpowers](https://github.com/obra/superpowers)。本项目与院校、研招网及模型服务商无隶属关系。代码与原创文档采用 MIT 许可；外部通知及第三方材料权利归原权利人。
