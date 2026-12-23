# IELTS Speaking Skill

[中文](README.md) · **English**　|　[Install](#install) · [Worked example](examples/practice.md) · [MIT](LICENSE)

**One story can give you several answers.** Start with a few notes in English or Chinese. Practise short Part 1 replies, retell a familiar experience across Part 2 cue cards and explore the wider topic in Part 3. Use the skill in **Codex** or **Claude Code**.

> **Your notes**　My roommate and I sold just two books all morning at a campus stall. She wrote “You’ll miss your stop” on a card next to a detective novel. We made more cards together. By the afternoon, we’d sold all our mysteries.

| The question changes | So does the way you tell it |
| --- | --- |
| Part 1 · Do you buy used books? | **Every now and then.** If a title catches my eye, I’ll read the first page before I decide. |
| Part 2 · A creative person | **What I find so clever about Mia is** that she can put herself in someone else’s shoes. |
| Part 2 · A problem you solved together | **What got things moving was** a little experiment. Mia wrote “You’ll miss your stop” on a card. |

[Read both full Part 2 answers →](examples/practice.md)

## Why natural expressions matter

Try saying these two versions aloud.

> **Plain**　The book was very interesting. I really liked it.
>
> **More specific**　I **couldn’t put it down**. I was so **caught up in the story** that I missed my stop.

*Couldn’t put it down* tells us you kept reading. *Caught up in the story* explains why you lost track of where you were. Missing your stop gives the listener a way to picture it. Neither expression would fit a book you barely opened.

Lexical resource accounts for **25%** of the IELTS Speaking score. The other equally weighted criteria cover fluency and coherence, grammar, and pronunciation. At Band 7, examiners look for flexibility, some use of idiomatic language, awareness of register and word combinations, and effective paraphrasing. No single phrase guarantees a band score. See [IELTS scoring](https://ielts.org/take-a-test/your-results/ielts-scoring-in-detail) and the [Speaking band descriptors](https://ielts.org/cdn/ielts-downloadable-assets/ielts-guidance-and-support/ielts-guides/ielts-speaking-band-descriptors.pdf).

[Explore everyday expressions in context →](references/expressions.md)

## Three ways to practise

### Part 1 · Choose an opener that fits the question

| Question | A reusable opening | One personal detail |
| --- | --- | --- |
| How often do you buy used books? | **Every now and then.** | I usually stop for a look on my way home. |
| Have you ever sold anything? | **Yeah, I have.** | My roommate and I once ran a book stall on campus. |
| Do you prefer shopping online or in person? | **It depends on what I’m after.** | If I’m just browsing, I’d rather go in person. |

### Part 2 · One story, two cue cards

Pick an experience you can remember easily. Reduce it to five prompts and practise with the full answers hidden.

**Roommate → two books → one-line cards → missed stop → sold out**

- **A person.** Try *If you want a book recommendation, my roommate Mia is the person to ask.* Then use *What I find so clever about her is…* to explain what the idea reveals about your roommate.
- **An experience.** Start with the setting. Use *The trouble was…* to introduce the problem and *What got things moving was…* to explain the turning point. Finish with your reaction.

Keep the facts and change the emphasis. If the examiner asks about a book you **wrote**, a story about selling books won’t cover it. Ask the skill to check which cue cards genuinely fit your story.

Give each cue point a spoken lead-in. Open with a relationship, a familiar object or a scene. For the final question, use a detail from the story to explain the reason or feeling.

### Pick up where you left off

When local storage is available, the skill can save your personal Part 2 draft, adaptations and revisions. Your facts and illustrative details stay separate. In a later session using the same library, try “Find my book stall story and tell it as a time I worked with someone.”

- **Just a question.** Part 1 gives a sample immediately. Part 2 asks once for a few details if it has no relevant story. Say “Give me a sample” to go straight to an answer.
- **A new cue or correction.** The skill checks whether the details fit the new prompt and revisits affected drafts when you correct a fact. Choosing to practise a fictional detail does not make it a fact about you.
- **Temporary practice.** Say “Skip the story library this time” to work in the current conversation only.

### Switch people or add another story

Start with a cue card. If a name is all the skill has, the skill asks for the details that matter in one short round, usually two questions. If the facts already support the answer, it starts writing. The book recommendation cards show creativity. To describe someone who changed your habits, the skill would also need to know what you started doing differently.

| Try saying | What happens |
| --- | --- |
| “Pick someone else this time.” | Skip this person for one answer and keep the original story. |
| “Add a friend from my band. No draft yet.” | Save a separate person, even if they share a name with someone else. |
| “That same roommate also took me to choir practice.” | Keep a second experience alongside the book stall story. |
| “Stop using the book stall story.” | Pause just that experience. Other stories remain available. |
| “Stop suggesting my roommate.” / “Bring my roommate back.” | Pause or resume a person. Individually paused stories stay paused. |
| “Show me my people and stories.” | Browse experiences by person. You can include paused entries. |

When planning practice, only cards supported by existing facts count as covered. Cards needing more information and poor matches appear separately. Older stories remain usable and can be linked when you know who they belong to.

### Part 3 · From a personal story to a discussion

After the book stall story, try **Do sales figures tell us how good a book is?** Explain what sales can tell us and what else you would look for in a good book. A follow-up like **Why do some books sell well for years?** shifts the focus to why new readers keep discovering a title.

The skill adapts to the question. It can explain a distinction, compare options, give an example or explore what would happen if a condition changed. For a mock interview, ask it to pose one question at a time and follow up on your answer. [Discussion practice](references/part3.md) · [Developing an argument](references/part3-development.md)

## Install

Choose your client. You need access to a compatible client and model. Ordinary practice needs no extra software. The optional local library needs macOS or Linux, Python 3.10+ and permission to read and write files. In other environments you can reuse stories within the current chat.

### Codex

Run this once in a terminal to install the skill for your user account.

```sh
git clone https://github.com/IvyYXX/ielts-speaking-skill.git "$HOME/.agents/skills/ielts-speaking-skill"
```

Start a new session and select `ielts-speaking-skill` from the skills menu, or try this prompt.

```text
$ielts-speaking-skill Part 1. How often do you read? I sometimes read mysteries before bed. Give me a short answer and explain one useful expression.
```

### Claude Code

```sh
git clone https://github.com/IvyYXX/ielts-speaking-skill.git "$HOME/.claude/skills/ielts-speaking-skill"
```

Try this in Claude Code.

```text
/ielts-speaking-skill A friend and I made a poster for a school play. She turned it into a giant train ticket. Adapt that story to a creative person and a time we worked together. Give me five memory cues for each.
```

**Without Git**　[Download the ZIP](https://github.com/IvyYXX/ielts-speaking-skill/archive/refs/heads/main.zip). Extract it, rename the folder containing `SKILL.md` to `ielts-speaking-skill` and move it to the corresponding skills directory above. The path should end in `ielts-speaking-skill/SKILL.md`. Restart the client if the skill does not appear.

**Update or uninstall**　For a Git installation, run `git pull --ff-only` inside the installed folder. To uninstall, move just that folder out of the skills directory. See the [Codex guide](https://developers.openai.com/codex/skills/) and [Claude Code guide](https://code.claude.com/docs/en/skills).

## Four prompts to try

```text
Part 1. Do you like cooking? I enjoy cooking but hate washing up. Give me practice versions for 6, 6.5 and 7. Keep the facts the same and explain one change in phrasing.
```

```text
Part 2. My roommate and I sold used books on campus. She suggested writing one-line recommendations. We both wrote some and sold all the mysteries. Adapt this story to a creative person and a time I worked with someone. Highlight each cue point’s opening phrase. Then give me just the keywords for retelling it.
```

```text
Part 2. A correction to the story I saved. We were selling used comics and my roommate wrote the cards. Update the original story. Would it fit a cue about something I created on my own? Just explain the fit.
```

```text
Part 3. Do sales figures tell us how good a book is? Give me a natural spoken answer for Band 7 practice. Then explain how the second point qualifies the first.
```

## Scope and privacy

- The worked examples are original practice material. The target bands guide practice. A written answer alone cannot establish pronunciation, real-time fluency or an overall Speaking score.
- Personal Part 2 drafts are saved by default when available under `~/.ielts-speaking/`, in plain text including previous revisions. The script works offline. Your client and model still process what you share. Use a personal environment and consider nicknames. Uninstalling the skill leaves your library in place. You can delete a story with its revisions, or a person with all linked stories and their revisions. Check unlinked older stories separately. [Storage guide](references/story-memory.md)
- The package includes practice instructions, original examples and a local tool. It includes no course documents, learner records or test bank. Paste a cue card from any season.
- This is an independent study project with no affiliation to the IELTS test providers. To suggest an improvement, [open an issue](https://github.com/IvyYXX/ielts-speaking-skill/issues) with a fictional or anonymised example, the prompt and the line that felt awkward.

[MIT License](LICENSE)
