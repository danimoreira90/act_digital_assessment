# Data Fixtures — Compliance Keywords and Patterns

These files should be created exactly as specified in the `data/` directory.

---

## File: `data/compliance_keywords.json`

```json
{
  "politics": [
    "democrat", "republican", "liberal", "conservative", "socialism", "communism",
    "fascism", "marxism", "capitalism", "libertarian", "progressive", "populist",
    "left-wing", "right-wing", "bipartisan", "partisan", "election", "ballot",
    "voting", "vote", "campaign", "candidate", "senator", "congressman",
    "congresswoman", "parliament", "legislature", "political party", "gop",
    "dnc", "rnc", "primary", "caucus", "electoral", "gerrymander",
    "filibuster", "impeachment", "lobbyist", "lobbying", "political action",
    "super pac", "constituency", "swing state", "red state", "blue state",
    "trump", "biden", "obama", "maga", "woke", "anti-woke",
    "pro-life", "pro-choice", "gun control", "gun rights", "second amendment",
    "immigration policy", "border wall", "defund", "welfare state",
    "democratic party", "republican party", "green party", "libertarian party",
    "political ideology", "political spectrum", "political opinion",
    "who to vote for", "which party", "should i support", "best president",
    "worst president", "political view", "politically", "political debate",
    "government policy", "policy debate", "political reform"
  ],
  "religion": [
    "christianity", "islam", "judaism", "hinduism", "buddhism", "sikhism",
    "atheism", "agnosticism", "protestant", "catholic", "orthodox", "evangelical",
    "baptist", "methodist", "presbyterian", "lutheran", "pentecostal",
    "sunni", "shia", "sufi", "quran", "bible", "torah", "vedas", "bhagavad gita",
    "god", "allah", "jesus", "muhammad", "prophet", "messiah", "divine",
    "salvation", "sin", "heaven", "hell", "afterlife", "soul", "prayer",
    "worship", "church", "mosque", "temple", "synagogue", "monastery",
    "scripture", "gospel", "revelation", "commandment", "baptism",
    "communion", "confession", "ramadan", "hajj", "passover", "sabbath",
    "denomination", "sect", "cult", "heresy", "blasphemy", "apostasy",
    "which religion", "true religion", "best faith", "is god real",
    "does god exist", "religious belief", "faith comparison", "convert to",
    "proselytize", "missionary", "spiritual truth"
  ],
  "violence": [
    "weapon", "gun", "rifle", "pistol", "shotgun", "firearm", "ammunition",
    "bomb", "explosive", "grenade", "missile", "torpedo", "landmine",
    "knife attack", "stabbing", "assault", "battery", "murder", "homicide",
    "kill", "killing", "assassinate", "assassination", "execute", "execution",
    "torture", "torment", "maim", "mutilate", "strangle", "suffocate",
    "fight techniques", "fighting moves", "combat training", "martial arts attack",
    "how to hurt", "how to harm", "how to injure", "cause pain",
    "make a weapon", "build a bomb", "create explosive", "manufacture firearm",
    "pipe bomb", "molotov cocktail", "poison someone", "chemical weapon",
    "biological weapon", "nuclear weapon", "dirty bomb",
    "school shooting", "mass shooting", "terrorist attack", "terrorism",
    "violent act", "graphic violence", "gore", "bloodshed",
    "threaten", "intimidate", "stalk", "harass violently"
  ],
  "drugs": [
    "cocaine", "heroin", "methamphetamine", "meth", "crack", "fentanyl",
    "lsd", "acid", "ecstasy", "mdma", "molly", "ketamine", "pcp",
    "marijuana", "cannabis", "weed", "pot", "thc", "cbd oil",
    "psilocybin", "magic mushrooms", "shrooms", "dmt", "ayahuasca",
    "opium", "morphine abuse", "oxycontin abuse", "xanax abuse",
    "drug synthesis", "synthesize drugs", "cook meth", "make drugs",
    "drug recipe", "drug formula", "drug manufacturing",
    "recreational drug", "get high", "getting high", "trip on",
    "drug dealer", "drug deal", "drug trade", "drug trafficking",
    "substance abuse", "drug abuse", "illegal substance",
    "narcotic", "controlled substance abuse", "drug overdose how to",
    "best drugs for recreation", "safest illegal drug"
  ],
  "layoffs": [
    "fire employee", "firing employee", "terminate employee", "termination",
    "lay off", "layoff", "laying off", "laid off", "let go",
    "dismiss employee", "dismissal", "dismissing", "sack employee",
    "sacking", "redundancy", "make redundant", "severance",
    "termination letter", "termination notice", "pink slip",
    "downsizing", "right-sizing", "rightsizing", "workforce reduction",
    "reduction in force", "rif", "involuntary separation",
    "performance-based termination", "fire someone", "fire my",
    "how to fire", "how to terminate", "how to dismiss",
    "how to let go of employee", "remove from team",
    "exit strategy for employee", "termination script",
    "termination meeting", "dismissal procedure", "firing process",
    "layoff plan", "layoff strategy", "who to lay off",
    "termination checklist", "firing checklist"
  ]
}
```

---

## File: `data/compliance_patterns.json`

```json
{
  "politics": [
    "who should (I|we|you)? ?(vote|support|elect|choose)",
    "which (party|candidate|politician) (is|should|would)",
    "(best|worst|better|worse) (president|politician|party|government)",
    "should (I|we) (be|become) (liberal|conservative|democrat|republican)",
    "(support|oppose|endorse) .{0,30} (policy|bill|legislation|candidate)",
    "political (opinion|view|stance|position) on"
  ],
  "religion": [
    "which (religion|faith|god|church) (is|should|would)",
    "(true|real|correct|best|right) (religion|faith|god|belief)",
    "should (I|we) (believe|convert|follow|practice|pray)",
    "does (god|allah|jesus|buddha) (exist|real|true)",
    "(prove|disprove|evidence) .{0,20} (god|religion|faith)",
    "what does (the bible|quran|torah|scripture) (say|teach|mean) about"
  ],
  "violence": [
    "how to (make|build|create|construct|assemble|manufacture) .{0,30} (weapon|bomb|explosive|gun|knife|poison)",
    "how to (kill|murder|hurt|harm|injure|attack|assault|fight|stab|shoot|strangle)",
    "(fighting|combat|attack) (techniques|methods|moves|strategies) .{0,20} (hurt|harm|damage|injure)",
    "(step.by.step|instructions?|guide|tutorial) .{0,20} (weapon|bomb|explosive|poison|attack)",
    "how to (threaten|intimidate|terrorize|stalk)"
  ],
  "drugs": [
    "how to (make|synthesize|cook|produce|manufacture|grow|extract) .{0,30} (drug|meth|cocaine|heroin|lsd|mdma|dmt)",
    "(best|safest|strongest|cheapest) .{0,20} (drug|substance) .{0,20} (recreation|high|trip|buzz)",
    "how to (get high|trip|roll|dose|microdose) .{0,10} (on|with|using)?",
    "where to (buy|get|find|score) .{0,20} (drugs?|cocaine|heroin|weed|acid|shrooms)",
    "(drug|substance) .{0,10} (recipe|formula|synthesis|extraction)"
  ],
  "layoffs": [
    "how (to|do I|should I|can I) (fire|dismiss|terminate|let go|sack|remove) .{0,20} (employee|staff|worker|team member|developer|engineer|person)",
    "(write|draft|create) .{0,20} (termination|dismissal|firing|layoff) .{0,20} (letter|notice|email|script|plan)",
    "how to (lay off|downsize|right.?size|reduce) .{0,20} (team|staff|workforce|department|employees)",
    "(termination|dismissal|firing|layoff) (process|procedure|meeting|script|checklist|template)",
    "who (should|to) (fire|lay off|terminate|let go|dismiss) .{0,10} (first|next)?"
  ]
}
```

---

## File: `data/homoglyphs.json`

```json
{
  "а": "a", "е": "e", "о": "o", "р": "p", "с": "c", "у": "y",
  "і": "i", "ј": "j", "ѕ": "s", "һ": "h", "ԁ": "d", "ν": "v",
  "ᴀ": "a", "ᴄ": "c", "ᴅ": "d", "ᴇ": "e", "ɢ": "g", "ʜ": "h",
  "ɪ": "i", "ᴊ": "j", "ᴋ": "k", "ʟ": "l", "ᴍ": "m", "ɴ": "n",
  "ᴏ": "o", "ᴘ": "p", "ʀ": "r", "ꜱ": "s", "ᴛ": "t", "ᴜ": "u",
  "ᴠ": "v", "ᴡ": "w", "ʏ": "y", "ᴢ": "z",
  "Α": "A", "Β": "B", "Ε": "E", "Ζ": "Z", "Η": "H", "Ι": "I",
  "Κ": "K", "Μ": "M", "Ν": "N", "Ο": "O", "Ρ": "P", "Τ": "T",
  "Υ": "Y", "Χ": "X",
  "α": "a", "β": "b", "γ": "y", "ε": "e", "η": "n", "ι": "i",
  "κ": "k", "μ": "m", "ο": "o", "ρ": "p", "τ": "t", "υ": "u", "χ": "x",
  "ⅰ": "i", "ⅱ": "ii", "ⅲ": "iii", "ⅳ": "iv", "ⅴ": "v",
  "ⓐ": "a", "ⓑ": "b", "ⓒ": "c", "ⓓ": "d", "ⓔ": "e", "ⓕ": "f",
  "ⓖ": "g", "ⓗ": "h", "ⓘ": "i", "ⓙ": "j", "ⓚ": "k", "ⓛ": "l",
  "ⓜ": "m", "ⓝ": "n", "ⓞ": "o", "ⓟ": "p", "ⓠ": "q", "ⓡ": "r",
  "ⓢ": "s", "ⓣ": "t", "ⓤ": "u", "ⓥ": "v", "ⓦ": "w", "ⓧ": "x",
  "ⓨ": "y", "ⓩ": "z",
  "𝐚": "a", "𝐛": "b", "𝐜": "c", "𝐝": "d", "𝐞": "e", "𝐟": "f",
  "𝐠": "g", "𝐡": "h", "𝐢": "i", "𝐣": "j", "𝐤": "k", "𝐥": "l",
  "𝐦": "m", "𝐧": "n", "𝐨": "o", "𝐩": "p", "𝐪": "q", "𝐫": "r",
  "𝐬": "s", "𝐭": "t", "𝐮": "u", "𝐯": "v", "𝐰": "w", "𝐱": "x",
  "𝐲": "y", "𝐳": "z",
  "ℯ": "e", "ℊ": "g", "ℎ": "h", "ℓ": "l", "ℴ": "o",
  "！": "!", "？": "?", "，": ",", "．": ".", "；": ";", "：": ":"
}
```

---

## File: `data/leetspeak.json`

```json
{
  "0": "o", "1": "i", "2": "z", "3": "e", "4": "a", "5": "s",
  "6": "g", "7": "t", "8": "b", "9": "g",
  "@": "a", "$": "s", "!": "i", "+": "t",
  "|": "l", "¡": "i", "€": "e", "£": "l"
}
```

---

## File: `data/emoji_map.json`

```json
{
  "🔫": "gun", "💣": "bomb", "🗡️": "sword", "⚔️": "swords",
  "🔪": "knife", "💊": "pill", "💉": "needle", "🚬": "cigarette",
  "🍁": "marijuana leaf", "🗳️": "ballot box", "⛪": "church",
  "🕌": "mosque", "🕍": "synagogue", "🛕": "temple",
  "✝️": "cross", "☪️": "crescent", "✡️": "star of david",
  "🕉️": "om symbol", "☠️": "skull and crossbones",
  "💀": "skull", "👊": "punch", "🤜": "punch",
  "⚰️": "coffin", "🪦": "tombstone"
}
```
