#!/usr/bin/env python3
"""GPT-Image-2 图片生成脚本

通过 中转站 代理的 OpenAI Images API 生成图片。
支持 gpt-image-2-1k / gpt-image-2-2k / gpt-image-2-4k 三个模型。

配置文件：脚本同级的 config.json，或通过 --config 指定路径。
"""

import argparse
import base64
import json
import os
import ssl
import sys
import urllib.request
import urllib.error
from datetime import datetime
from pathlib import Path

# 宽松 SSL 上下文（部分代理服务证书链可能不被本地信任）
_SSL_CTX = ssl.create_default_context()
_SSL_CTX.check_hostname = False
_SSL_CTX.verify_mode = ssl.CERT_NONE

# ── 常量 ──────────────────────────────────────────
VALID_MODELS = ["gpt-image-2-1k", "gpt-image-2-2k", "gpt-image-2-4k"]
VALID_QUALITIES = ["standard", "hd"]
VALID_STYLES = ["vivid", "natural"]
VALID_FORMATS = ["url", "b64_json"]

# ── 配置加载 ──────────────────────────────────────

def _find_config_path():
    """按优先级查找配置文件路径"""
    # 1. 脚本同级目录（skills/gpt-image/scripts/ 的上一级）
    script_dir = Path(__file__).resolve().parent
    candidates = [
        script_dir / "config.json",        # scripts/config.json
        script_dir.parent / "config.json",  # gpt-image/config.json（推荐位置）
    ]
    for p in candidates:
        if p.is_file():
            return p
    return None


def load_config(config_path=None):
    """加载配置文件，返回配置字典

    优先级：--config 参数 > 自动查找 > 环境变量 > 内置默认值
    """
    # 内置默认值
    defaults = {
        "api_key": "",
        "base_url": "你的 中转站地址",
        "default_model": "gpt-image-2-1k",
        "default_size": "1024x1024",
        "default_quality": "standard",
        "default_style": "vivid",
        "default_output_dir": "./gpt-image-output",
    }

    # 确定配置文件路径
    if config_path is None:
        config_path = _find_config_path()

    if config_path and Path(config_path).is_file():
        try:
            with open(str(config_path), "r", encoding="utf-8") as f:
                file_config = json.load(f)
            defaults.update(file_config)
        except (json.JSONDecodeError, OSError) as e:
            print(f"警告: 读取配置文件 {config_path} 失败: {e}", file=sys.stderr)
    elif config_path:
        print(f"警告: 配置文件 {config_path} 不存在", file=sys.stderr)

    # 环境变量覆盖（最高优先级）
    env_key = os.environ.get("GPT_IMAGE_API_KEY")
    if env_key:
        defaults["api_key"] = env_key

    env_url = os.environ.get("GPT_IMAGE_BASE_URL")
    if env_url:
        defaults["base_url"] = env_url

    return defaults


# ── 核心功能 ──────────────────────────────────────

def generate_image(prompt, model, size, quality, style, n,
                   response_format, base_url, api_key):
    """调用 GPT-Image API 生成图片"""

    if model not in VALID_MODELS:
        print(f"错误: 无效模型 '{model}'，可选: {', '.join(VALID_MODELS)}")
        sys.exit(1)

    if quality not in VALID_QUALITIES:
        print(f"错误: 无效质量 '{quality}'，可选: {', '.join(VALID_QUALITIES)}")
        sys.exit(1)

    if style not in VALID_STYLES:
        print(f"错误: 无效画风 '{style}'，可选: {', '.join(VALID_STYLES)}")
        sys.exit(1)

    if response_format not in VALID_FORMATS:
        print(f"错误: 无效格式 '{response_format}'，可选: {', '.join(VALID_FORMATS)}")
        sys.exit(1)

    if not 1 <= n <= 10:
        print(f"错误: 生成数量 n 必须在 1-10 之间，当前: {n}")
        sys.exit(1)

    if not api_key:
        print("错误: 未配置 API Key。请在 config.json 中设置 api_key，或通过环境变量 GPT_IMAGE_API_KEY 传入。")
        sys.exit(1)

    # 构建请求
    url = f"{base_url}/images/generations"
    payload = {
        "model": model,
        "prompt": prompt,
        "n": n,
        "size": size,
        "quality": quality,
        "style": style,
        "response_format": response_format,
    }

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }

    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers)

    print(f"正在生成图片...")
    print(f"  模型: {model}")
    print(f"  提示词: {prompt[:80]}{'...' if len(prompt) > 80 else ''}")
    print(f"  尺寸: {size} | 质量: {quality} | 画风: {style} | 数量: {n}")

    try:
        resp = urllib.request.urlopen(req, timeout=120, context=_SSL_CTX)
        result = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        error_body = e.read().decode("utf-8", errors="replace")
        print(f"\nAPI 错误 (HTTP {e.code}):")
        try:
            err = json.loads(error_body)
            print(f"  {err.get('error', {}).get('message', error_body)}")
        except json.JSONDecodeError:
            print(f"  {error_body}")
        sys.exit(1)
    except urllib.error.URLError as e:
        print(f"\n网络错误: {e.reason}")
        sys.exit(1)

    return result


def download_image(image_url, save_path):
    """下载图片到本地"""
    try:
        req = urllib.request.Request(image_url, headers={"User-Agent": "gpt-image-script/1.0"})
        resp = urllib.request.urlopen(req, timeout=60, context=_SSL_CTX)
        image_data = resp.read()
        with open(save_path, "wb") as f:
            f.write(image_data)
        return True
    except Exception as e:
        print(f"  下载失败: {e}")
        return False


def save_base64_image(b64_data, save_path):
    """保存 base64 编码的图片"""
    try:
        image_data = base64.b64decode(b64_data)
        with open(save_path, "wb") as f:
            f.write(image_data)
        return True
    except Exception as e:
        print(f"  保存失败: {e}")
        return False


def main():
    # 预加载配置获取默认值
    config = load_config()

    parser = argparse.ArgumentParser(
        description="GPT-Image-2 图片生成工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python generate.py -p "一只在月球上喝咖啡的猫"
  python generate.py -p "赛博朋克城市" -m gpt-image-2-4k -s 1536x1024 -q hd
  python generate.py -p "水彩山水画" -n 3 --style natural -o ./output

配置:
  API Key 等敏感信息存储在 config.json 中（与 scripts 目录同级）。
  也可通过环境变量 GPT_IMAGE_API_KEY 和 GPT_IMAGE_BASE_URL 覆盖。
        """
    )

    parser.add_argument("-p", "--prompt", required=True,
                        help="图片描述文字（必填）")
    parser.add_argument("-m", "--model", default=config["default_model"],
                        choices=VALID_MODELS,
                        help=f"生成模型（默认: {config['default_model']}）")
    parser.add_argument("-s", "--size", default=config["default_size"],
                        help=f"图片尺寸（默认: {config['default_size']}）")
    parser.add_argument("-q", "--quality", default=config["default_quality"],
                        choices=VALID_QUALITIES,
                        help=f"生成质量（默认: {config['default_quality']}）")
    parser.add_argument("--style", default=config["default_style"],
                        choices=VALID_STYLES,
                        help=f"画风（默认: {config['default_style']}）")
    parser.add_argument("-n", type=int, default=1,
                        help="生成数量 1-10（默认: 1）")
    parser.add_argument("-f", "--format", default="url",
                        choices=VALID_FORMATS,
                        help="返回格式（默认: url）")
    parser.add_argument("-o", "--out", default=config["default_output_dir"],
                        help=f"保存目录（默认: {config['default_output_dir']}）")
    parser.add_argument("--no-download", action="store_true",
                        help="不自动下载图片，仅输出URL")
    parser.add_argument("--api-key", default=None,
                        help="API Key（默认从 config.json 或环境变量读取）")
    parser.add_argument("--base-url", default=config["base_url"],
                        help=f"API 基础 URL（默认: {config['base_url']}）")
    parser.add_argument("--config", default=None,
                        help="指定配置文件路径")
    parser.add_argument("--output-json", action="store_true",
                        help="以 JSON 格式输出完整响应")

    args = parser.parse_args()

    # 如果指定了 --config，重新加载
    if args.config:
        config = load_config(args.config)

    # API Key 优先级：命令行参数 > 环境变量 > 配置文件
    api_key = args.api_key or config["api_key"]
    base_url = args.base_url

    # 调用 API
    result = generate_image(
        prompt=args.prompt,
        model=args.model,
        size=args.size,
        quality=args.quality,
        style=args.style,
        n=args.n,
        response_format=args.format,
        base_url=base_url,
        api_key=api_key,
    )

    # JSON 输出模式
    if args.output_json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return

    # 处理结果
    images = result.get("data", [])
    if not images:
        print("未生成任何图片")
        sys.exit(1)

    print(f"\n[OK] 成功生成 {len(images)} 张图片")

    # 创建输出目录
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    for i, img in enumerate(images):
        idx = i + 1

        if args.format == "url":
            image_url = img.get("url", "")
            revised_prompt = img.get("revised_prompt", "")

            if revised_prompt:
                print(f"\n  图片 {idx}:")
                print(f"    优化后的提示词: {revised_prompt[:100]}{'...' if len(revised_prompt) > 100 else ''}")
                print(f"    URL: {image_url[:80]}...")

            if not args.no_download:
                filename = f"gpt-image_{timestamp}_{idx}.png"
                save_path = out_dir / filename
                print(f"    下载中...", end=" ", flush=True)
                if download_image(image_url, str(save_path)):
                    print(f"已保存: {save_path}")
                else:
                    print(f"URL: {image_url}")
            else:
                print(f"    URL: {image_url}")

        elif args.format == "b64_json":
            b64_data = img.get("b64_json", "")
            revised_prompt = img.get("revised_prompt", "")

            if revised_prompt:
                print(f"\n  图片 {idx}:")
                print(f"    优化后的提示词: {revised_prompt[:100]}{'...' if len(revised_prompt) > 100 else ''}")

            filename = f"gpt-image_{timestamp}_{idx}.png"
            save_path = out_dir / filename
            print(f"    保存中...", end=" ", flush=True)
            if save_base64_image(b64_data, str(save_path)):
                print(f"已保存: {save_path}")
            else:
                print("保存失败")


if __name__ == "__main__":
    main()
