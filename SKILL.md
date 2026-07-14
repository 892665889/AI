---
name: gpt-image
description: "使用 GPT-Image-2 模型生成图片。当用户要求生成图片、画图、创建图像、AI生图、文生图，或提到gpt-image、GPT图片、gpt生图时使用。也适用于用户想要创作插画、海报、概念图、头像等视觉内容的场景。支持3种分辨率模型(1k/2k/4k)，可控制尺寸、质量、画风和数量。"
---

# GPT-Image 图片生成

通过 MXAI 代理的 GPT-Image-2 API 生成图片。

## 配置文件

API Key 等敏感信息存储在 `config.json`（与 scripts 目录同级），脚本启动时自动加载。

```json
{
  "api_key": "你的API Key",
  "base_url": "你的 中转站地址",
  "default_model": "gpt-image-2-1k",
  "default_size": "1024x1024",
  "default_quality": "standard",
  "default_style": "vivid",
  "default_output_dir": "./gpt-image-output"
}
```

**API Key 优先级**（从高到低）：
1. `--api-key` 命令行参数
2. `GPT_IMAGE_API_KEY` 环境变量
3. `config.json` 中的 `api_key` 字段

也可通过 `--config` 参数指定自定义配置文件路径。

## 快速使用

```bash
python3 scripts/generate.py --prompt "你的图片描述"
```

## 脚本参数

| 参数 | 简写 | 必填 | 说明 | 默认值 |
|------|------|------|------|--------|
| `--prompt` | `-p` | 是 | 图片描述文字 | - |
| `--model` | `-m` | 否 | 模型：gpt-image-2-1k / gpt-image-2-2k / gpt-image-2-4k | 读取配置 |
| `--size` | `-s` | 否 | 图片尺寸 | 读取配置 |
| `--quality` | `-q` | 否 | 质量：standard / hd | 读取配置 |
| `--style` | | 否 | 画风：vivid / natural | 读取配置 |
| `--n` | | 否 | 生成数量（1-10） | 1 |
| `--format` | `-f` | 否 | 返回格式：url / b64_json | url |
| `--out` | `-o` | 否 | 保存目录 | 读取配置 |
| `--no-download` | | 否 | 不自动下载图片，仅输出URL | 默认下载 |
| `--api-key` | | 否 | API Key（默认从配置文件读取） | 读取配置 |
| `--base-url` | | 否 | API 基础 URL | 读取配置 |
| `--config` | | 否 | 指定配置文件路径 | 自动查找 |
| `--output-json` | | 否 | 以 JSON 格式输出完整响应 | 关闭 |

## 模型选择

| 模型 | 分辨率 | 适用场景 |
|------|--------|----------|
| gpt-image-2-1k | 1K | 快速预览、头像、小图，速度最快 |
| gpt-image-2-2k | 2K | 平衡选择，大多数场景够用 |
| gpt-image-2-4k | 4K | 高清海报、打印、大图，质量最好 |

## 尺寸选项

常见尺寸：`1024x1024`（方形）、`1536x1024`（横版）、`1024x1536`（竖版）

不同模型可能支持不同最大尺寸，1k 模型建议不超过 1024px，2k 不超过 2048px，4k 可达 4096px。

## 使用示例

```bash
# 最简单的用法
python3 scripts/generate.py --prompt "一只在月球上喝咖啡的猫"

# 指定高清模型和竖版尺寸
python3 scripts/generate.py -p "赛博朋克城市夜景" -m gpt-image-2-4k -s 1024x1536

# 高质量自然画风
python3 scripts/generate.py -p "春天的樱花小路" -q hd --style natural

# 批量生成4张
python3 scripts/generate.py -p "水彩风格的山水画" -n 4

# 指定输出目录
python3 scripts/generate.py -p "可爱的小狗" -o ./my-images

# 用自定义配置文件
python3 scripts/generate.py -p "风景" --config /path/to/my-config.json
```

## 注意事项

- API 有速率限制：RPM 40，RPD 700
- 生成的图片 URL 有时效性，默认自动下载到本地
- prompt 越具体，生成效果越好
- 需要网络访问 你的 中转站地址
- 脚本自动处理 SSL 证书兼容性问题
