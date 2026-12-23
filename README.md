# 每日情报站

每天早上 6:17 自动抓取 AI 与开发、独立游戏和 Godot、硬件数码、冷知识四类新闻，整理成一个网页。全部跑在 GitHub 上，不花钱，也不用自己的服务器。

## 上线只要三步

### 1. 把项目放上 GitHub

1. 把 zip 解压到 `C:\Dev\daily-digest`。打开这个文件夹，应该直接看到 `index.html` 和 `.github`。
2. 打开 GitHub Desktop，选 **File → Add local repository**，选中这个文件夹。
3. 它会说这里还不是仓库，点蓝色的 **create a repository**。在弹出的窗口里把 **Local path** 改成 `C:\Dev`，让最下面一行显示 `C:\Dev\daily-digest`，再点 **Create repository**。不要勾选 “Initialize this repository with a README”，不然会盖掉这份说明。
4. 点 **Publish repository**，**取消勾选 “Keep this code private”**，然后发布。免费账号的 GitHub Pages 只支持公开仓库。

> 不要用网页拖拽上传。GitHub 网页会悄悄漏掉 `.github` 这种以点开头的文件夹，自动更新就不会运行。

### 2. 打开网站开关

在仓库网页点 **Settings → Pages**，把 **Source** 选成 **GitHub Actions**。选完就生效，没有保存按钮。

### 3. 运行第一次

点 **Actions → 更新每日情报 → Run workflow**，再点绿色的 **Run workflow**。等两分钟左右，出现绿色的勾就好了。

你的网址是 `https://你的GitHub用户名.github.io/daily-digest/`。用手机打开后可以加到主屏幕，像 App 一样用。

之后什么都不用管，每天早上会自动更新。GitHub 忙的时候可能晚几分钟到一小时。

## 想改点什么

| 想做的事 | 改哪里 |
| --- | --- |
| 换新闻源、改感兴趣的关键词 | `scripts/sources.py` |
| 某个英文名字被翻译坏了 | 加进 `scripts/sources.py` 最下面的 `PROTECTED_TERMS` |
| 改每天更新的时间 | `.github/workflows/update.yml` 里的 `cron: "17 6 * * *"`，前两个数字是分和时 |
| 改每个分类最多几条 | `scripts/fetch_digest.py` 里的 `PER_CATEGORY` |
| 换颜色 | `assets/style.css` 最上面 |

改完在 GitHub Desktop 里 Commit 再 Push，网站会自己更新。机器人每天也会提交数据，所以动手之前先点一下 **Pull origin**。

## 在自己电脑上看

```
pip install -r requirements.txt
python scripts/fetch_digest.py
python -m http.server
```

然后打开 http://localhost:8000 。直接双击 `index.html` 是看不到新闻的，浏览器不允许。

## 遇到问题

| 情况 | 怎么办 |
| --- | --- |
| 运行成功，但提示“还差一步” | 第 2 步的开关没选对，选成 GitHub Actions 后再运行一次 |
| 网页打开是 404 | 第一次上线要多等几分钟；再检查网址里的用户名和仓库名 |
| 网页底部说有几个新闻源没抓到 | 正常，会自动跳过。如果同一个源连续很多天都失败，就在 `sources.py` 里删掉或换掉它 |
| 标题和摘要变成英文 | 免费翻译当天被限流了，第二天通常会恢复 |

## 几件要知道的事

- 英文新闻的摘要是原文开头几句的机器翻译，偶尔会翻得怪。每张卡片都留着英文原标题。
- 收藏和已读只存在你当前用的浏览器里，手机和电脑不会同步。别人打开你的网址也看不到。

## 文件说明

```
daily-digest/
├── index.html                    网页骨架
├── assets/
│   ├── style.css                 外观
│   ├── app.js                    筛选、收藏、已读
│   └── favicon.svg               网页图标
├── data/digest.json              每天自动生成的新闻数据
├── scripts/
│   ├── sources.py                新闻源和关键词（平时只改这个）
│   └── fetch_digest.py           抓取、去重、打分、翻译
├── requirements.txt              Python 依赖，只有 feedparser
└── .github/workflows/update.yml  每天自动运行的设置
```
