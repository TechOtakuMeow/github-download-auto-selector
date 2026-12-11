// ==UserScript==
// @name         GitHub下载幻镜（Auto Selector）
// @name:zh-CN   GitHub下载幻镜
// @namespace    https://github.com/TechOtakuMeow/github-download-auto-selector
// @version      2.0.3
// @description  在 GitHub 的 Release / Raw / ZIP / Git Clone / 文件列表挂上加速入口，顺序来自你自己跑的测速结果。
// @author       TechOtakuMeow
// @license      GPL-3.0
// @match        https://github.com/*
// @grant        GM_getValue
// @grant        GM_setValue
// @grant        GM_registerMenuCommand
// @grant        GM_unregisterMenuCommand
// @grant        GM_notification
// @grant        GM_setClipboard
// @grant        GM_xmlhttpRequest
// @grant        window.onurlchange
// @connect      127.0.0.1
// @connect      localhost
// @run-at       document-end
// ==/UserScript==

/*
 * 设计要点：
 * 1. 脚本本身不变，速度数据靠导入（选导出的 JSON 文件，或粘内容）。
 * 2. 没有数据时从内置池里随机挑 5 个，标「未测速」，不冒充推荐。
 * 3. 五个注入点：Release 资产、Raw、Code 里的 Download ZIP、Git Clone、
 *    文件列表单文件下载。每个都能在菜单里单独关掉。
 * 4. SSH 那条只换端口（443），不经过代理 —— SSH 协议没有公益加速源。
 */
(function () {
    'use strict';

    const KEY = 'ghAccelData';
    const SCHEMA = 1;
    // 自己的版本，跟 SKILL.md 和 speedtest.py 的 VERSION 保持一致，check_release.py 会校验
    const SELF_VERSION = "2.0.3";

    // 内置池：公开、过得了审的公益节点，和根目录的 node-pool.json 是同一份。
    // 没有测速数据时拿它随机挑几个——不保证快，只保证点得动。
    // 改这里就要同步改 node-pool.json，check_release.py 会核对两边是不是同一批地址。
    const BUILTIN = [
        "https://api.gitproxy.dev/",
        "https://cdn.crashmc.com/",
        "https://cfgh.ikgy.top/",
        "https://cors.isteed.cc/",
        "https://down.npee.cn/",
        "https://fastgit.cc/",
        "https://free.cn.eu.org/",
        "https://getgit.love8yun.eu.org/",
        "https://gg.z321.cc.cd/",
        "https://ggg.clwap.dpdns.org/",
        "https://gh.07150721.xyz/",
        "https://gh.198962.xyz/",
        "https://gh.996986.xyz/",
        "https://gh.acmsz.top/",
        "https://gh.chjina.com/",
        "https://gh.dpik.top/",
        "https://gh.h233.eu.org/",
        "https://gh.idayer.com/",
        "https://gh.inkchills.cn/",
        "https://gh.jasonzeng.dev/",
        "https://gh.monlor.com/",
        "https://gh.noki.icu/",
        "https://gh.nxnow.top/",
        "https://gh.padao.fun/",
        "https://gh.qfmc0721.cc/",
        "https://gh.zwy.one/",
        "https://ghfast.top/",
        "https://ghm.078465.xyz/",
        "https://ghp.keleyaa.com/",
        "https://ghproxy.cxkpro.top/",
        "https://ghproxy.homeboyc.cn/",
        "https://ghproxy.monkeyray.net/",
        "https://ghproxy.xzhouqd.com/",
        "https://ghpxy.hwinzniej.top/",
        "https://git.669966.xyz/",
        "https://git.820828.xyz/",
        "https://git.951959483.xyz/",
        "https://git.yylx.win/",
        "https://github-proxy.lixxing.top/",
        "https://github.788787.xyz/",
        "https://github.880824.xyz/",
        "https://github.akams.cn/",
        "https://github.boki.moe/",
        "https://github.boringhex.top/",
        "https://github.chenc.dev/",
        "https://github.cnxiaobai.com/",
        "https://github.crdz.eu.org/",
        "https://github.ednovas.xyz/",
        "https://github.geekery.cn/",
        "https://github.ihnic.com/",
        "https://github.ikgy.top/",
        "https://github.mlmle.cn/",
        "https://github.tbap.top/",
        "https://github.tbedu.top/",
        "https://github.tianrld.top/",
        "https://github.zzrbk.xyz/",
        "https://gitproxy.mrhjx.cn/",
        "https://gp.871201.xyz/",
        "https://hydra.javad.dev/",
        "https://mirror.houlang.cloud/",
        "https://moeyy.cn/gh-proxy/",
        "https://proxy.baguoyuyan.com/",
        "https://rapidgit.jjda.de5.net/",
        "https://raw.ihtw.moe/",
        "https://wget.la/",
        "https://xget.xi-xu.me/"
    ];

    // ---------- 数据 ----------

    // 脚本和项目同版本发布，结果文件里也记版本 —— 对不上就说明有一边是旧的
    function selfVersion() {
        try {
            const v = GM_info && GM_info.script && GM_info.script.version;
            if (v) return String(v);
        } catch (e) { /* 不是 Tampermonkey 就退回注入的常量 */ }
        return SELF_VERSION;
    }

    function dataVersion(d) {
        return d && d.version ? String(d.version) : '';
    }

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
                        text: `已从本机服务同步：${d.nodes.length} 个节点（上次测速 ${ageText(d)}）`,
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
            '填本机结果服务的地址（3-本地服务 窗口里那一行，形如\n' +
            'http://127.0.0.1:8899/result.json?token=xxxx）。\n\n' +
            '留空则关闭自动同步，只用手动导入。',
            cur
        );
        if (v === null) return;
        setSource(v);
        if (v.trim()) autoSync(true);
    }

    // ---------- 时间 ----------
    // 只说到这个粒度：越精确越容易被当成「刚测过所以一定快」

    function ageText(d) {
        if (!d) return '未测速';
        const t = Date.parse(d.measuredAt);
        if (!t) return '时间未知';
        const mins = Math.floor((Date.now() - t) / 60000);
        if (mins < 1) return '刚刚';
        if (mins < 60) return mins + ' 分钟前';
        const hours = Math.floor(mins / 60);
        if (hours < 24) return hours + ' 小时前';
        return Math.floor(hours / 24) + ' 天前';
    }

    function daysSince(iso) {
        const t = Date.parse(iso);
        if (!t) return null;
        return Math.floor((Date.now() - t) / 86400000);
    }

    // ---------- 排序 ----------

    // 显示名就是域名：去掉协议和尾斜杠。清单里不存 name，省一份要跟着改的冗余
    function labelOf(base) {
        return String(base).replace(/^https?:\/\//, '').replace(/\/+$/, '');
    }

    // 有数据用数据的顺序（后端已按速度排好）；没数据就退回内置池，随机挑
    function ranked() {
        const d = loadData();
        if (!d) return { nodes: BUILTIN.map(b => ({ name: labelOf(b), base: b })), measured: false, age: '未测速' };
        return {
            nodes: d.nodes.map(n => ({ name: labelOf(n.base), base: n.base, tier: n.tier, kbps: n.kbps })),
            measured: true,
            age: ageText(d)
        };
    }

    // 每次刷新重新洗一遍：T1 里随机拿 5 个。T1 不够 5 个就用 T2 靠前的补，
    // 池子凑到 5 个再随机——固定推同一个"第一名"只会把它压垮。
    const SHOW = 5;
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
        if (!r.measured) return { nodes: shuffle(r.nodes).slice(0, SHOW), measured: false, age: r.age, shortage: false, usable: 0 };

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

    // 整页只洗一次：同一个页面里所有「下载 1」必须是同一个节点，
    // 否则两个文件点的同一个位置走的却是不同节点，没法对照。
    let pagePick = null;
    function getPick() {
        if (!pagePick) pagePick = pickShown();
        return pagePick;
    }

    // ---------- 功能开关 ----------

    const FEATURES = [
        { key: 'release', label: 'Release 资产加速' },
        { key: 'raw', label: 'Raw 按钮加速' },
        { key: 'zip', label: 'Code 里 Download ZIP' },
        { key: 'clone', label: 'Git Clone 加速' },
        { key: 'quick', label: '文件列表单文件下载' }
    ];

    function featOn(key) {
        const v = GM_getValue('aa_feat_' + key, true);
        return v === null || v === undefined ? true : !!v;
    }

    function featureLabel(key) {
        const f = FEATURES.filter(x => x.key === key)[0];
        return f ? f.label : key;
    }

    function toggleFeature(key) {
        const on = !featOn(key);
        GM_setValue('aa_feat_' + key, on);
        registerMenu();
        rerender();
        GM_notification({
            text: `已${on ? '开启' : '关闭'}「${featureLabel(key)}」`,
            title: 'GitHub下载幻镜',
            timeout: 2500
        });
    }

    // ---------- UI ----------

    const BTN_CSS = 'display:inline-flex;align-items:center;margin-left:2px;padding:1px 5px;' +
        'font-size:11px;line-height:18px;border:1px solid var(--borderColor-default,#d0d7de);' +
        'border-radius:6px;color:var(--fgColor-muted,#59636e);text-decoration:none;white-space:nowrap;';
    const COPY_CSS = BTN_CSS + 'cursor:pointer;background:transparent;font-family:inherit;';
    // 未测速：红色，最显眼；数据旧了：黄色。都带感叹号
    const WARN_RED = 'margin-left:6px;font-size:11px;font-weight:600;color:var(--fgColor-danger,#cf222e);';
    const WARN_YELLOW = 'margin-left:6px;font-size:11px;font-weight:600;color:var(--fgColor-attention,#9a6700);';
    const MUTED = 'font-size:11px;color:var(--fgColor-muted,#59636e);';
    const CLOUD_SVG = '<svg aria-hidden="true" height="16" viewBox="0 0 16 16" width="16" fill="currentColor" ' +
        'style="vertical-align:text-bottom"><path d="M9 12h2l-3 3-3-3h2V7h2v5zm3-8c0-.44-.91-3-4.5-3C5.08 1 3 2.92 3 5 ' +
        '1.02 5 0 6.52 0 8c0 1.53 1 3 3 3h3V9.7H3C1.38 9.7 1.3 8.28 1.3 8c0-.17.05-1.7 1.7-1.7h1.3V5c0-1.39 1.56-2.7 ' +
        '3.2-2.7 2.55 0 3.13 1.55 3.2 1.8v1.2H12c.81 0 2.7.22 2.7 2.2 0 2.09-2.25 2.2-2.7 2.2h-2V11h2c2.08 0 4-1.16 ' +
        '4-3.5C16 5.06 14.08 4 12 4z"></path></svg>';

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
    const HOWTO = '测速：双击 1-测速.bat（命令行 python3 scripts/speedtest.py）\n' +
        '跑完点油猴图标 → 「📥 导入测速结果」→ 打开用户目录的 GitHubDownloadAutoSelector 文件夹，选 speedtest-result.json';
    const PROJECT = 'https://github.com/TechOtakuMeow/github-download-auto-selector';

    // 速度数据是快照，节点死没死脚本不知道 —— 这层警告必须一直在
    // compact 给窄容器（Code 下拉）用：只留两个字，说明放 title
    function appendWarnings(wrap, pick, compact) {
        if (!pick.measured) {
            wrap.appendChild(el('span', {
                style: WARN_RED,
                title: '还没测速，这里不放按钮。\n\n' +
                    '现在这几颗按钮是从内置池里随机挑的，一个都没测过。\n' +
                    '池子里哪些节点还能用、有多快，只有测过才知道。\n' +
                    '公益节点里大部分已经失效或者很慢，随手挑一个多半下不动。\n\n' +
                    '跑一次测速再回来：\n' + HOWTO + '\n\n' + PROJECT
            }, compact ? '未测速' : '！未测速'));
            return;
        }

        // 版本对不上比「数据旧」更要紧：节点池和拼接方式都可能换过，旧数据未必还适用
        const dv = dataVersion(loadData());
        const sv = selfVersion();
        if (!dv) {
            wrap.appendChild(el('span', {
                style: WARN_RED,
                title: '这份数据里没记版本号，是更早的脚本测出来的。\n' +
                    '项目改过几轮，节点池和拼接规则都可能不一样，旧结果不一定还对得上。\n\n' +
                    '用当前版本重测一遍最省事：\n' + HOWTO + '\n\n' + PROJECT
            }, compact ? '旧数据' : '！数据无版本'));
            return;
        }
        if (dv !== sv) {
            wrap.appendChild(el('span', {
                style: WARN_RED,
                title: `这份数据测于 ${dv}，脚本是 ${sv}，两边版本不一致。\n` +
                    '升级后节点池和拼接规则都可能变过，旧数据不一定还能用。\n' +
                    '要么把两边升到同一版，要么用当前版本重测一遍。\n\n' +
                    HOWTO + '\n\n' + PROJECT
            }, compact ? '版本不符' : `！版本不符（${dv}）`));
            return;
        }
        if (pick.shortage) {
            wrap.appendChild(el('span', {
                style: WARN_RED,
                title: `T1 ${pick.t1} 个、T2 ${pick.t2} 个，加起来不到 ${NEED} 个。\n` +
                    `能用的节点太少，下载途中很可能一个接一个失效，下到最后就断了。\n\n` +
                    `先确认网络本身没问题（直连 GitHub 能不能打开、有没有挂代理）。\n` +
                    `然后更新节点池：把本项目升到最新版（内置池随版本走），` +
                    `或者自己往 node-pool.user.json 里补几个信任的节点。\n` +
                    `补完重测一次再导入，别拿旧数据硬撑。\n\n` +
                    HOWTO + '\n\n' + PROJECT
            }, compact ? '节点少' : `！可用节点少（${pick.usable}）`));
        }
        const days = daysSince((loadData() || {}).measuredAt);
        if (days !== null && days >= 3) {
            const stale = days >= 7;
            wrap.appendChild(el('span', {
                style: stale ? WARN_RED : WARN_YELLOW,
                title: `这批速度数据测于 ${ageText(loadData())}，节点可能已经失效或变慢。\n` +
                    `油猴不知道节点还活着没有，越旧的数据越不能信。\n` +
                    (stale
                        ? '已经超过一周，建议现在就重测一次，别等下载到一半卡住。\n'
                        : '先用着可以，但下载不顺就立刻重测，别反复试同一批节点。\n') +
                    '\n' + HOWTO + '\n\n' + PROJECT
            }, compact ? '数据旧' : `！${days} 天前测过`));
        }
    }

    // absUrl 是完整的原始地址，节点 base 拼在前面
    function makeButtons(absUrl, compact) {
        const wrap = el('span', { class: 'aa-accel', style: 'display:inline-flex;flex-wrap:wrap;align-items:center;' });
        const pick = getPick();
        const m = pick.measured;

        pick.nodes.forEach((n, i) => {
            const base = n.base.endsWith('/') ? n.base : n.base + '/';
            const tierText = n.tier === 'T1' ? 'T1 优秀' : (n.tier === 'T2' ? 'T2 可用' : '未分级');
            const speed = n.kbps ? `${Math.round(n.kbps)} KB/s` : '未测过速度';
            const title = m
                ? `${tierText}\n节点：${n.name}\n速度：${speed}\n数据：${pick.age}\n\n每次刷新换一批，点了就走这个节点`
                : `内置池节点：${n.name}\n还没测速——从池子里随机挑的，不代表快慢。\n\n${HOWTO}`;
            wrap.appendChild(el('a', {
                class: 'aa-btn',
                href: base + absUrl, target: '_blank', rel: 'noreferrer noopener',
                style: BTN_CSS,
                title: title
            }, `下载 ${i + 1}`));
        });

        appendWarnings(wrap, pick, compact);
        return wrap;
    }

    // ---------- 注入：Release 资产 ----------
    // 行结构是 li > 左 div(文件名) + 右 div(sha256 / 下载图标)，
    // Source code (zip) / (tar.gz) 也是同一套行结构，只是链接走 /archive/refs/tags/。
    // 挂在文件名后面会把文件名挤换行，所以追加到 li 最右边。

    function injectRelease() {
        if (!featOn('release') || !/\/releases/.test(location.pathname)) return;
        document.querySelectorAll(
            'a[href*="/releases/download/"], a[href*="/archive/refs/tags/"]'
        ).forEach(a => {
            // 自己挂的按钮里也含这些路径，不排掉就会一层套一层
            if (a.closest('.aa-accel')) return;
            const href = a.getAttribute('href');
            if (!href) return;
            const li = a.closest('li');
            if (!li || li.querySelector('.aa-accel')) return;

            // 结构变了就别往下钻：万一下一级不是 div 而是 li，会插到别的资产行里
            const left = a.parentElement && a.parentElement.parentElement;
            const right = left && left.nextElementSibling;
            const host = (right && right.tagName !== 'LI') ? right : li;

            const wrap = makeButtons('https://github.com' + href);
            wrap.style.marginLeft = 'auto';
            host.appendChild(wrap);
        });
    }

    // ---------- 注入：Raw ----------

    function injectRaw() {
        if (!featOn('raw') || !/\/blob\//.test(location.pathname)) return;
        const rawBtn = document.querySelector(
            'a[data-testid="raw-button"]:not(.aa-btn), a[href*="/raw/"]:not(.aa-btn)');
        if (!rawBtn) return;
        const holder = rawBtn.parentElement;
        if (!holder || holder.querySelector('.aa-accel')) return;
        const abs = 'https://raw.githubusercontent.com' +
            location.pathname.replace(/^\/([^/]+)\/([^/]+)\/blob\//, '/$1/$2/');
        rawBtn.insertAdjacentElement('afterend', makeButtons(abs));
    }

    // ---------- 注入：Code 下拉里的 Download ZIP ----------
    // 下拉是 React 渲染的，只在打开时才存在；按 href 认，不认类名。
    // 面板只有 ~280px 宽，塞进原 li 会挤爆，所以单独起一行。
    // Release 页的 "Source code (zip)" 也走 /archive/，但归 injectRelease 管，这里排除掉。

    function injectZip() {
        if (!featOn('zip')) return;
        if (/\/releases/.test(location.pathname)) return;

        pruneZip();

        document.querySelectorAll('a[href$=".zip"][href*="/archive/refs/heads/"]').forEach(a => {
            // 同上：加速后的下载链接也以 .zip 结尾，会被自己再匹配一次
            if (a.closest('.aa-accel')) return;
            const href = a.getAttribute('href');
            if (!href) return;
            const li = a.closest('li') || a.parentElement;
            if (!li) return;
            if ([...document.querySelectorAll('.aa-accel-row')].some(w => w._aaLi === li)) return;

            const row = el('li', {
                class: 'aa-accel aa-accel-row',
                style: 'display:flex;flex-wrap:wrap;align-items:center;gap:4px;padding:0 8px 6px 34px;'
            });
            row._aaLi = li;
            row.appendChild(makeButtons('https://github.com' + href, true));
            li.insertAdjacentElement('afterend', row);
        });
    }

    // ---------- 注入：Git Clone ----------
    // HTTPS 走代理，SSH 只换 443 端口 —— 后者不加速，只绕端口封锁。
    // Code 面板的 tab 是 React 重建的：切一次 HTTPS / SSH / GitHub CLI 就换一批节点，
    // 旧的那组如果不跟着掉，就会一行叠一行。

    function injectClone() {
        if (!featOn('clone')) return;

        // 先无条件清一遍：切到 GitHub CLI tab 时页面上没有合法的 clone 地址，
        // 上一轮挂在被复用容器里的按钮不会自己消失
        pruneClone();

        document.querySelectorAll('input[value]').forEach(inp => {
            const v = inp.value || '';
            const https = v.match(/^https:\/\/github\.com\/([^/]+)\/([^/]+?)(?:\.git)?$/);
            const ssh = v.match(/^git@github\.com:([^/]+)\/([^/]+?)(?:\.git)?$/);
            if (!https && !ssh) return;

            const holder = inp.parentElement;
            if (!holder) return;
            // 这个输入框已经挂过了就不再挂（tab 切回来时不能重复）
            if ([...document.querySelectorAll('.aa-clone')].some(w => w._aaInput === inp)) return;

            const wrap = el('span', {
                class: 'aa-accel aa-clone',
                style: 'display:flex;flex-wrap:wrap;align-items:center;gap:4px;margin-top:6px;'
            });
            wrap._aaInput = inp;
            wrap.dataset.for = v;

            if (https) {
                const repo = `${https[1]}/${https[2]}.git`;
                const pick = getPick();
                if (pick.measured) {
                    wrap.appendChild(el('span', { style: MUTED }, '加速克隆：'));
                    pick.nodes.forEach((n, i) => {
                        const base = n.base.endsWith('/') ? n.base : n.base + '/';
                        const tierText = n.tier === 'T1' ? 'T1 优秀' : (n.tier === 'T2' ? 'T2 可用' : '未分级');
                        const speed = n.kbps ? `${Math.round(n.kbps)} KB/s` : '未测过速度';
                        wrap.appendChild(copyBtn(String(i + 1), 'git clone ' + base + 'https://github.com/' + repo,
                            `${tierText}\n节点：${n.name}\n速度：${speed}\n数据：${pick.age}\n\n点击复制命令`));
                    });
                }
                // SSH 这条不依赖节点，没测速也照给
                wrap.appendChild(copyBtn('SSH 443',
                    'git clone ssh://git@ssh.github.com:443/' + repo,
                    'GitHub 官方提供的 443 端口 SSH。\n解决 22 端口被网络封掉的情况，不加速。\n\n点击复制命令'));
                appendWarnings(wrap, pick, true);
            } else {
                // 老界面还留着 SSH 输入框的情况
                const repo = `${ssh[1]}/${ssh[2]}.git`;
                wrap.appendChild(el('span', { style: MUTED }, '443 端口：'));
                wrap.appendChild(copyBtn('复制',
                    'git clone ssh://git@ssh.github.com:443/' + repo,
                    'GitHub 官方提供的 443 端口 SSH。\n解决 22 端口被网络封掉的情况，不加速。\n\n点击复制命令'));
            }
            holder.insertAdjacentElement('afterend', wrap);
        });
    }

    // 宿主没了 / 内容换了 / 位置被 React 挪走 —— 这组按钮就是孤儿，删掉重挂
    function pruneClone() {
        document.querySelectorAll('.aa-clone').forEach(w => {
            const inp = w._aaInput;
            if (!inp || !document.contains(inp) ||
                inp.value !== w.dataset.for ||
                w.previousElementSibling !== inp.parentElement) {
                w.remove();
            }
        });
    }

    function pruneZip() {
        document.querySelectorAll('.aa-accel-row').forEach(w => {
            const li = w._aaLi;
            if (!li || !document.contains(li) || w.previousElementSibling !== li) w.remove();
        });
    }

    function copyBtn(text, cmd, title) {
        const b = el('button', { type: 'button', style: COPY_CSS, title: title }, text);
        b.onclick = (ev) => {
            ev.preventDefault();
            ev.stopPropagation();
            try {
                GM_setClipboard(cmd, 'text');
                GM_notification({ text: '已复制：' + cmd, title: 'GitHub下载幻镜', timeout: 2500 });
            } catch (e) {
                alert('复制失败，手动来吧：\n' + cmd);
            }
        };
        return b;
    }

    // ---------- 注入：文件列表单文件下载 ----------
    // 鼠标移到行上才出现云图标，不占列表宽度

    function injectQuick() {
        if (!featOn('quick')) return;
        if (!/^\/[^/]+\/[^/]+(\/(blob|tree)\/.*)?$/.test(location.pathname)) return;

        document.querySelectorAll('tr.react-directory-row').forEach(tr => {
            // 宽屏和小屏各有一份文件名链接，只给第一份挂图标的话，窄窗口就看不见
            const links = tr.querySelectorAll('.react-directory-truncate > a[href*="/blob/"]');
            if (links.length === 0) return;

            const pick = getPick();
            const n = pick.nodes[0];
            if (!n) return;
            const base = n.base.endsWith('/') ? n.base : n.base + '/';
            const tier = n.tier === 'T1' ? 'T1 优秀' : (n.tier === 'T2' ? 'T2 可用' : '未分级');
            const speed = n.kbps ? `${Math.round(n.kbps)} KB/s` : '未测过速度';
            const meta = pick.measured
                ? `${tier} · ${n.name}\n速度：${speed}\n数据：${pick.age}`
                : `${n.name}\n还没测速，这里只是清单顺序`;

            links.forEach(a => {
                const next = a.nextElementSibling;
                if (next && next.classList.contains('aa-file-dl')) return;
                const href = a.getAttribute('href');
                if (!href) return;

                const name = a.getAttribute('title') || a.textContent.trim();
                const abs = 'https://raw.githubusercontent.com' +
                    href.replace(/^\/([^/]+)\/([^/]+)\/blob\//, '/$1/$2/');

                const wrap = el('span', {
                    class: 'aa-accel aa-file-dl',
                    style: 'display:none;margin-left:6px;'
                });
                const link = el('a', {
                    href: base + abs, download: name, target: '_blank',
                    rel: 'noreferrer noopener',
                    style: 'color:var(--fgColor-accent,#0969da);text-decoration:none;',
                    title: `下载 ${name}\n${meta}\n\n` +
                        '整页所有文件都用这一个节点；想换就刷新页面。\n' +
                        '点了没反应就用 Ctrl+左键或右键另存为。'
                });
                link.innerHTML = CLOUD_SVG;
                wrap.appendChild(link);
                a.insertAdjacentElement('afterend', wrap);
            });

            if (!tr.dataset.aaHover) {
                tr.dataset.aaHover = '1';
                tr.addEventListener('mouseenter', () => showQuick(tr, true));
                tr.addEventListener('mouseleave', () => showQuick(tr, false));
            }
        });
    }

    function showQuick(tr, on) {
        tr.querySelectorAll('.aa-file-dl').forEach(e => { e.style.display = on ? 'inline' : 'none'; });
    }

    // ---------- 调度 ----------

    const INJECTORS = [
        ['release', injectRelease],
        ['raw', injectRaw],
        ['zip', injectZip],
        ['clone', injectClone],
        ['quick', injectQuick]
    ];

    // 注入本身会改动 DOM，观察器会再触发一次注入 —— 不拦住就成了自己喂自己的死循环
    let injecting = false;
    function injectAll() {
        if (injecting) return;
        injecting = true;
        INJECTORS.forEach(([key, fn]) => {
            if (!featOn(key)) return;
            try { fn(); } catch (e) { }
        });
        setTimeout(() => { injecting = false; }, 60);
    }

    // 只有数据或开关变了才清空重挂
    function rerender() {
        clearInjected();
        pagePick = null;      // 数据换了，重新洗一次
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
                    '。\n两边版本对不上：把项目和油猴脚本都升到最新版，再重测一次。');
            }
            throw new Error('这个文件不是测速结果：里面没有带 https 地址的节点列表。\n' +
                '要的是用户目录 GitHubDownloadAutoSelector 文件夹里的 speedtest-result.json。\n' +
                '如果确实是刚测的，先确认油猴脚本（' + selfVersion() + '）和测速脚本是同一版本。');
        }
        return d;
    }

    function applyImport(d) {
        const cur = loadData();
        const dv = dataVersion(d);
        const sv = selfVersion();

        // 旧数据、没版本、版本不符 —— 都先问一句，别让人以为导进来就万事大吉
        const ask = [];
        if (cur && d.measuredAt && cur.measuredAt &&
            Date.parse(d.measuredAt) < Date.parse(cur.measuredAt)) {
            ask.push('这份数据比现在的还旧（' + ageText(d) + '）');
        }
        if (!dv) {
            ask.push('这份数据没记版本号，是更早的脚本测的');
        } else if (dv !== sv) {
            ask.push('这份数据是 ' + dv + ' 测的，当前脚本是 ' + sv);
        }
        if (ask.length && !confirm(ask.join('。\n') + '。\n\n仍然导入？导入后按钮旁会标出问题。')) return;

        saveData(d);
        registerMenu();
        rerender();
        GM_notification({
            text: `已导入 ${d.nodes.length} 个节点（${ageText(d)}）`,
            title: 'GitHub下载幻镜',
            timeout: 4000
        });
    }

    // 不碰剪贴板读权限：要数据就让用户选文件或自己粘
    function openImportDialog() {
        showPasteDialog('');
    }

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
            (errMsg ? errMsg + '。' : '') + '双击 1-测速.bat 跑一次测速（命令行：python3 scripts/speedtest.py），' +
            '再打开用户目录的 GitHubDownloadAutoSelector 文件夹选 speedtest-result.json，或者把内容粘到下面。'));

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
            alert(
                '还没有测速数据。\n\n' +
                '页面上的按钮现在是从内置池里随机挑的，一个都没测过。\n' +
                '公益节点里大部分已经失效或者很慢，直接点大概率下不动。\n\n' +
                '强烈建议先测速再用：\n' + HOWTO + '\n\n' +
                '最新节点池与用法：' + PROJECT
            );
            return;
        }
        const t1 = d.nodes.filter(n => n.tier === 'T1');
        const t2 = d.nodes.filter(n => n.tier === 'T2');
        const lines = d.nodes.slice(0, 8).map((n) => {
            const tag = n.tier ? n.tier + '  ' : '';
            const sp = n.kbps ? Math.round(n.kbps) + ' KB/s' : '';
            return `  ${tag}${n.name}  ${sp}`;
        });
        const days = daysSince(d.measuredAt);
        const dv = dataVersion(d);
        const sv = selfVersion();
        const verLine = dv === sv
            ? `版本：${sv}`
            : `版本：${dv || '未记录'}（脚本 ${sv}）← 对不上，建议重测`;
        const tips = [];
        if (t1.length + t2.length < 5) {
            tips.push('！能用的节点不到 5 个，换一份新的节点池再测一次。');
        }
        if (days !== null && days >= 7) {
            tips.push(`！数据已经 ${days} 天没更新，节点多半换了一批，建议重测。`);
        } else if (days !== null && days >= 3) {
            tips.push(`数据 ${days} 天前测的，下载不顺就重测。`);
        }
        alert(`数据：${ageText(d)}\n${verLine}\n优秀 ${t1.length} 个 / 可用 ${t2.length} 个\n\n` +
            lines.join('\n') +
            (tips.length ? '\n\n' + tips.join('\n') : '') +
            '\n\n节点会死，下载不动了就重测一次。\n' + PROJECT);
    }

    function clearData() {
        const d = loadData();
        const ok = confirm(
            '确定清除已导入的测速数据？\n\n' +
            (d ? `现在是 ${d.nodes.length} 个节点，测于 ${ageText(d)}。\n\n` : '') +
            '清掉之后按钮回到内置池里随机挑，标「未测速」——\n' +
            '那等于从整个节点池里随机挑，大部分节点可能都连不上，下载效果会极差。\n\n' +
            '还想用就重新导入 speedtest-result.json，数据不备份。\n' +
            '最新节点池与用法：' + PROJECT
        );
        if (!ok) return;
        GM_setValue(KEY, '');
        registerMenu();
        rerender();
        GM_notification({ text: '已清除测速数据，按钮回到内置池随机挑', timeout: 3000 });
    }

    // ---------- 菜单 ----------

    let menuIds = [];
    function registerMenu() {
        menuIds.forEach(id => { try { GM_unregisterMenuCommand(id); } catch (e) { } });
        menuIds = [];
        const d = loadData();
        menuIds.push(GM_registerMenuCommand(`📥 导入测速结果（${d ? ageText(d) : '未测速'}）`, openImportDialog));
        const src = getSource();
        menuIds.push(GM_registerMenuCommand(`🔗 本机结果地址（${src ? '已配置' : '未配置'}）`, askSource));
        menuIds.push(GM_registerMenuCommand(`ℹ️ 当前数据（${d ? d.nodes.length + ' 个节点' : '无'}）`, showStatus));
        FEATURES.forEach(f => {
            menuIds.push(GM_registerMenuCommand(
                `${featOn(f.key) ? '✅' : '❌'} ${f.label}`,
                () => toggleFeature(f.key)
            ));
        });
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

    // Code 面板一打开就得挂上，等全量扫描会慢一拍；
    // 其余的注入点用短防抖补，别让面板的展开动画把定时器一直往后推
    let panelLock = 0;
    function injectPanels() {
        if (Date.now() < panelLock) return;
        panelLock = Date.now() + 60;
        try { injectZip(); } catch (e) { }
        try { injectClone(); } catch (e) { }
    }

    // Release 资产、Code 下拉、文件列表都是动态加载的
    const mo = new MutationObserver(() => {
        if (injecting) return;
        injectPanels();
        clearTimeout(mo._t);
        mo._t = setTimeout(injectAll, 60);
    });
    mo.observe(document.documentElement, { childList: true, subtree: true });
})();
