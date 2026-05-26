import argparse
import os
from datetime import datetime

from google import genai

MODEL_NAME = "gemini-3-flash-preview"


def analyze_audio(
    audio_path: str,
    analysis_prompt: str,
    api_key: str | None = None,
    output_dir: str = "output",
    name: str | None = None,
) -> dict:
    """使用 Gemini 分析音频文件。

    Args:
        audio_path: 音频文件路径
        analysis_prompt: 分析提示词文本
        api_key: Google API Key（未提供时从环境变量读取）
        output_dir: 输出根目录
        name: 自定义输出名称

    Returns:
        dict: {
            "report_path": 分析报告路径,
            "text": 分析文本内容,
            "output_folder": 输出文件夹路径,
        }
    """
    if not api_key:
        api_key = os.environ.get("GOOGLE_API_KEY") or os.environ.get("LYRIA_API_KEY")
    if not api_key:
        raise ValueError("API key required. Set GOOGLE_API_KEY or LYRIA_API_KEY env var.")

    client = genai.Client(api_key=api_key)
    uploaded = client.files.upload(file=audio_path)

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=[uploaded, analysis_prompt],
    )

    base_name = os.path.splitext(os.path.basename(audio_path))[0]
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_name = name or f"{base_name}_analysis_{timestamp}"

    output_folder = os.path.join(output_dir, output_name)
    os.makedirs(output_folder, exist_ok=True)

    report_path = os.path.join(output_folder, f"{output_name}.md")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(f"# Analysis: {os.path.basename(audio_path)}\n\n")
        f.write(f"**Model:** {MODEL_NAME}\n")
        f.write(f"**Date:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        f.write(response.text)

    return {
        "report_path": report_path,
        "text": response.text,
        "output_folder": output_folder,
    }


def main():
    parser = argparse.ArgumentParser(description="Analyze a song using Google Gemini.")
    parser.add_argument("input", help="Path to the audio file (mp3/wav/flac)")
    parser.add_argument("prompt", help="Path to the prompt text file")
    parser.add_argument("-d", "--input-dir", default="input", help="Input directory (default: input)")
    parser.add_argument("-o", "--output-dir", default="output", help="Output root directory (default: output)")
    parser.add_argument("-n", "--name", default=None, help="Output name. Default: <input_name>_analysis_<timestamp>")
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
            print(f"Error: Audio file not found: {args.input} (also checked {input_path})")
            exit(1)

    if not os.path.isfile(args.prompt):
        prompt_path = os.path.join(args.input_dir, args.prompt)
        if os.path.isfile(prompt_path):
            args.prompt = prompt_path
        else:
            print(f"Error: Prompt file not found: {args.prompt} (also checked {prompt_path})")
            exit(1)

    with open(args.prompt, "r", encoding="utf-8") as f:
        analysis_prompt = f.read().strip()

    if not analysis_prompt:
        print(f"Error: {args.prompt} is empty")
        exit(1)

    print(f"Analyzing: {args.input}")
    print(f"Prompt: {analysis_prompt}")

    result = analyze_audio(
        audio_path=args.input,
        analysis_prompt=analysis_prompt,
        api_key=args.api_key,
        output_dir=args.output_dir,
        name=args.name,
    )

    print(result["text"])
    print(f"\nAnalysis saved to {result['report_path']}")


if __name__ == "__main__":
    main()
