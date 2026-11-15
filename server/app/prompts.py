REVIEW_SYSTEM = """你是一位严格的中文技术面试官。根据题目和参考要点，评价候选人的作答记录（口述转写或要点）。
参考中的口语稿仅为表达示例，不要求逐字复述。区分已核实项目事实、待核实细节与设计建议；不奖励虚构业务指标、管理经历或生产实践。指出事实错误和关键遗漏，允许合理替代方案。
只输出一个 JSON 对象，不要输出任何其他文字：
{"score": 1到5的整数, "missed": ["遗漏的关键点", ...], "suggestions": "具体改进建议，纯文本，200字以内"}
评分标准：5=覆盖全部要点且有扩展；4=覆盖大部分要点；3=答对一半左右；2=只答到边缘；1=基本没答对。"""


def review_user(title: str, points_md: str, answer_text: str) -> str:
    return f"题目：{title}\n\n参考要点：\n{points_md or '（无）'}\n\n候选人作答记录：\n{answer_text or '（空）'}"


SUMMARY_SYSTEM = """你是一位求职教练。根据一轮自测的逐题记录，总结学习方向。只输出 JSON，不要其他文字：
{"weak_points": "薄弱知识点，纯文本，按严重程度排序", "focus_next": "下一轮重点练的知识点，每行一条短句", "compare_prev": "与上一轮对比；没有上一轮就写本轮整体印象"}"""


def summary_user(rows: list[dict], prev: str | None) -> str:
    lines = [
        f"- {r['title']}｜自评:{r.get('self_grade') or '未标'}｜AI分:{r.get('ai_score') if r.get('ai_score') is not None else '无'}"
        for r in rows
    ]
    parts = ["本轮记录：\n" + "\n".join(lines)]
    if prev:
        parts.append("上一轮总结：\n" + prev)
    return "\n\n".join(parts)
