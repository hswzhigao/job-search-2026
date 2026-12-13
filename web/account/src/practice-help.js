// Small, offline stepping stones. Each exercise leads to a project change the learner can demonstrate.
export const guides = [
  {
    clue:'先把 JD 想成 Java 接口的入参。假设校验要求去掉两端空格后至少 10 个字符，分别数一下 A 和 B。',
    demo:'text = "  Java  "\nprint(text.strip())       # Java\nprint(len(text.strip()))  # 4',
    action:'在 valid_jd 里先写 n = len(text.strip())，再判断上下限。把 Java 换成 10 个字母，看返回值变没变。',
    debug:'9 个字母加空格也通过了？打印去空格前后的长度，检查是否把 strip 写在 len 里面。',
    opening:'这次我先验证了输入长度。即使输入合法，我还需要检查……',
    task:'给 JD 匹配加一个校验接口',
    build:'在下载的练习文件里给 FastAPI 加 POST /check。先用 valid_jd 返回布尔值，再把长度约束放进 Pydantic。比较两版接口。',
    proof:'提交空对象、短 JD、恰好 10 字和仅含空格的 JD。保存 HTTP 状态和响应，解释何时会得到 200 和 false，何时是 422。',
    transfer:'如果规则改成至少 20 字，怎么让接口文档和实际校验一致？'
  },
  {
    clue:'先用 7 个字母演示。每块 4 个字，重叠 1 个。第一块 abcd，第二块由 d 开始，得到 defg。把 4 和 1 换成课里的数字。',
    demo:'s = "abcdefg"\nprint(s[0:4])  # abcd\nprint(s[3:7])  # defg',
    action:'在 windows 里让起点每次增加 size - overlap。切片的右边界不包含在结果里。当前窗口已经覆盖末尾就停止。',
    debug:'刚好一整块又多出一段？先打印起点和终点，再检查 i + size >= len(text) 时有没有退出。',
    opening:'我先用无标点文本测边界。多出的内容由重叠部分和新增字符组成。真实段落还要考虑……',
    task:'防止简历里的项目和结果被切开',
    build:'虚构三段项目经历，分别把关键结果放在段中、段尾和窗口边界。对比无重叠和 70 字重叠，记录是否有单个片段同时保留动作和结果。',
    proof:'保留三个输入、两套切分结果和一处失败样本。说明重复文本增加的代价。',
    transfer:'如果项目标题和结果相隔超过一个窗口，你会如何处理？'
  },
  {
    clue:'只看“热点”和“热门”。虽然都有“热”，中文相邻两个字才构成一个词项。再想想“回源压力”和“缓存”在业务上有什么关系。',
    demo:'a = {"热点", "请求"}\nb = {"热门", "缓存"}\nprint(a & b)  # set()，交集为空',
    action:'先把 terms 的英文词转小写去重，再用 word[i:i+2] 取中文相邻双字。试试“缓存层”能拆出哪些词。',
    debug:'“缓存层”少了“存层”？检查 range(len(word)-1)。输入有空格时，要在每个独立中文串中分别取双字。',
    opening:'用户可能说回源压力，简历上却只写了缓存。关键词路会……，向量路可能……',
    task:'验证同义表达能否找回简历证据',
    build:'用本课 Redis、Kafka、Vue 三段样本，先记下两次查询的词项榜和 BGE 首位。再把“请求”换成“数据”，用 terms 求交集，判断对照是否还成立。',
    proof:'记录原始查询、期望片段、词项交集和实测首位。向量模型不可用时标记缺测。将单例结论限定在本组样本。',
    transfer:'如果三个片段都不相关，为什么向量第一名依然存在？'
  },
  {
    clue:'先把两张榜画成两列。每张榜第一名加 1/61，第二名加 1/62。E2 在几张榜出现？',
    demo:'print(1/61)       # 约 0.0164\nprint(1/62 + 1/62) # 约 0.0323',
    action:'在 fuse 里先遍历榜单，内层用 enumerate(ranking, 1) 取名次和 ID。每次都累加到同一个 ID，再降序排序。',
    debug:'两次第二名仍靠后？看有没有用赋值覆盖旧分数，或每轮重建 scores。打印 E2 的两次累计值。',
    opening:'我没有把两路原始分数直接相加，因为它们的量纲不同。采用名次融合的代价是……',
    task:'给简历检索做一份对照评测',
    build:'用两张固定候选榜先验证 fuse。再构造术语、改写和无关查询各两条。记录单路和融合的第一名及正确证据的名次。用真实检索时单独标注模型和样本。',
    proof:'对有证据的查询算 Hit@1，另记无关查询的误引次数。保留一例退步或无收益的样本，模拟榜单只能写成算法实验。',
    transfer:'为什么取 3 条候选、总共也只有 3 段时，Hit@3 不容易发现排序问题？'
  },
  {
    clue:'先遮住所有分数。把别人的行和没选中的文档划掉，再看剩下的行是否达到阈值。',
    demo:'row = {"owner":"甲", "doc":"A", "score":0.8}\nprint(row["doc"] in ["B"])  # False',
    action:'在 allowed 里分开写三个布尔判断，再用 and 连接。先测同名文档不同账号，然后只改变分数。',
    debug:'不同用户也能查到？检查是不是用了 or。用一条外部账号高分记录做反例，任何分数都不能覆盖权限条件。',
    opening:'向量相似度只回答内容像不像，能否查看还要取决于……',
    task:'给 PDF 问答加“无证据不回答”的测试',
    build:'建立两位虚构用户的同名文档，覆盖本人命中、他人高分、未选中、低分四种情况。用 allowed 先过滤，再用计数器表示是否触发生成。',
    proof:'保存每个输入、候选 ID 和生成次数。被过滤时不能触发生成。只测 Python 列表时不能声称完成线上向量库隔离。',
    transfer:'如果先全库取前五再过滤，会丢失什么？'
  },
  {
    clue:'把“引用是否存在”和“模型给了几分”分开看。观察 B 中引用条数发生变化后，分项数字有没有一起变。',
    demo:'s = "实现 Redis\\n缓存"\nprint(" ".join(s.split()))  # 实现 Redis 缓存',
    action:'在 verified 里先统一空白，再检查非空引用是否是原文的连续子串。把 80% 改成 90% 做一次对照。',
    debug:'空引用也通过？空字符串是任意字符串的子串，先用 bool(clean) 检查。命中了原句也不能证明总结没有夸大。',
    opening:'我把同一句简历原文配上两种引用，发现程序删掉了虚构数字，但……',
    task:'为 JD 评分做引用复核',
    build:'在练习接口增加 needs_review 字段，遇到无有效引用时标记待复核。用真实原句、虚构数字、空引用、换行差异做回归。',
    proof:'保存 4 个响应和断言。说明分数是否有变化，哪些情况仍需人工处理。不要把字符匹配描述成解决了模型幻觉。',
    transfer:'模型引用“参与”原句，却总结为“主导”，你怎么发现？'
  },
  {
    clue:'在纸上画两个格子代表两次尝试。第一次失败还能用一个格子，第二次失败就没有了。成功时不需要用完额度。',
    demo:'for attempts in [1, 2, 3]:\n    print(attempts < 2)  # True, False, False',
    action:'先处理成功分支，再判断失败次数。先运行 python interview_lab.py 7 单测 route，最后再用 all 联调。',
    debug:'第二次还在重试？attempts 包含本次尝试，检查是否多写了等号。若 all 报早期 TODO，先单测第 7 题。',
    opening:'我用一个只读工具模拟超时，把尝试次数放入状态。达到上限时……如果换成写操作……',
    task:'实现有停止条件的工具调用工作流',
    build:'在练习文件中补全 route，记录每次 read 的次数、结果和退出原因。分别模拟首次成功、重试成功、连续失败，再把上限改成 3，补一组测试。',
    proof:'提交三种轨迹和新边界断言。固定路由写成 LangGraph 条件工作流。只有实际接入并验证了模型选工具，才写自主决策。',
    transfer:'如果读操作变成投递简历，怎样避免重复投递？'
  }
];

const areas = [
  /fastapi|pydantic|python|接口校验/i,
  /分块|切块|切片|chunk/i,
  /向量检索|embedding|\bbge\b|语义检索|\brag\b|检索增强/i,
  /rrf|混合检索|融合排序|召回评测|检索评测/i,
  /qdrant|向量库|知识库|多租户|文档权限/i,
  /引用|幻觉|证据校验|评分复核/i,
  /langgraph|agent|智能体|工具调用|tool calling|工作流/i
];
export function projectFor(text){
  const matches=areas.map((pattern,i)=>pattern.test(text)?i+1:0);
  return [7,6,5,4,2,3,1].find(i=>matches[i-1]) || 0;
}
