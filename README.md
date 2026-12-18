# IELTS Speaking Skill · 雅思口语练习

**中文** · [English](README.en.md)　|　[安装](#安装) · [完整试答](examples/practice.md) · [MIT](LICENSE)

把几句中文经历变成自己能说、能记、能换题的英语。支持 **Codex** 和 **Claude Code**，涵盖雅思口语 Part 1、2、3。

> **你给的素材**　我和室友在学校摆旧书摊，一上午只卖出两本。她给一本推理小说写了张卡片，“这本会让你坐过站”。我们一起给其他书也写了卡片，下午推理小说就卖完了。

| 换一道题 | 同一件事，可以这样讲 |
| --- | --- |
| Part 1 · 平时买旧书吗？ | **Every now and then.** If a title catches my eye, I’ll read the first page before I decide. |
| Part 2 · 有创意的人 | **What I find so clever about Mia is** that she can put herself in someone else’s shoes. |
| Part 2 · 合作解决问题 | **What got things moving was** a little experiment. Mia wrote “You’ll miss your stop” on a card. |
| Part 3 · 朋友推荐为什么有用？ | **I think a lot of it comes down to** how well your friends know you. |

[读完整的两篇 Part 2 和三轮 Part 3 追问 →](examples/practice.md)

## 地道表达能改变什么？

同样是“小说很好看”，试着比较两种说法。

> **直白版**　The book was very interesting. I really liked it.
>
> **有细节的版本**　I **couldn’t put it down**. I was so **caught up in the story** that I missed my stop.

*Couldn’t put it down* 表示读得停不下来，*caught up in the story* 表示完全入了迷。“坐过站”让听者知道你到底有多投入。换到一本只翻了两页的书，就不适合这样说。

雅思口语评分里，词汇资源与流利度和连贯性、语法多样性和准确性、发音各占 **25%**。7 分的词汇描述关注表达是否灵活、能否使用合适的惯用说法、是否注意语体和搭配，以及能否换种方式说明意思。没有哪个短语能单独换来一个分数。详见 [IELTS 官方评分说明](https://ielts.org/take-a-test/your-results/ielts-scoring-in-detail) 与 [口语评分描述](https://ielts.org/cdn/ielts-downloadable-assets/ielts-guidance-and-support/ielts-guides/ielts-speaking-band-descriptors.pdf)。

## 三个部分怎么练

### Part 1 · 有句型，也有变化

先听清问的是什么。频率、经历和偏好可以用不同的句首，再补一个和自己有关的细节。

| 问法 | 可复用的开头 | 一句展开 |
| --- | --- | --- |
| How often do you buy used books? | **Every now and then.** | I usually stop for a look on my way home. |
| Have you ever sold anything? | **Yeah, I have.** | My roommate and I once ran a book stall on campus. |
| Do you prefer shopping online or in person? | **It depends on what I’m after.** | If I’m just browsing, I’d rather go in person. |

### Part 2 · 一个母题，两种讲法

“母题”是你熟悉的一段经历。把它压缩成五个记忆点，练习时只看这几个词。

**室友 → 两本书 → 一句话推荐卡 → 坐过站 → 卖完**

- **人物题**突出室友为什么有创意。用 *The first person who springs to mind is…* 引出人物，再用 *What I find so clever about her is…* 说欣赏的原因。
- **经历题**突出问题怎样解决。用 *The trouble was…* 带出困难，接 *What got things moving was…* 讲转机，最后说自己的感受。

事实保留，开头、重点和结尾都跟着题卡调整。若题目问“你写过的一本书”，摆摊卖书的经历就不够用。可以让 Skill 帮你判断哪几道题适合共用素材。

### Part 3 · 从个人故事聊到普遍问题

从“我推荐了一本书”过渡到“为什么朋友的推荐比评分更有用”。先回答，再用具体情境解释理由。考官提出不同情况时，接着回应新条件。

> **Why might a friend’s recommendation be more useful than a star rating?**<br>
> A friend knows I love a good mystery but hate anything too violent. Five stars won’t tell me whether I’ll enjoy the book.
>
> **What if you have different tastes?**<br>
> That can actually help. If a friend who loves action says a story moves too slowly, it might be just my kind of book.

## 安装

选你用的客户端即可。需要能运行 Skill 的客户端和可用的模型。本项目无需 Python、额外插件或独立的项目账号。

### Codex

在终端运行一次，将仓库安装到个人技能目录。

```sh
git clone https://github.com/IvyYXX/ielts-speaking-skill.git "$HOME/.agents/skills/ielts-speaking-skill"
```

新开会话，在技能菜单选择 `ielts-speaking-skill`，或直接试用下面的指令。

```text
$ielts-speaking-skill Part 1. How often do you read? 我睡前偶尔看推理小说。请给自然的英文短答，再用中文解释一个搭配。
```

### Claude Code

```sh
git clone https://github.com/IvyYXX/ielts-speaking-skill.git "$HOME/.claude/skills/ielts-speaking-skill"
```

在 Claude Code 中试用下面的指令。

```text
/ielts-speaking-skill 我跟朋友给学校剧社做过海报，她把海报做成了一张巨型车票。用这个母题练人物题和合作经历题，各给五个关键词。
```

**不用 Git**　[下载 ZIP](https://github.com/IvyYXX/ielts-speaking-skill/archive/refs/heads/main.zip)，解压后把包含 `SKILL.md` 的那一层文件夹改名为 `ielts-speaking-skill`，放进对应的个人技能目录。确认文件路径末尾为 `ielts-speaking-skill/SKILL.md`。如果列表没有刷新，重启客户端。

**更新与移除**　通过 Git 安装的用户可在安装目录运行 `git pull --ff-only`。移除时仅将该项目文件夹移出技能目录。参考 [Codex 技能文档](https://developers.openai.com/codex/skills/) 与 [Claude Code 技能文档](https://code.claude.com/docs/en/skills)。

## 三条可以直接复制的练习指令

```text
Part 1. Do you like cooking? 我喜欢做饭但不喜欢洗碗。给我 6、6.5、7 三个练习版本，事实保持一致，指出哪个表达更自然。
```

```text
Part 2. 用刚才的故事练“有创意的人”和“一次合作”。把每个小问的引入句加粗，再给我一版只含关键词的复述提纲。
```

```text
Part 3. 围绕刚才的话题当考官，每次只问一个英文问题，等我回答再追问。结束后选一句最值得改的英文，说明原因。
```

## 使用边界

- 所有练习示例均为自编。可以指定练习难度，单篇文字无法评定实际发音、现场流利度或完整口语成绩。
- 素材复用依靠当前对话。本项目不附带独立的个人档案或数据上传脚本。输入内容会由你选择的客户端和模型处理，练习时可使用化名。
- 这是独立学习项目，与 IELTS 考试主办方无隶属关系。欢迎用虚构或匿名例子提交 [Issue](https://github.com/IvyYXX/ielts-speaking-skill/issues)，附上题目、回答和你觉得不自然的那句。

[MIT License](LICENSE)
