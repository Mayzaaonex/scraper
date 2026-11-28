#
#Youtube Downloader Using Yt-dlp
#


import importlib
import shutil
import subprocess
import sys


def ensure_ytdlp():
    """Check for yt-dlp; if missing, offer to install it via pip."""
    try:
        return importlib.import_module("yt_dlp")
    except ImportError:
        print("yt-dlp is not installed.")
        answer = input("Install it now with 'pip install yt-dlp'? (y/n): ").strip().lower()
        if answer != "y":
            print("Okay, install it manually first: pip install yt-dlp")
            sys.exit(1)
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", "yt-dlp"])
        except subprocess.CalledProcessError:
            print("Installation failed. Try manually: pip install yt-dlp")
            sys.exit(1)
        importlib.invalidate_caches()
        return importlib.import_module("yt_dlp")


yt_dlp = ensure_ytdlp()

HAS_FFMPEG = shutil.which("ffmpeg") is not None


def fetch_info(url):
    with yt_dlp.YoutubeDL({"quiet": True, "noplaylist": True}) as ydl:
        return ydl.extract_info(url, download=False)


def list_resolutions(info):
    heights = {
        f["height"]
        for f in info.get("formats", [])
        if f.get("vcodec") not in (None, "none") and f.get("height")
    }
    return sorted(heights, reverse=True)


def choose_quality(resolutions):
    print("\nChoose quality:")
    print("  0. Best available (auto)")
    for i, h in enumerate(resolutions, 1):
        print(f"  {i}. {h}p")
    print(f"  {len(resolutions) + 1}. Audio only (mp3)")

    while True:
        choice = input("Enter a number: ").strip()
        if choice.isdigit() and 0 <= int(choice) <= len(resolutions) + 1:
            return int(choice)
        print("Invalid number, try again.")


def build_options(choice, resolutions):
    opts = {
        "outtmpl": "%(title)s [%(height)sp].%(ext)s",
        "noplaylist": True,
    }

    # Audio only
    if choice == len(resolutions) + 1:
        opts["format"] = "bestaudio/best"
        opts["outtmpl"] = "%(title)s.%(ext)s"
        opts["postprocessors"] = [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }
        ]
        return opts

    limit = f"[height<={resolutions[choice - 1]}]" if choice > 0 else ""

    if HAS_FFMPEG:
        # Prefer mp4/m4a streams so the final file is mp4; fall back to any
        # streams and merge them into mp4 anyway.
        opts["format"] = (
            f"bestvideo{limit}[ext=mp4]+bestaudio[ext=m4a]/"
            f"bestvideo{limit}+bestaudio/"
            f"best{limit}"
        )
        opts["merge_output_format"] = "mp4"
    else:
        # Without ffmpeg, separate video and audio streams can't be merged,
        # so grab a single pre-merged file instead.
        print("\n[!] ffmpeg not found, using a pre-merged format (max ~720p).")
        print("    Install ffmpeg to get 1080p and above.")
        opts["format"] = f"best{limit}[ext=mp4]/best{limit}"

    return opts


def main():
    url = input("Enter the URL of the video you want to download: ").strip()
    if not url:
        print("URL is empty.")
        return

    try:
        info = fetch_info(url)
    except Exception as e:
        print(f"Failed to fetch video info: {e}")
        return

    print(f"\nTitle: {info.get('title')}")
    resolutions = list_resolutions(info)
    if not resolutions:
        print("No video resolutions found, continuing with best quality.")

    choice = choose_quality(resolutions)
    opts = build_options(choice, resolutions)

    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            ydl.download([url])
        print("\nDone, check the folder.")
    except Exception as e:
        print(f"Download failed: {e}")


if __name__ == "__main__":
    main()
