# JingleVerse Activity Catalog Verification Notes

All activities in `backend/domain/catalog.json` are curated static content owned by **Member 3**. No answer keys are generated dynamically by an LLM at runtime, and `catalog_summary_for_planner()` strips `correctIndex` and `explanation` before any planner invocation.

## 1. Verified Emoji Decoding & Trivia Packs

| Pack ID | Category | Question ID | Answer (`correctIndex`) | Verification Notes |
|---|---|---|---|---|
| `winter_easy` | `emoji_decoding` | `emoji_home_alone` | `1` (*Home Alone*) | Iconic 1990 Christmas film featuring tree, boy left at home, shocked expression; other 3 distractors have distinct emoji themes. |
| `winter_easy` | `emoji_decoding` | `winter_season_cycle` | `1` (*Winter*) | Standard meteorological/astronomical four-season cycle (spring, summer, autumn, winter). |
| `winter_easy` | `emoji_decoding` | `winter_snow_crystals` | `1` (*Six*) | Ice crystals grow with hexagonal 6-fold symmetry; unambiguous integer answer. |
| `emoji_decode_christmas` | `emoji_decoding` | `emoji_polar_express` | `1` (*The Polar Express*) | Depicts steam train, snow, golden ticket, and sleigh bell from the 2004 film/book. |
| `emoji_decode_christmas` | `emoji_decoding` | `emoji_rudolph` | `2` (*Rudolph the Red-Nosed Reindeer*) | Reindeer + red circle + glowing light + sleigh uniquely identifies Rudolph. |
| `emoji_decode_christmas` | `emoji_decoding` | `emoji_frosty` | `0` (*Frosty the Snowman*) | Snowman + top hat + carrot + snow uniquely identifies Frosty. |
| `christmas_trivia_basic` | `trivia` | `trivia_carol_author` | `0` (*Charles Dickens*) | *A Christmas Carol* was published by Charles Dickens in December 1843. |
| `christmas_trivia_basic` | `trivia` | `trivia_december_date` | `1` (*December 25*) | Standard Gregorian calendar date for Christmas Day. |
| `christmas_trivia_basic` | `trivia` | `trivia_jingle_bells_vehicle` | `1` (*A one-horse open sleigh*) | Matches the exact opening lyrics of James Lord Pierpont's *Jingle Bells*. |
| `christmas_trivia_medium` | `trivia` | `trivia_tchaikovsky_ballet` | `1` (*The Nutcracker*) | Premiered in December 1892 at the Mariinsky Theatre, St. Petersburg. |
| `christmas_trivia_medium` | `trivia` | `trivia_twelve_days_first` | `1` (*A partridge in a pear tree*) | First day gift in the traditional English carol. |
| `christmas_trivia_medium` | `trivia` | `trivia_reindeer_count_poem` | `1` (*Eight*) | *A Visit from St. Nicholas* (1823) names eight reindeer; Rudolph was created later in 1939. |

## 2. Warm-up Polls (Ungraded)

| Warm-up ID | Tone | Purpose |
|---|---|---|
| `festive_traditions_poll` | `cozy` | Opinion poll; zero points, reveals aggregate counts only after viewer responds. |
| `playful_party_poll` | `playful` | Opinion poll; zero points, reveals aggregate counts only after viewer responds. |
| `competitive_warm_poll` | `competitive` | Opinion poll; zero points, reveals aggregate counts only after viewer responds. |

## 3. Ornament Prompts & Spin Safety Checks

* **Ornament prompts** (`wish_for_friends`, `favorite_memory_wish`, `celebrate_group`): Optional wish text up to 100 chars, default `shareText: false`, blank ornaments always valid.
* **Spin prompts** (`spin_truth_memory`, `spin_truth_gift`, `spin_dare_santa_laugh`, `spin_dare_emoji_story`, `spin_challenge_carol`, `spin_challenge_compliment`): Reviewed to ensure no camera/microphone requirement, no invasive personal disclosure, and zero-penalty skipping.
