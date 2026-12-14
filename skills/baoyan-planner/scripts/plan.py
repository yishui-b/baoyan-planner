"""Offline application planning. Standard library only, no network or persistence."""
import argparse
import json
import math
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit

CN = timezone(timedelta(hours=8))
TOPICS = {
    "计算机视觉": ["图像分类", "目标检测", "图像分割", "计算机视觉", "视觉识别"],
    "自然语言处理": ["文本分类", "语言模型", "自然语言处理", "机器翻译", "信息抽取"],
    "软件工程": ["软件测试", "软件工程", "分布式系统", "编译器", "数据库系统"],
    "数据科学": ["数据挖掘", "统计建模", "时序预测", "回归分析", "数据科学"],
    "智能制造": ["机器人工程", "运动控制", "机械设计", "智能制造"],
    "能源材料": ["锂电池", "储能材料", "电化学", "光伏材料"],
    "教育研究": ["课堂观察", "教学设计", "教育测量", "课程评价"],
    "社会调查": ["深度访谈", "扎根理论", "问卷调查", "田野调查"],
    "经济与金融": ["资产定价", "双重差分", "计量经济", "公司金融"],
}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def integer(x, low, high):
    return type(x) is int and low <= x <= high


def parse_time(s):
    if not s:
        return None
    t = datetime.fromisoformat(s)
    require(t.tzinfo is not None, "时间需带时区")
    return t.astimezone(CN)


def keywords(text, topics):
    require(isinstance(topics, dict), "topics 应为对象")
    hits = {}
    for label, terms in topics.items():
        require(isinstance(terms, list) and all(isinstance(t, str) and len(t.strip()) >= 2 for t in terms),
                "关键词须为至少两个字符的字符串")
        found = sorted({term for term in terms if term.casefold() in text.casefold()})
        if found:
            hits[label] = found
    return hits


def position(history, year, group):
    """Descriptive historical bands, not personal probabilities."""
    unknown = "待定位"
    if not history or not group:
        return unknown, "缺少可比申请记录或对照组"
    if (history.get("group") != group or history.get("complete") is not True
            or history.get("outcome") != "拟录取" or not history.get("source")):
        return unknown, "组别、来源、分母或结果口径不匹配"
    years = set()
    total = successes = 0
    for y, n, k in history["counts"]:
        require(integer(y, 2000, 2200) and y not in years and integer(n, 1, 10**8)
                and integer(k, 0, n), "往年样本重复或计数非法")
        years.add(y)
        if year - 3 <= y < year:
            total += n
            successes += k
    if total < 30 or len([y for y in years if year-3 <= y < year]) < 2:
        return unknown, "近三届不足两届或有效申请不足 30 份"
    p, z = successes / total, 1.96
    center = p + z*z/(2*total)
    half = z * math.sqrt(p*(1-p)/total + z*z/(4*total**2))
    lo, hi = [(center + sign*half)/(1+z*z/total) for sign in (-1, 1)]
    label = "保·相对备选" if lo >= .65 else "稳·主申" if lo >= .35 else "冲·挑战" if hi < .35 else unknown
    return label, f"同组拟录取 {successes}/{total}，Wilson 区间 {lo:.1%}–{hi:.1%}；{history['source']}"


def assess(row, profile, hits, now, demo):
    require(row["kind"] == "接收推免", "仅接受接收推免通知")
    require(isinstance(row["topics"], list) and all(isinstance(t, str) for t in row["topics"])
            and integer(row["year"], 2000, 2200), "方向列表或年度非法")
    url = urlsplit(row["source"])
    require(url.scheme == "https" and url.hostname and not url.username
            and (url.hostname == "example.org") == demo, "检查来源或演示标记")
    checked = parse_time(row["checked"])
    require(checked and checked <= now, "缺少核验日或核验日晚于规划日")
    due = parse_time(row.get("due"))
    start = parse_time(row.get("opens"))
    require(not (due and start) or due > start, "起止时间顺序错误")
    overlap = sorted(set(hits).intersection(row["topics"]))
    if not overlap:
        return None
    gaps = []
    if row["year"] != profile["year"]:
        gaps.append("非目标届")
    if not due:
        gaps.append("期限待核")
    elif due <= now:
        gaps.append("该节点已截止")
    if not start and (not due or due > now):
        gaps.append("开放时间待核")
    elif start and start > now:
        gaps.append("尚未开放")
    if profile.get("degrees") and row["degree"] not in profile["degrees"]:
        gaps.append("学位不符")
    if profile.get("regions") and row["region"] not in profile["regions"]:
        gaps.append("地区不符")
    if row.get("verified") is not True:
        gaps.append("接收细则仅部分核对")
    if profile.get("recommended") is not True:
        gaps.append("推免资格未确认")
    if row.get("other_checked") is not True:
        gaps.append("其他条件或例外待人工核实")
    for field, label, better in [("rank", "排名", -1), ("cet6", "六级", 1)]:
        minimum = row.get(field)
        if minimum is not None:
            value = profile.get(field)
            limit = 100 if field == "rank" else 710
            require(integer(minimum, 1, limit), "门槛值非法")
            if value is None:
                gaps.append(label + "待补")
            else:
                require(integer(value, 1, limit), "成绩或排名非法")
                if value * better < minimum * better:
                    gaps.append(f"{label}未达已录入门槛（本人 {value}，门槛 {minimum}）")
    if gaps:
        tier, why = "暂不分档", "；".join(gaps)
    else:
        tier, why = position(row.get("history"), profile["year"], profile.get("group"))
    return {"school": row["school"], "department": row["department"], "program": row["program"],
            "degree": row["degree"], "year": row["year"], "topics": overlap, "tier": tier,
            "why": why, "event": row["event"], "due": due.isoformat() if due else None,
            "source": row["source"], "checked": checked.date().isoformat(), "notes": row["notes"]}


def plan(resume, data, now, *, demo=False):
    require(isinstance(resume, str) and resume.strip(), "简历为空")
    require(data["demo"] is demo, "演示数据必须显式传 --demo，真实数据不可使用此参数")
    require(now is not None and now.tzinfo is not None, "规划日期须带时区")
    profile = data["profile"]
    for key in ("degrees", "regions"):
        require(isinstance(profile.get(key, []), list) and
                all(isinstance(x, str) and x.strip() for x in profile.get(key, [])), "地区和学位须为列表")
    require(not profile.get("group") or isinstance(profile["group"], str) and profile["group"].strip(),
            "请核实可比组标识")
    require(integer(profile["year"], 2000, 2200), "目标年度非法")
    hits = keywords(resume, {**TOPICS, **data.get("topics", {})})
    rows = []
    for option in data["options"]:
        result = assess(option, profile, hits, now, demo)
        if result:
            rows.append(result)
    rows.sort(key=lambda r: (r["tier"] == "暂不分档", r["due"] or "9999", -len(r["topics"])))
    return {"demo": demo, "as_of": now.astimezone(CN).isoformat(), "hits": hits, "rows": rows}


def render(report):
    out = ["# " + ("【虚构演示，禁止用于择校】" if report["demo"] else "") + "保研规划初筛",
           "", "核对时间：" + report["as_of"], "",
           "关键词只用于发现方向。分档描述同组历史情况，不是个人录取概率；“保”不保证录取。",
           "", "## 简历方向线索", ""]
    for name, terms in report["hits"].items():
        out.append(f"- {name}：{'、'.join(terms)}")
    if not report["hits"]:
        out.append("未命中现有词表，请补充专业词或改用技能逐段分析。")
    out.extend(["", "## 院系与去向路径", ""])
    if not report["rows"]:
        out.append("暂无匹配院系。请扩大已核实的接收通知范围，不能据此认定没有机会。")
    for r in report["rows"]:
        out += [f"### {r['tier']}｜{r['school']} · {r['department']}",
                "", f"{r['year']} 级 · {r['degree']} · {r['program']} ｜ {'、'.join(r['topics'])}",
                "", r["why"], "", r["event"] + "：" + (r["due"] or "待核"),
                "", r["notes"], "", f"依据（{r['checked']} 核对）：{r['source']}", ""]
    out += ["## 下一步", "", "- 今天：逐项查官网，分别核对材料、预报名与正式系统节点。",
            "- 本周：挑一个相关项目，准备方法取舍、个人贡献、验证证据各一条。",
            "- 复盘：取得新通知、成绩或真实结果后重新运行，比较分档原因。"]
    return "\n".join(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("resume", type=Path)
    parser.add_argument("data", type=Path)
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        data = json.loads(args.data.read_text(encoding="utf-8-sig"))
        now = parse_time(data["as_of"]) if args.demo else datetime.now(CN)
        result = plan(args.resume.read_text(encoding="utf-8-sig"), data, now, demo=args.demo)
        print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else render(result))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError) as exc:
        print("输入错误，请核对数据约定：" + type(exc).__name__,
              file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
