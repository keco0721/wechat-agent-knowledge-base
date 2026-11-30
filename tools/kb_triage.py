#!/usr/bin/env python3
"""知识库分拣工具：把一条导入资料按《微信知识库工作手册》的规则归档。

对应手册（2026-11-21 执行版）的规则：
  1. 先分类型：参考资料 / 待解问题 / 亲历 / 待办 / 跳过（闲聊不入库）
  2. 按消息标识去重：同一条消息（--msg-id）只处理一次；同一消息可以拆成
     多个组成部分（--part：原文 / 观察 / 解释 / 推测 / 未测项 / 问题）分别
     入库，各记各的，指向同一来源——观察和推测绝不混在一条里。
     同一消息的不同组成部分落到同一主题时，追加为同一条笔记里的
     独立小节（拆分链：观察 → 推测 → 结论共用一条笔记），不另建新笔记、
     也不被标题查重误拦。标题相似查重仍保留，作为第二道防线。
  3. 三层证据（--layer）：1 = 原文与附件；2 = 情境记录（观察、解释、推测、
     未测项）；3 = 满足证据条件的结论。第 3 层必须给出适用范围（--scope）
     和可回查位置（--ref），缺了会警告。
  4. 场景（--scene 学生 / 工厂）：记录本条适用的场景，组织维度不同
     （学生按课程/知识点，工厂按设备/工序/工位）。
  5. 按类型落位：
     - 参考资料、亲历 → 在分类文件夹里按模板新建笔记，并登记进 index.md
     - 待解问题 → 追加到 待写清单.md（未勾选项）
     - 待办 → 追加到 待办.md
  处理记录保存在知识库根目录的 .triage-state.json（消息标识 → 已处理部分），
  重复同步同一批消息时自动跳过已处理的部分。

用法示例：
  python3 kb_triage.py --kb ../knowledge-base --msg-id 7529... \
      --title "简历细节与找实习方向" --type 参考资料 --category 其他 \
      --source "微信截图，2026-11-20" --file ./content.md

  # 同一条消息拆两条：观察一条、推测一条（同一个 --msg-id，不同 --part）
  python3 kb_triage.py --kb ../knowledge-base --msg-id 7530... \
      --title "二号机换班前异响" --type 亲历 --part 观察 --layer 2 \
      --source "微信，工厂员工原话"
  python3 kb_triage.py --kb ../knowledge-base --msg-id 7530... \
      --title "二号机异响可能源于轴承（待核实）" --type 亲历 --part 推测 \
      --layer 2 --source "微信，工厂员工原话"

  echo "梯形图到底怎么写" | python3 kb_triage.py --kb ../knowledge-base \
      --title "梯形图怎么写" --type 待解问题

--dry-run 只打印将要做什么，不写文件、不记处理状态。
"""
import argparse
import datetime
import json
import os
import re
import sys

TYPES = ["参考资料", "待解问题", "亲历", "待办", "跳过"]
NOTE_TYPES = {"参考资料", "亲历"}
PARTS = ["原文", "观察", "解释", "推测", "未测项", "问题"]
SCENES = ["学生", "工厂"]
STATE_FILE = ".triage-state.json"


def read_notes(kb):
    """Return {title_stem: path} for all notes, plus full text for search."""
    notes = {}
    texts = {}
    notes_dir = os.path.join(kb, "notes")
    for root, _dirs, files in os.walk(notes_dir):
        for fn in files:
            if fn.endswith(".md"):
                path = os.path.join(root, fn)
                stem = fn[:-3]
                notes[stem] = path
                with open(path, encoding="utf-8") as f:
                    texts[stem] = f.read()
    return notes, texts


def find_duplicate(title, keywords, notes, texts):
    """Duplicate if the title already exists as a note, or a keyword set
    strongly overlaps an existing note's title."""
    if title in notes:
        return title
    title_chars = set(re.sub(r"\s+", "", title))
    for stem in notes:
        stem_chars = set(re.sub(r"\s+", "", stem))
        if not stem_chars:
            continue
        overlap = len(title_chars & stem_chars) / max(len(title_chars | stem_chars), 1)
        if overlap >= 0.6:
            return stem
    for kw in keywords:
        if kw and any(kw == stem or kw in stem for stem in notes):
            return next(stem for stem in notes if kw == stem or kw in stem)
    return None


def load_state(kb):
    path = os.path.join(kb, STATE_FILE)
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return {"processed": []}


def save_state(kb, state):
    path = os.path.join(kb, STATE_FILE)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=1)


def append_line(path, line):
    with open(path, "a", encoding="utf-8") as f:
        f.write(line.rstrip("\n") + "\n")


def build_note(a, content, today):
    body = content.strip() if content.strip() else "（待补充）"
    lines = [
        f"# {a.title}",
        "",
        f"- 日期：{today}",
        f"- 分类：{a.category}",
        f"- 来源：{a.source or '未注明'}",
        "- 状态：已归档 / 待消化",
    ]
    if a.msg_id:
        lines.append(f"- 消息标识：{a.msg_id}")
    lines.append(f"- 组成部分：{a.part}")
    if a.scene:
        lines.append(f"- 场景：{a.scene}")
    if a.layer:
        lines.append(f"- 证据层：第 {a.layer} 层")
    if a.scope:
        lines.append(f"- 适用范围：{a.scope}")
    if a.ref:
        lines.append(f"- 回查位置：{a.ref}")
    lines += ["", "## 内容", "", body, "", "## 还没搞懂的地方", "",
              "（读的时候卡在哪里，写在这里；想通了删掉）", ""]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description="知识库分拣：分类、查重、归档")
    ap.add_argument("--kb", required=True, help="知识库根目录（Obsidian Vault）")
    ap.add_argument("--title", required=True, help="这条资料的主题")
    ap.add_argument("--type", required=True, choices=TYPES, help="按手册分的类")
    ap.add_argument("--category", default="其他", help="分类文件夹名，如 专业课 / AI与工具 / 英语 / 其他")
    ap.add_argument("--source", default="", help="来源，如 微信截图 / 某书第几章 / 某人所说")
    ap.add_argument("--file", default="", help="正文文件；不给则读标准输入")
    ap.add_argument("--keywords", default="", help="查重关键词，逗号分隔")
    ap.add_argument("--msg-id", default="", help="消息标识：同一条消息只处理一次（按 标识+组成部分 去重）")
    ap.add_argument("--part", default="原文", choices=PARTS,
                    help="同一消息的组成部分：原文/观察/解释/推测/未测项/问题，可拆开分别入库")
    ap.add_argument("--scene", default="", choices=SCENES + [""], help="场景：学生 / 工厂")
    ap.add_argument("--layer", type=int, choices=[1, 2, 3], default=0,
                    help="证据层：1 原文附件 / 2 情境记录 / 3 有证据的结论（需 --scope 与 --ref）")
    ap.add_argument("--scope", default="", help="适用范围（第 3 层结论必填）")
    ap.add_argument("--ref", default="", help="可回查位置，如 课件第 12 页 / 签认单编号（第 3 层结论必填）")
    ap.add_argument("--force", action="store_true", help="即使查重命中也强制新建")
    ap.add_argument("--dry-run", action="store_true", help="只打印计划，不写文件")
    args = ap.parse_args()

    kb = os.path.abspath(args.kb)
    if not os.path.isdir(os.path.join(kb, "notes")):
        print(f"错误：{kb} 不像知识库根目录（缺少 notes/ 文件夹）")
        return 1
    today = datetime.date.today().isoformat()
    content = ""
    if args.file:
        with open(args.file, encoding="utf-8") as f:
            content = f.read()
    elif args.type in NOTE_TYPES and not sys.stdin.isatty():
        # Only note types use a body; never block waiting for stdin otherwise.
        content = sys.stdin.read()

    print(f"分拣：主题「{args.title}」类型={args.type} 分类={args.category}"
          + (f" 组成部分={args.part}" if args.part != "原文" else "")
          + (f" 场景={args.scene}" if args.scene else "")
          + (f" 证据层={args.layer}" if args.layer else ""))

    if args.type == "跳过":
        print("结果：闲聊/无存档价值，按手册跳过，不入库。")
        return 0

    # 手册规则：按消息标识去重——同一条消息的同一组成部分只处理一次。
    state = load_state(kb)
    if args.msg_id and not args.force:
        for rec in state["processed"]:
            if rec["msg_id"] == args.msg_id and rec["part"] == args.part:
                print(f"结果：这条消息的「{args.part}」部分已在 {rec['date']} 处理过"
                      f"（{rec['title']}），按手册只处理一次，跳过。")
                return 0

    if args.layer == 3 and (not args.scope or not args.ref):
        print("警告：第 3 层结论按手册必须附适用范围（--scope）和可回查位置（--ref），"
              "现在缺失——先补齐，或降为第 2 层记录。")

    def mark_processed(note_path=""):
        if args.msg_id and not args.dry_run:
            rec = {
                "msg_id": args.msg_id, "part": args.part,
                "title": args.title, "type": args.type, "date": today,
            }
            if note_path:
                rec["note"] = note_path
            state["processed"].append(rec)
            save_state(kb, state)

    notes, texts = read_notes(kb)
    keywords = [k.strip() for k in args.keywords.split(",") if k.strip()]

    if args.type in NOTE_TYPES:
        # 拆分链：同一条消息的其他组成部分已建过笔记 → 本部分追加为
        # 同一条笔记里的独立小节，不另建笔记，也不走标题查重。
        if args.msg_id and not args.force:
            for rec in state["processed"]:
                if rec["msg_id"] != args.msg_id or rec["part"] == args.part:
                    continue
                chain_path = rec.get("note", "")
                if not chain_path and rec["title"] in notes:
                    chain_path = notes[rec["title"]]
                if chain_path and os.path.exists(chain_path):
                    if args.dry_run:
                        print(f"[dry-run] 将把「{args.part}」部分追加进已有笔记：{chain_path}")
                        return 0
                    section = [f"\n## 组成部分：{args.part}（{today}）", ""]
                    if args.layer:
                        section.append(f"- 证据层：第 {args.layer} 层")
                    if args.scope:
                        section.append(f"- 适用范围：{args.scope}")
                    if args.ref:
                        section.append(f"- 回查位置：{args.ref}")
                    section += ["", content.strip() if content.strip() else "（待补充）", ""]
                    with open(chain_path, "a", encoding="utf-8") as f:
                        f.write("\n".join(section))
                    mark_processed(chain_path)
                    print(f"结果：同一消息的拆分链——「{args.part}」部分已追加进笔记 "
                          f"{chain_path}（独立小节，与其他部分分开存放）。")
                    return 0
        dup = find_duplicate(args.title, keywords, notes, texts)
        if dup and not args.force:
            print(f"结果：疑似重复——已有笔记「{dup}」（{notes[dup]}）。")
            print("处理：按手册只处理一次。如需更新，把新内容补进那条旧笔记；确认要新建请加 --force。")
            return 0
        folder = os.path.join(kb, "notes", args.category)
        note_path = os.path.join(folder, f"{args.title}.md")
        index_path = os.path.join(kb, "index.md")
        if args.dry_run:
            print(f"[dry-run] 将新建笔记：{note_path}")
            print(f"[dry-run] 将登记索引：{index_path}（{args.category} 分类下）")
            return 0
        os.makedirs(folder, exist_ok=True)
        with open(note_path, "w", encoding="utf-8") as f:
            f.write(build_note(args, content, today))
        append_line(index_path, f"- {today} [[{args.title}]] — （一句话说明待补）")
        mark_processed(note_path)
        print(f"结果：已新建笔记 {note_path}，并登记进 index.md。")
        return 0

    if args.type == "待解问题":
        target = os.path.join(kb, "待写清单.md")
        line = f"- [ ] {args.title}" + (f"（来源：{args.source}）" if args.source else "")
        if args.dry_run:
            print(f"[dry-run] 将追加到 {target}：{line}")
            return 0
        append_line(target, line)
        mark_processed()
        print(f"结果：已记入待写清单 {target}，想通后再转成正式笔记。")
        return 0

    if args.type == "待办":
        target = os.path.join(kb, "待办.md")
        line = f"- [ ] {args.title}" + (f"（来源：{args.source}）" if args.source else "")
        if args.dry_run:
            print(f"[dry-run] 将追加到 {target}：{line}")
            return 0
        append_line(target, line)
        mark_processed()
        print(f"结果：已记入待办 {target}。")
        return 0

    return 0


if __name__ == "__main__":
    sys.exit(main())
