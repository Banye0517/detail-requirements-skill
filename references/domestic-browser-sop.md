# 国内官方旗舰店一站式低频采集规范

用于智能体在宿主已登录浏览器（如 WorkBuddy 浏览器连接器、ego-browser、Chrome Profile 等）中，零人工找链、零频控拦截地获取当季最新商详正文。

## 1. 渠道白名单与黑名单

- **只采国内主流官方源**：
  1. 天猫官方旗舰店 / 天猫超市：`https://detail.tmall.com/item.htm?id=<id>`
  2. 京东自营官方旗舰店：`https://item.jd.com/<sku>.html`
  3. 淘宝官方企业/旗舰店：`https://item.taobao.com/item.htm?id=<id>`
  4. 品牌官方认证有赞旗舰店：`https://detail.youzan.com/...`
- **永久禁用**：Weee、亚米（Yami）、Amazon 等海外跨境搬运站（商详滞后 1–2 年），以及非品牌官方的三方个人分销店、礼盒混装店。

## 2. 按销量锁当季主推款 + 低频防风控节奏

电商平台（京东 `PC频控页`、天猫 `rgv587`）主要拦截短时间高频并发请求。必须遵守以下节奏：

1. **检索按销量排序**：
   - 天猫/淘宝：`https://s.taobao.com/search?q=<品牌+品类>&sort=sale-desc`
   - 京东：`https://search.jd.com/Search?keyword=<品牌+品类+京东自营>&psort=3`
2. **控制总页面数**：每个指定品牌只执行 **1 次站内搜索 + 打开 1–2 个官方旗舰热销单品页**（3 家品牌全程仅 6–9 次导航，即可获得 50–80 张当季正文切片）。
3. **拟人间隔与懒加载滚动**：
   - 每次页面跳转前等待 `4–5 秒`，严禁 `Promise.all` 并发开页。
   - 进入天猫详情页后，先定位点击 `图文详情` / `宝贝详情` 标签，再分 12–16 步每次向下滚动 `700px`（每步停顿 `550ms`），确保懒加载原图替换掉 `tps` 占位图。
   - 顶部会员入会券、淘金币横幅、大促补贴条、末尾物流公关图在裁切时一律剔除。

## 3. 正文图片提取选择器参考

- **天猫（`detail.tmall.com`）**：容器 `.desc-root, #content, [class*='descV8'], [id*='desc']` 下的 `img`（优先取 `data-src` / `data-ks-lazyload` / `currentSrc` 含 `alicdn.com` 且宽度 `≥450px` 的图片，下载时带 `Referer: https://detail.tmall.com/`）。
- **京东（`item.jd.com`）**：容器 `#J-detail-content, .ssd-module-wrap, #detail [class*='detail-content']` 下的 `img`（`data-lazyload` / `src`）及子节点计算样式 `getComputedStyle(el).backgroundImage`（含 `360buyimg.com`，下载时带 `Referer: https://item.jd.com/`）。

## 4. 拼接标尺图与 9:16 保比例裁切

下载切片后调用本包 `scripts/stitch_detail_sheets.py`：

```sh
python scripts/stitch_detail_sheets.py stitch ./raw_slices/sku01 ./sheets --label sku01_良品铺子
python scripts/stitch_detail_sheets.py crop ./sheets/sku01_良品铺子_full.jpg 800 2160 ./images/ref_01.jpg
```

查看生成的 `*_sheet.jpg` 左侧 `y` 坐标标尺，按自然模块起止坐标裁切，确保不截断标题与核心主体，不拉伸变形。
