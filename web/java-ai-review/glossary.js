'use strict';

window.ReviewGlossary = (() => {
  const references = {
    OA: [['GitLab CI/CD', 'https://docs.gitlab.com/ci/']],
    DB: [['MySQL 索引', 'https://dev.mysql.com/doc/refman/8.4/en/mysql-indexes.html'], ['MySQL EXPLAIN', 'https://dev.mysql.com/doc/refman/8.4/en/explain-output.html']],
    SP: [['Spring 事务传播', 'https://docs.spring.io/spring-framework/reference/data-access/transaction/declarative/tx-propagation.html'], ['Spring AOP 代理', 'https://docs.spring.io/spring-framework/reference/core/aop/proxying.html']],
    KF: [['Apache Kafka Consumer API', 'https://kafka.apache.org/41/javadoc/org/apache/kafka/clients/consumer/KafkaConsumer.html']],
    RL: [['Redis 分布式锁', 'https://redis.io/docs/latest/develop/clients/patterns/distributed-locks/'], ['事务发件箱模式', 'https://microservices.io/patterns/data/transactional-outbox.html'], ['Redisson 锁和续期', 'https://github.com/redisson/redisson/blob/master/docs/data-and-services/locks-and-synchronizers.md']],
    TP: [['Java ThreadPoolExecutor', 'https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/concurrent/ThreadPoolExecutor.html']],
    AI: [['OpenAI API Prompt 缓存', 'https://developers.openai.com/api/docs/guides/prompt-caching']],
    M2: [['RAG 论文', 'https://arxiv.org/abs/2005.11401'], ['模型评测', 'https://developers.openai.com/api/docs/guides/evaluation-best-practices']],
    M3: [['OpenID Connect Core', 'https://openid.net/specs/openid-connect-core-1_0.html'], ['OAuth 2.0 安全建议', 'https://www.rfc-editor.org/rfc/rfc9700.html']],
    M4: [['事务发件箱模式', 'https://microservices.io/patterns/data/transactional-outbox.html'], ['MySQL EXPLAIN', 'https://dev.mysql.com/doc/refman/8.4/en/explain-output.html']]
  };
  let entries = [];
  let names = new Map();
  let expression;
  let active;

  const fold = (text) => text.normalize('NFKC').toLowerCase();

  function load(groups) {
    entries = Object.entries(groups).flatMap(([group, terms]) =>
      terms.map((entry) => ({...entry, group}))
    );
    names = new Map();
    entries.forEach((entry, index) => {
      entry.id = String(index);
      const spellings = new Set([entry.term, ...(entry.aliases || [])].map((name) => name.toLowerCase()));
      for (const name of spellings) {
        if (!names.has(name)) names.set(name, []);
        names.get(name).push(entry);
      }
    });
    const word = '[A-Za-z0-9_]';
    const parts = [...names.keys()].sort((a, b) => b.length - a.length).map((name) => {
      const literal = name.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
      return (/^[a-z0-9_]/i.test(name) ? `(?<!${word})` : '') + literal +
        (/[a-z0-9_]$/i.test(name) ? `(?!${word})` : '');
    });
    expression = parts.length ? new RegExp(parts.join('|'), 'gi') : null;
  }

  function matches(text, scope) {
    if (!expression) return [];
    return [...text.matchAll(expression)].flatMap((match) => {
      const candidates = names.get(match[0].toLowerCase()) || [];
      const entry = candidates.find((item) => item.group === scope) || candidates[0];
      if (!entry) return [];
      return [{text: match[0], at: match.index, entry}];
    });
  }

  function element(tag, text, className) {
    const node = document.createElement(tag);
    if (text) node.textContent = text;
    if (className) node.className = className;
    return node;
  }

  function trigger(term, entry) {
    const button = element('button', term, 'glossary-term');
    button.type = 'button';
    button.dataset.term = entry.id;
    button.setAttribute('aria-label', `查看术语解释：${term}`);
    button.setAttribute('aria-expanded', 'false');
    return button;
  }

  function annotate(root, scope) {
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    const nodes = [];
    while (walker.nextNode()) nodes.push(walker.currentNode);
    nodes.forEach((node) => {
      const found = matches(node.data, scope);
      if (!found.length) return;
      const result = document.createDocumentFragment();
      let last = 0;
      for (const match of found) {
        result.append(node.data.slice(last, match.at), trigger(match.text, match.entry));
        last = match.at + match.text.length;
      }
      result.append(node.data.slice(last));
      node.replaceWith(result);
    });
    if (root.querySelector('[data-term]')) root.dataset.termHost = '';
  }

  function codeTerms(wrapper, text) {
    const found = new Map(matches(text).map((match) => [match.entry, match.text]));
    if (!found.size) return;
    const area = element('div', '', 'code-terms');
    area.dataset.termHost = '';
    area.append(element('span', '代码术语', 'muted'));
    for (const [entry, spelling] of found) area.append(trigger(spelling, entry));
    wrapper.append(area);
  }

  function close({restore = false} = {}) {
    if (!active) return;
    const {button, panel} = active;
    active = null;
    button.setAttribute('aria-expanded', 'false');
    button.removeAttribute('aria-controls');
    panel.remove();
    if (restore) button.focus({preventScroll: true});
  }

  function definition(entry) {
    const content = document.createDocumentFragment();
    content.append(element('p', entry.definition));
    const example = element('p', '', 'term-example');
    example.append(element('strong', '题库里的例子'), document.createTextNode('　' + entry.example));
    content.append(example);
    return content;
  }

  function show(button) {
    if (active?.button === button) {
      close();
      return;
    }
    close();
    const entry = entries[Number(button.dataset.term)];
    const host = button.closest('[data-term-host]');
    if (!entry || !host) return;
    const panel = element('div', '', 'term-definition');
    panel.id = 'active-term-definition';
    panel.setAttribute('role', 'region');
    panel.setAttribute('aria-labelledby', 'active-term-heading');
    panel.tabIndex = -1;
    const title = element('h4', entry.term);
    title.id = 'active-term-heading';
    const dismiss = element('button', '关闭', 'term-dismiss');
    dismiss.type = 'button';
    dismiss.onclick = () => close({restore: true});
    const header = element('div', '', 'term-heading');
    header.append(title, dismiss);
    panel.append(header, definition(entry));
    host.append(panel);
    active = {button, panel};
    button.setAttribute('aria-expanded', 'true');
    button.setAttribute('aria-controls', panel.id);
    panel.focus({preventScroll: true});
    if (panel.getBoundingClientRect().bottom > window.innerHeight - 70) {
      panel.scrollIntoView({block: 'center'});
    }
  }

  function renderIndex(container, namesByGroup, query, group) {
    const words = fold(query.trim()).split(/\s+/).filter(Boolean);
    const shown = entries.filter((entry) =>
      (!group || entry.group === group) && words.every((word) =>
        fold([entry.term, ...(entry.aliases || []), entry.definition, entry.example].join(' ')).includes(word))
    );
    const fragment = document.createDocumentFragment();
    for (const [id, title] of Object.entries(namesByGroup)) {
      const items = shown.filter((entry) => entry.group === id);
      if (!items.length) continue;
      const section = element('section', '', 'materials-card glossary-group');
      section.append(element('h3', title));
      for (const entry of items) {
        const item = element('details', '', 'glossary-index-item');
        item.append(element('summary', entry.term), definition(entry));
        section.append(item);
      }
      if (references[id]) {
        const sources = element('p', '', 'glossary-sources muted');
        for (const [name, url] of references[id]) {
          const link = element('a', name);
          link.href = url;
          link.target = '_blank';
          link.rel = 'noopener';
          sources.append(link);
        }
        section.append(sources);
      }
      fragment.append(section);
    }
    if (!shown.length) fragment.append(element('p', '没有找到对应术语。可以试试缩写、中文名或更短的关键词。', 'empty'));
    container.replaceChildren(fragment);
    return shown.length;
  }

  document.addEventListener('click', (event) => {
    const target = event.target.closest('button[data-term]');
    if (target) show(target);
  });
  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && active) close({restore: true});
  });

  return {load, annotate, codeTerms, close, renderIndex};
})();
