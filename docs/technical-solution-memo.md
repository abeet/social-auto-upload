# 技术方案备忘

## 2026-12-16 视频"上传完成"必须以平台进度状态判定

- 判断视频传完，只能看平台自己的上传状态（进度条消失、预览区出现、"取消上传"变"重新上传"之类），不能用"标题框/表单已可见"兜底：这些元素在上传一开始就可见，会让后续填表、设封面在视频没传完时就执行（小红书封面入口因此超时）。
- 不要靠"上传成功/分辨率"等文案关键词判断：平台改版后文案会变，旧关键词会失配，然后静默退化到兜底分支。
- 小红书 2026-12 改版：封面入口是悬停才显示的 `div.cover-edit-entry`，会被"PK封面"引导浮层挡住；弹窗内用 `label.upload-btn` 上传、点"完成"确认，编辑区比例为 3:4。

## 2026-12-14 stealth.min.js 会破坏平台页面功能

- `utils/base_social_media.set_init_script` 注入的 `stealth.min.js` 已多次被证实破坏平台页面：支付宝登录 iframe / qiankun 微应用不渲染；抖音视频分片上传只发初始化请求、约 60s 后报"上传失败"并无限重传。
- patchright 本身已处理自动化特征，新代码不要再调用 `set_init_script`；平台出现"页面功能异常但无 HTTP 错误"时，先去掉 stealth 对比验证。
- 抖音视频上传已去掉 stealth；抖音图文、快手、视频号、小红书等处仍在注入，遇到同类症状按此结论处理。

## 2026-12-14 依赖与浏览器安装约束

- `sau_cli.py` 启动时一次性导入全部平台模块：任一平台缺依赖（如文章渲染用的 `tinycss2`）或缺 `conf.py`，所有平台的 CLI 都不可用。新增依赖时必须让全部平台导入链保持可用。
- 修改 `pyproject.toml` 依赖后必须同步执行 `uv lock` 并提交 `uv.lock`；否则 `uv sync` / `uv run --frozen` 会装出缺包的环境（曾漏掉 `tinycss2`）。可用 `uv lock --check` 校验。
- patchright 1.58 起 Chromium 改为 Chrome for Testing（下载路径 `builds/cft/...`），`npmmirror.com/mirrors/playwright` 镜像不提供该路径，设置 `PLAYWRIGHT_DOWNLOAD_HOST` 指向它会下载失败；直接用默认源（`cdn.playwright.dev`）即可。`docs/install.md` 中的镜像建议对新版本已不适用。
