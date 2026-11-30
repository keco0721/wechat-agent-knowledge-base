#!/usr/bin/env python3
"""桌面快捷方式：一键创建打开知识库（Obsidian 仓库）的桌面快捷方式。

用法（在项目根目录）：
  python3 tools/make_kb_shortcut.py [--vault knowledge-base] [--name 知识库]
                                    [--platform auto|linux|windows|darwin]
                                    [--desktop <桌面文件夹>] [--dry-run]

原理：快捷方式打开的是 Obsidian 的 vault URI（obsidian://open?vault=<仓库名>），
需要本机已安装 Obsidian，并且已经用它打开过一次该仓库（让 Obsidian 登记这个仓库名）。
  - Linux：在 ~/Desktop 写一个 .desktop 文件（没有 Desktop 文件夹时放
    ~/.local/share/applications），双击即用 xdg-open 打开仓库
  - Windows：在桌面写一个 .url 快捷方式，双击即用系统注册的 obsidian:// 协议打开
  - macOS：暂不支持自动创建，会打印手动做法

只写一个快捷方式文件，不改知识库、不动任何配置。
"""
import argparse
import os
import platform
import sys
from pathlib import Path
from urllib.parse import quote

REPO_ROOT = Path(__file__).resolve().parent.parent


def vault_uri(name: str) -> str:
    return f"obsidian://open?vault={quote(name, safe='')}"


def linux_content(name: str) -> str:
    uri = vault_uri(name)
    return (
        "[Desktop Entry]\n"
        "Type=Application\n"
        f"Name={name} 知识库\n"
        f"Comment=在 Obsidian 里打开知识库 {name}\n"
        f'Exec=xdg-open "{uri}"\n'
        "Icon=obsidian\n"
        "Terminal=false\n"
        "Categories=Office;\n"
    )


def windows_content(name: str) -> str:
    return "[InternetShortcut]\n" f"URL={vault_uri(name)}\n"


def desktop_dir(system: str, override: str | None) -> Path:
    if override:
        return Path(override).expanduser()
    home = Path.home()
    if system == "windows":
        return home / "Desktop"
    # Linux：优先用 ~/Desktop，没有则放应用目录（开始菜单里也能找到）
    desktop = home / "Desktop"
    if desktop.is_dir():
        return desktop
    return home / ".local" / "share" / "applications"


def main() -> int:
    ap = argparse.ArgumentParser(description="创建打开知识库的桌面快捷方式")
    ap.add_argument("--vault", default=str(REPO_ROOT / "knowledge-base"),
                    help="知识库文件夹（默认：项目里的 knowledge-base）")
    ap.add_argument("--name", default="",
                    help="仓库名（默认：知识库文件夹的名字）")
    ap.add_argument("--platform", default="auto",
                    choices=["auto", "linux", "windows", "darwin"],
                    help="目标平台（默认按当前系统判断；传 windows/linux 可在别的系统上测试生成）")
    ap.add_argument("--desktop", default="",
                    help="快捷方式放哪里（默认：当前系统的桌面文件夹）")
    ap.add_argument("--dry-run", action="store_true", help="只打印，不写文件")
    args = ap.parse_args()

    vault = Path(args.vault).expanduser()
    if not vault.is_dir():
        print(f"仓库文件夹不存在：{vault}", file=sys.stderr)
        print("先把 knowledge-base/ 复制到这台电脑上，或用 --vault 指定它的位置。",
              file=sys.stderr)
        return 1
    name = args.name or vault.resolve().name

    system = args.platform
    if system == "auto":
        system = {"Linux": "linux", "Windows": "windows",
                  "Darwin": "darwin"}.get(platform.system(), "linux")

    if system == "darwin":
        print("macOS 暂不支持自动创建快捷方式，手动做法：")
        print(f"  在 Finder 里打开 Obsidian，把仓库文件夹 {vault} 拖到程序坞，")
        print("  或右键文件夹 →「制作替身」放到桌面。")
        return 0

    if system == "linux":
        target_dir = desktop_dir("linux", args.desktop or None)
        target = target_dir / f"{name}.desktop"
        content = linux_content(name)
    else:
        target_dir = desktop_dir("windows", args.desktop or None)
        target = target_dir / f"{name}.url"
        content = windows_content(name)

    print(f"仓库：{vault}（名：{name}）")
    print(f"快捷方式：{target}")
    if args.dry_run:
        print("--- 内容（dry-run，未写入）---")
        print(content, end="")
        return 0

    target_dir.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    if system == "linux":
        os.chmod(target, 0o755)
    print("已创建。双击即可在 Obsidian 里打开知识库。")
    print("注意：需要本机已安装 Obsidian，并且已经用它打开过一次这个仓库。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
