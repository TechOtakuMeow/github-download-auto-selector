GitHub下载幻镜 —— 把 GitHub 的下载地址换到测出来能用的加速节点上。

项目主页（完整说明、新版本、问题反馈）：
https://github.com/TechOtakuMeow/github-download-auto-selector


一、先跑一次测速

  ./1-测速.sh
  它会先算出大概要下多少流量，输入 Y 回车才开始。
  全部节点跑完一般 3-5 分钟，理论最多约 700 MB，实际会少很多。

  跑完得到  speedtest-result.json ，后面全靠它。它不在这个目录里，在：
    ~/.local/share/github-download-auto-selector/   （macOS 是 ~/Library/Application Support/GitHubDownloadAutoSelector/）
  测速跑完会把完整路径打出来。升级、换目录都不会弄丢这份结果。
  想调参数（轮数、阈值、并发）改 config.ini，每项都有注释，改完重跑即可。
  提示权限不足的话：chmod +x *.sh

二、怎么用（三种，挑一种）

  方式 A  浏览器脚本，点按钮就下
    1) 浏览器装 Tampermonkey
    2) 把 userscript/github-enhance.user.js 拖进浏览器，确认安装
    3) 打开 GitHub 任意页面 → 油猴菜单 →「导入测速结果」→ 到上面那个目录里选 speedtest-result.json
    注意：脚本本身不含速度数据。不导入这个文件，它只能从候选里随机挑，按钮上标「未测速」。

  方式 B  自己拼地址
    从 speedtest-result.json 里挑一个 T1 节点，把原始地址接在它后面：
      节点  https://某个节点/
      原始  https://github.com/owner/repo/releases/download/v1/xxx.zip
      拼好  https://某个节点/https://github.com/owner/repo/releases/download/v1/xxx.zip
    Release 资产、源码 zip、raw 文件、git clone 都是这个拼法。

  方式 C  交给 AI 助手
    把这个目录整个交给装了 AI 助手的机器（里面有 SKILL.md），说一句
    「这个 release 下不动，用加速节点拉下来」。


三、目录里都是什么

  1-测速.sh             —— 测速，结果写到 ~/.local/share/github-download-auto-selector/
  2-定时测速.sh         —— 建 crontab 任务，隔几天自动测一次（先打印计划，确认才写）
  3-本地服务.sh         —— 起本机结果服务，浏览器脚本可以自动取最新结果
  4-停止服务.sh         —— 停掉后台的服务
  config.ini            —— 测速参数，每项带注释
  node-pool.json        —— 候选节点清单，想加节点直接往里写
  speedtest-result.json —— 测速结果，跑完才有；在数据目录，不在这里
  scripts/              —— 测速、定时、本地服务的脚本
  userscript/           —— 浏览器脚本，Tampermonkey 用
  SKILL.md              —— 给 AI 助手看的规则，不装助手用不上
  install.py            —— 把这份技能装进本机的 AI 助手，运行后逐个问
  LICENSE.md            —— GPL-3.0 全文
  _findpy.sh            —— 找 Python 的小工具，不用管


四、常见问题

  跑了没反应或者报错
    直接在终端里跑 ./1-测速.sh，错误会留在终端里。

  提示没找到 Python 3
    装 python3.8 以上（apt / brew 都行），再跑一次。

  测速全是「连不上」
    先确认不加速时 GitHub 能不能打开。直连也不通，问题在本地网络，跟节点无关。

  测速全是 SLOW
    阈值对这段网络偏高：./1-测速.sh --speed-limit 60 重跑一次，或换个时段。

  本地服务提示端口用不了
    换一个：./3-本地服务.sh 9000，然后把新地址重新填进油猴菜单。

  装了脚本但页面没按钮
    还没导入测速结果，或者那几个入口在油猴菜单里被关掉了。


四档分级怎么读、定时任务怎么撤、隐私和免责，项目主页的 README 里都有。
