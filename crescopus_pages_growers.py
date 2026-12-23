"""Crescopus content library: grower topics, version 2 drafts.

Rewritten December 2026 for "List your Opus" (apps, products, services and businesses) and
checked against how Crescopus works today.

Written from a neutral point of view ("the grower", "the builder"), to sit alongside the
builder pages. Load them as drafts with:

    python load_pages.py <your-user-id> --growers
"""

PAGES = [
    {
        "key": "grower-role",
        "title": "What does a grower do on Crescopus?",
        "tags": ["start", "growers", "roles", "overview"],
        "summary": "A grower helps an Opus (an app, product, service or small business) find customers and earn more, usually for a share of what they help create. The builder keeps ownership.",
        "disclaimer": None,
        "body": '''
<p>A grower knows how to find an audience: marketing, social media, sales, partnerships, PR or distribution. Plenty of good work stalls because the person who built it doesn't have the time or experience for this. That is where a grower comes in.</p>
<h3>What a grower brings</h3>
<ul>
<li>Skills and effort to grow the audience and income</li>
<li>A plan, agreed with the builder in a CrescoPlan</li>
<li>A record of the time and costs they put in, kept in the CrescoLedger</li>
</ul>
<h3>What the grower gets</h3>
<p>The grower and the builder agree the reward between themselves, usually a share of the revenue. Crescopus gives them a clear way to set the terms and keep a shared record.</p>
<h3>Who owns the Opus</h3>
<p>The builder does, and stays in charge of it. The two of them can agree that the grower gets first refusal if it is ever sold.</p>
''',
    },
    {
        "key": "grower-getting-started",
        "title": "How does a grower get started?",
        "tags": ["start", "growers", "getting-started", "steps", "signup"],
        "summary": "Sign up as a grower, fill in your free grower card, then browse for an Opus that fits.",
        "disclaimer": None,
        "body": '''
<ol>
<li><strong>Sign up as a grower.</strong> Each account is either a builder or a grower. You can also sign in with Google, LinkedIn or GitHub, then choose the grower role once.</li>
<li><strong>Fill in your card.</strong> It tells builders who you are, what you offer and what you're looking for. See "What should a grower put on their card?"</li>
<li><strong>Browse.</strong> See the apps, products, services and businesses that builders have listed.</li>
<li><strong>Reach out.</strong> When something looks like a good fit, send the builder a short intro.</li>
<li><strong>Plan together.</strong> If the builder accepts, a CrescoPlan opens for the two of you, with goals, revenue terms, a ledger and messages.</li>
</ol>
<p>Builders can also find growers and reach out first, so a good card matters.</p>
''',
    },
    {
        "key": "grower-card",
        "title": "What should a grower put on their card?",
        "tags": ["growers", "card", "profile", "pitch"],
        "summary": "A short summary, a clear description of the skills on offer, the kind of Opus you want to work with, and any results you can show.",
        "disclaimer": None,
        "body": '''
<p>Your card is what builders see first, so make it clear and specific.</p>
<h3>What to include</h3>
<ul>
<li><strong>Card summary:</strong> one or two lines on what you do, for example "Local marketing and social media for food businesses".</li>
<li><strong>About:</strong> who you are, how you work, and examples of what you've grown.</li>
<li><strong>Offers:</strong> the help you can bring, such as social, paid ads, SEO, local marketing or sales leads.</li>
<li><strong>Needs:</strong> what you're looking for, such as a revenue share or an ad budget.</li>
</ul>
<h3>Tips</h3>
<ul>
<li>Be specific. "Helped a bakery double its online orders in six months" says more than "experienced marketer".</li>
<li>Say which types of Opus you know best: apps, products, services or businesses.</li>
<li>Only claim what you can back up. Builders may ask for evidence.</li>
<li>Keep it up to date. You can edit it at any time.</li>
</ul>
''',
    },
    {
        "key": "grower-finding-apps",
        "title": "How does a grower find an Opus to work with?",
        "tags": ["growers", "find", "browse", "opus", "search", "filters"],
        "summary": "Browse shows every Opus builders have listed. Filter by type, needs, offers or verified ID, then open a card to see the full pitch.",
        "disclaimer": None,
        "body": '''
<p>Browse shows a card for each app, product, service and business. Open one to see the pitch, what the builder needs and what they offer.</p>
<h3>Filters</h3>
<ul>
<li><strong>Type:</strong> app, product, service or business. Only types that have something listed are shown.</li>
<li><strong>Needs and Offers:</strong> for example builders who need local marketing, or who offer a revenue share.</li>
<li><strong>Trust:</strong> only builders whose ID has been verified.</li>
</ul>
<h3>Things worth checking</h3>
<ul>
<li>Does it fit your skills and experience?</li>
<li>Is it already earning, or starting from scratch? Both can work, but the plan will look very different.</li>
<li>Where does it sell? A local service needs different help from an online shop.</li>
<li>Could the builder cope with more customers?</li>
</ul>
''',
    },
    {
        "key": "grower-connecting",
        "title": "How does a grower contact a builder?",
        "tags": ["growers", "connect", "connection-request", "introduction", "contact"],
        "summary": "Open the card and choose \"Start a CrescoPlan\" to send a short intro. The builder can accept or decline. Nothing is agreed at this stage.",
        "disclaimer": None,
        "body": '''
<p>Open the card and choose <strong>Start a CrescoPlan</strong>. You write a short intro and confirm you understand that Crescopus isn't a party to any arrangement between you.</p>
<h3>A good intro</h3>
<ul>
<li>Says why this Opus caught your interest</li>
<li>Gives one or two ideas for how it could grow</li>
<li>Points to relevant experience</li>
<li>Stays short. The detail comes later, in the CrescoPlan.</li>
</ul>
<h3>What happens next</h3>
<p>The builder can accept or decline, and you can withdraw your request until they answer. If they accept, a CrescoPlan and private messages open for you both. That doesn't commit either of you to any goals or revenue terms.</p>
''',
    },
    {
        "key": "grower-my-crescos",
        "title": "What happens after a builder accepts?",
        "tags": ["growers", "crescoplan", "partnership", "messages", "process"],
        "summary": "A CrescoPlan opens for the two of you, with four tabs: Goals, Revenue, Ledger and Messages. You can find it under My CrescoPlans.",
        "disclaimer": None,
        "body": '''
<ul>
<li><strong>Goals:</strong> what you're trying to achieve together, who does what and how you'll measure success</li>
<li><strong>Revenue:</strong> how revenue is shared, and when you're paid</li>
<li><strong>Ledger:</strong> the CrescoLedger, a shared record of costs, time and revenue</li>
<li><strong>Messages:</strong> a private conversation between you and the builder</li>
</ul>
<p>A good first step is to say hello in Messages, then draft some goals.</p>
<p>Anything waiting for you, such as a new message, a plan to agree or a ledger entry to confirm, shows under <strong>Needs your attention</strong> on your Home page. You can also get emails about these, and switch them off in your account settings.</p>
''',
    },
    {
        "key": "grower-crescoplan",
        "title": "How do we agree our goals?",
        "tags": ["growers", "crescoplan", "goals", "actions", "measures"],
        "summary": "In the Goals tab of your CrescoPlan. It sets out needs and offers, actions with owners and dates, and how success will be measured. It counts once you've both agreed the same version.",
        "disclaimer": "This page explains how Crescopus works. It is not legal, tax or financial advice.",
        "body": '''
<h3>What the goals contain</h3>
<ul>
<li><strong>Needs and offers:</strong> what each of you needs and brings</li>
<li><strong>Actions:</strong> what will be done, who owns it, by when, and its status</li>
<li><strong>Measures of success:</strong> a target, the evidence that will show it, and when you'll review it</li>
</ul>
<h3>How they are agreed</h3>
<p>Either of you can edit the goals. Each save creates a new version, and it only counts as agreed when you've both agreed the latest one. The history shows every version.</p>
<h3>Choosing good measures</h3>
<p>Pick something you can both see, such as installs for an app, orders for a product, bookings for a service or monthly sales for a business.</p>
<p>A CrescoPlan is a shared working plan. If you want certainty about your legal position, take independent advice.</p>
''',
    },
    {
        "key": "grower-ledger",
        "title": "How does a grower record their time and costs?",
        "tags": ["growers", "crescoledger", "ledger", "time", "costs", "rates"],
        "summary": "In the CrescoLedger. You add an entry for a cost or your time, and the builder confirms it. Time is valued at an hourly rate you both agree.",
        "disclaimer": None,
        "body": '''
<p>The CrescoLedger is a shared record of what each of you puts in and what the Opus earns. The builder chooses its currency.</p>
<h3>Adding entries</h3>
<p>Add things like ad spend, a tool subscription or hours worked, with a link to the receipt if there is one. The builder confirms each entry, or sends a query if something needs checking. Confirming only means agreeing that the entry is accurate.</p>
<h3>Time and hourly rates</h3>
<p>Time is valued at an hourly rate you both agree. Until then it is saved at zero, marked "rate pending". When you propose a rate, you choose whether it also applies to those pending entries.</p>
<h3>Recoverable or Goodwill</h3>
<ul>
<li><strong>Recoverable:</strong> can be recovered later, if you both agree how.</li>
<li><strong>Goodwill:</strong> not to be recovered, but counted as your contribution.</li>
</ul>
''',
    },
    {
        "key": "grower-getting-paid",
        "title": "How does a grower get paid?",
        "tags": ["growers", "payment", "revenue-share", "money", "recovery"],
        "summary": "Directly by the builder, on the revenue terms you both agree in your CrescoPlan. Crescopus never holds or moves money.",
        "disclaimer": "This page explains how Crescopus works. It is not legal, tax or financial advice.",
        "body": '''
<h3>Agreeing the terms</h3>
<p>The Revenue tab takes you through five short steps. Together you agree:</p>
<ul>
<li>Which revenue is shared: all of it, only revenue above a baseline, or only sales you bring in</li>
<li>Your percentage, and whether it's taken from gross revenue, net revenue or profit</li>
<li>How often you're paid, and the evidence the builder shares each time</li>
<li>How long it runs, the notice period, and any buyout or first refusal</li>
</ul>
<p>If you're paid on sales you bring in, be clear about how you'll both know which ones they are, such as a discount code or asking new customers how they heard about the business. Say whether repeat purchases count too.</p>
<h3>Being paid</h3>
<p>The builder records revenue in the CrescoLedger with evidence, and you confirm it. They then pay you directly, for example by bank transfer. Crescopus cannot collect money for you.</p>
<h3>Getting costs back</h3>
<p>If you've agreed that a cost or some time is recoverable, record the repayment as a recovery settlement in the ledger, so you both agree what is still outstanding. Nothing is recovered automatically.</p>
''',
    },
    {
        "key": "grower-protecting-effort",
        "title": "How can a grower protect their time and effort?",
        "tags": ["growers", "trust", "protection", "risk", "agreement"],
        "summary": "Agree goals and revenue terms before you do much work, record time and costs as you go, and get entries confirmed.",
        "disclaimer": "This page explains how Crescopus works. It is not legal, tax or financial advice.",
        "body": '''
<p>Working for a share of future revenue carries risk. Some good habits help:</p>
<ul>
<li><strong>Agree goals and revenue terms first.</strong> They only count once you've both agreed the same version.</li>
<li><strong>Agree the evidence.</strong> Know which report or statement will show the revenue, and check it before you confirm an entry.</li>
<li><strong>Agree an hourly rate early.</strong> Time is saved at zero until you do.</li>
<li><strong>Record as you go.</strong> Add time and costs promptly, and ask for them to be confirmed.</li>
<li><strong>Agree the ending too.</strong> The notice period and buyout decide what happens if one of you wants to stop.</li>
<li><strong>Promote honestly.</strong> You're responsible for following advertising and data protection rules in what you do.</li>
</ul>
<p>Crescopus does not check or guarantee any figures, and isn't a party to what you agree. For anything important, get independent advice.</p>
''',
    },
    {
        "key": "grower-disagreements",
        "title": "What if we disagree about a ledger entry?",
        "tags": ["growers", "crescoledger", "disagreement", "query", "dispute", "crescoguide"],
        "summary": "Use Query for a quick question, or raise a dispute to set out both sides and agree a fix. Either of you can ask the CrescoGuide for a neutral summary.",
        "disclaimer": "This page explains how Crescopus works. It is not legal, tax or financial advice.",
        "body": '''
<h3>Query</h3>
<p>If an entry waiting for you doesn't look right, choose <strong>Query</strong> and say what needs checking.</p>
<h3>Dispute</h3>
<p>For something bigger, choose <strong>Raise a dispute</strong>.</p>
<ul>
<li>The entries are locked until it's settled. They still count in the totals, marked "in dispute".</li>
<li>You each give your side, and can add a link to evidence.</li>
<li>Either of you proposes a resolution. When the other agrees, the ledger is updated.</li>
<li>If the other person doesn't respond for 14 days, you can close it without agreement. The record stays.</li>
</ul>
<h3>CrescoGuide summaries</h3>
<p>Either of you can ask the CrescoGuide, an AI tool, for a neutral summary of both sides. It is advisory only and may contain mistakes. Each account has three free summaries.</p>
<p>Crescopus doesn't decide disputes. If you still can't agree, an independent mediator may help.</p>
''',
    },
    {
        "key": "grower-multiple-apps",
        "title": "Can a grower work with more than one Opus?",
        "tags": ["growers", "multiple", "opus", "partnerships"],
        "summary": "Yes. Each one is a separate CrescoPlan with its own goals, revenue terms, ledger and messages.",
        "disclaimer": None,
        "body": '''
<p>You can work with several builders, or on more than one Opus from the same builder. Crescopus doesn't limit how many CrescoPlans a grower has.</p>
<p>Be open with each builder about your other commitments, especially if they compete with each other.</p>
''',
    },
    {
        "key": "grower-ending",
        "title": "How does a grower end a partnership or leave Crescopus?",
        "tags": ["growers", "ending", "withdraw", "leave", "card", "pause"],
        "summary": "Either of you can end a partnership at any time from Messages. You can also ask to pause it, withdraw your card, or close your account.",
        "disclaimer": None,
        "body": '''
<h3>Ending a partnership</h3>
<p>Open the CrescoPlan, go to Messages and choose <strong>End this partnership</strong>. Give a short reason, which the builder will see. The plan and ledger become read-only but stay available to you both. Check the notice period in your revenue terms first, and agree what is still owed.</p>
<h3>Taking a break</h3>
<p>You can ask to pause instead. It pauses when the builder agrees, and either of you can resume it.</p>
<h3>Withdrawing your card</h3>
<p>Your card disappears from Browse straight away and pending requests are declined. You choose which partnerships to end at the same time, and you can restore the card later.</p>
<h3>Closing your account</h3>
<p>You can do this from your account settings. Your CrescoPlans are ended but kept, read-only, for the other person, with your name shown as "Former member".</p>
''',
    },
    {
        "key": "grower-cost",
        "title": "Does it cost a grower anything to use Crescopus?",
        "tags": ["growers", "cost", "fees", "free", "pricing"],
        "summary": "No. Growers never pay, and Crescopus never takes a percentage of what you earn.",
        "disclaimer": None,
        "body": '''
<p>Your card, browsing, connecting and every CrescoPlan are free for you as a grower. The builder's subscription covers the CrescoPlan for both of you, and Crescopus never takes a percentage of what you earn together.</p>
<p>If the builder's trial or subscription ends, a CrescoPlan above their limit becomes read-only for you both until they subscribe again. Messages stay open and nothing is deleted.</p>
''',
    },
]
