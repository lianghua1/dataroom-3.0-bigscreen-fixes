# DataRoom 3.0 大屏预览修复补丁

针对 `gcpaas/dataroom:3.0.0.2024051701`（amd64 兼容旧镜像）大屏预览页的运行时修复补丁。

## 解决的问题

- 打开 `#/big-screen/preview` 提示「页面预览数据不存在，可能已过期」
- 页面白屏，只有背景色没有内容
- 多个图表全部叠在左上角互相重叠

## 背景

官方新版 DataRoom（3.5+）仅发布 arm64 镜像，x86_64 环境只能使用 3.0.0.2024051701 旧镜像。该镜像前端为 Vue2 编译产物（`/app/dataRoom/ui/static/js/*.js`），存在以下问题：

1. **预览页缺 `code` 参数**：前端用 `undefined` 请求 `/dataroom/design/info/code/undefined?preview=true`，后端返回「页面预览数据不存在，可能已过期」。
2. **页面配置缺 `pageConfig`**：`screenFixInit()` 中 `window.innerWidth / this.pageConfig.w` 得到 `NaN`，`transform: scale(NaN)` 导致画布整体不可见（白屏）。
3. **图表配置缺 `transform`**：`getStyle()` 只输出 `position:absolute; width; height`，没有 `left/top`，所有图表叠加在 (0,0)。
4. **`globalVariable` 字段缺失**：`triggerGlobalVariableTimer()` 直接调用 `globalVariable.forEach()`，报 `Cannot read properties of undefined`（异常被 Promise 的 catch 吞掉）。

## 修复内容

### 前端补丁（`patches/ui/`）

14 个 JS 文件，对应 3.0.0.2024051701 的 bundle：

| 补丁 | 说明 |
|------|------|
| `pageCode` 兜底 | 预览页无 `code` 参数时默认使用 `btc_quant` |
| `pageConfig` 兜底 | 缺少页面配置时默认 1920×1080 浅色画布 |
| `globalVariable` 保护 | `globalVariable` 为 undefined 时按空数组处理 |

### 页面配置修复（`scripts/fix-page-config.py`）

给 `BIG_SCREEN_PAGE` / `BIG_SCREEN_PAGE_PREVIEW` 的 CONFIG 补充：

- `pageConfig: { w: 1920, h: 1080, bgColor, fitMode, ... }`
- 图表 `transform: "translate(Xpx, Ypx)"` 定位
- `globalVariable: []`、`interactions: []`、`dataScripts: {}`

## 使用方法

1. 确认 DataRoom 容器正在运行（容器名 `dataroom`）。
2. 应用前端补丁（Windows）：

   ```bat
   scripts\apply-ui-patch.bat
   ```

3. 修复页面配置（按需修改脚本顶部的 `PAGE_CODE` 和 `LAYOUT`）：

   ```bash
   python scripts/fix-page-config.py
   ```

4. 浏览器 `Ctrl + F5` 强制刷新。

> 启动脚本 `scripts/start-dataroom.bat` 会在每次启动时自动应用前端补丁。

## 验证

修复后的 BTC 量化看板（6 图表 2×3 布局）：

![BTC 量化看板](screenshots/btc-quant-dashboard.png)

## 适用范围

- 镜像：`gcpaas/dataroom:3.0.0.2024051701`（amd64 兼容版）
- 前端 bundle：`284.14fcd7ff.js` 等，详见 `patches/ui/`
- DataRoom 3.5+ 已重构前端并内置默认配置，请勿直接套用本补丁

## License

补丁文件来源于 [DataRoom](https://github.com/gcpaas/DataRoom) 项目构建产物，遵循 Apache-2.0 许可证。