# 离线数据接口 · Python 3.10+

将简历转为 UTF-8 纯文本；目录与个人条件使用 UTF-8 JSON。先确认提取结果，缺失值用 null。仅在本地私有工作区运行，不把原始数据存入技能目录。命令中的路径相对本技能目录：

```bash
python3 scripts/plan.py /path/to/private/resume.txt /path/to/private/options.json --json
```

不加 --json 时打印 Markdown。脚本不联网、不读密钥，不解析 PDF，不会自动认定你有推免资格。只返回方向命中、结构化核对和分档；完整的方向论证、专业边界、面试与行动建议由调用技能的 AI 整理。脚本不验证网页真实性；正式数据必须由使用者先按 evidence.md 检查。

- 顶层：demo 为 false，profile 为下述对象，options 为候选数组；可选 topics 为方向名到关键词数组的映射，同名替换内置词表。比如 {"计算机视觉":["缺陷检测","实例分割"]}。按短句匹配连续关键词，过滤部分明确否定、计划和他人负责的表述。复杂转折仍可能漏判或误判。结果只用于发现方向，不是本人贡献或熟练程度的证明，须逐项核实。
- profile：year 为目标入学年；rank 为专业前百分之几的数值（0 < rank ≤ 100，专业前 9.5% 填 9.5，越小越好，不要取整），cet6 为整数；recommended 为是否已确认推免资格；degrees、regions 为可接受的学位及地区字符串数组，空数组不限。group 为人工核实的可比组标识，没有填 null，不能只根据学校层次分组。
- options 每项：kind 固定“接收推免”；school、department、program、degree、region、year 标识目标；topics 为关联方向名列表，应与词表方向名一致。source 为 HTTPS 原文链接，checked 为核查时间，opens 和 due 为同一事件的开始与截止，不确定填 null；event 写明截止的是什么，notes 保留校区、轮次、例外和待核项。时间格式为 2026-09-10T12:00:00+08:00。每条记录只对应一个事件，多节点不能合并为同一时间。
- verified 只在该轮完整细则经核对后为 true；other_checked 只在已逐项确认本人满足未编码的条件且无冲突后为 true。rank 和 cet6 可选，rank 同样支持小数且按包含边界比较，严格小于等其他口径须人工核实，只能放无例外且并列必需的门槛；任选条件须整组人工核对，不要机械填入单一考试。未核实时保留 false。
- 输出按待办时限排序。action 分为“准备”“待核或待开放”“排除”，只指本轮该节点。未核实不等于不达标，未开放不代表能立即提交。时间未知应优先查明，已经截止、非目标届、明确门槛或意愿不符的记录不排入待办。
- history 可选：group 对应 profile.group；source 为可追溯出处；complete 仅在分母完整且不同年份可比时为 true；outcome 只接受“拟录取”；counts 每行为 [入学年, 同组有效申请数, 其中拟录取数]。例：{"group":"G1","source":"授权汇总表版本A","complete":true,"outcome":"拟录取","counts":[[2024,50,18],[2025,40,15]]}。无数据就省略，不能拿示例填空。
- demo=true 只供虚构演练，须传 --demo、指定 as_of 并使用 example.org 域名；非演示始终使用运行时北京时间。
