import argparse
import os
from datetime import datetime

from google import genai

MODEL_NAME = "lyria-3-pro-preview"


def generate_music(
    prompt: str,
    api_key: str | None = None,
    image_path: str | None = None,
    output_dir: str = "output",
    name: str | None = None,
) -> dict:
    """调用 Google Lyria 生成音乐。

    Args:
        prompt: 音乐生成提示词文本
        api_key: Google API Key（未提供时从环境变量读取）
        image_path: 可选的图片文件路径
        output_dir: 输出根目录
        name: 自定义输出名称

    Returns:
        dict: {
            "audio_path": 生成的音频文件路径,
            "log_path": 歌词/描述日志路径,
            "text": 文本输出内容,
            "output_folder": 输出文件夹路径,
        }
    """
    if not api_key:
        api_key = os.environ.get("GOOGLE_API_KEY") or os.environ.get("LYRIA_API_KEY")
    if not api_key:
        raise ValueError("API key required. Set GOOGLE_API_KEY or LYRIA_API_KEY env var.")

    client = genai.Client(api_key=api_key)

    contents = [prompt]
    if image_path:
        uploaded = client.files.upload(file=image_path)
        contents.insert(0, uploaded)

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=contents,
    )

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_name = name or f"lyria_{timestamp}"

    output_folder = os.path.join(output_dir, output_name)
    os.makedirs(output_folder, exist_ok=True)

    audio_path = os.path.join(output_folder, f"{output_name}.mp3")
    log_path = os.path.join(output_folder, f"{output_name}.txt")

    text_parts = []
    with open(log_path, "w", encoding="utf-8") as log_file:
        for part in response.parts:
            if part.text is not None:
                text_parts.append(part.text)
                log_file.write(part.text + "\n")
            elif part.inline_data is not None:
                with open(audio_path, "wb") as f:
                    f.write(part.inline_data.data)

    return {
        "audio_path": audio_path,
        "log_path": log_path,
        "text": "\n".join(text_parts),
        "output_folder": output_folder,
    }


def main():
    parser = argparse.ArgumentParser(description="Generate music from a prompt file using Google Lyria.")
    parser.add_argument("input", help="Path to the prompt text file")
    parser.add_argument("-o", "--output-dir", default="output", help="Output directory (default: output)")
    parser.add_argument("-d", "--input-dir", default="input", help="Input directory for images (default: input)")
    parser.add_argument("-n", "--name", default=None, help="Output filename (without extension). Default: <input_name>_<timestamp>")
    parser.add_argument("-i", "--image", default=None, help="Path to an image file to include as input")
    parser.add_argument("--api-key", default=os.environ.get("GOOGLE_API_KEY") or os.environ.get("LYRIA_API_KEY"), help="Google API key (or set GOOGLE_API_KEY env var)")
    args = parser.parse_args()

    if not args.api_key:
        print("Error: API key required. Use --api-key or set GOOGLE_API_KEY/LYRIA_API_KEY environment variable.")
        exit(1)

    if not os.path.isfile(args.input):
        input_path = os.path.join(args.input_dir, args.input)
        if os.path.isfile(input_path):
            args.input = input_path
        else:
            print(f"Error: Input file not found: {args.input} (also checked {input_path})")
            exit(1)

    with open(args.input, "r", encoding="utf-8") as f:
        prompt = f.read().strip()

    if not prompt:
        print(f"Error: {args.input} is empty")
        exit(1)

    print(f"Prompt ({args.input}): {prompt}")

    image_path = None
    if args.image:
        if not os.path.isfile(args.image):
            image_path_alt = os.path.join(args.input_dir, args.image)
            if os.path.isfile(image_path_alt):
                image_path = image_path_alt
            else:
                print(f"Error: Image file not found: {args.image} (also checked {image_path_alt})")
                exit(1)
        else:
            image_path = args.image
        print(f"Image: {image_path}")

    result = generate_music(
        prompt=prompt,
        api_key=args.api_key,
        image_path=image_path,
        output_dir=args.output_dir,
        name=args.name,
    )

    print(result["text"])
    print(f"Audio saved to {result['audio_path']}")
    print(f"Log saved to {result['log_path']}")
    print(f"Output folder: {result['output_folder']}")


if __name__ == "__main__":
    main()
