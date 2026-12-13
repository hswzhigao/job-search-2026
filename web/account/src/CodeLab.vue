<script setup>
import {computed,ref} from 'vue';
import source from './interview_lab.py?raw';
const props=defineProps({number:Number, entry:Object});
const tasks=[
  '补 valid_jd。去掉首尾空白，判断有效长度。再写一条恰好 10 个汉字的断言。',
  '补 windows。先拒绝非法重叠，再按步长取字符串切片。画出 4 字窗口、重叠 1 字的两个区间。',
  '补 terms。用 re.findall 分离英文单词和中文串，再用切片组成相邻双字集合。用“热点”和“热门”验算。',
  '补 fuse。用字典保存累计分数，按分数降序输出 ID。增加一个只有单路召回的用例。',
  '补 allowed。要求身份、文档和最低分同时成立。再写一个同名文档但属于另一用户的反例。',
  '补 verified。统一空白并排除空引用，检查连续原文。增加一个数字被篡改的用例。',
  '补 route。测试成功、可重试、必须停止三种结果。读 choose，看 LangGraph 如何使用它。最后运行所有测试并演示接口。'
];
const reference=computed(()=>source.split('# solution '+props.number+'\n')[1].split('    # end')[0].trimEnd());
const starter=source.replace(/    # solution (\d)\n[\s\S]*?    # end/g, '    raise NotImplementedError("TODO $1")');
const download='data:text/plain;charset=utf-8,'+encodeURIComponent(starter);
const report=ref(''),error=ref('');
function verify(){
  const lines=report.value.split(/\r?\n/).map(line=>line.trim());
  const expected=props.number===7 ? [...tasks.map((_,i)=>'PASS '+(i+1)),'PASS API 4/4'] : ['PASS '+props.number];
  if(!expected.every(text=>lines.includes(text))) {
    error.value='还没找到完整的通过记录。请按上面的命令运行，检查报错里的断言，再粘贴最后的 PASS 行。';
    return;
  }
  props.entry.tested=Date.now();
  report.value='';
  error.value='';
}
</script>
<template>
  <details class="code-lab" :open="!!entry.passed">
    <summary>本地 Python 实操 · {{ entry.tested?'已登记测试结果':'约 25 分钟' }}</summary>
    <p>{{ tasks[number-1] }}</p>
    <a :href="download" download="interview_lab.py">下载练习项目 interview_lab.py ↓</a>
    <p class="lab-fine">7 次共用同一个文件，只需下载一次。不要覆盖已写的代码。只在自己的电脑运行。</p>
    <details :open="number===1 && !entry.tested">
      <summary>第一次准备环境 · macOS / Linux</summary>
      <p>使用 Python 3.11 或 3.12。新建空目录，放入下载文件，终端进入该目录，依次执行。以后新开终端只需再次激活虚拟环境。</p>
      <pre>python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install "fastapi&gt;=0.115,&lt;1" "langgraph&gt;=1,&lt;2" "pydantic&gt;=2,&lt;3" httpx uvicorn</pre>
      <p>如果使用 3.12，把第一行改用 python3.12。用编辑器打开文件，搜索 TODO {{ number }}。先运行看到报错，再把整行 raise 换成你的实现，缩进四个空格。</p>
    </details>
    <pre>python interview_lab.py {{ number===7?'all':number }}</pre>
    <details v-if="number===1">
      <summary>再做一步 · 亲手在 FastAPI 添加接口</summary>
      <p>在 app = FastAPI() 后面添加这个只依赖第一个函数的接口。Query 是文件里已有的 Pydantic 模型。</p>
      <pre>@app.post("/check")
def check_jd(body: Query):
    return {"valid": valid_jd(body.jd)}</pre>
      <p>运行 python interview_lab.py serve，在 <a href="http://127.0.0.1:8571/docs" target="_blank" rel="noopener">本机文档</a> 选择 POST /check。依次提交 {"jd":"Java"} 和 {}。第一次返回 200 和 false，第二次缺必填字段会返回 422。能解释为什么短字符串在这个练习和线上接口表现不同吗？</p>
      <p>练习把长度判断写在函数里，线上把约束写在请求模型中。试着把 Query 的 jd 改成 jd: str = Field(min_length=10)，重启再测。完成后改回原定义，以便最后的集成测试沿用原始约定。</p>
    </details>
    <details><summary>卡住了？对照参考实现，再关掉自己写</summary><pre>{{ reference }}</pre></details>
    <template v-if="number===7">
      <p>跑通后执行 python interview_lab.py serve，打开 <a href="http://127.0.0.1:8571/docs" target="_blank" rel="noopener">本机接口文档</a>，在 POST /demo 点 Try it out，输入下方 JSON。</p>
      <pre>{"jd":"负责 Redis 缓存开发与优化","failures":1,"quote":"Redis 缓存"}</pre>
      <p>把 failures 改成 2，再改回 0 并把 quote 改为“提速 80%”。分别解释人工接管和空引用。演示接口用固定候选顺序、模拟工具，未接入真实模型。</p>
    </template>
    <form v-if="!entry.tested" @submit.prevent="verify">
      <textarea v-model="report" maxlength="500" rows="2" aria-label="本地测试输出" :placeholder="number===7?'贴入全部 PASS 行，含接口测试结果':'仅粘贴 PASS 行，不含路径或个人数据'"/>
      <p class="lab-fine">只在本地核对文字，无法核验代码是否独立完成。可以先练口述，再回来补实操。</p>
      <p v-if="error" role="alert">{{ error }}</p>
      <button class="lab-outline">登记测试结果</button>
    </form>
    <p v-else role="status">已登记本地测试。换一个输入，先预测，再跑一次。</p>
  </details>
</template>
