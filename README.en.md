# IELTS Speaking Skill

[中文](README.md) · **English**　|　[Install](#install) · [Worked example](examples/practice.md) · [MIT](LICENSE)

Turn a few notes in English or Chinese into answers you can tell in your own words. Practise IELTS Speaking Parts 1, 2 and 3 in **Codex** or **Claude Code**.

> **Your notes**　My roommate and I sold just two books all morning at a campus stall. She wrote “You’ll miss your stop” on a card next to a detective novel. We made more cards together. By the afternoon, we’d sold all our mysteries.

| The question changes | So does the way you tell it |
| --- | --- |
| Part 1 · Do you buy used books? | **Every now and then.** If a title catches my eye, I’ll read the first page before I decide. |
| Part 2 · A creative person | **What I find so clever about Mia is** that she can put herself in someone else’s shoes. |
| Part 2 · A problem you solved together | **What got things moving was** a little experiment. Mia wrote “You’ll miss your stop” on a card. |
| Part 3 · Why do friends’ recommendations help? | **I think a lot of it comes down to** how well your friends know you. |

[Read both full Part 2 answers and three follow-ups →](examples/practice.md)

## Why natural expressions matter

Try saying these two versions aloud.

> **Plain**　The book was very interesting. I really liked it.
>
> **More specific**　I **couldn’t put it down**. I was so **caught up in the story** that I missed my stop.

*Couldn’t put it down* tells us you kept reading. *Caught up in the story* explains why you lost track of where you were. Missing your stop gives the listener a way to picture it. Neither expression would fit a book you barely opened.

Lexical resource accounts for **25%** of the IELTS Speaking score. The other equally weighted criteria cover fluency and coherence, grammar, and pronunciation. At Band 7, examiners look for flexibility, some use of idiomatic language, awareness of register and word combinations, and effective paraphrasing. No single phrase guarantees a band score. See [IELTS scoring](https://ielts.org/take-a-test/your-results/ielts-scoring-in-detail) and the [Speaking band descriptors](https://ielts.org/cdn/ielts-downloadable-assets/ielts-guidance-and-support/ielts-guides/ielts-speaking-band-descriptors.pdf).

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

- **A person.** Start with *The first person who springs to mind is…* and use *What I find so clever about her is…* to explain what the idea reveals about your roommate.
- **An experience.** Start with the setting. Use *The trouble was…* to introduce the problem and *What got things moving was…* to explain the turning point. Finish with your reaction.

Keep the facts and change the emphasis. If the examiner asks about a book you **wrote**, a story about selling books won’t cover it. Ask the skill to check which cue cards genuinely fit your story.

### Part 3 · Turn a personal story into a discussion

Move from a book you recommended to a broader question about trust. Give a view, explain it through an everyday situation and adapt when the examiner changes the conditions.

> **Why might a friend’s recommendation be more useful than a star rating?**<br>
> A friend knows I love a good mystery but hate anything too violent. Five stars won’t tell me whether I’ll enjoy the book.
>
> **What if you have different tastes?**<br>
> That can actually help. If a friend who loves action says a story moves too slowly, it might be just my kind of book.

## Install

Choose your client. You need access to a compatible client and model. The skill itself requires no Python, extra plugins or separate account.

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

## Three prompts to try

```text
Part 1. Do you like cooking? I enjoy cooking but hate washing up. Give me practice versions for 6, 6.5 and 7. Keep the facts the same and explain one change in phrasing.
```

```text
Part 2. Adapt the story I just shared to a creative person and a time I worked with someone. Highlight each cue point’s opening phrase. Then give me just the keywords for retelling it.
```

```text
Part 3. Act as the examiner. Ask one question at a time and wait for my answer before following up. At the end, pick one sentence I could improve and tell me why.
```

## Scope and privacy

- The worked examples are original practice material. The target bands guide practice. A written answer alone cannot establish pronunciation, real-time fluency or an overall Speaking score.
- Story reuse works within the current conversation. The project ships no learner database or upload script. Your chosen client and model process your input. Consider using fictional names.
- This is an independent study project with no affiliation to the IELTS test providers. To suggest an improvement, [open an issue](https://github.com/IvyYXX/ielts-speaking-skill/issues) with a fictional or anonymised example, the prompt and the line that felt awkward.

[MIT License](LICENSE)
