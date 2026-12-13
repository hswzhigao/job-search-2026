"""21 天练习。Python 3.11+。运行 python interview_lab.py 1，最后运行 python interview_lab.py all。
仅使用虚构资料。固定向量排名和故障模拟不调用外部模型。本地实验仅绑定回环地址。
"""
import re
import sys
from typing import TypedDict
from collections import defaultdict
from fastapi import FastAPI
from fastapi.testclient import TestClient
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

# 1. 只用 strip 后的长度判断。实际应用让 Pydantic 声明约束。
def valid_jd(text: str) -> bool:
    # solution 1
    return 10 <= len(text.strip()) <= 20000
    # end

# 2. 无标点时的滑窗简化版。不要让最后一个窗口产生冗余的尾块。
def windows(text: str, size=420, overlap=70) -> list[str]:
    # solution 2
    if not 0 <= overlap < size:
        raise ValueError("invalid overlap")
    parts = []
    for i in range(0, len(text), size - overlap):
        parts.append(text[i:i + size])
        if i + size >= len(text):
            break
    return parts
    # end

# 3. 英文词和相邻中文双字去重。这里仅练纯英文字母和基本汉字。
def terms(text: str) -> set[str]:
    # solution 3
    result = set(re.findall("[a-z]+", text.lower()))
    for word in re.findall("[一-鿿]+", text):
        result.update(word[i:i+2] for i in range(len(word)-1))
    return result
    # end

# 4. 输入多张榜，输出合并后的 ID 列表。平分保留首次出现顺序。
def fuse(rankings: list[list[str]]) -> list[str]:
    # solution 4
    scores = defaultdict(float)
    for ranking in rankings:
        for position, key in enumerate(ranking, 1):
            scores[key] += 1 / (60 + position)
    return sorted(scores, key=scores.get, reverse=True)
    # end

# 5. 只允许本人、本次选中的文档，且相似度至少 0.42。
def allowed(owner, docs, row) -> bool:
    # solution 5
    return row["owner"] == owner and row["doc"] in docs and row["score"] >= .42
    # end

# 6. 检查非空引用是否是对应片段的连续子串，先统一空白。
def verified(source: str, quote: str) -> bool:
    # solution 6
    clean = " ".join(quote.split())
    return bool(clean) and clean in " ".join(source.split())
    # end

# 7. 返回 "done"、"retry" 或 "handoff"。attempts 是已经尝试的次数。
def route(success: bool, attempts: int) -> str:
    # solution 7
    if success:
        return "done"
    return "retry" if attempts < 2 else "handoff"
    # end

def check(n):
    if n == 1:
        assert not valid_jd(" 123456789 "), "空白不计入长度"
        assert valid_jd("a"*10) and valid_jd("a"*20000), "边界值应通过"
        assert not valid_jd("a"*20001), "超长"
    elif n == 2:
        assert windows("") == [] and windows("甲"*420) == ["甲"*420], "不要多出一段"
        assert windows("abcdefg", 4, 1) == ["abcd","defg"], "步长 = size - overlap"
        assert windows("甲"*421)[1] == "甲"*71, "保留末尾"
        try:
            windows("x", 2, 2)
        except ValueError:
            pass
        else:
            raise AssertionError("重叠不能大于等于窗口")
    elif n == 3:
        assert terms("Redis redis 缓存层") == {"redis","缓存","存层"}, "大小写、中文二元组和去重"
        assert terms("A 热 点") == {"a"}, "不能跨空格拼词"
    elif n == 4:
        assert fuse([["E1","E2"],["E3","E2"]]) == ["E2","E1","E3"], "按 ID 加分"
        assert fuse([[],["E3"]]) == ["E3"] and not fuse([[],[]]), "空榜单"
    elif n == 5:
        row = dict(owner="甲",doc="A",score=.8)
        assert allowed("甲",["A"],row) and not allowed("乙",["A"],row), "账号过滤"
        assert not allowed("甲",["B"],row), "文档过滤"
        assert not allowed("甲",["A"],dict(row,score=.1)), "低分"
    elif n == 6:
        assert verified("实现 Redis\n缓存","Redis 缓存"), "统一换行"
        assert not verified("缓存","缓存提速") and not verified("缓存","  "), "虚构或空白"
    elif n == 7:
        assert route(True,2) == "done" and route(False,1) == "retry", "成功或者首次失败"
        assert route(False,2) == route(False,3) == "handoff", "不能无限重试"
    print(f"PASS {n}")

class Query(BaseModel):
    jd: str
    failures: int = Field(default=0, ge=0, le=2)
    quote: str = "Redis 缓存"

class State(TypedDict):
    attempts: int
    failures: int

def read(state: State):
    return {"attempts":state["attempts"] + 1}

def choose(state: State):
    result = route(state["attempts"] > state["failures"], state["attempts"])
    return "read" if result == "retry" else END

graph = StateGraph(State)
graph.add_node("read",read)
graph.add_edge(START,"read")
graph.add_conditional_edges("read",choose,["read",END])
worker = graph.compile()
app = FastAPI()

@app.post("/demo")
def demo(body: Query):
    if not valid_jd(body.jd):
        return {"status":"invalid"}
    state = worker.invoke({"attempts":0,"failures":body.failures})
    if state["attempts"] <= body.failures:
        return {"status":"handoff"}
    rows = [dict(owner="甲",doc="A",score=.8,text="实现 Redis 缓存"),
            dict(owner="乙",doc="A",score=1.,text="不应出现")]
    passages = [p for row in rows if allowed("甲",["A"],row) for p in windows(row["text"])]
    sources = {f"E{i}":text for i,text in enumerate(passages,1)}
    lexical = [key for key,text in sources.items() if terms(body.jd) & terms(text)]
    # 固定第二路顺序做演示，绝非实际向量推理。这里把不同练习串起来，不是线上 JD 架构。
    order = fuse([lexical,list(sources)])
    matches = [key for key in order if verified(sources[key],body.quote)]
    return {"status":"done","matched":matches,"attempts":state["attempts"]}

def integration():
    client = TestClient(app)
    def call(**kwargs):
        return client.post("/demo",json={"jd":"负责 Redis 缓存开发与优化",**kwargs}).json()
    assert call(jd="Java") == {"status":"invalid"}
    assert call(failures=1) == {"status":"done","matched":["E1"],"attempts":2}
    assert call(failures=2) == {"status":"handoff"}
    assert call(quote="提速 80%")["matched"] == []
    print("PASS API 4/4")

if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("请移除 -O，开启断言后运行")
    arg = sys.argv[1] if len(sys.argv) > 1 else "all"
    if arg == "serve":
        import uvicorn
        uvicorn.run(app,host="127.0.0.1",port=8571)
    elif arg == "all":
        for i in range(1,8):
            check(i)
        integration()
    elif arg in set("1234567"):
        check(int(arg))
    else:
        raise SystemExit("请输入 1 到 7、all 或 serve")
