<p align="center">
  <a href="https://yishui-b.github.io/baoyan-planner/"><img src="baoyan.png" width="680" alt="保研导航 · yishui-b/baoyan-planner · 点击在线体验"></a>
</p>

<h1 align="center">一个帮你规划保研的 AI Skill</h1>

<p align="center">
  <strong>从一份脱敏简历出发，选研究方向、核对院系门槛、练习导师追问。</strong>
</p>

<p align="center">
  <a href="https://yishui-b.github.io/baoyan-planner/"><strong>在线体验 ↗</strong></a>　·　
  <a href="#用-ai-规划"><strong>用我的简历</strong></a>　·　
  <a href="examples/report.md">看示例报告</a>　·　
  <a href="skills/baoyan-planner/SKILL.md">阅读 Skill</a>
</p>

## 同一份简历，能帮我解决什么？

[模拟简历](examples/resume.txt) · 计算机类，专业前 9%，六级 510，做过图像分类和软件测试。

- **选方向**：建议先讲图像分类。你能解释为什么按路段拆分数据，还有误判报告作证。
- **筛院系**：4 个模拟院系中，3 个通过初筛。丁校要求六级 550，暂不列入冲稳保。
- **练面试**：如果把同一段视频的相邻帧分到训练集和测试集，结果会有什么变化？
- **排计划**：这周先核对截止时间，再整理一页误判对照，最后练一次项目答辩。

**[在手机上试试 →](https://yishui-b.github.io/baoyan-planner/)** 免安装、免注册。网页只演示虚构案例，不上传简历，不预测录取结果。

## 六级从 510 到 550，就能多一所「保底校」吗？

把六级改成 **550 分**，四个院系都过了示例门槛，却全部变成了「待定位」。这是因为样本只覆盖六级 500–549 分，换到新的分数段，没有可比数据，不能照搬原来的分档。

[![虚构院系的申请组合：甲校挑战、乙校主申、丙校相对备选、丁校未达六级门槛，附七天准备计划](examples/options.png)](examples/report.md)

[切换专业排名、六级和推免资格](https://yishui-b.github.io/baoyan-planner/)，比较 18 种虚构背景的初筛结果。示例使用合成样本；正式申请请核对目标院系当届接收通知。

## 面试只有三分钟，先讲哪个项目？

这份简历里，视觉项目有具体的判断和产出。软件测试只写了任务，如果确实发现过缺陷，可以再补上复现和修复验证过程。

[![本地 Qwen 问答实测摘录：为什么不分档、面试主讲哪个项目、导师如何追问。点击进入问答回放。](demo.gif)](https://yishui-b.github.io/baoyan-planner/#ai)

动图是本地 Qwen 2.5 7B 多轮实测的问答摘录，按原文重新排版。[查看文字回放](https://yishui-b.github.io/baoyan-planner/#ai)。体验页不调用在线模型，切换选项只展示脚本预先计算的结果。

<details>
<summary><strong>展开查看两段项目经历的对照分析</strong></summary>

[![项目证据对照：主攻视觉模型评估，探索软件可靠性测试，并列出面试前要核对的问题](examples/direction.png)](examples/report.md)

两张图截自 [AI 规划报告示例](examples/report.md)，学生、院系和样本均为虚构。**AI Skill** 负责组织分析和准备建议；**本地脚本** 只按输入做初筛，不会直接生成上述完整报告。

</details>

## 用 AI 规划

**不写代码也能用。** 先删去简历中的姓名、学号、联系方式、证件号、导师姓名和未公开成果。选一种方式准备好对话：

- **普通 AI 对话（如 DeepSeek）：** 把 [Skill 正文](skills/baoyan-planner/SKILL.md) 和 [核查规则](skills/baoyan-planner/references/evidence.md) 的内容复制到同一段对话，再发送下面的提问。
- **支持 SKILL.md 的客户端：** [下载仓库](https://github.com/yishui-b/baoyan-planner/archive/refs/heads/main.zip) 并解压，将 [baoyan-planner 整个目录](skills/baoyan-planner) 放入客户端的技能目录，按客户端说明启用。

```text
请用 baoyan-planner 帮我做推免规划。
目标入学年：[填写]；意向地区：[填写]；学硕 / 专硕 / 直博：[填写]。
推免资格：[已确认 / 待确认]；脱敏简历：[粘贴专业、排名口径、外语、项目和个人贡献]。

1. 用我的项目原句解释主方向和备选方向，各指出一个证据缺口。
2. 列出值得核对的院系、专业和学位，附当届接收通知、截止时间和待核条件。
3. 把往年参考与当届可申请项分开。缺少可比申请数据时不要硬排冲稳保。
4. 从导师角度追问我的项目，并给出未来七天最值得完成的三件事。
```

没有联网工具时，请提供目标院系的官方链接和通知正文。普通聊天不会自动读取本地文件或运行脚本。本项目不附模型、密钥或全国录取库；发送给云端模型前请再次检查脱敏内容。

## 本地初筛

<p align="center">
  <a href="https://github.com/yishui-b/baoyan-planner/actions/workflows/test.yml"><img alt="离线测试" src="https://github.com/yishui-b/baoyan-planner/actions/workflows/test.yml/badge.svg?branch=main"></a>
  <a href="#本地初筛"><img alt="Python 3.10+" src="https://img.shields.io/badge/Python-3.10%2B-23648A"></a>
  <a href="LICENSE"><img alt="MIT 许可" src="https://img.shields.io/badge/License-MIT-087963"></a>
</p>

[下载 ZIP](https://github.com/yishui-b/baoyan-planner/archive/refs/heads/main.zip) 并解压，在仓库根目录运行。需要 Python 3.10+，只用标准库，不联网，也不需要 API 密钥。

```bash
python3 skills/baoyan-planner/scripts/plan.py examples/resume.txt examples/demo.json --demo
```

你会看到方向关键词、四个虚构院系的分档或排除理由、预报名截止时间和下一步。演示使用[固定日期和合成样本](examples/demo.json)，不可用于真实择校。

<details>
<summary><strong>冲、稳、保怎么算？为什么有时不给结论？</strong></summary>

先看当届接收细则、推免资格、申请窗口和个人意愿。学校推荐本校学生的办法不等于目标院系接收推免生的条件。只有上岸帖、往年通知或不完整样本时，先列待核事项。

条件满足后，默认要求前三届中至少两届、合计至少 30 份同口径可比申请，用同组拟录取数和有效申请数计算 Wilson 95% 区间。

| 模拟拟录取 / 有效申请 | 初筛结果 | 判断依据 |
|---|---|---|
| 12 / 100 | 冲 · 挑战 | 区间上界低于 35% |
| 50 / 100 | 稳 · 主申 | 下界至少 35% 且低于 65% |
| 88 / 100 | 保 · 相对备选 | 下界至少 65%，仍有风险 |
| 六级 510，要求 550 | 暂不分档 | 不用历史数据覆盖硬条件 |

区间跨过 35% 且下界不足 35% 时，保留待定位。阈值是演示策略，未经真实去向校准。[查看完整规则与限制](skills/baoyan-planner/references/evidence.md)

</details>

<details>
<summary><strong>查看两所院校的历史通知示例，或换成自己的数据</strong></summary>

对照 [北师大人工智能学院](https://ai.bnu.edu.cn/ggjxz/tzgg/df9187fe0a2b4ef4a98e9d0edf5d77b5.htm) 与 [陕西师大人工智能与计算机学院](https://ccs.snnu.edu.cn/info/1061/86851.htm) 的不同节点。只整理了 2027 级人工智能专硕部分信息，非在招名单；“计算机视觉”等是示例映射，不是官方研究方向承诺。

```bash
python3 skills/baoyan-planner/scripts/plan.py examples/resume.txt examples/official-history.json
```

换成自己的数据：在仓库外新建私有目录，参考 [历史示例](examples/official-history.json) 和[输入约定](skills/baoyan-planner/references/data.md) 填好条件、来源和时间。按需扩充关键词。不要从虚构演示复制样本。输出默认是 Markdown，追加 `--json` 可供其他系统读取。

```bash
python3 skills/baoyan-planner/scripts/plan.py ../private/resume.txt ../private/options.json
```

脚本只做关键词初筛和结构化检查；不会自动解析成绩、核验网页或决定个人资格。阈值是可复算的演示策略，并未用真实去向校准。只有上岸帖、过期通知或缺少可比样本时，保留待核，不预测最终去向。正式申请请以招生单位和研招网最新信息为准。

</details>

## 贡献与隐私

欢迎补充跨学科词表、特殊条款反例和匿名测试。只提交虚构学生信息；院校条目提供官方来源、年度、适用范围和核查日期。不要提交简历、私有数据、录取名单、联系人或 API 密钥，也不要在 Issue 中粘贴原始个人资料。使用云端模型前请自行核对发送内容。

```bash
python3 -m unittest discover -s tests -v
```

原创工作流，组织方式参考 [Anthropic Skills](https://github.com/anthropics/skills) 和 [Superpowers](https://github.com/obra/superpowers)。本项目与院校、研招网及模型服务商无隶属关系。代码与原创文档采用 MIT 许可；外部通知及第三方材料权利归原权利人。
