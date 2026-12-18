# 🎅 Santa Gift Video · 圣诞老人送礼物

**选一个开场，说出想要的礼物，剩下的交给你的 AI 助手。**

> 我想在加班时听到窗外有声音。擦开玻璃，圣诞老人把一台比办公桌还大的游戏机吊到了窗外。最后他冲我眨眨眼，别说话。

这是一个中文 Agent Skill。它会帮你设计反转、生成四张风格统一的参考图、制作短片，再检查口型、物件落地与声音。也可以只要分镜和提示词，不需要账号。

## 安装与使用

在支持 Agent Skills 的助手中发送下面一句。

```text
请把 https://github.com/0xMomo-NGClubs/santa-gift-video 安装为我的个人 Skill，然后用 $santa-gift-video 帮我做一条圣诞送礼短视频，先让我选开场和礼物。
```

或使用 [Skills CLI](https://github.com/vercel-labs/skills) 安装到你选定的助手。

```sh
npx skills add 0xMomo-NGClubs/santa-gift-video --skill santa-gift-video
```

也可下载 [ZIP](https://github.com/0xMomo-NGClubs/santa-gift-video/archive/refs/heads/main.zip)，解压后把含 `SKILL.md` 的目录改名为 `santa-gift-video`，放入宿主的个人 skills 目录。重新加载助手后就能开始。

| 助手只需要知道 | 你可以这样答 |
| --- | --- |
| 怎么开始？ | 开门、擦窗、办公室停电、推开车库门，或自由发挥 |
| 想收到什么？ | 一辆复古小汽车、一只巨型毛绒熊，或写下你的愿望 |

试着说「先只出一张揭晓图」「控制在我的预算内」「只给我提示词」或「结尾闭口微笑，音乐铺满」。完整制作默认采用 12 秒、竖屏 9:16、720p。工具、时长与构图都可以按需调整。

## 默认就有同款 BGM

[试听内置配乐](assets/default-bgm.wav) · 从两段参考视频中整理的约 13 秒歌曲片段，含演唱。助手会在本机用 FFmpeg 把它从开头铺到片尾，保留敲门、圣诞老人的对白和旋翼声。直接说「换成我这首歌」或「只保留原声」即可更改。只做混音无需 API Key。

## 没有视频工具？

已有生成工具可直接使用。内置 ZZAI 适配器只需 Python 3.9+，本地剪辑另需 FFmpeg 和 ffprobe。助手会先报价，付费生成前确认范围。仅安装不会联网生成或扣费。带参考图的询价也会上传图片，脚本需要单独指定 `--allow-upload`。

**[注册 ZZAI](https://0xmomo.com/zzai)** · [已有账号，直接建令牌](https://api.seedance.nz/keys) · [官方文档](https://www.zzai.app/docs/)

1. 下载后在本机打开配置向导。macOS 双击 `setup.command`，Windows 双击 `setup.cmd`。Linux 或不能双击时，在本目录终端运行 `python3 scripts/zzai.py setup`。Windows 也可以用 `py -3 scripts/zzai.py setup`。
2. 选新注册、已有账号或已有 Key。本人在浏览器完成登录，进入「API 令牌」→「新建令牌」，建议单独设置额度和有效期。
3. 复制后粘贴到**本机终端的隐藏输入框**，不要贴进聊天。向导调用一次不扣费的图片报价验证，可选择为此 Skill 保存到当前账户。若使用自己的环境变量，设置 `ZHENZHEN_API_KEY` 或 `ZZAI_API_KEY` 即可。

本地保存可选。macOS / Linux 使用个人目录 `~/.config/santa-gift-video/credential` 下的用户可读写明文文件（权限 600）；Windows 使用 `%LOCALAPPDATA%\santa-gift-video\credential`，由当前账户 DPAPI 保护。共享电脑建议使用宿主的私密环境变量。可删除本地配置并在控制台撤销令牌。

## 制作与隐私

默认顺序是先出一张礼物揭晓图，确认后复用它生成老人、开场与落地画面，最后按剧情顺序交给视频模型。默认 ZZAI 组合为 GPT Image 2.6 低价版 1K + PixVerse V7，可选 MiniMax H3 ComfyUI Max 补镜。默认只询价这套主方案，补镜另算。想比较模型可以说「先比价，别生成」。实际费用以平台结算为准。

配置验证和通用报价只发送示例文字。带素材的报价及生成会把所选参考图、提示词传给相应服务商；授权信息仅发往 ZZAI 官方 API。结果和任务记录保存在本地。请使用自己有权使用的素材，分享前检查画面和文件信息。

[制作方法](references/director.md) · [脚本与费用说明](references/production.md) · [Skill 入口](SKILL.md)
