# 三方讨论：让 Codex 和 Neon 独立出方案

用途：每轮 Claude 写完 `分析.md` 和 `决策.md` 后，把下面的提示词分别发给 Codex（GPT）和 Neon（Gemini），让它们独立挑错、给出自己的方案，再由 Claude 核对数据后合成几套方案放到网站上。

调用前先读 `~/.claude/codex使用说明.md` 和 `~/.claude/agy使用说明.md`。2026-12-03 实际用过、能跑通的命令（两个并行后台跑，各约 10–15 分钟）：

```bash
# Codex：只读沙箱，结果写到 -o 指定的文件
env -u HTTP_PROXY -u HTTPS_PROXY codex exec --skip-git-repo-check -s read-only -C "C:/Users/benjamin/Desktop/管理" -o <scratchpad>/codex_out.md "$(cat <scratchpad>/prompt.txt)" </dev/null
# Neon：回答在 stream-json 最后一行 event=result 的 result.response 里
cd "C:/Users/benjamin/Desktop/管理" && agy --model gemini-4-neon-high --add-dir <scratchpad> --print-timeout 900s --output-format stream-json -p "$(cat <scratchpad>/prompt.txt)" </dev/null > <scratchpad>/neon.jsonl
```

先用 `工具/数据摘要.py` 生成数据摘要放进 scratchpad，让它们少啃原始 JSON。**它们的结论必须回到原始数据核实**，两家都出过错（见 `数据字段说明.md`）。

## 提示词模板（把 N、路径换掉）

```
你是 MarkSimos 商战模拟（快消品营销模拟）的参谋。我方是公司 A，共 5 家公司竞争，一共 4 轮决策（阶段 1–4），现在要做第 N 轮决策。
评分：相对增加的市场份额（按零售额）+ 累计净利润，5 家互相比较。总目标：4 轮结束时总分最高，要有长远眼光。

请读这些文件（只读，不要修改或新建任何文件，不要联网）：
1. C:\Users\benjamin\Desktop\管理\MarkSimos学员手册-整合版.md —— 规则全文
2. C:\Users\benjamin\Desktop\管理\决策记录.md —— 之前每轮的决定和复盘
3. C:\Users\benjamin\Desktop\管理\轮次\第{N-1}轮\分析.md —— Claude 写的本轮分析
4. C:\Users\benjamin\Desktop\管理\轮次\第N轮\决策.md —— Claude 给的本轮建议
5. <scratchpad>\阶段{N-1}数据摘要.txt —— 从原始数据整理出的表
6. 需要更多细节时查原始数据 C:\Users\benjamin\Desktop\管理\轮次\第{N-1}轮\marksimos_阶段{N-1}_公司A.json
7. 字段含义：C:\Users\benjamin\Desktop\管理\工具\数据字段说明.md

请独立判断，不要附和 Claude。输出（中文，Markdown）：
A. 对 Claude 方案的逐条意见：同意哪些、不同意哪些，每条给数据证据；指出它推理里你认为错误的事实或假设。
B. 你自己的第 N 轮完整决策：公司层面（技术投资、效率投资）→ 各品牌销售团队预算 → 每个单品逐项（技术、原料、产量、出厂价、广告、目标细分、促销、经销商最低订货量/折扣、零售终端费用、额外返利），并算出总花费和产能占用（标准包，小包=0.5，大包=2）。必须满足：原料≤技术+2，技术≤公司最高技术，出厂价在成本 50%–300%，折扣≤6%，返利≤25%。
C. 你方案的核心逻辑、预期收益（份额、利润的方向和大致量级，标明是估算及依据）、主要风险和应对。
D. 剩余轮次的大致路线（每轮重点、预算分配、最后一轮怎么收）。
E. 你拿不准的地方。
数字只从文件里来，推算要标「估算」。
```
