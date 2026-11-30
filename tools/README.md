# 工具

## kb_sync.sh —— 知识库自动同步

知识库有改动时自动 git 提交并推送（没有改动就跳过；不是 git 仓库会明确报错）。
适合放进 crontab 每 10 分钟跑一次：

```bash
./kb_sync.sh /path/to/knowledge-base
```

## bridge_guard.sh —— 守护进程健康检查

每分钟检查一次桥接守护进程：活着就安静退出；不在了就先试 systemd 拉起，
没装服务则用 nohup 兜底拉起。放进 crontab：

```bash
* * * * * /path/to/tools/bridge_guard.sh >> /path/to/bridge/guard.log 2>&1
```

## kb_triage.py —— 知识库分拣

把一条要导入知识库的资料，按 `docs/微信知识库工作手册.md` 的规则走完分拣：

1. **分类型**：参考资料 / 待解问题 / 亲历 / 待办 / 跳过（闲聊不入库）
2. **查重**：两道防线——先按消息标识去重（`--msg-id`，同一条消息只处理一次，处理记录存知识库根目录 `.triage-state.json`），再查标题/关键词和已有笔记是否相撞（这是手册里真实踩过的坑：同一批资料被处理两遍）
3. **拆分记录**：同一条消息可用 `--part`（原文/观察/解释/推测/未测项/问题）拆开入库，指向同一来源，观察和推测不混记；同主题的多个组成部分会追加进同一条笔记的独立小节（拆分链），不另建笔记、也不被标题查重误拦
4. **证据分层**：`--layer 1/2/3` 标注证据层；第 3 层结论必须带 `--scope`（适用范围）和 `--ref`（回查位置），缺了会警告；`--scene 学生/工厂` 记录场景
5. **落位**：
   - 参考资料、亲历 → 在对应分类文件夹按模板新建笔记 + 登记 `index.md`
   - 待解问题 → 进 `待写清单.md`
   - 待办 → 进 `待办.md`

```bash
# 参考资料建笔记
python3 kb_triage.py --kb ../knowledge-base \
  --title "EmoteLab 表情包工具" --type 参考资料 --category AI与工具 \
  --source "微信提醒，2026-11-20" --file ./content.md

# 没搞懂的问题先进待写清单
echo "梯形图到底怎么写" | python3 kb_triage.py --kb ../knowledge-base \
  --title "梯形图怎么写" --type 待解问题

# 先看计划、不真写：加 --dry-run
```

AI 助手（如 Muse）处理微信消息时可以调用这个工具落盘，
也可以照同样的规则手工归档——规则本身在手册里，工具只是把它变成可执行的一步。
