"""Preview or initialize a local learning vault. Python 3.9+, standard library only."""
import argparse
import json
import os
from pathlib import Path
import stat

SKILL = Path(__file__).resolve().parents[1]
FOLDERS = ("每日文章", "重点", "重点/思维模型", "重点/方法技巧", "重点/认知洞察",
           "重点/我的思考", ".obsidian", ".obsidian/snippets")
CSS = ".obsidian/snippets/cognitive-map.css"
APPEARANCE = ".obsidian/appearance.json"


def check_path(path, directory):
    if not os.path.lexists(path):
        return
    mode = path.lstat()
    if stat.S_ISLNK(mode.st_mode) or getattr(mode, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0):
        raise ValueError(f"检测到链接或重解析点，停止写入 {path}")
    if not (stat.S_ISDIR if directory else stat.S_ISREG)(mode.st_mode):
        raise ValueError(f"文件类型冲突 {path}")


def initialize(target, apply):
    root = target.expanduser()
    if not root.is_absolute() or ".." in root.parts or str(root).startswith(("//", "\\\\")):
        raise ValueError("请提供本机绝对路径，不使用网络路径或 ..")
    check_path(root, True)
    root = root.resolve()
    if root == Path.home().resolve() or root == root.parent or root == SKILL or SKILL in root.parents:
        raise ValueError("请指定独立的笔记库目录")
    if not root.parent.is_dir():
        raise ValueError("请先确认上级目录存在")
    if root.exists() and not (root / ".obsidian").is_dir() and any(
        p.name not in (".DS_Store", "desktop.ini", "Thumbs.db") for p in root.iterdir()
    ):
        raise ValueError("目录非空且没有 .obsidian，请选择空目录或已有库根目录")

    files = {
        "学习索引.md": (SKILL / "templates/学习索引.md").read_bytes(),
        "认知地图.canvas": (SKILL / "templates/认知地图.canvas").read_bytes(),
        CSS: (SKILL / "assets/cognitive-map.css").read_bytes(),
    }
    for folder in FOLDERS:
        check_path(root / folder, True)
    for name in [*files, APPEARANCE]:
        check_path(root / name, False)

    # Never enable an unknown stylesheet or overwrite the user's appearance settings.
    css_path = root / CSS
    settings = root / APPEARANCE
    if css_path.exists() and css_path.read_bytes() != files[CSS]:
        print("保留自定义 cognitive-map.css，请自行核对样式及开关。")
    elif settings.exists():
        config = json.loads(settings.read_text(encoding="utf-8-sig"))
        if not isinstance(config, dict) or not isinstance(config.get("enabledCssSnippets", []), list):
            raise ValueError("外观配置格式不符，请先检查 appearance.json")
        if "cognitive-map" not in config.get("enabledCssSnippets", []):
            print("保留已有外观设置，请在 Obsidian 外观中手动启用 cognitive-map。")
    else:
        files[APPEARANCE] = b'{"enabledCssSnippets":["cognitive-map"]}\n'

    print("初始化" if apply else "只读预览", root)
    if apply:
        root.mkdir(exist_ok=True)
    for name in FOLDERS:
        path = root / name
        if not path.exists():
            print("新建目录" if apply else "将建目录", name)
            if apply:
                path.mkdir()
    for name, data in files.items():
        path = root / name
        if path.exists():
            print("保留", name)
            continue
        print("新建文件" if apply else "将建文件", name)
        if apply:
            with path.open("xb") as output:
                output.write(data)
            if path.read_bytes() != data:
                raise OSError(f"文件回读不一致 {path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("vault", type=Path, help="本机笔记库绝对路径")
    parser.add_argument("--apply", action="store_true", help="创建缺项，默认只预览")
    args = parser.parse_args()
    try:
        initialize(args.vault, args.apply)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"初始化未完成，已存在的内容不会被替换。{exc}\n")
