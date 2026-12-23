"use strict";

/* ================================================================ 本地存储
   收藏和已读只存在这个浏览器里。换手机、换浏览器不会同步。 */

const store = {
  get(key) {
    try {
      return JSON.parse(localStorage.getItem(`daily-digest:${key}`)) || {};
    } catch {
      return {};
    }
  },
  set(key, value) {
    try {
      localStorage.setItem(`daily-digest:${key}`, JSON.stringify(value));
    } catch {
      /* 无痕模式可能不让存：页面照常能用，只是关掉后不记得 */
    }
  },
};

const state = {
  digest: null,
  loadedAt: 0,
  tab: location.hash.slice(1) || "all",
  read: store.get("read"), // { 文章id: 标记时间 }
  saved: store.get("saved"), // { 文章id: 整篇内容 }，所以第二天新闻换了，收藏还在
  hideRead: Boolean(store.get("settings").hideRead),
};

const isRead = (item) => item.id in state.read;
const isSaved = (item) => item.id in state.saved;

/* ================================================================ 小工具 */

const $ = (id) => document.getElementById(id);

/** 建一个元素。文字一律用 textContent 写入，新闻标题里就算有代码也不会被执行。 */
function el(tag, attributes = {}, ...children) {
  const node = document.createElement(tag);
  for (const [name, value] of Object.entries(attributes)) {
    if (value !== undefined && value !== null) node.setAttribute(name, value);
  }
  node.append(...children.filter((child) => child !== null));
  return node;
}

function icon(name) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  const use = document.createElementNS("http://www.w3.org/2000/svg", "use");
  svg.setAttribute("class", "icon");
  svg.setAttribute("aria-hidden", "true");
  use.setAttribute("href", `#icon-${name}`);
  svg.append(use);
  return svg;
}

const clock = (date) => `${date.getHours()}:${String(date.getMinutes()).padStart(2, "0")}`;

/** 例：今天 9:05、昨天 21:30、12月20日 18:10 */
function formatTime(iso) {
  const date = new Date(iso);
  const midnight = (d) => new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime();
  const days = Math.round((midnight(new Date()) - midnight(date)) / 86400000);
  const day = days === 0 ? "今天" : days === 1 ? "昨天" : `${date.getMonth() + 1}月${date.getDate()}日`;
  return `${day} ${clock(date)}`;
}

function partOfDay(hour) {
  if (hour < 5) return "凌晨";
  if (hour < 11) return "早上";
  if (hour < 13) return "中午";
  if (hour < 18) return "下午";
  return "晚上";
}

/* ================================================================ 顶部：像素日期和进度 */

// 5×7 点阵字，1 是亮的格子
const GLYPHS = {
  0: "01110 10001 10001 10001 10001 10001 01110",
  1: "00100 01100 00100 00100 00100 00100 01110",
  2: "01110 10001 00001 00110 01000 10000 11111",
  3: "01110 10001 00001 00110 00001 10001 01110",
  4: "00010 00110 01010 10010 11111 00010 00010",
  5: "11111 10000 11110 00001 00001 10001 01110",
  6: "01110 10000 10000 11110 10001 10001 01110",
  7: "11111 00001 00010 00100 00100 00100 00100",
  8: "01110 10001 10001 01110 10001 10001 01110",
  9: "01110 10001 10001 01111 00001 00001 01110",
  月: "01111 01001 01111 01001 01111 01001 10011",
  日: "11111 10001 10001 11111 10001 10001 11111",
};

function drawPixelDate(text) {
  const cell = 8; // 每格 8，方块画 7，留 1 的缝
  let left = 0;
  const paths = [...text].map((char, index) => {
    const isDigit = /\d/.test(char);
    let path = "";
    GLYPHS[char].split(" ").forEach((row, y) => {
      [...row].forEach((bit, x) => {
        if (bit === "1") path += `M${(left + x) * cell} ${y * cell}h7v7h-7z`;
      });
    });
    left += isDigit && /\d/.test(text[index + 1]) ? 6 : 7; // 数字和“月”“日”之间多空一格
    return `<path class="${isDigit ? "digit" : "unit"}" d="${path}"/>`;
  });
  const width = (left - 2) * cell - 1;
  $("pixel-date").innerHTML = `<svg viewBox="0 0 ${width} 55" preserveAspectRatio="xMinYMid" shape-rendering="crispEdges">${paths.join("")}</svg>`;
}

function renderHeader() {
  const { date, generated_at: generatedAt } = state.digest;
  if (!generatedAt) {
    $("updated").textContent = "还没有抓过新闻";
    return;
  }
  const [year, month, day] = date.split("-").map(Number);
  const weekday = "日一二三四五六"[new Date(year, month - 1, day).getDay()];
  const updated = new Date(generatedAt);
  const hoursOld = (Date.now() - updated) / 3600000;

  drawPixelDate(`${month}月${day}日`);
  document.title = `每日情报站 ${month}月${day}日`;
  $("updated").textContent = hoursOld > 36
    ? `数据停在 ${year} 年 ${month} 月 ${day} 日，已经 ${Math.round(hoursOld / 24)} 天没更新。去 GitHub 仓库的 Actions 页面看看哪里出错了。`
    : `${year} 年 ${month} 月 ${day} 日，星期${weekday}，${partOfDay(updated.getHours())} ${clock(updated)} 更新`;
  $("updated").classList.toggle("is-stale", hoursOld > 36);
}

function renderProgress() {
  const { items, categories } = state.digest;
  $("progress").hidden = items.length === 0;
  const done = items.filter(isRead).length;
  $("progress-text").textContent = done === items.length ? `今天 ${items.length} 条，全部看完了` : `今天 ${items.length} 条，看了 ${done} 条`;
  $("hide-read").setAttribute("aria-pressed", state.hideRead);
  $("pixels").replaceChildren(...categories.map(({ id }) => {
    const pixels = items.filter((item) => item.category === id);
    return el("span", { class: "pixel-group", "data-category": id },
      ...pixels.map((item) => el("span", { class: isRead(item) ? "pixel is-read" : "pixel" })));
  }));
}

/* ================================================================ 分类标签 */

function renderTabs() {
  const { items, categories } = state.digest;
  const unread = (list) => list.filter((item) => !isRead(item)).length;
  const tabs = [
    { id: "all", name: "全部", count: unread(items) },
    ...categories.map(({ id, name }) => ({ id, name, count: unread(items.filter((item) => item.category === id)) })),
    { id: "saved", name: "收藏", count: Object.keys(state.saved).length },
  ];
  if (!tabs.some((tab) => tab.id === state.tab)) state.tab = "all";

  // 第一次建按钮，之后只更新数字，这样横向滚动的位置和键盘焦点都不会丢
  const nav = $("tabs");
  if (nav.children.length !== tabs.length) {
    nav.replaceChildren(...tabs.map(({ id, name }) => {
      const button = el("button", { class: "tab", type: "button", "data-category": id }, name, el("span", { class: "tab-count" }));
      button.addEventListener("click", () => selectTab(id));
      return button;
    }));
  }
  tabs.forEach(({ id, count }, index) => {
    nav.children[index].setAttribute("aria-pressed", id === state.tab);
    nav.children[index].querySelector(".tab-count").textContent = count || "";
  });
}

function selectTab(id) {
  state.tab = id;
  history.replaceState(null, "", `#${id}`);
  renderTabs();
  renderList();
  $("tabs").querySelector('[aria-pressed="true"]').scrollIntoView({ block: "nearest", inline: "center" });
  window.scrollTo(0, Math.min(window.scrollY, $("header").offsetHeight));
}

/* ================================================================ 新闻卡片 */

function createCard(item) {
  // 只接受 http(s) 链接
  const link = (attributes, ...children) => {
    const anchor = el("a", { href: /^https?:/.test(item.url) ? item.url : null, target: "_blank", rel: "noopener noreferrer", ...attributes }, ...children);
    const opened = () => setTimeout(() => setRead(item, true, card)); // 等浏览器先打开链接
    anchor.addEventListener("click", opened);
    anchor.addEventListener("auxclick", (event) => event.button === 1 && opened()); // 鼠标中键
    return anchor;
  };

  const saveButton = el("button", { class: "action save", type: "button" }, icon("save"), el("span"));
  const readButton = el("button", { class: "action mark", type: "button" }, icon("read"), el("span"));
  saveButton.addEventListener("click", () => setSaved(item, !isSaved(item), card));
  readButton.addEventListener("click", () => setRead(item, !isRead(item), card));

  const card = el("article", { class: "card", "data-category": item.category },
    el("div", { class: "card-meta" },
      el("span", { class: "source" }, item.source),
      item.points ? el("span", {}, `${item.points} 分`) : null,
      el("time", { datetime: item.published_at }, formatTime(item.published_at))),
    el("h2", { class: "card-title" }, link({}, item.title)),
    item.title_original ? el("p", { class: "card-original" }, item.title_original) : null,
    el("p", { class: "card-summary" }, item.summary),
    el("div", { class: "card-actions" }, saveButton, readButton, link({ class: "action open" }, "看原文", icon("open"))));

  refreshCard(card, item);
  return card;
}

/** 让卡片上的按钮和颜色跟当前状态一致 */
function refreshCard(card, item) {
  card.classList.toggle("is-read", isRead(item));
  const set = (selector, pressed, on, off) => {
    const button = card.querySelector(selector);
    button.setAttribute("aria-pressed", pressed);
    button.querySelector("span").textContent = pressed ? on : off;
  };
  set(".save", isSaved(item), "已收藏", "收藏");
  set(".mark", isRead(item), "已读", "标为已读");
}

function setRead(item, value, card) {
  state.read = store.get("read"); // 先读最新的，免得覆盖另一个标签页刚做的标记
  if (value) state.read[item.id] = Date.now();
  else delete state.read[item.id];
  store.set("read", state.read);

  refreshCard(card, item);
  renderProgress();
  renderTabs();
  if (value && state.hideRead && state.tab !== "saved") {
    const next = card.nextElementSibling || card.previousElementSibling;
    card.remove();
    if (next) next.querySelector(".mark").focus({ preventScroll: true });
    else renderList();
  }
}

function setSaved(item, value, card) {
  state.saved = store.get("saved");
  if (value) state.saved[item.id] = { ...item, saved_at: Date.now() };
  else delete state.saved[item.id];
  store.set("saved", state.saved);
  // 在“收藏”页取消收藏时卡片先留着，按错了可以马上按回来
  refreshCard(card, item);
  renderTabs();
}

function notice(title, ...text) {
  $("list").replaceChildren(el("div", { class: "notice" }, el("strong", {}, title), ...text));
}

function renderList() {
  const { items } = state.digest;
  if (state.tab === "saved") {
    const saved = Object.values(state.saved).sort((a, b) => b.saved_at - a.saved_at);
    if (saved.length === 0) return notice("还没有收藏", "点卡片上的“收藏”，文章就会一直留在这里，第二天新闻换了也不会消失。");
    return $("list").replaceChildren(...saved.map(createCard));
  }
  if (items.length === 0) {
    return notice("还没有新闻", "打开 GitHub 仓库的 Actions 页面，运行一次“更新每日情报”，大约两分钟后刷新这里。");
  }

  const inTab = items.filter((item) => state.tab === "all" || item.category === state.tab);
  const visible = inTab.filter((item) => !state.hideRead || !isRead(item));
  if (inTab.length === 0) return notice("今天这一类没有新内容", "明天早上会再抓一次。");
  if (visible.length === 0) return notice("看完了", "这一类今天的新闻都看过了。关掉“隐藏已读”可以再看一遍。");
  $("list").replaceChildren(...visible.map(createCard));
}

/* ================================================================ 底部：新闻源状态 */

function renderFooter() {
  const { sources } = state.digest;
  const broken = sources.filter((source) => !source.ok);
  const parts = [el("p", {}, "英文内容的标题和摘要是机器翻译，细节请以原文为准。")];
  if (sources.length) {
    const summary = `${sources.length} 个新闻源，今天 ${sources.length - broken.length} 个正常`;
    parts.push(broken.length
      ? el("details", {}, el("summary", {}, `${summary}，看看哪些没抓到`),
        el("ul", {}, ...broken.map((source) => el("li", {}, `${source.name}：${source.error}`))))
      : el("p", {}, `${summary}。`));
  }
  $("footer").replaceChildren(...parts);
}

/* ================================================================ 启动 */

function render() {
  renderHeader();
  renderProgress();
  renderTabs();
  renderList();
  renderFooter();
}

async function load() {
  try {
    const response = await fetch(`data/digest.json?t=${Date.now()}`, { cache: "no-store" });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const digest = await response.json();
    state.loadedAt = Date.now();
    if (digest.generated_at && digest.generated_at === state.digest?.generated_at) return;
    state.digest = digest;
    render();
  } catch (error) {
    if (state.digest) return; // 已经有内容在看，断网就先不打扰
    $("updated").textContent = "没有读到新闻数据";
    if (location.protocol === "file:") {
      notice("直接双击打开看不到新闻", "浏览器不允许本地网页读取数据文件。在项目文件夹打开终端，运行 ",
        el("code", {}, "python -m http.server"), " ，再访问 ", el("code", {}, "http://localhost:8000"), " 。");
    } else {
      notice("没有读到新闻数据", `检查一下网络，然后刷新页面。（${error.message}）`);
    }
  }
}

$("hide-read").addEventListener("click", () => {
  state.hideRead = !state.hideRead;
  store.set("settings", { hideRead: state.hideRead });
  renderProgress();
  renderList();
});

// 标签页开着没关、第二天再切回来时，自动换成新内容
document.addEventListener("visibilitychange", () => {
  if (!document.hidden && Date.now() - state.loadedAt > 30 * 60 * 1000) load();
});

// 另一个标签页改了收藏或已读，这边也跟着更新
window.addEventListener("storage", () => {
  state.read = store.get("read");
  state.saved = store.get("saved");
  if (state.digest) render();
});

// 清掉 90 天前的已读记录，免得越存越多
for (const [id, time] of Object.entries(state.read)) {
  if (Date.now() - time > 90 * 86400000) delete state.read[id];
}
store.set("read", state.read);

load();
