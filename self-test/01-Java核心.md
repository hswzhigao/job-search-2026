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

## Java 进阶

- [ ] 15. ArrayList 和 LinkedList 的区别？实际开发中为什么几乎都用 ArrayList？
<details><summary>要点</summary>数组 vs 双向链表；ArrayList 随机访问 O(1)、内存连续、CPU 缓存友好；LinkedList 中间插入理论上快，但要先遍历定位，实际往往更慢。</details>
- [ ] 16. equals 和 hashCode 为什么要一起重写？
<details><summary>要点</summary>HashMap 先用 hashCode 定位桶，再用 equals 比较；只重写 equals 会导致相等的对象落在不同桶里，查不到。</details>
- [ ] 17. String、StringBuilder、StringBuffer 的区别？
<details><summary>要点</summary>String 不可变；StringBuilder 可变、线程不安全、性能高；StringBuffer 方法加了 synchronized，线程安全；循环拼接用 StringBuilder。</details>
- [ ] 18. Java 的四种引用（强、软、弱、虚）分别用在什么场景？
<details><summary>要点</summary>强引用不回收；软引用内存不足时回收，适合缓存；弱引用下次 GC 就回收，用于 ThreadLocalMap 的 key、WeakHashMap；虚引用用于跟踪对象回收，如管理堆外内存。</details>
- [ ] 19. 类加载过程和双亲委派机制？为什么要双亲委派？
<details><summary>要点</summary>加载 → 验证 → 准备 → 解析 → 初始化；先委托父加载器加载，父加载器加载不了才自己加载；防止核心类被篡改、避免重复加载。</details>
- [ ] 20. synchronized 修饰静态方法和普通方法，锁的是什么？
<details><summary>要点</summary>静态方法锁的是 Class 对象，普通方法锁的是当前实例 this；两者不互斥。</details>
- [ ] 21. 什么是死锁？怎么排查和避免？
<details><summary>要点</summary>互斥、占有且等待、不可抢占、循环等待四个条件同时满足；jstack 能直接显示死锁信息；避免：固定加锁顺序、tryLock 加超时、缩小锁范围。</details>
- [ ] 22. CAS 是什么？ABA 问题怎么解决？
<details><summary>要点</summary>比较并交换，CPU 原子指令实现的无锁更新；ABA：值从 A 改成 B 又改回 A，CAS 察觉不到；用版本号解决，如 AtomicStampedReference。</details>
- [ ] 23. Spring Bean 的生命周期？
<details><summary>要点</summary>实例化 → 属性注入 → Aware 回调 → BeanPostProcessor 前置处理 → 初始化方法（@PostConstruct、afterPropertiesSet）→ 后置处理（AOP 代理在这里生成）→ 使用 → 销毁。</details>
- [ ] 24. Spring 怎么解决循环依赖？为什么构造器注入解决不了？
<details><summary>要点</summary>三级缓存：一级放完整 Bean，二级放早期引用，三级放对象工厂（用于生成 AOP 代理）；构造器注入时对象还没实例化，拿不到早期引用；Spring Boot 2.6 起默认禁止循环依赖。</details>
- [ ] 25. Spring AOP 的实现原理？JDK 动态代理和 CGLIB 的区别？
<details><summary>要点</summary>运行时生成代理对象；JDK 代理要求目标实现接口，CGLIB 通过生成子类实现，不能代理 final 方法；Spring Boot 2.x 起默认用 CGLIB。</details>
- [ ] 26. @Transactional 加在 private 方法上，或者同一个类里方法互相调用，为什么不生效？
<details><summary>要点</summary>事务靠代理实现，private 方法代理不到；同类内部调用走的是 this，不经过代理；解决：拆到另一个 Bean，或注入自己再调用。</details>
- [ ] 27. Java 8 的 Stream 用过哪些操作？并行流要注意什么？
<details><summary>要点</summary>map、filter、flatMap、collect（groupingBy、toMap）等；并行流默认用公共 ForkJoinPool，里面有阻塞 IO 会拖慢整个应用；toMap 遇到重复 key 会抛异常。</details>
- [ ] 28. Java 的 SPI 机制是什么？Dubbo 的 SPI 有什么增强？
<details><summary>要点</summary>通过 META-INF/services 下的配置文件加载接口实现；Dubbo 的 SPI 支持按名字加载、依赖注入、自适应扩展（运行时按参数选实现）。</details>
- [ ] 29. OOM 有哪几种？分别怎么定位？
<details><summary>要点</summary>堆溢出（Java heap space）用 dump 文件加 MAT 分析；元空间溢出（Metaspace）一般是动态生成类太多；栈溢出（StackOverflowError）一般是递归太深；直接内存溢出（Direct buffer memory）多见于 Netty；无法创建新线程（unable to create native thread）通常是线程数过多。</details>

## 结果

能讲清 __ / 29，模糊 __，不会 __ → 自评分：__
