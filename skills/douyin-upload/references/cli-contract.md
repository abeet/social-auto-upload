# 抖音 CLI 契约

这个 skill 默认假设当前环境已经安装并可调用 `sau` 命令。

## 命令列表

### 登录

```bash
sau douyin login --account <account>
```

- 必填参数:
  - `--account`
- 作用:
  - 启动抖音登录流程，为指定账号生成或刷新 cookie 文件
  - 如果登录过程中生成本地二维码图片，agent 应优先直接把图片展示/发送给用户扫码，而不是只回传路径
- 账号说明:
  - `--account` 传的是用户自定义的 `account_name`，不是固定只能叫 `creator`
  - 一个 `account_name` 对应一个账号文件，可用于多账号隔离和并发任务

### 校验 cookie

```bash
sau douyin check --account <account>
```

- 必填参数:
  - `--account`
- 预期输出:
  - `valid`：cookie 可用
  - `invalid`：cookie 缺失或已失效

### 上传视频

```bash
sau douyin upload-video \
  --account <account> \
  --file <video-path> \
  --title "<title>" \
  [--desc "<description>"] \
  [--tags tag1,tag2] \
  [--schedule "YYYY-MM-DD HH:MM"] \
  [--thumbnail-portrait <3x4-image-path>] \
  [--thumbnail-landscape <4x3-image-path>] \
  [--declaration "<declaration>"] \
  [--collection "<collection>"] \
  [--product-link <url>] \
  [--product-title "<title>"] \
  [--debug] \
  [--headless | --headed]
```

- 必填参数:
  - `--account`
  - `--file`
  - `--title`
- 可选参数:
  - `--desc`
  - `--tags`
  - `--schedule`
  - `--thumbnail-portrait`：竖封面（3:4）；旧参数 `--thumbnail` 等同于它
  - `--thumbnail-landscape`：横封面（4:3）；可与 `--thumbnail-portrait` 同时传，两张封面都会设置
  - `--declaration`：自主声明，必须是弹窗里的原文；不传时默认「内容为个人观点或见解」
  - `--collection`：加入已存在的合集
  - `--product-link`
  - `--product-title`
  - `--debug`
  - `--headless`
  - `--headed`

## 自主声明

抖音声明弹窗为单选，没有「原创」选项，可选值：

- `内容由AI生成`
- `内容为个人观点或见解`（默认）
- `内容为转载信息`
- `内容含营销推广信息`
- `虚构演绎，仅供娱乐`
- `无需添加自主声明`

声明会作为标签展示给观众；用户内容明显不属于默认类型时，按用户意图显式传 `--declaration`。

## 上传失败重试

视频上传中页面报「上传失败」时 CLI 会自动重传，最多 3 次；仍失败则命令报错退出，不会无限重传。

### 上传图文

```bash
sau douyin upload-note \
  --account <account> \
  --images <image-1> [image-2 ...] \
  --title "<title>" \
  [--note "<content>"] \
  [--tags tag1,tag2] \
  [--schedule "YYYY-MM-DD HH:MM"] \
  [--debug] \
  [--headless | --headed]
```

- 必填参数:
  - `--account`
  - `--images`
  - `--title`
- 可选参数:
  - `--note`
  - `--tags`
  - `--schedule`
  - `--debug`
  - `--headless`
  - `--headed`

## 话题数量限制

- 抖音每个作品最多只能添加 5 个话题，`upload-video` 和 `upload-note` 的 `--tags` 都不要超过 5 个
- 用户给的话题超过 5 个时，先用提问工具询问用户：保留前 5 个，还是重新手工输入 5 个以内的话题

## 发布策略

- 如果不传 `--schedule`，CLI 使用立即发布
- 如果传了 `--schedule`，CLI 自动切换为定时发布
- 时间格式为:

```text
YYYY-MM-DD HH:MM
```

## 额外说明

- `upload-video` 每次命令只支持一个视频文件
- `upload-note` 每次命令支持多张图片
- 视频描述字段统一使用 `--desc`
- 图文正文统一使用 `--note`
- `upload-note` 当前不支持 GIF
- `upload-note` 当前最多支持 35 张图片
