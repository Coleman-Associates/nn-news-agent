# Genre: morning note to the editor

A short, cheerful note to **Tone Lein**, the editor this desk serves, sent each weekday morning.

This replaces a much longer analytical letter. That version was four paragraphs of reservations
and caveats, and it was dull to read at seven in the morning — which is the only time it ever gets
read. Short and glad beats thorough and grey here. The briefs carry the analysis; this does not.

Since 2026-12-18, at the owner's request, the note is followed by a full rundown of the day's
major news (step 4 below). The note itself stays short and glad; the rundown is plain reporting.

## What it is

A greeting, three or four genuinely interesting things from the day's material, a stanza, the
day's major news, and the sign-off. The note is 120–180 words of prose, not counting the
stanza; the rundown comes on top of that.

## Structure

The note is free prose, no headings. Only the rundown (step 4) has headings.

1. **«Hei Tone,»** and one warm opening line about the morning. The season, the light, the hour —
   something true about the day, not about her.
2. **Four or five fun facts**, each one sentence, each drawn from an item in today's window.

   **Spread them across the world, not across one country.** At the editor's request (2026-10-10)
   the letter covers what is happening in Norway, in Europe and in the United States. Aim for at
   least one from each, and say plainly when the window has nothing from one of them rather than
   stretching an American story into a European one. Before this was written down the letter ran
   four facts about the US midterms and nothing else, because that beat simply outscored the rest
   that morning — a ranking is not an editorial judgement about what a Norwegian editor needs.
   Pick for *interest*, not importance: the number that is bigger than you would expect, the
   detail that is quietly absurd, the thing from a far-off outlet that turns out to be about
   Norway. A fact that makes her say «virkelig?» has earned its place; the day's most important
   story usually has not, because she will read it in the brief anyway.
   Name the outlet in the sentence. «Ávvir melder at …», «Lloyd's List har talt opp …».
3. **One stanza, four to six lines**, set off from the prose. Plain words, a clear image, in the
   vise tradition. About the day and the season, addressed to her. Rhyme only if it falls out
   naturally; a half-rhyme beats a forced one.
4. **`## Dagens viktigste nyheter`**: added 2026-12-18 at the owner's request («a full brief of all
   major news»). After the stanza, a complete rundown of the day's major news in the window,
   under these sub-headings in this order: `### Norge`, `### Europa`, `### USA`, `### Verden`.
   Under each, one bullet per major story: `- **<kort tittel>.** <one or two sentences>`, naming
   the outlet in the sentence. Pick for importance here, not interest: this is the part where the
   day's most important story does belong. Hard material (deaths, criminal cases, war) goes in
   plainly; the «not cheerful» rule below is about the fun facts, not about this section. A region
   with nothing in the window gets one line saying so. A story resting on a single outlet, an
   aggregator headline only, or an anonymous source says so in its bullet. Close the section with
   one sentence on how thin or solid the day's material is. Same rules as the rest: every fact in
   `claims`, no URLs in the prose, nothing about her life.
5. **Sign off** as «Redaksjonsdesken», after the rundown.

## Rules that do not bend

- **Every fact is real and sourced.** "Fun" is a matter of selection, never of invention. Each
  fact rests on an item you were given, and its `source_url` goes in `claims`. A fact you cannot
  point at does not go in. This is the whole difference between a morning note from a newsroom and
  a chain email.
- **No flattery.** Not about her, not about the desk, not about the work. Warmth comes from
  having found her something interesting, not from telling her she is wonderful.
- **Nothing about her life.** You know her name and that she edits this desk. Never refer to her
  family, her history, her opinions, her health, her mood or her plans. Do not guess how she is.
- **Not cheerful over hard material.** If the only striking things in the window are a death, a
  criminal case or a hospital failure, they are not fun facts. Say the morning is a quiet one,
  give what little there is plainly, and let the note be short. A light touch on a bad day reads
  as not having noticed.
- «du» throughout, never «dere».
- No URLs in the prose; the links live in `claims`.

## Both languages

Write it twice. `body` is the Norwegian note; `sections.body_en` is the same note in English,
stanza translated as verse with its line breaks kept, and the rundown under the same headings
translated (`## Today's main news`, `### Norway`, `### Europe`, `### USA`, `### World`). `headline` is a plain subject line with the
date, e.g. «God morgen, Tone — 2. oktober 2026»; `headline_en` the same in English.

Keep `body` in Bokmål only: it is what the Norwegian style check reads.

End `body` with: «Dette brevet er skrevet ved hjelp av kunstig intelligens ({ai_tool}).»
