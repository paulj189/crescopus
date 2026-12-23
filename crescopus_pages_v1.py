"""Crescopus content library, version 2 drafts (written from a builder's point of view).

Rewritten December 2026 for "List your Opus" (apps, products, services and businesses) and
checked against how Crescopus works today. crescopus_pages_v1.md is the same text for reading;
run `python crescopus_pages_v1.py` after an edit to rebuild it.
"""

NOTICE = (
    "This page explains how Crescopus works. It is not legal, tax or financial advice. "
    "If it differs from the terms you have agreed to, those terms apply."
)

PAGES = [
    {
        "key": "what-is-crescopus",
        "title": "What is Crescopus?",
        "tags": ["start", "overview", "crescopus", "opus"],
        "summary": "Crescopus connects people who've built something with people who can grow it. You list your Opus: an app, product, service or small business. Then you find a grower and share the upside.",
        "disclaimer": None,
        "body": '''
<p>Plenty of good work stalls because the person who built it doesn't have the time, skills or appetite to market it. Crescopus connects those <strong>builders</strong> with <strong>growers</strong>: people who know how to find an audience.</p>
<p>The name comes from the Latin <em>cresco</em>, to grow, and <em>opus</em>, a work. Your <strong>Opus</strong> is the work you want to grow: an app, product, service or small business.</p>
<h3>What Crescopus does</h3>
<ul>
<li>Lets you list your Opus for free and find a grower who fits</li>
<li>Gives the two of you a shared CrescoPlan, with goals, revenue terms and private messages</li>
<li>Keeps a shared CrescoLedger of costs, time and revenue that you both confirm</li>
</ul>
<h3>What Crescopus does not do</h3>
<ul>
<li>It never holds or moves your money. You and your grower settle directly with each other.</li>
<li>It does not take ownership of your Opus, or a percentage of your revenue.</li>
<li>It does not give legal, tax or financial advice, and it isn't a party to what you agree.</li>
</ul>
''',
    },
    {
        "key": "what-can-i-list",
        "title": "What can I list on Crescopus?",
        "tags": ["start", "listing", "opus", "types", "rules"],
        "summary": "An app, a product, a service or a small business that you own or have the right to list. A few things aren't allowed, such as gambling, weapons and investment schemes.",
        "disclaimer": None,
        "body": '''
<p>Whatever you list is called your <strong>Opus</strong>. It can be one of four types:</p>
<ul>
<li><strong>App:</strong> a mobile, web or desktop app</li>
<li><strong>Product:</strong> something you sell, physical or digital</li>
<li><strong>Service:</strong> work you do for customers</li>
<li><strong>Business:</strong> a small business as a whole</li>
</ul>
<h3>What you can't list</h3>
<ul>
<li>Anything illegal, or that infringes someone else's rights</li>
<li>Adult content or services</li>
<li>Gambling</li>
<li>Weapons</li>
<li>Investment or get-rich schemes</li>
</ul>
<h3>Your responsibilities</h3>
<p>You are responsible for what you list and sell, including its quality, safety, delivery, refunds, insurance and any licences it needs. Your customers buy from you, never from Crescopus. The Terms of Use have the full rules.</p>
''',
    },
    {
        "key": "builders-and-growers",
        "title": "What is the difference between a builder and a grower?",
        "tags": ["roles", "builders", "growers"],
        "summary": "A builder owns the Opus. A grower brings the skills and effort to grow it. Each CrescoPlan is between one builder and one grower.",
        "disclaimer": None,
        "body": '''
<h3>Builders</h3>
<p>A builder has made something and owns it: an app, product, service or small business. As a builder you list your Opus, choose which grower to work with and stay in charge of what you've built.</p>
<h3>Growers</h3>
<p>A grower knows how to find an audience, for example through marketing, social media, sales, partnerships or PR. A grower makes one card about themselves and usually works for a share of what they help create.</p>
<h3>One builder, one grower</h3>
<p>Each CrescoPlan is between one builder and one grower, about one Opus. Each account is either a builder or a grower.</p>
''',
    },
    {
        "key": "how-it-works",
        "title": "How does Crescopus work from start to finish?",
        "tags": ["start", "process", "getting-started", "steps"],
        "summary": "List your Opus, connect with a grower, agree a CrescoPlan and keep a shared CrescoLedger. You settle up directly with each other.",
        "disclaimer": None,
        "body": '''
<ol>
<li><strong>List your Opus.</strong> Your card says what it is, what you need and what you offer.</li>
<li><strong>Browse and reach out.</strong> You can approach growers and they can approach you. A short intro is all it takes.</li>
<li><strong>Connect.</strong> When a request is accepted, a CrescoPlan opens for the two of you, with private messages.</li>
<li><strong>Agree your goals.</strong> Set out who does what, by when, and how you'll measure success.</li>
<li><strong>Agree the revenue terms.</strong> Decide which revenue is shared, how much the grower receives and when it's paid.</li>
<li><strong>Keep the ledger.</strong> Record costs, time and revenue. The other person confirms each entry.</li>
<li><strong>Settle up.</strong> You pay your grower directly, on the terms you agreed.</li>
</ol>
<p>Either of you can end the partnership at any time, and you can pause it if you both agree.</p>
''',
    },
    {
        "key": "listing-your-app",
        "title": "How do I list my Opus?",
        "tags": ["listing", "builders", "getting-started", "card"],
        "summary": "Choose \"List your Opus\" on your Home page, pick its type and fill in a few details. Listing is free, and you can add more to your card afterwards.",
        "disclaimer": None,
        "body": '''
<ol>
<li>On your Home page, choose <strong>List your Opus</strong>.</li>
<li>Pick the type: app, product, service or business.</li>
<li>Add its name, a tagline, a short description and a category. Apps also ask for a platform. The other types ask where it sells, and services and businesses can add a location.</li>
<li>Publish it. Your card can be seen straight away.</li>
<li>Choose <strong>Edit card</strong> to add images, a fuller pitch, and your Needs and Offers.</li>
</ol>
<h3>Tips for a good card</h3>
<ul>
<li>Say who it's for, how it's going so far and what makes it worth growing</li>
<li>Be specific about the help you need, for example social media, local marketing or sales leads</li>
<li>Use honest figures. Your grower will see the real ones in the ledger</li>
</ul>
<p>You can list more than one Opus. Each has its own card.</p>
''',
    },
    {
        "key": "choosing-a-grower",
        "title": "How do I choose the right grower?",
        "tags": ["growers", "choosing", "comparing", "browse"],
        "summary": "Browse growers by what they offer, look at their experience and badges, and talk before you agree goals and revenue terms.",
        "disclaimer": None,
        "body": '''
<p>On Browse, the Growers tab shows every grower's card. You can filter by what they need, what they offer and whether their ID is verified.</p>
<h3>Questions worth asking</h3>
<ul>
<li>What similar work have you grown, and what happened?</li>
<li>What would you do in the first few weeks?</li>
<li>What access to my accounts would you need, and why?</li>
<li>How will you keep me up to date?</li>
<li>What happens if results are slow?</li>
</ul>
<h3>Take your time</h3>
<p>Accepting a request opens a CrescoPlan so you can talk and plan. It doesn't commit you to any goals or revenue terms. Those only count once you've both agreed them.</p>
''',
    },
    {
        "key": "trust-and-safety",
        "title": "Can I trust a grower?",
        "tags": ["start", "trust", "safety", "badges", "growers"],
        "summary": "Crescopus gives you badges, a shared plan and a confirmed ledger, and keeps your money out of the middle. It can't guarantee how anyone will behave.",
        "disclaimer": NOTICE,
        "body": '''
<h3>What helps</h3>
<ul>
<li><strong>Badges.</strong> A badge such as "ID verified" or "LinkedIn linked" means that one check was done. It isn't an endorsement.</li>
<li><strong>A shared record.</strong> Goals, revenue terms and ledger entries only count when you've both agreed or confirmed them, and the history is kept.</li>
<li><strong>Your money stays with you.</strong> Crescopus never holds it.</li>
<li><strong>You keep your Opus.</strong> A CrescoPlan doesn't transfer ownership.</li>
</ul>
<h3>What Crescopus cannot do</h3>
<ul>
<li>Guarantee that a grower will deliver results</li>
<li>Check what members say about their experience</li>
<li>Collect money that someone fails to pay</li>
</ul>
<h3>Sensible precautions</h3>
<ul>
<li>Ask for examples or references</li>
<li>Start with a few small goals</li>
<li>Give a grower only the access they need, and never share your passwords</li>
<li>Keep your conversations in Crescopus messages, so there is a record</li>
</ul>
''',
    },
    {
        "key": "app-ownership",
        "title": "Do I keep ownership of my Opus?",
        "tags": ["ownership", "builders", "rights"],
        "summary": "Yes. Using Crescopus doesn't transfer ownership. A CrescoPlan is about growing your Opus together, not selling it.",
        "disclaimer": NOTICE,
        "body": '''
<p>You stay the owner of your app, product, service or business. Neither Crescopus nor your grower gets a stake in it by joining a CrescoPlan.</p>
<h3>Two optional terms to know about</h3>
<p>The revenue terms can include:</p>
<ul>
<li><strong>First refusal:</strong> if you decide to sell your Opus, your grower gets the first chance to buy it. It's suggested for apps and products, and switched off to begin with for services and businesses.</li>
<li><strong>A buyout:</strong> you can end the grower's share early by paying a price you've agreed in advance.</li>
</ul>
<p>Both are your choice, and only apply if you both agree them. If your grower will create something for you, such as designs or content, agree in writing who owns it.</p>
''',
    },
    {
        "key": "how-money-works",
        "title": "Does Crescopus handle my money?",
        "tags": ["start", "money", "payments", "settlement"],
        "summary": "No. Crescopus never holds or moves money, and never takes a percentage. Revenue stays in your own accounts and you pay your grower directly.",
        "disclaimer": NOTICE,
        "body": '''
<p>Your customers pay you as they do now. You then pay your grower directly, for example by bank transfer, on the terms the two of you agreed.</p>
<h3>What Crescopus gives you</h3>
<ul>
<li>Revenue terms that set out the share, how often you settle up and the evidence you'll show</li>
<li>A CrescoLedger where costs, time and revenue are recorded and confirmed by both of you</li>
</ul>
<h3>Worth knowing</h3>
<ul>
<li>Crescopus cannot collect an unpaid share for either of you.</li>
<li>You are responsible for your own tax. Consider getting independent advice.</li>
</ul>
''',
    },
    {
        "key": "revenue-tracking",
        "title": "How is revenue recorded and checked?",
        "tags": ["revenue", "tracking", "crescoledger", "ledger", "evidence"],
        "summary": "You add revenue to the CrescoLedger with a link to the evidence, and your grower confirms it. Only confirmed entries count in the totals.",
        "disclaimer": None,
        "body": '''
<ol>
<li>Either of you adds a revenue entry to the CrescoLedger, usually the builder.</li>
<li>Include a link to the evidence, or a reference.</li>
<li>The other person confirms it, or sends a query if something needs checking.</li>
</ol>
<h3>What counts as evidence</h3>
<p>You choose this together in the revenue terms. For example:</p>
<ul>
<li><strong>App:</strong> App Store, Google Play or payment provider reports</li>
<li><strong>Product:</strong> shop or marketplace sales reports</li>
<li><strong>Service:</strong> invoices and a list of introduced customers</li>
<li><strong>Business:</strong> a monthly sales report or accounts summary</li>
</ul>
<p>Leave out sales tax and VAT, and remove customers' personal details before you share anything. Crescopus doesn't check the figures itself.</p>
''',
    },
    {
        "key": "revenue-streams",
        "title": "Can I work with more than one grower?",
        "tags": ["revenue", "growers", "multiple", "crescoplan"],
        "summary": "Yes. Each grower has a separate CrescoPlan, with its own goals, revenue terms, ledger and messages.",
        "disclaimer": None,
        "body": '''
<p>You can work with several growers on the same Opus, or with different growers on different Opuses. Each partnership is a separate CrescoPlan, and growers can't see each other's.</p>
<h3>Avoid sharing the same revenue twice</h3>
<p>If two growers work on the same Opus, make sure their shares don't overlap by accident. For example, one could earn on trade customers they introduce, and the other on sales from social media. The "Only sales the grower brings in" option in the revenue terms is made for this.</p>
<p>The number of active CrescoPlans you can have depends on your subscription. See "Does Crescopus cost anything?"</p>
''',
    },
    {
        "key": "revenue-share",
        "title": "How do we agree the revenue share?",
        "tags": ["revenue", "split", "share", "terms", "baseline"],
        "summary": "In the Revenue tab of your CrescoPlan. Five short steps cover which revenue is shared, how much, when it's paid and how it ends. It counts once you both agree the same version.",
        "disclaimer": NOTICE,
        "body": '''
<p>The first step is to choose which revenue is shared:</p>
<ul>
<li><strong>All revenue.</strong> Simple, and fair when there's little or no income yet.</li>
<li><strong>Only revenue above a baseline.</strong> You keep the income you already have, and share the growth beyond it.</li>
<li><strong>Only sales the grower brings in.</strong> The share covers customers you can trace to the grower's work.</li>
</ul>
<h3>Then you choose</h3>
<ul>
<li>Whether the percentage is taken from gross revenue, net revenue (after fees) or profit</li>
<li>The grower's percentage, with a lower rate above a set amount if you want one</li>
<li>How often you settle up, and the evidence you'll share</li>
<li>How long it runs, the notice period, and whether a buyout or first refusal applies</li>
</ul>
<p>Crescopus suggests a starting point for each type of Opus, and a calculator shows what each choice means in money. You can change any of it. The terms are an agreement between you and your grower. Crescopus isn't a party to it.</p>
''',
    },
    {
        "key": "trial-and-formalising",
        "title": "What is a CrescoPlan?",
        "tags": ["start", "crescoplan", "goals", "partnership", "exploring"],
        "summary": "A CrescoPlan is the shared space for you and one grower. It holds your goals, revenue terms, CrescoLedger and messages.",
        "disclaimer": NOTICE,
        "body": '''
<p>A CrescoPlan opens when a connection request is accepted. It has four parts:</p>
<ul>
<li><strong>Goals:</strong> what you each need and offer, actions with owners and dates, and measures of success</li>
<li><strong>Revenue:</strong> how revenue is shared</li>
<li><strong>Ledger:</strong> the CrescoLedger of costs, time and revenue</li>
<li><strong>Messages:</strong> your private conversation</li>
</ul>
<h3>How things are agreed</h3>
<p>Either of you can edit the goals or the revenue terms. Each save makes a new version, and it only counts as agreed when you've both agreed the latest one. Earlier versions stay in the history.</p>
<h3>Taking a break</h3>
<p>Either of you can ask to pause a CrescoPlan, and it pauses when the other agrees. Messages stay open, and goals, revenue and the ledger are frozen until one of you resumes it. Paused plans don't count towards a subscription.</p>
''',
    },
    {
        "key": "ending-a-partnership",
        "title": "How do I end a partnership?",
        "tags": ["ending", "exit", "partnership", "withdraw"],
        "summary": "Either of you can end it at any time from the Messages tab, with a short reason. You both keep a read-only copy of the plan and ledger.",
        "disclaimer": NOTICE,
        "body": '''
<p>Open the CrescoPlan, go to Messages and choose <strong>End this partnership</strong>. You'll be asked for a short reason, which your grower will see.</p>
<h3>What happens</h3>
<ul>
<li>Messaging closes, and the plan and ledger can no longer be changed.</li>
<li>You both keep read-only access to the plan, its history and the ledger.</li>
</ul>
<h3>Revenue already earned</h3>
<p>Ending a CrescoPlan on Crescopus doesn't settle anything between you. Check the notice period and any buyout in your revenue terms, and agree what is still owed. If you're unsure of your rights, get independent legal advice.</p>
<h3>Withdrawing your card</h3>
<p>If you only want to stop new requests, withdraw your card instead. It disappears from Browse, you choose which partnerships carry on, and you can restore it later.</p>
''',
    },
    {
        "key": "costs-and-fees",
        "title": "Does Crescopus cost anything?",
        "tags": ["costs", "fees", "pricing", "free", "subscription", "trial"],
        "summary": "Listing, browsing and connecting are free, and growers never pay. Builders pay a simple subscription for active CrescoPlans after a 30-day free trial. We never take a percentage.",
        "disclaimer": NOTICE,
        "body": '''
<h3>Free for everyone</h3>
<p>Listing your Opus, making a grower card, browsing and sending requests are free. Growers never pay.</p>
<h3>Builders</h3>
<p>The builder covers the CrescoPlan for both people. A 30-day free trial starts with your first CrescoPlan, and no card is needed. After that you choose a subscription by the number of active CrescoPlans: Solo for one, Studio for up to five, or Unlimited. Current prices are on the Pricing page.</p>
<ul>
<li>Paused and ended CrescoPlans don't count.</li>
<li>If your trial or subscription ends, plans above your limit become read-only. Nothing is deleted.</li>
<li>You can cancel at any time, and ask for a refund within 14 days of a payment.</li>
</ul>
<p>CrescoPlans that a founder builder starts during a founder period are free for the life of the plan.</p>
''',
    },
    {
        "key": "how-crescopus-differs",
        "title": "How is Crescopus different from selling up or hiring a marketer?",
        "tags": ["comparison", "alternatives", "selling"],
        "summary": "You keep your Opus and share the upside with a grower, instead of selling it or paying upfront for marketing whether or not it works.",
        "disclaimer": None,
        "body": '''
<h3>Selling</h3>
<p>You usually receive a one-off payment, and give up ownership and future income.</p>
<h3>Hiring a marketer or agency</h3>
<p>You usually pay a fixed fee, whether or not sales grow.</p>
<h3>A CrescoPlan</h3>
<p>You keep your Opus, and your grower is rewarded through a share of the revenue you agree. You both have a reason to see it succeed.</p>
<h3>The trade-offs</h3>
<ul>
<li>You give up part of your future revenue, on the terms you agree</li>
<li>If sales don't grow, your grower may earn little, so choose someone who will stay committed</li>
<li>It is an ongoing working relationship, not a one-off transaction</li>
</ul>
''',
    },
    {
        "key": "getting-help",
        "title": "Who can I contact if I need help?",
        "tags": ["start", "help", "support", "contact", "dispute"],
        "summary": "Email info@crescodigo.com for help with Crescopus. For disagreements, start with a query or dispute in the ledger. For legal, tax or money questions, get professional advice.",
        "disclaimer": NOTICE,
        "body": '''
<h3>Questions about using Crescopus</h3>
<p>Email <a href="mailto:info@crescodigo.com">info@crescodigo.com</a>.</p>
<h3>Disagreements with your grower</h3>
<p>Start by talking in Messages. If it's about a ledger entry, use <strong>Query</strong> for a quick question or <strong>Raise a dispute</strong> to set out both sides and agree a fix. Either of you can ask the CrescoGuide, an AI tool, for a neutral summary. It is advisory only and may contain mistakes. Crescopus doesn't decide disputes.</p>
<h3>Legal, tax or financial questions</h3>
<p>Crescopus cannot give legal, tax or financial advice. Please ask an independent professional.</p>
''',
    },
]


def fields_for(page):
    """The content fields for one page, in the shape the content library expects."""
    return {
        "summary": {"type": "short_text", "label": "In short", "value": page["summary"]},
        "body": {"type": "rich_text", "label": "More detail", "value": page["body"].strip()},
    }


def as_markdown():
    """All the pages as one readable document (crescopus_pages_v1.md)."""
    import re

    def md(html):
        html = re.sub(r"<ol>(.*?)</ol>", lambda m: re.sub(r"<li>", "<li>1. ", m[1]), html, flags=re.S)
        for pattern, new in ((r"<li>(?!1\. )", "- "), (r"<li>", ""), (r"<h3>", "\n### "), (r"</h3>", "\n"),
                             (r"<p>", "\n"), (r"</?(ul|ol)>\n?", "\n"), (r"</?strong>", "**"), (r"</?em>", "*"),
                             (r'<a href="[^"]*">|</a>|</li>|</p>', "")):
            html = re.sub(pattern, new, html)
        return re.sub(r"\n{3,}", "\n\n", html).strip()

    parts = [f"# Crescopus guide: version 2 draft pages\n\nWritten from a builder's point of view. "
             f"Built from crescopus_pages_v1.py; edit that file, not this one.\n\n"
             f"{len(PAGES)} pages. Pages tagged `start` appear first in the guide."]
    for n, page in enumerate(PAGES, 1):
        text = (f"## {n}. {page['title']}\n\n`{page['key']}`  |  tags: {', '.join(page['tags'])}\n\n"
                f"**In short:** {page['summary']}\n\n{md(page['body'])}")
        if page["disclaimer"]:
            text += f"\n\n*Notice shown with this page: {page['disclaimer']}*"
        parts.append(text)
    return "\n\n---\n\n".join(parts) + "\n"


if __name__ == "__main__":
    from pathlib import Path
    Path(__file__).with_suffix(".md").write_text(as_markdown(), encoding="utf-8")
