# 根因排查记录

## 现象

1. 打开 `http://127.0.0.1:8081/dataroom/index.html#/big-screen/preview?code=btc_quant&isVisit=true`
   提示「页面预览数据不存在，可能已过期」。
2. 修复 code 参数后，页面变成纯白屏。
3. 给画布加默认尺寸后，图表能显示但 6 个图表全部叠在左上角。

## 定位过程

### 1. 「页面预览数据不存在，可能已过期」

- 后端接口 `GET /dataroom/design/info/code/{code}?preview=true` 会读取 `BIG_SCREEN_PAGE_PREVIEW` 快照。
- 当前端 URL 丢失 `code` 参数时，实际请求为 `/dataroom/design/info/code/undefined?preview=true`，快照不存在，接口返回 `{"code":500,"msg":"页面预览数据不存在，可能已过期"}`。
- 复现：`curl "http://127.0.0.1:8081/dataroom/design/info/code/undefined?preview=true"`。

### 2. 白屏

- 前端 `284.14fcd7ff.js` 的 `screenFixInit()`：

  ```js
  var e = window.innerWidth,
      t = window.innerHeight,
      n = e / this.pageConfig.w,   // pageConfig 缺失时为 NaN
      i = t / this.pageConfig.h;
  o.style.transform = "scale(" + n + ")"; // scale(NaN) -> 画布不可见
  ```

- 接口返回的页面对象没有 `pageConfig` 字段（3.0 的 `BasePageDTO` 类本身不含该字段），前端 `pageConfig` 为 `{}`。
- 结论：3.0 的 `BasePageDTO` 不返回 `pageConfig`，前端需要默认值兜底。

### 3. 图表叠加

- 前端 `getStyle(chart)` 返回：

  ```js
  { position: "absolute", width: chart.w + "px", height: chart.h + "px",
    transform: chart.transform, zIndex: chart.z || 0 }
  ```

- 没有 `left/top`，图表位置完全依赖配置中的 `transform`。
- 通过接口创建的页面只写了 `x/y/w/h`，没有写 `transform`，导致所有图表堆在 `(0,0)`。

### 4. globalVariable 空指针

- `triggerGlobalVariableTimer()` 直接调用 `this.canvasInst.pageInfo.globalVariable.forEach(...)`。
- 页面配置没有 `globalVariable` 字段时抛 `TypeError`，异常被 `Promise.catch` 吞掉，只打印到 console。

## 修复方式

- 前端（`patches/ui/`）：
  - `pageCode` 无参默认 `btc_quant`
  - `pageConfig` 缺失时默认 1920×1080 浅色画布
  - `globalVariable` 空数组保护
- 数据（`scripts/fix-page-config.py`）：
  - CONFIG 补 `pageConfig`
  - 图表补 `transform: translate(x, y)`
  - 补 `globalVariable` 等空字段

## 验证

- Chrome 无头浏览器截图确认 6 个图表按 2×3 布局正常渲染。
- 后端日志确认 6 个数据集查询全部成功。