# Content-Workbench
内容渠道工作台

## 本地预览

用 `python3 tools/preview-server.py` 启动（默认端口 8765），访问 `http://127.0.0.1:8765/index.html`。
该服务器对所有响应下发 `Cache-Control: no-store`，避免改动后浏览器仍命中旧版页面；
`python3 -m http.server` 不下发缓存头，可能出现刷新后仍是旧代码的现象。

## 部署缓存约定

页面之间跳转与数据层脚本引用均带版本参数（壳内 iframe 加时间戳、`retention-data.js?v=`），
因此发布时 HTML 必须不缓存、静态资源可长缓存，否则用户会加载到新 HTML 与旧 JS 的混合版本：

```nginx
location ~* \.html$ { add_header Cache-Control "no-store, must-revalidate"; }
location ~* \.(js|css)$ { expires 7d; }
```
