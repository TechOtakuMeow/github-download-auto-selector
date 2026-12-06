// ==UserScript==
// @name         GitHub下载幻镜（Auto Selector）
// @name:zh-CN   GitHub下载幻镜
// @namespace    https://github.com/TechOtakuMeow/github-download-auto-selector
// @version      1.0.0
// @description  在 GitHub 的 Release / Raw 等位置挂上加速链接，顺序来自你自己跑的测速结果，不用我们的结论。
// @author       TechOtakuMeow
// @license      GPL-3.0
// @match        https://github.com/*
// @grant        GM_getValue
// @grant        GM_setValue
// @grant        GM_registerMenuCommand
// @grant        GM_unregisterMenuCommand
// @grant        GM_notification
// @grant        GM_xmlhttpRequest
// @grant        window.onurlchange
// @run-at       document-end
// ==/UserScript==

/*
 * 设计要点：
 * 1. 脚本本身不变，速度数据靠导入（选导出的 JSON 文件，或粘内容）。
 * 2. 没有数据时按候选清单顺序挂按钮，明确标「未测速」，不冒充推荐。
 * 3. 数据不会强制过期，只显示「上次测速 X 天前」，用户自己判断要不要重测。
 * 4. 只做 Release 资产和 Raw 单文件两个注入点（MVP）。
 */
(function () {
    'use strict';

    const KEY = 'ghAccelData';
    const SCHEMA = 1;
    // 候选清单：只有域名，没有任何速度结论。构建时由 tools/build-userscript.ps1 注入。
    const CANDIDATES = /*INJECT_CANDIDATES*/ [];

    // ---------- 数据 ----------

    function loadData() {
        try {
            const raw = GM_getValue(KEY, '');
            if (!raw) return null;
            const d = typeof raw === 'string' ? JSON.parse(raw) : raw;
            if (!validData(d)) return null;
            return d;
        } catch (e) {
            return null;
        }
    }

    function validData(d) {
        if (!d || d.schema !== SCHEMA) return false;
        if (!Array.isArray(d.nodes) || d.nodes.length === 0) return false;
        return d.nodes.every(n => n && typeof n.base === 'string' && /^https:\/\//.test(n.base));
    }

    function saveData(d) {
        GM_setValue(KEY, JSON.stringify(d));
    }

    // ---------- 本机结果服务（可选） ----------
    // 配了地址就每次打开 GitHub 时拉一次；拉不到就当没配，静默退回本地已有数据。
    const SRC_KEY = 'ghAccelSource';
    let lastSync = 0;

    function getSource() {
        return String(GM_getValue(SRC_KEY, '') || '').trim();
    }

    function setSource(url) {
        GM_setValue(SRC_KEY, url.trim());
        registerMenu();
    }

    function autoSync(force) {
        const url = getSource();
        if (!url) return;
        if (!force && Date.now() - lastSync < 5 * 60 * 1000) return;   // 5 分钟内不重复拉
        lastSync = Date.now();
        try {
            GM_xmlhttpRequest({
                method: 'GET',
                url: url,
                timeout: 8000,
                onload: (r) => {
                    if (r.status !== 200) return;
                    let d;
                    try { d = JSON.parse(r.responseText); } catch (e) { return; }
                    if (!validData(d)) return;
                    const cur = loadData();
                    // 服务端比本地新才覆盖，别把本地更新的数据顶掉
                    if (cur && Date.parse(cur.measuredAt || 0) >= Date.parse(d.measuredAt || 0)) return;
                    saveData(d);
                    registerMenu();
                    rerender();
                    GM_notification({
                        text: `已从本机服务同步：${d.nodes.length} 个节点（${ageText(d)}）`,
                        title: 'GitHub下载幻镜',
                        timeout: 3000
                    });
                }
            });
        } catch (e) { /* 拿不到就算了，不能因此挡住页面 */ }
    }

    function askSource() {
        const cur = getSource();
        const v = prompt(
            '填本机结果服务的地址（4-本地服务 窗口里那一行，形如\n' +
            'http://127.0.0.1:8899/result.json?token=xxxx）。\n\n' +
            '留空则关闭自动同步，只用手动导入。',
            cur
        );
        if (v === null) return;
        setSource(v);
        if (v.trim()) autoSync(true);
    }

    function daysSince(iso) {
        const t = Date.parse(iso);
        if (!t) return null;
        return Math.floor((Date.now() - t) / 86400000);
    }

    function ageText(d) {
        if (!d) return '未测速';
        const n = daysSince(d.measuredAt);
        if (n === null) return '测速时间未知';
        if (n <= 0) return '今天测过';
        return `上次测速 ${n} 天前`;
    }

    // 有数据用数据的顺序（后端已按速度排好）；没有数据用候选清单，标未测速
    function ranked() {
        const d = loadData();
        if (d) return { nodes: d.nodes, measured: true, age: ageText(d) };
        return { nodes: CANDIDATES, measured: false, age: '未测速' };
    }

    // 每次刷新重新洗一遍：T1 里随机拿 3 个。T1 不够 5 个就用 T2 靠前的补，
    // 候选池凑到 5 个再随机——固定推同一个"第一名"只会把它压垮。
    const SHOW = 3;
    const NEED = 5;

    function shuffle(arr) {
        const a = arr.slice();
        for (let i = a.length - 1; i > 0; i--) {
            const j = Math.floor(Math.random() * (i + 1));
            const t = a[i]; a[i] = a[j]; a[j] = t;
        }
        return a;
    }

    function pickShown() {
        const r = ranked();
        if (!r.measured) return { nodes: r.nodes.slice(0, SHOW), measured: false, age: r.age, shortage: false, usable: 0 };

        // tier 字段是新版测速写的；老结果没有 tier，就按"有速度"当可用
        const t1 = r.nodes.filter(n => n.tier === 'T1');
        const t2 = r.nodes.filter(n => n.tier === 'T2' || (!n.tier && n.kbps > 0));
        let pool = t1.slice();
        if (pool.length < NEED) pool = pool.concat(t2.slice(0, NEED - pool.length));

        return {
            nodes: shuffle(pool).slice(0, SHOW),
            measured: true,
            age: r.age,
            shortage: t1.length + t2.length < NEED,
            usable: t1.length + t2.length,
            t1: t1.length,
            t2: t2.length
        };
    }

    // ---------- UI ----------

    const BTN_CSS = 'display:inline-flex;align-items:center;gap:3px;margin-left:6px;padding:1px 6px;' +
        'font-size:11px;line-height:18px;border:1px solid var(--borderColor-default,#d0d7de);' +
        'border-radius:6px;color:var(--fgColor-muted,#59636e);text-decoration:none;white-space:nowrap;';
    const NOTE_CSS = 'margin-left:6px;font-size:11px;color:var(--fgColor-muted,#59636e);';
    // 未测速：红色，最显眼；数据旧了：黄色。都带感叹号
    const WARN_RED = 'margin-left:6px;font-size:11px;font-weight:600;color:var(--fgColor-danger,#cf222e);';
    const WARN_YELLOW = 'margin-left:6px;font-size:11px;font-weight:600;color:var(--fgColor-attention,#9a6700);';

    function el(tag, attrs, text) {
        const e = document.createElement(tag);
        for (const k in attrs) {
            if (k === 'style') e.style.cssText = attrs[k];
            else if (k === 'class') e.className = attrs[k];
            else e.setAttribute(k, attrs[k]);
        }
        if (text) e.textContent = text;
        return e;
    }

    function clearInjected() {
        document.querySelectorAll('.aa-accel').forEach(e => e.remove());
    }

    // 怎么测速：只在用户主动点菜单时给一行指路，不再自动弹窗
    const HOWTO = '测速：双击 2-测速.bat（命令行 python3 scripts/speedtest.py）\n' +
        '跑完点油猴图标 → 「📥 导入测速结果」→ 选 speedtest-result.json';

    function makeButtons(absUrl) {
        const wrap = el('span', { class: 'aa-accel', style: 'display:inline-flex;flex-wrap:wrap;align-items:center;' });
        const pick = pickShown();
        const nodes = pick.nodes;
        const m = pick.measured;
        const age = pick.age;
        nodes.forEach((n) => {
            const base = n.base.endsWith('/') ? n.base : n.base + '/';
            const href = base + absUrl;
            const tierText = n.tier === 'T1' ? 'T1 优秀' : (n.tier === 'T2' ? 'T2 可用' : '可用');
            const speed = n.kbps ? `${Math.round(n.kbps)} KB/s` : '未测过速度';
            const title = m
                ? `${tierText}\n节点：${n.name}\n速度：${speed}\n数据：${age}\n\n每次刷新会换一个，点击用这个节点下载`
                : `候选节点：${n.name}\n还没测速——这里是清单顺序，不代表快慢。\n\n${HOWTO}`;
            const a = el('a', {
                href: href, target: '_blank', rel: 'noreferrer noopener',
                style: BTN_CSS,
                title: title
            }, '⚡ 下载');
            wrap.appendChild(a);
        });

        if (!m) {
            wrap.appendChild(el('span', {
                style: WARN_RED,
                title: '还没测过速。\n现在这几个按钮只是候选清单，谁快谁慢不知道。\n\n' + HOWTO
            }, '！未测速'));
        } else {
            if (pick.shortage) {
                wrap.appendChild(el('span', {
                    style: WARN_RED,
                    title: `T1 ${pick.t1} 个、T2 ${pick.t2} 个，加起来不到 ${NEED} 个。\n` +
                        `能用的节点太少，下载途中很可能一个接一个失效。\n\n` +
                        `先确认网络本身没问题（直连 GitHub 能不能打开、有没有挂代理）。\n` +
                        `然后更新节点池：把本项目升到最新版（内置池随版本走），` +
                        `或者自己往 node-pool.user.json 里补几个信任的节点。\n\n` + HOWTO
                }, `！可用节点少（${pick.usable}）`));
            }
            // 快照是导入那一刻的，之后节点死脚本也不知道 —— 数据越旧，越该重测
            const d = daysSince((loadData() || {}).measuredAt);
            if (d !== null && d >= 3) {
                const stale = d >= 7;
                wrap.appendChild(el('span', {
                    style: stale ? WARN_RED : WARN_YELLOW,
                    title: `这批速度数据是 ${d} 天前测的，节点可能已经失效或变慢。\n` +
                        `油猴不知道节点是否还活着，只能靠你重测后再导一次。\n\n` + HOWTO
                }, `！${d} 天前测过`));
            }
        }
        return wrap;
    }

    // Release 资产行
    function injectRelease() {
        if (!/\/releases/.test(location.pathname)) return;
        document.querySelectorAll('a[href*="/releases/download/"]').forEach(a => {
            if (!a.getAttribute('href') || a.classList.contains('aa-accel')) return;
            const row = a.closest('li') || a.parentElement;
            if (!row || row.querySelector('.aa-accel')) return;
            const abs = 'https://github.com' + a.getAttribute('href');
            a.insertAdjacentElement('afterend', makeButtons(abs));
        });
    }

    // Raw 按钮
    function injectRaw() {
        if (!/\/blob\//.test(location.pathname)) return;
        const rawBtn = document.querySelector('a[data-testid="raw-button"], a[href*="/raw/"]');
        if (!rawBtn) return;
        const holder = rawBtn.parentElement;
        if (!holder || holder.querySelector('.aa-accel')) return;
        const abs = 'https://raw.githubusercontent.com' +
            location.pathname.replace(/^\/([^/]+)\/([^/]+)\/blob\//, '/$1/$2/');
        rawBtn.insertAdjacentElement('afterend', makeButtons(abs));
    }

    // 注入本身会改动 DOM，观察器会再触发一次注入 —— 不拦住就成了自己喂自己的死循环
    let injecting = false;
    function injectAll() {
        if (injecting) return;
        injecting = true;
        try { injectRelease(); } catch (e) { }
        try { injectRaw(); } catch (e) { }
        setTimeout(() => { injecting = false; }, 120);
    }

    // 只有数据变了才清空重挂
    function rerender() {
        clearInjected();
        injecting = false;
        injectAll();
    }

    // ---------- 导入 ----------

    function parseInput(text) {
        if (!text) throw new Error('没有内容');
        const d = JSON.parse(text);
        if (!validData(d)) {
            // schema 对不上多半是版本错位：脚本旧了或结果文件旧了，说清该动哪边
            if (d && typeof d.schema === 'number' && d.schema !== SCHEMA) {
                throw new Error('结果文件的格式是 schema=' + d.schema + '，这个脚本只认 schema=' + SCHEMA +
                    '。\n要么升级油猴脚本，要么用当前版本的 speedtest.py 重新测一次。');
            }
            throw new Error('这个文件不是测速结果：里面没有带 https 地址的节点列表。\n' +
                '要的是测速目录下的 speedtest-result.json。');
        }
        return d;
    }

    function applyImport(d) {
        const cur = loadData();
        if (cur && d.measuredAt && cur.measuredAt &&
            Date.parse(d.measuredAt) < Date.parse(cur.measuredAt)) {
            if (!confirm('这份数据比现在的还旧（' + ageText(d) + '），确定要用它覆盖吗？')) return;
        }
        saveData(d);
        registerMenu();
        rerender();
        GM_notification({
            text: `已导入 ${d.nodes.length} 个节点（${ageText(d)}）`,
            title: 'GitHub下载幻镜',
            timeout: 4000
        });
    }

    // 不碰剪贴板：要数据就让用户选文件或自己粘，少一个高权限接口
    function openImportDialog() {
        showPasteDialog('');
    }

    // 剪贴板被拒（菜单点击的手势常常传不到页面）时退回手贴
    function showPasteDialog(errMsg) {
        document.querySelectorAll('.aa-accel-dialog').forEach(e => e.remove());
        const mask = el('div', {
            class: 'aa-accel-dialog',
            style: 'position:fixed;inset:0;background:rgba(0,0,0,.45);z-index:99999;display:flex;align-items:center;justify-content:center;'
        });
        const box = el('div', {
            style: 'background:var(--bgColor-default,#fff);color:var(--fgColor-default,#1f2328);width:min(680px,92vw);' +
                'border-radius:10px;padding:16px;box-shadow:0 10px 40px rgba(0,0,0,.3);font-size:13px;'
        });
        box.appendChild(el('div', { style: 'font-weight:600;margin-bottom:6px;' }, '导入测速结果'));
        box.appendChild(el('div', { style: 'color:var(--fgColor-muted,#59636e);margin-bottom:8px;' },
            (errMsg ? errMsg + '。' : '') + '双击 2-测速.bat 跑一次测速（命令行：python3 scripts/speedtest.py），' +
            '再在测速目录里选 speedtest-result.json，或者把内容粘到下面。'));

        // 选文件：比剪贴板干净，也不用额外权限
        const pick = el('input', { type: 'file', accept: '.json,application/json', style: 'margin:2px 0 8px;font-size:12px;' });
        pick.onchange = () => {
            const f = pick.files && pick.files[0];
            if (!f) return;
            const fr = new FileReader();
            fr.onload = () => { ta.value = String(fr.result || '').trim(); };
            fr.readAsText(f, 'utf-8');
        };
        box.appendChild(pick);
        const ta = el('textarea', {
            style: 'width:100%;height:160px;font-family:ui-monospace,monospace;font-size:12px;' +
                'border:1px solid var(--borderColor-default,#d0d7de);border-radius:6px;padding:8px;box-sizing:border-box;',
            placeholder: '也可以直接把 JSON 内容粘在这里'
        });
        box.appendChild(ta);
        const bar = el('div', { style: 'display:flex;gap:8px;justify-content:flex-end;margin-top:10px;' });
        const cancel = el('button', { style: 'padding:4px 12px;border-radius:6px;border:1px solid var(--borderColor-default,#d0d7de);background:transparent;cursor:pointer;' }, '取消');
        const ok = el('button', { style: 'padding:4px 12px;border-radius:6px;border:1px solid transparent;background:#1f883d;color:#fff;cursor:pointer;' }, '导入');
        bar.appendChild(cancel); bar.appendChild(ok);
        box.appendChild(bar);
        mask.appendChild(box);
        document.body.appendChild(mask);
        ta.focus();

        const close = () => mask.remove();
        cancel.onclick = close;
        mask.onclick = e => { if (e.target === mask) close(); };
        ok.onclick = () => {
            try {
                applyImport(parseInput(ta.value.trim()));
                close();
            } catch (e) {
                alert('导入失败：' + e.message);
            }
        };
    }

    function showStatus() {
        const d = loadData();
        if (!d) {
            alert('还没有测速数据。\n\n双击 2-测速.bat 跑一次（命令行：python3 scripts/speedtest.py）\n' +
                '跑完点菜单「📥 导入测速结果」选 speedtest-result.json。');
            return;
        }
        const t1 = d.nodes.filter(n => n.tier === 'T1');
        const t2 = d.nodes.filter(n => n.tier === 'T2');
        const lines = d.nodes.slice(0, 8).map((n) => {
            const tag = n.tier ? n.tier + '  ' : '';
            const sp = n.kbps ? Math.round(n.kbps) + ' KB/s' : '';
            return `  ${tag}${n.name}  ${sp}`;
        });
        alert(`数据：${ageText(d)}\n优秀 ${t1.length} 个 / 可用 ${t2.length} 个\n\n` +
            lines.join('\n') +
            (t1.length + t2.length < 5 ? '\n\n！能用的节点不到 5 个，建议换一份新的节点池再测。' : '') +
            '\n\n节点会死，下载不动了就重测一次。');
    }

    function clearData() {
        GM_setValue(KEY, '');
        registerMenu();
        rerender();
        GM_notification({ text: '已清除测速数据，按钮回到候选清单顺序', timeout: 3000 });
    }

    // ---------- 菜单 ----------

    let menuIds = [];
    function registerMenu() {
        menuIds.forEach(id => { try { GM_unregisterMenuCommand(id); } catch (e) { } });
        menuIds = [];
        const d = loadData();
        menuIds.push(GM_registerMenuCommand(`📥 导入测速结果（${ageText(d)}）`, openImportDialog));
        const src = getSource();
        menuIds.push(GM_registerMenuCommand(`🔗 本机结果地址（${src ? '已配置' : '未配置'}）`, askSource));
        menuIds.push(GM_registerMenuCommand(`ℹ️ 当前数据（${d ? d.nodes.length + ' 个节点' : '无'}）`, showStatus));
        if (d) menuIds.push(GM_registerMenuCommand('🗑 清除测速数据', clearData));
    }

    // ---------- 生命周期 ----------

    registerMenu();
    autoSync(false);
    setTimeout(injectAll, 800);
    window.addEventListener('urlchange', () => {
        autoSync(false);
        setTimeout(injectAll, 800);
    });

    // GitHub 的 Release / 文件列表是动态加载的
    const mo = new MutationObserver(() => {
        if (injecting) return;
        clearTimeout(mo._t);
        mo._t = setTimeout(injectAll, 400);
    });
    mo.observe(document.documentElement, { childList: true, subtree: true });
})();
