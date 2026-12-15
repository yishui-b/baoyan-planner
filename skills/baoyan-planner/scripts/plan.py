"""Offline application planning. Standard library only, no network or persistence."""
import argparse
import json
import math
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit

CN = timezone(timedelta(hours=8))
DEMO_GROUP = "计算机类·前10%·六级500至549·同一预推免轮次"


class InputError(ValueError):
    """Safe, actionable messages that never include the source document."""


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
        raise InputError(why)


def integer(x, low, high):
    return type(x) is int and low <= x <= high


def parse_time(s):
    if not s:
        return None
    try:
        t = datetime.fromisoformat(s)
    except (TypeError, ValueError):
        raise InputError("时间请写为 2026-09-10T12:00:00+08:00，未知填 null") from None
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
            or history.get("outcome") != "拟录取" or not isinstance(history.get("source"), str)
            or not history["source"].strip()):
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
        group = profile.get("group")
        # Changing a number in demo.json must not silently reuse its old cohort.
        if demo and group == DEMO_GROUP and not (
            integer(profile.get("rank"), 1, 10) and integer(profile.get("cet6"), 500, 549)
        ):
            group = None
        tier, why = position(row.get("history"), profile["year"], group)
    return {"school": row["school"], "department": row["department"], "program": row["program"],
            "degree": row["degree"], "year": row["year"], "topics": overlap, "tier": tier,
            "why": why, "event": row["event"], "due": due.isoformat() if due else None,
            "source": row["source"], "checked": checked.date().isoformat(), "notes": row["notes"]}


def plan(resume, data, now, *, demo=False):
    require(isinstance(resume, str) and resume.strip(), "简历为空")
    require(data["demo"] is demo, "演示数据必须显式传 --demo，真实数据不可使用此参数")
    require(now is not None and now.tzinfo is not None, "规划日期须带时区")
    profile = data["profile"]
    require(isinstance(profile, dict), "profile 应为个人条件对象")
    require(isinstance(data["options"], list), "options 应为院系列表")
    require(isinstance(data.get("topics", {}), dict), "topics 应为方向词表")
    require(profile.get("rank") is None or integer(profile["rank"], 1, 100),
            "rank 填专业前百分之几（前 9% 填 9），口径不明填 null")
    require(profile.get("cet6") is None or integer(profile["cet6"], 1, 710),
            "cet6 填六级分数（1–710），没有成绩填 null")
    require(profile.get("recommended") is None or type(profile["recommended"]) is bool,
            "recommended 请填 true、false 或 null，不能填文字")
    for key in ("degrees", "regions"):
        require(isinstance(profile.get(key, []), list) and
                all(isinstance(x, str) and x.strip() for x in profile.get(key, [])), "地区和学位须为列表")
    require(not profile.get("group") or isinstance(profile["group"], str) and profile["group"].strip(),
            "请核实可比组标识")
    require(integer(profile["year"], 2000, 2200), "目标年度非法")
    hits = keywords(resume, {**TOPICS, **data.get("topics", {})})
    rows = []
    for i, option in enumerate(data["options"], 1):
        try:
            result = assess(option, profile, hits, now, demo)
        except InputError as exc:
            raise InputError(f"第 {i} 条院系记录：{exc}") from None
        except KeyError as exc:
            raise InputError(f"第 {i} 条院系记录缺少字段 {exc.args[0]}") from None
        except (ValueError, TypeError, AttributeError, OverflowError):
            raise InputError(f"第 {i} 条院系记录格式不对，请检查时间、网址和往年样本") from None
        if result:
            rows.append(result)
    rows.sort(key=lambda r: (r["tier"] == "暂不分档", r["due"] or "9999", -len(r["topics"])))
    return {"demo": demo, "as_of": now.astimezone(CN).isoformat(), "hits": hits, "rows": rows}


def render(report):
    out = ["# " + ("【虚构演示，禁止用于择校】" if report["demo"] else "") + "保研规划初筛",
           "", "核对时间：" + report["as_of"], "",
           "关键词只用于发现方向。分档描述同组历史情况，不是个人录取概率；“保”不保证录取。",
           "", "## 简历方向线索", ""]
    rows = report["rows"]
    passed = [r for r in rows if r["tier"] != "暂不分档"]
    if rows:
        out[4:4] = [
            f"匹配 {len(rows)} 条记录，{len(passed)} 条通过已录入条件，"
            f"其中 {sum(r['tier'] == '待定位' for r in passed)} 条缺少明确分档依据。", ""
        ]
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
    if passed:
        first = min(passed, key=lambda r: r["due"])
        today = (f"已通过初筛的记录中，最早是 {first['school']} · {first['department']} 的"
                 f"{first['event']}（{first['due']}）。先核对所需材料和提交入口。")
    elif rows:
        today = "先逐项查看暂不分档的原因。已截止的节点只作复盘；缺信息不等于未达标。"
    else:
        today = "检查项目用词和院系方向是否一致；没有对应词条时，把亲自做的一件事交给 AI 分析。"
    out += ["## 下一步", "", "- 今天：" + today,
            "- 本周：挑一个相关项目，准备方法取舍、个人贡献、验证证据各一条。",
            "- 复盘：取得新通知、成绩或真实结果后重新运行，比较分档原因。"]
    return "\n".join(out)


def main():
    parser = argparse.ArgumentParser(description="推免条件初筛（离线）。在仓库根目录运行示例："
                                     "python3 skills/baoyan-planner/scripts/plan.py --demo")
    parser.add_argument("resume", type=Path, nargs="?", help="脱敏简历 UTF-8 文本")
    parser.add_argument("data", type=Path, nargs="?", help="院系与个人条件 JSON")
    parser.add_argument("--demo", action="store_true", help="仅使用虚构示例，不传路径则使用仓库示例")
    parser.add_argument("--json", action="store_true", help="输出结构化数据")
    args = parser.parse_args()
    try:
        if args.demo and args.resume is None and args.data is None:
            examples = Path(__file__).resolve().parent / "../../../examples"
            args.resume, args.data = examples / "resume.txt", examples / "demo.json"
        require(args.resume and args.data, "请依次提供简历文本和院系 JSON，或仅传 --demo 体验仓库示例")
        require(args.resume.suffix.lower() not in (".pdf", ".doc", ".docx"),
                "请先将简历脱敏并另存为 UTF-8 纯文本 .txt")
        data = json.loads(args.data.read_text(encoding="utf-8-sig"))
        require(isinstance(data, dict), "院系 JSON 顶层应为对象")
        require(data.get("demo") is args.demo, "虚构示例请加 --demo；真实数据请设 demo 为 false 并去掉 --demo")
        now = parse_time(data["as_of"]) if args.demo else datetime.now(CN)
        result = plan(args.resume.read_text(encoding="utf-8-sig"), data, now, demo=args.demo)
        print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else render(result))
    except InputError as exc:
        message = str(exc)
    except json.JSONDecodeError as exc:
        message = f"院系 JSON 第 {exc.lineno} 行第 {exc.colno} 列格式不对，请检查引号和逗号"
    except KeyError as exc:
        message = f"请补充字段 {exc.args[0]}，参考 references/data.md"
    except OSError:
        message = "读不到文件，请核对路径和权限。内置示例需要下载完整仓库并保留 examples 目录"
    except UnicodeError:
        message = "文件编码错误，请将简历文本和院系 JSON 另存为 UTF-8"
    except (ValueError, TypeError, AttributeError, RecursionError, OverflowError):
        message = "请按 references/data.md 核对个人条件和院系列表格式"
    else:
        return 0
    print("输入错误：" + message, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
