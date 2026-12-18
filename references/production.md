# 工具与接入

能用用户现有工具就沿用，按其文档映射角色图、物品图、时长、画幅、原声和结果查询。下列命令仅对应内置的 ZZAI 适配器。使用 Python 3.9+。在项目工作目录运行，将示例里的 `scripts/` 换为本 Skill 的实际脚本目录；Windows 可用 `py -3`。

## 首次使用

1. `python3 scripts/zzai.py doctor` 仅检查配置来源、FFmpeg 和 ffprobe，不联网，不展示 Key。不检查无关账户、聊天记录、浏览器或其他项目。
2. 缺少视频工具时，显示 [注册 ZZAI](https://0xmomo.com/zzai) 以及 [已有账户直接创建令牌](https://api.seedance.nz/keys)。有可用 Key 则跳过注册。
3. 提供安装目录内的 `setup.command`（macOS）或 `setup.cmd`（Windows）本地文件链接，或让用户在自己终端执行 `python3 scripts/zzai.py setup`。向导可打开注册页、令牌页并接收隐藏输入。用户自行完成注册登录，在「API 令牌」里选「新建令牌」，设置合适的额度、有效期和模型范围，复制 Key 到终端，验证后自行选择保存。不要代签、代充值或要求截图。远程机器没有图形界面时，直接在个人浏览器打开所列链接。
4. 优先使用当前进程的 `ZHENZHEN_API_KEY`，其次 `ZZAI_API_KEY`。向导的本地配置只供本适配器读取，不会把 Key 写入 Skill、shell 启动文件或系统环境变量。远程或共享宿主优先使用宿主的私密环境变量设置，避免共享文件。更换 Key 可重新运行向导，环境变量优先。撤销请到令牌页，删除本地文件不会撤销令牌。
5. `python3 scripts/zzai.py check` 使用无私人信息的图片报价验证，不产生任务。仅有视频权限时用不带参考图的 video 命令报价验证。不要把 Key 写进命令行、日志或提示词。

## 从估价到成品

```sh
python3 scripts/zzai.py quote --seconds 12
```

这一步只传通用文字，查询一次 GPT Image 2.6 低价版单图价格和一次 PixVerse V7 视频价格，按四张图加一段视频粗估。它不做跨模型比价，也不包含 H3 补镜。若用户只问价格，到这里为止。下列命令默认只查实际参数的价格，**提供 --ref 时即使仅报价也会将图片上传给 ZZAI**。仅在用户授权素材外发后添加 --allow-upload，使用事先获准的素材，去掉不必要的定位等元数据；只有文字时也会向 ZZAI 发送提示词。单次报价不代表授权。

先把项目专属提示词分别写入 UTF-8 文本。下面是各步的模板，需拿到上一步的实际输出后再做下一步。获得对应范围的授权后，在命令末尾加 `--submit --max-cny 金额`，把“金额”替换为这一步授权的正数人民币限额，**只执行一次**。已有授权可直接运行带提交的命令，脚本会先重新报价。单次自动检查的是预估金额，最终实扣可能不同。每步都要用实扣更新剩余预算；若实扣缺失先核对，预算不足则停在已有成果，不降级或追加付费任务。

```sh
python3 scripts/zzai.py image --prompt 03.txt --out 03.png
python3 scripts/zzai.py image --prompt 02.txt --allow-upload --ref 03.png --out 02.png
python3 scripts/zzai.py image --prompt 01.txt --allow-upload --ref 02.png --out 01.png
python3 scripts/zzai.py image --prompt 04.txt --allow-upload --ref 02.png --ref 03.png --out 04.png
python3 scripts/zzai.py video --prompt video.txt --seconds 12 --allow-upload --ref 01.png --ref 02.png --ref 03.png --ref 04.png --out take.mp4
```

- `image` 用 GPT Image 2.6 低价版 1K，PNG。每张图有独立提示词，正文用“参考图一”等说明用途。
- `video` 用 PixVerse V7，720p，原生音频。图片按命令顺序编号，提示词写 `@image1 ` 等，每个标签后有空格。只用文字时去掉全部图片标签和 --ref。混合参考不能强制锁死帧。支持 3–60 秒，默认 12 秒。三个入口均可追加 `--ratio 16:9`，默认 9:16。
- `ending` 用 MiniMax H3 ComfyUI Max，默认 3 秒、768p，接收单张衔接图，提示词用 `<Picture 1>`。费用另计。先评估是否可以在本地修好，再决定补镜。
- 每个输出旁生成 `.job.json`，仅存任务号、类型、状态和可用时的实扣，不含 Key 或媒体直链。不要发布这些文件。输出名或任务记录已存在时不会重新付费提交。若提交响应丢失、记录中没有任务号，先在控制台定位原任务，核实后从原任务下载。不要删记录盲重试。401 / 403 请核对权限，429 稍后再查；不回显原始服务响应。
- 保留提示词、授权范围、成片时长与实际费用摘要。交付包只列入已选媒体和经过整理的文字材料。

```sh
python3 scripts/zzai.py resume --out take.mp4
python3 scripts/zzai.py ending --prompt ending.txt --allow-upload --ref first.png --seconds 3 --out end.mp4
```

## 剪辑

无论主片来自哪个服务，默认在本地运行第一条命令。以下四种用法选一种，输入使用未混入歌曲的主片。替换片尾前检查切点，示例中的 10.04 秒只作演示。

```sh
# 默认混入内置歌曲
python3 scripts/finish.py take.mp4 --out final.mp4
# 换成无对白的微笑片尾，内置音乐继续
python3 scripts/finish.py take.mp4 --cut 10.04 --ending end.mp4 --out smile.mp4
# 使用指定歌曲
python3 scripts/finish.py take.mp4 --music music.wav --out custom.mp4
# 只留原声
python3 scripts/finish.py take.mp4 --no-music --out live.mp4
```

脚本按安装位置读取 [随包歌曲](../assets/default-bgm.wav)，无需上传。片长超过约 13 秒时音乐会循环，检查接缝处的唱词。默认增益为 -6 dB，原声中人声频段较响时自动压低音乐。需要更轻的配乐可加 `--gain -10`。补镜时保留切点之前的主片原声，丢弃补镜音轨，将补镜缩放到原画幅。脚本不会分离人声、修口型或自动挑选镜头。成片听看检查后再交付。

接口变动时核对 [ZZAI 文档](https://www.zzai.app/docs/)、[PixVerse V7](https://www.zzai.app/docs/#models-pixverse-v7) 与 [H3](https://www.zzai.app/docs/#minimax-h3-comfyui-max)。
