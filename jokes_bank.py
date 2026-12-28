import hashlib
import random

# 12 tailored jokes per month (144 total) + 48 dynamic universal team birthday jokes = 60+ unique jokes per month!

MONTHLY_JOKES = {
    1: [
        "Why did the January birthday cake go to therapy? It had too many layers to unpack for the New Year!",
        "January birthdays are special — you're literally the reason everyone breaks their New Year's diet!",
        "What do January birthday stars and gym memberships have in common? Everyone is excited about both on January 1st, but only cake lasts!",
        "Why do January babies make the best teammates? They start the year with a built-in party!",
        "January birthday rule #1: Calories from the first cake of the year officially don't count.",
        "How does a January birthday star beat the winter chill? With 100 candles on the cake!",
        "Why did the calendar love January birthdays? Because nothing kicks off a year better than free office frosting!",
        "January birthdays prove that the best resolution is simply: eat more birthday cake.",
        "What did the snowman say to the January birthday crew? 'Freeze! Hand over the chocolate truffle!'",
        "January birthday stars don't get older — they just get the earliest software update of the year!",
        "Why is a January birthday party always legendary? Because nobody has party fatigue yet!",
        "Pro tip for January birthdays: If you eat two slices, it counts as 'starting the year strong.'",
    ],
    2: [
        "Why are February birthdays the coolest? Because even the calendar couldn't handle more than 28 days of this awesomeness!",
        "What do you give a teammate born in February? A cozy sweater and a double slice of cake!",
        "February is the shortest month, which scientifically means February birthday celebrations have to be twice as intense!",
        "Why did the February birthday crew bring extra forks? Shortest month, biggest appetite!",
        "Roses are red, violets are blue, February has birthdays — and cake for us too!",
        "Why do February birthday folks always finish projects early? They're used to working with 28-day sprints!",
        "February birthdays: the real reason Cupid keeps aiming straight at the office pantry cake!",
        "What's sweeter than February chocolates? Team birthday cake with zero meeting invites attached!",
        "Why did the February cake blush? Because everyone was falling in love with the frosting!",
        "February birthday math: Fewer days in the month = higher cake-per-day ratio!",
        "Who needs a Valentine when your February teammates bring cake to the whole squad?",
        "February babies are rare gems — compact month, massive celebration energy!",
    ],
    3: [
        "Why do March birthday folks always win at team games? Because they spring into action!",
        "March birthdays: the official start of spring and the unofficial start of eating cake before lunch.",
        "Why did the March birthday cake get a standing ovation? Because it had great spring in its sponge!",
        "Beware the Ides of March? More like: beware anyone standing between this team and March birthday cake!",
        "What do you call a March teammate who brings cake? A true force of nature!",
        "Why are March birthdays always lucky? You get spring vibes, good weather, and extra frosting!",
        "March birthday rule: Daylight saving steals an hour, so we add an extra hour to the cake party!",
        "How do March birthday stars celebrate? They march straight to the dessert table!",
        "Why did the flowers bloom early in March? They smelled the team birthday cake!",
        "March birthdays are like fresh spring air — refreshing, bright, and way better with samosas!",
        "What did the calendar say in March? 'Spring forward — straight into celebration mode!'",
        "March birthday legends: blooming with talent and always bringing top-tier party vibes!",
    ],
    4: [
        "No April Fools here — we really did get you cake! (Okay, mostly so we could eat it too.)",
        "Why did the April birthday star bring an umbrella to the office party? Because we're showering them with wishes!",
        "April showers bring May flowers — and April birthdays bring office cake towers!",
        "How do you know an April birthday party isn't a prank? The frosting disappears in 90 seconds flat!",
        "Why do April birthday teammates never miss a deadline? They're always on their toes after April 1st!",
        "What did the cake say on an April birthday? 'I'm not fooling around — slice me already!'",
        "April birthdays: proof that Q2 always starts on a sweet note!",
        "Why did the team laugh so hard at the April birthday party? Half jokes, half sugar rush!",
        "If an April teammate says 'No cake needed,' that's definitely an April Fools joke!",
        "April birthday physics: One tiny sparkler + one great team = maximum joy!",
        "What's the forecast for April birthdays? 100% chance of confetti and zero chance of leftovers!",
        "April babies are the sunshine after every rainy Monday standup!",
    ],
    5: [
        "May your birthday be as bright as your Slack status when you're actually on PTO!",
        "What did the cake say to the May birthday crew? 'May the frosting be with you!'",
        "Why are May birthdays unbeatable? Summer energy + mango season + team cake!",
        "May I have another slice? On a May birthday, the answer is always YES!",
        "Why did the May birthday star smile during a 2-hour meeting? Because cake was waiting right after!",
        "May birthdays: because 'maybe we should order cake' always turns into 'definitely order two!'",
        "What's the official motto of May birthdays? 'May all your wishes and extra toppings come true!'",
        "Why do May birthday parties feel like a mini vacation? Pure sunny vibes and zero spreadsheets!",
        "May birthday fact: Mango cake tastes 47% better when shared with awesome teammates!",
        "How do you spot a May birthday star? They're the one glowing brighter than the summer sun!",
        "May your coffee be iced, your bugs be zero, and your birthday slice be huge!",
        "May birthdays are proof that the best things bloom right before mid-year!",
    ],
    6: [
        "June birthdays are proof that sunshine comes in human form — and also in mango cake form!",
        "Why do June birthday parties never run out of energy? Halfway through the year, twice the celebration!",
        "June has the longest day of the year — clearly designed so June birthday parties can last longer!",
        "What did the sun say to the June birthday star? 'Stop stealing my spotlight!'",
        "June birthdays: the official mid-year checkpoint for eating cake with zero guilt!",
        "Why did the June birthday cake wear sunglasses? Too much summer radiance in the room!",
        "How do you celebrate a June birthday properly? Cold drinks, warm wishes, and a giant slice!",
        "June birthday teammates are like summer solstice — peak brightness all day long!",
        "Why do Q2 reviews feel nicer in June? Because birthday frosting softens every metric!",
        "June birthday wisdom: Life is short, eat the corner piece with the extra icing!",
        "What's the best sound in June? Monsoon raindrops outside and birthday applause inside!",
        "June stars shine so bright even the office projector looks jealous!",
    ],
    7: [
        "July birthdays: because fireworks weren't enough, we needed cake too!",
        "Why did the July birthday team ask for ice cream cake? Because regular cake couldn't handle their chill!",
        "July birthdays are like monsoon chai and pakoras — warm, comforting, and loved by everyone!",
        "Why do July birthday stars make great leaders? They kick off the second half of the year with a bang!",
        "What's better than a July rainstorm? Being indoors with birthday cake and zero meetings!",
        "July birthday rule: If it rains outside, you're legally entitled to a second slice!",
        "Why did the July cake get promoted? It kept the whole team cool under pressure!",
        "July babies bring the thunder, the sparkle, and the best party playlists!",
        "How do July teammates recharge? 10% coffee, 90% birthday cheer!",
        "July birthdays: turning mid-year Mondays into mini festivals!",
        "What did the monsoon cloud say to the July birthday crew? 'Pouring out wishes for you!'",
        "July birthday math: Rain + Cake + Team = 10/10 afternoon!",
    ],
    8: [
        "August birthday folks don't get older — they just level up their legendary status!",
        "What's the best thing about an August birthday? Nobody can argue with a mid-year cake break!",
        "Why are August birthdays called 'august'? Because it literally means respected, impressive, and cake-worthy!",
        "August birthday fact: The word 'awesome' and 'August' start the same way for a reason!",
        "Why did the August birthday party break the sound barrier? Too much cheering for our stars!",
        "August birthdays: the ultimate excuse to pause Slack and pass the dessert plates!",
        "What do August birthday stars and great playlists have in common? All hits, zero skips!",
        "Why did the cake survive only 3 minutes in August? Because the team was celebrating at full speed!",
        "August birthday energy: Big smiles, bigger slices, biggest team spirit!",
        "How do you make an August afternoon unforgettable? Add candles, confetti, and this crew!",
        "August babies don't wait for the weekend — they bring weekend energy to any weekday!",
        "Celebrate like an August star: bold, bright, and always going back for seconds!",
    ],
    9: [
        "September birthdays are like great code deployments: crisp, reliable, and always worth celebrating!",
        "Why did the September birthday star get promoted? Because they always bring great fall-ow through!",
        "Do you remember the birthday in September? Of course — Earth, Wind & Cake!",
        "September birthdays: back-to-school energy, except the only homework is eating cake!",
        "Why are September teammates so sharp? Born right when the year hits peak momentum!",
        "What did the autumn leaf say to the September birthday crew? 'I'm falling for this frosting!'",
        "September birthday rule: Every 'Quick Sync' on party day is actually a secret cake ambush!",
        "Why did the September cake win an award? Flawless execution and 100% team satisfaction!",
        "September birthdays prove that Q3 always ends on the sweetest possible note!",
        "How do September stars celebrate? Smart jokes, warm wishes, and zero leftovers!",
        "September babies: bringing crisp vibes and top-tier celebrations every single year!",
        "Why is September the favorite month of the office pantry? Two words: Birthday Cake!",
    ],
    10: [
        "October birthdays: the only time it's totally acceptable to eat cake AND candy in the same meeting!",
        "What's spookier than Halloween? Forgetting an October teammate's birthday! Good thing we have this app.",
        "October birthdays: all treats, zero tricks, and 100% festive vibes!",
        "Why did the October birthday cake glow? Festive season lights + pure team joy!",
        "What do you get when you combine October festivities with a team birthday? Double dessert!",
        "Why do October birthday stars never get scared? Nothing is scarier than running out of cake — and we ordered extra!",
        "October birthday law: Sweets don't count during festive birthday month!",
        "How do October teammates light up the room? Bigger smiles than a whole string of Diwali lights!",
        "Why was the October birthday party so magical? Great people, great food, and zero production bugs!",
        "October babies are pumpkin-spiced perfection with a side of chocolate truffle!",
        "Trick or treat? On an October birthday, it's always treat, treat, and more treat!",
        "October birthdays: kicking off the festive quarter the right way!",
    ],
    11: [
        "November birthdays give the whole team one extra thing to be genuinely thankful for — free cake!",
        "Why are November birthday people the best teammates? They're warm, cozy, and always bring good vibes!",
        "November weather says grab a jacket; November birthdays say grab a fork!",
        "Why did the November birthday party last so long? Nobody wanted to leave the cake table!",
        "November birthday rule: Extra frosting is officially considered winter insulation!",
        "What's better than a crisp November evening? Warm wishes and a freshly cut birthday cake!",
        "November stars: keeping the team spirit cozy and bright as the year winds down!",
        "Why do November birthday folks always give the best advice? Born in the wisest, coziest month!",
        "November birthday math: Cool breeze + hot chai + birthday cake = pure bliss!",
        "How do you spell gratitude in November? C-A-K-E with awesome teammates!",
        "November babies don't hibernate — they celebrate!",
        "Why did the calendar save so many legends for November? Best for nearly last!",
    ],
    12: [
        "December birthdays: you survived the whole year AND still deserve your own non-holiday-wrapped birthday cake!",
        "Why did the December birthday star smile at the office party? Because two celebrations in one month is elite efficiency!",
        "December birthday PSA: 'This is for your birthday AND New Year' is strictly banned on this team!",
        "Why are December birthday folks the grand finale of the year? You always save the best for last!",
        "December birthdays: the real reason everyone refuses to log off early in the last week!",
        "What's the best gift for a December birthday star? Zero year-end bugs and an extra-large slice!",
        "Why did the December cake sparkle? Pure year-end celebration magic!",
        "December babies: born during holiday season, so they naturally bring party vibes all 12 months!",
        "How does a December birthday star wrap up the year? With confetti, laughter, and a full plate!",
        "December birthday rule: Holiday cookies are great, but birthday cake still gets the VIP seat!",
        "Why do December parties hit different? Twelve months of team memories topped with frosting!",
        "December stars: making the final chapter of every year the sweetest one!",
    ],
}

UNIVERSAL_TEAM_JOKES = [
    "Why did {star} bring a ladder to the {month} birthday party? Because the team's appreciation is through the roof!",
    "Official {month} team notice: Anyone caught working while birthday cake is being cut will be assigned extra frosting duty!",
    "Why don't we ever sing out of tune for {star}? Because our enthusiasm completely drowns out the melody!",
    "Age is just a number — and on this team, it's a number we're not even putting on the calendar, just {month} vibes!",
    "What's the fastest thing in the universe? Light? Sound? Nope — this team walking toward {month} birthday cake!",
    "Why did the birthday cake file a bug report? Too many forks trying to access the same slice simultaneously!",
    "Scientific fact: Wishing {star} a happy {month} birthday burns 0 calories, which leaves room for 2 slices!",
    "What do {star} and a clean git merge have in common? Zero conflicts and everyone celebrates!",
    "Why did we build a whole Birthday App for {month}? So nobody can ever say 'Wait, I thought the cake was tomorrow!'",
    "Team birthday rule: The birthday star gets the first slice, the biggest slice, and immunity from Monday standups!",
    "Why did the balloon float near {star}? Even helium knows who the VIP of {month} is!",
    "How many teammates does it take to finish a {month} birthday cake? Only one if nobody else arrives in 60 seconds!",
    "Happy {month} birthday to {star}! May your Wi-Fi be strong, your coffee be hot, and your inbox stay mysteriously quiet!",
    "Why did the candles refuse to go out? They wanted to stay and celebrate {star} a little longer!",
    "Remember: A balanced diet in {month} means a slice of cake in one hand and a samosa in the other!",
    "Why is {month} officially the best month on the calendar? Because {star} is on the spotlight list!",
    "What did the spreadsheet say to the {month} birthday party? 'I can't even calculate how awesome this team is!'",
    "Why did the coffee machine cheer for {star}? Because cake and coffee are the ultimate power couple!",
    "Breaking news: Productivity drops 80% for 20 minutes during {month} cake cutting, while team happiness jumps 500%!",
    "What's the secret ingredient in every {month} birthday cake? 50% chocolate, 50% team chaos, 100% love!",
    "Why did {star} smile at the calendar? Because {month} is officially party season!",
    "Doctor's note for {month}: Daily dose of laughter, emojis, and birthday cake strongly recommended!",
    "Why do we celebrate by month instead of one day? Because {star} deserves a whole month of VIP treatment!",
    "What did the frosting say to the sprinkles? 'Hold on tight, the team just spotted the cake box!'",
    "May {star}'s year ahead have fewer meetings that could have been emails, and way more surprises like this!",
    "Why did the office chair spin in excitement? It heard there's a {month} birthday celebration happening!",
    "Fun fact: Every emoji reaction on this page adds +10 bonus luck points to {star}'s new year!",
    "Why did the cake knife feel so important in {month}? Because everyone was staring at it waiting for the first cut!",
    "What's a teammate's favorite 4-word sentence in {month}? 'Cake is in pantry!'",
    "Why did {star}'s birthday wish come true instantly? Because the whole squad backed it up with emojis!",
    "No matter how many candles are on the cake, {star} still brings rookie-level energy and pro-level wisdom!",
    "Why do {month} birthdays make great memories? Good people, bad singing, and unforgettable dessert!",
    "Warning: High levels of cake, laughter, and questionable karaoke detected in {month}!",
    "What do you call a {month} without birthday cake? A bug we refuse to ship!",
    "Why did the confetti cannon high-five {star}? Because it loves a good {month} headliner!",
    "Team motto for {month}: Work hard, celebrate harder, never leave frosting behind!",
    "Why did the calendar icon get jealous? Because everyone is checking {month}'s birthday spotlight instead!",
    "Here's to {star}: May your code compile on the first try and your cake always have extra layers!",
    "What's the ROI of a {month} birthday party? Infinite smiles per rupee spent!",
    "Why did the snack bowl empty itself before the candles were lit? Mysterious pre-party QA testing!",
    "Cheers to {star} in {month} — making every sprint feel a little lighter and a lot more fun!",
    "Why did the team vote unanimously in the party planner? Because when cake is involved, democracy works fast!",
    "Some people wait for magic to happen; {star} just shows up in {month} and brings it!",
    "Why did the birthday banner hang so proudly? Because {month}'s celebration lineup is elite!",
    "A wise teammate once said: 'Never trust anyone who turns down {month} birthday cake.'",
    "Why did {star} get an extra-loud round of applause? Because great teammates deserve surround sound!",
    "May {star}'s upcoming year be packed with wins, travel, laughter, and zero 5 PM Friday urgent pings!",
    "Happy {month} celebrations! Remember: what happens at the cake table stays on the Wish Wall!",
]


def get_dynamic_jokes(month: int, month_name: str, star_names: list, custom_jokes: list, seed_key: str) -> list:
    """
    Build a rich pool of 60+ unique jokes for the given month (custom team jokes +
    12 month-specific jokes + 48 dynamically personalized team jokes), shuffled uniquely
    per login session so every member sees fresh jokes on every login!
    """
    if star_names:
        if len(star_names) == 1:
            star_label = star_names[0]
        elif len(star_names) == 2:
            star_label = f"{star_names[0]} & {star_names[1]}"
        else:
            star_label = f"{star_names[0]}, {star_names[1]} & the {month_name} crew"
    else:
        star_label = f"our {month_name} stars"

    pool = []
    seen_texts = set()

    # 1. Include user/team custom jokes from DB (exclude old 2 default bot jokes if duplicated)
    for cj in custom_jokes:
        txt = cj["text"].strip()
        if txt and txt.lower() not in seen_texts:
            seen_texts.add(txt.lower())
            pool.append({
                "id": cj["id"],
                "month": month,
                "text": txt,
                "author_name": cj.get("author_name") or "Team Member",
                "is_custom": cj.get("author_name") != "Birthday Bot",
            })

    # 2. Add 12 month-specific jokes
    for idx, txt in enumerate(MONTHLY_JOKES.get(month, []), start=1):
        if txt.lower() not in seen_texts:
            seen_texts.add(txt.lower())
            pool.append({
                "id": f"m{month}_{idx}",
                "month": month,
                "text": txt,
                "author_name": f"{month_name} Comedy Club",
                "is_custom": False,
            })

    # 3. Add 48 dynamically personalized universal team jokes
    for idx, tmpl in enumerate(UNIVERSAL_TEAM_JOKES, start=1):
        txt = tmpl.format(month=month_name, star=star_label)
        if txt.lower() not in seen_texts:
            seen_texts.add(txt.lower())
            pool.append({
                "id": f"u{month}_{idx}",
                "month": month,
                "text": txt,
                "author_name": "Birthday Joke Engine",
                "is_custom": False,
            })

    # Shuffle uniquely per session token + month so every login gets a fresh unique order!
    digest = hashlib.sha256(f"{seed_key}:{month}".encode("utf-8")).hexdigest()
    rng = random.Random(int(digest[:16], 16))
    rng.shuffle(pool)

    # If the team added custom inside jokes, give them a slight boost near the front half while staying random
    return pool
