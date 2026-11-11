# 自测 01：Java 核心

能讲清就勾上 `[x]`。讲不清的题，在题目后面写「模糊」或「不会」。

## 集合

- [ ] 1. HashMap 的底层结构、扩容机制，JDK 8 为什么引入红黑树？
<details><summary>要点</summary>数组 + 链表 / 红黑树；默认容量 16、负载因子 0.75，扩容翻倍并重新分布（高位判断）；链表长度 ≥ 8 且容量 ≥ 64 时转红黑树，把最坏查找从 O(n) 降到 O(log n)。</details>

- [ ] 2. ConcurrentHashMap 在 JDK 7 和 8 的实现区别？
<details><summary>要点</summary>7：分段锁 Segment；8：CAS + synchronized 锁桶头节点，粒度更细；size 用 baseCount + CounterCell 统计。</details>

## 并发

- [ ] 3. synchronized 和 ReentrantLock 的区别？锁升级过程？
<details><summary>要点</summary>关键字 vs API；后者可中断、可超时、可公平、支持多个 Condition；锁升级：无锁 → 偏向锁 → 轻量级锁（自旋） → 重量级锁（注意 JDK 15 起默认禁用偏向锁）。</details>

- [ ] 4. 线程池的核心参数和任务提交流程？拒绝策略有哪些？你项目里线程池怎么配？
<details><summary>要点</summary>core、max、keepAlive、队列、线程工厂、拒绝策略；流程：核心线程 → 入队 → 扩到 max → 拒绝；四种拒绝策略；IO 密集和 CPU 密集配置不同；要能结合一选的异步 AI 初评讲。</details>

- [ ] 5. volatile 能保证什么、不能保证什么？
<details><summary>要点</summary>可见性和有序性（内存屏障），不保证原子性；典型用法：状态标志、DCL 单例。</details>

- [ ] 6. AQS 的原理？CountDownLatch、Semaphore 怎么基于它实现？
<details><summary>要点</summary>state + CLH 双向队列；独占 / 共享两种模式；CountDownLatch 是共享模式下 state 递减到 0 时唤醒。</details>

- [ ] 7. CompletableFuture 怎么编排多个异步任务？异常怎么处理？
<details><summary>要点</summary>thenApply / thenCompose / thenCombine / allOf；exceptionally / handle；记得指定自定义线程池，别用公共 ForkJoinPool。</details>

- [ ] 8. ThreadLocal 的原理和内存泄漏问题？多租户上下文怎么透传到异步线程？
<details><summary>要点</summary>ThreadLocalMap 的 key 是弱引用、value 是强引用，用完要 remove；线程池场景用 TransmittableThreadLocal 或手动包装 Runnable；**能结合一选的租户上下文透传讲，是加分题**。</details>

## JVM

- [ ] 9. JVM 内存区域划分？哪些区域会 OOM？
<details><summary>要点</summary>堆、方法区 / 元空间、虚拟机栈、本地方法栈、程序计数器；除程序计数器外都可能 OOM。</details>

- [ ] 10. 常见垃圾回收器（CMS、G1、ZGC）的区别？怎么选？
<details><summary>要点</summary>CMS 低停顿但有碎片（已移除）；G1 分 Region、可预测停顿，是 JDK 9+ 默认；ZGC 超低停顿，适合大堆。</details>

- [ ] 11. 线上 CPU 飙高 / 频繁 Full GC，你怎么排查？
<details><summary>要点</summary>top → top -Hp 找线程 → jstack 看栈；jstat 看 GC；jmap / MAT 分析堆转储；Arthas。**最好准备一个自己的真实排查故事**。</details>

## Spring

- [ ] 12. Spring 事务的传播行为？哪些情况事务会失效？
<details><summary>要点</summary>REQUIRED、REQUIRES_NEW、NESTED 等；失效：同类内部调用、非 public 方法、异常被吞、抛出受检异常未配 rollbackFor、多线程。</details>

- [ ] 13. Spring Boot 自动配置的原理？
<details><summary>要点</summary>@EnableAutoConfiguration → 读取 AutoConfiguration.imports（老版本是 spring.factories）→ @Conditional 系列注解按条件装配。</details>

- [ ] 14. Java 17 / 21 有哪些你用过的新特性？虚拟线程适合什么场景？
<details><summary>要点</summary>record、sealed、switch 模式匹配、文本块；虚拟线程适合大量阻塞 IO 的场景，比如调用 LLM API 并发等待。</details>

## 结果

能讲清 __ / 14，模糊 __，不会 __ → 自评分：__
