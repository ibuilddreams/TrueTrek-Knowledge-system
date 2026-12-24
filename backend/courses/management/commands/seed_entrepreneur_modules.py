"""Add modules 4–8 to the first thirty Entrepreneur Pathway courses.

The first three modules of ENT-101 through ENT-114, ENT-201 through
ENT-214, and ENT-301 through ENT-302 are already in the catalog. This
command leaves those rows alone and writes the five modules that bring
each of those courses to eight. Every new module carries three lessons,
one quiz and one assignment, in the same shape as the modules already
on the course.

Safe to re-run: modules, lessons, quizzes and assignments are matched by
title, so a second run updates the copy and does not create duplicates.
It does not read or change seeddata.py.

    python manage.py seed_entrepreneur_modules
"""

from datetime import timedelta

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from assignments.models import Assignment
from common.models import Status
from common.ordering import get_next_order
from courses.models import Course, CourseInstructor
from lessons.models import Lesson
from modules.models import Module
from quizzes.models import Choice
from quizzes.models import Question as QuizQuestion
from quizzes.models import Quiz


def lesson(title, description, body):
    return {
        "title": title,
        "description": description,
        "minutes": 9,
        "body": body.strip(),
    }


def question(text, choices, answer):
    return {"text": text, "choices": choices, "answer": answer}


def quiz(number, topic, description, questions):
    return {
        "title": f"Module {number} — Knowledge Check: {topic}",
        "description": description,
        "passing_score": 70,
        "minutes": 10,
        "questions": questions,
    }


def assignment(number, title, items):
    lines = "\n".join(f"{index}. {item}" for index, item in enumerate(items, start=1))
    return {
        "title": f"Module {number} — {title}",
        "description": "Submit:\n" + lines,
        "total_marks": 150,
        "due_in_days": 14,
    }


def module(number, title, description, lessons, quiz_def, assignment_def):
    return {
        "order": number,
        "title": title,
        "description": description,
        "lessons": lessons,
        "quiz": quiz_def,
        "assignment": assignment_def,
    }


# Modules 4–8 only. Titles must stay distinct from the three modules each
# course already has, and from the generated placeholders "Foundations" and
# "Applied Practice".
COURSE_MODULES = {
    "ENT-101": [
        module(
            4,
            "Decisions Without a Map",
            "Choosing the next move when the information is incomplete.",
            [
                lesson(
                    "Most Decisions Are Reversible",
                    "Separating the choices you can undo from the ones you cannot.",
                    """
## The useful split

A founder makes dozens of choices a week. Treating every one as permanent
is how weeks disappear into research.

Most choices are reversible. A price, a landing page, a first offer, the
order of this week's work — you can change them after you see what
happens. A few are not. Signing a long lease, taking on debt you cannot
repay from the business, or giving away a large share of the company are
in that second group (ENT-108).

## How to tell them apart

Ask two questions before you spend more than an hour on a decision:

- If this is wrong, what does it cost to undo?
- How long until I know whether it was wrong?

If the cost is a few days and the answer arrives quickly, decide with
what you have and move. Save the slow deliberation for the choices that
are expensive to reverse.

## What waiting actually costs

Waiting feels careful. Often it is the comfortable work from Module 1:
planning instead of talking to a customer. A reversible decision made
this week teaches more than a perfect decision made next month, because
the market answers the version you actually shipped.

## A rule you can keep

Write the decision, the reason, and the date you will review it. If the
review date arrives and the choice was wrong, change it. The record is
what stops you defending a decision only because you already made it.
""",
                ),
                lesson(
                    "Deciding With What You Have",
                    "Using the evidence in front of you without pretending it is complete.",
                    """
## Incomplete is the normal case

You will rarely have the full picture. Customers contradict each other.
A competitor changes price. Your own numbers cover three weeks, not three
years. Waiting for certainty is waiting for a condition the job does not
offer.

## What counts as enough

Enough is not "I feel sure." Enough is:

- You know which customer the decision is for.
- You know what you expect to happen if you are right.
- You know what result would tell you that you were wrong.
- The downside of being wrong is one you can carry.

If those four are missing, the next step is not more planning. It is one
conversation, one small test, or one number you do not yet have
(ENT-102, ENT-105).

## Advice is not a decision

Ask people who have done the thing. Then decide yourself. Collecting
five opinions and adopting the last one you heard is not diligence. It
is handing the choice to whoever spoke most recently.

## Write the expectation down

Before you act, write one sentence: "If this works, I will see ___ within
___." After the period, compare. That habit turns a guess into something
you can learn from, which is the only reason to decide before you feel
ready.
""",
                ),
                lesson(
                    "A Decision Log",
                    "Keeping a short record so the same choice is not remade every month.",
                    """
## Why a log

Without a record, every hard week reopens last month's decision. You
argue with yourself, ask the same people again, and lose the days the
business needed for customers.

A decision log is a page, not a system. Date, the choice, why, what you
expected, and the review date. Five lines.

## What belongs in it

Put in the choices that will still matter in a month: who you are
selling to, what you charge, what you will not build, and any commitment
that spends money or reputation. Leave out the colour of a button.

## Reviewing it

On the review date, write what actually happened beside the expectation.
Three outcomes are useful:

- It worked, and you now know something you did not.
- It failed, and you know what to change.
- You never checked, which means the decision was a mood.

The third is the one to catch. A decision nobody revisits was never a
decision. It was a hope with a date on it.

## Using it when you are tired

The log is for the week when rejection is loud (Module 2). Read what you
already decided and why. Change it only if the evidence changed, not
because the week felt bad.
""",
                ),
            ],
            quiz(
                4,
                "Decisions",
                "Four questions on reversible choices, enough evidence and the decision log.",
                [
                    question(
                        "Which choice should get the slow deliberation?",
                        [
                            "The colour of a landing-page button",
                            "The order of this week's customer calls",
                            "A long lease or a large share of the company",
                            "The subject line of one email",
                        ],
                        2,
                    ),
                    question(
                        "What makes evidence enough for a reversible decision?",
                        [
                            "You feel completely sure",
                            "You know the customer, the expected result, what would prove you wrong, and a downside you can carry",
                            "Five people gave an opinion",
                            "A competitor has already done it",
                        ],
                        1,
                    ),
                    question(
                        "What should you write before you act?",
                        [
                            "A full business plan",
                            "One sentence saying what you expect to see, and by when",
                            "A list of everyone who disagreed",
                            "The logo brief",
                        ],
                        1,
                    ),
                    question(
                        "What does a decision log stop you doing?",
                        [
                            "Talking to customers",
                            "Changing a choice after the evidence changes",
                            "Reopening last month's choice only because the week felt bad",
                            "Asking anyone for advice",
                        ],
                        2,
                    ),
                ],
            ),
            assignment(
                4,
                "Decide and Record",
                [
                    "Three decisions you are currently delaying, marked reversible or hard to reverse.",
                    "For one reversible decision, the four tests of enough evidence, and the choice you made.",
                    "The one-sentence expectation, with the date you will check it.",
                    "One decision you took advice on, and the sentence that shows the choice stayed yours.",
                    "A decision log with at least four entries: date, choice, reason, expectation, review date.",
                    "One past choice you reopened without new evidence, and what that cost in days.",
                    "The review note for one older decision: what you expected, and what happened.",
                ],
            ),
        ),
        module(
            5,
            "Saying No",
            "Protecting the work that matters by declining the rest.",
            [
                lesson(
                    "Every Yes Spends the Same Hours",
                    "Seeing a new opportunity as a trade, not a bonus.",
                    """
## The hidden price

An opportunity that looks free still costs the hours you would have
spent on the customer, the product, or getting paid. Those hours do not
come back (ENT-104).

Founders early on say yes because saying no feels like closing a door.
The door that actually closes is the one on the work you already chose.

## Three kinds of yes

- **A yes that serves the vision** from Module 3. Keep it.
- **A yes that is interesting** and unrelated. This is the expensive one.
- **A yes that is really fear** of disappointing someone. Name it.

If you cannot say which of the three a request is, you are not ready to
agree.

## The sentence

"Not this month" is a complete answer. You do not owe a long apology for
protecting the work you already committed to. A short no, given quickly,
wastes less of everyone's time than a slow maybe.

## Practice on small things

Decline one low-value request this week and notice what you did with the
hour. That is the evidence that saying no is a business skill, not a
personality trait.
""",
                ),
                lesson(
                    "What the Vision Filters Out",
                    "Using the vision from Module 3 as the test for a new request.",
                    """
## A filter, used

Module 3 said a vision is specific enough to tell you what to say no to.
This is where that sentence earns its place.

Take the request and ask: does this move the one-to-two-year destination,
or does it only make this week feel busy? Busy is not the same as closer.

## Attractive and still wrong

The dangerous requests are the ones you could do well. A favour for a
friend, a second product, a partnership that flatters you. Skill is not
the test. Fit is.

Write the request in one line. Write the current destination in one line.
If the first line does not serve the second, decline it or park it with a
date.

## Telling people

You can be direct without being cold:

- Say what you are focused on.
- Say you cannot take this on properly.
- Offer a later date only if you mean it.

A false "maybe later" becomes a second job: remembering to refuse again.

## Keep a no list

Beside the decision log, keep a short list of things you declined and
why. When the same request returns, you do not start the argument again.
""",
                ),
                lesson(
                    "Protecting the Week",
                    "Building the no into the calendar before the requests arrive.",
                    """
## Decide before you are asked

The easiest no is the one you made on Sunday. If the week's customer
hours, making hours and admin hours are already placed, a new request has
to displace something named. That is a clearer conversation than "I'll
see if I have time."

## A simple placement

- Customer conversations or delivery first.
- Making or improving the thing second.
- Admin in a short block, not scattered through the day.
- Everything else waits for a gap, and most weeks have no gap.

## When the request is from someone you owe

Family, a coach, a former teammate. Gratitude is real. It still does not
create hours. Offer a specific smaller help if you can, or a clear no.
Doing the work badly because you could not refuse helps nobody.

## Check at the end of the week

Count the hours that went to unplanned yeses. If that number is large,
the week was run by other people's priorities. Next week's no list starts
there.
""",
                ),
            ],
            quiz(
                5,
                "Saying No",
                "Four questions on the cost of a yes, the vision filter and the weekly no.",
                [
                    question(
                        "What does an apparently free opportunity still spend?",
                        [
                            "Only money",
                            "The hours you would have spent on the customer, the product, or getting paid",
                            "Your competitor's time",
                            "Nothing, if you enjoy it",
                        ],
                        1,
                    ),
                    question(
                        "What is the test for an attractive request?",
                        [
                            "Whether you could do it well",
                            "Whether it fits the destination you already chose",
                            "Whether the person asking is senior",
                            "Whether it can be done this weekend",
                        ],
                        1,
                    ),
                    question(
                        "Why is a false 'maybe later' costly?",
                        [
                            "It is rude",
                            "You have to refuse the same request a second time",
                            "It changes the price",
                            "It always becomes a contract",
                        ],
                        1,
                    ),
                    question(
                        "What should a new request have to do if the week is already placed?",
                        [
                            "Wait until you feel less busy",
                            "Displace something you have already named",
                            "Be accepted if it takes under an hour",
                            "Be forwarded to someone else automatically",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                "Practise the No",
                [
                    "Five recent yeses, each marked as serving the vision, interesting but unrelated, or fear of disappointing someone.",
                    "One request you declined this week, with the short sentence you used.",
                    "Your one-to-two-year destination in one line, and three requests tested against it.",
                    "One attractive request you declined because skill was not the same as fit.",
                    "A no list with at least three items and the reason for each.",
                    "Next week's hours placed into customer work, making, and admin, before any new request.",
                    "The hours last week that went to unplanned yeses, and what you will refuse next time.",
                ],
            ),
        ),
        module(
            6,
            "The Operating Week",
            "A repeatable week, so the business does not depend on mood.",
            [
                lesson(
                    "Three Kinds of Work",
                    "Sorting the week into selling, making, and admin.",
                    """
## The three jobs, again

Module 1 named the real jobs: make something people want, tell enough of
them it exists, and do not run out of money. A week that ignores any one
of those is incomplete, however full it felt.

## A usable split

- **Selling:** conversations, follow-ups, offers, asking for the payment.
- **Making:** the work the customer actually receives.
- **Admin:** invoices, records, the messages that keep promises.

Most founders overweight the one they enjoy and call the others "later."
Later is how a business becomes a hobby.

## Put numbers on it

You do not need a perfect ratio. You need a minimum. For example: five
customer conversations, the delivery you already promised, and one admin
block. If a week misses a minimum, that is the first thing next week
repairs.

## Do not hide inside one kind

A week of only making feels productive and sells nothing. A week of only
talking, with nothing delivered, spends trust. The split is the check.
""",
                ),
                lesson(
                    "The Monday Choice",
                    "Picking the few outcomes that would make the week count.",
                    """
## Not a task list

A list of twenty tasks guarantees a busy week and an unclear one. Choose
three outcomes:

- One customer outcome: a conversation, a delivery, a payment.
- One making outcome: the smallest finished piece.
- One admin outcome that is already late or legally required.

Everything else is optional until those three have moved.

## Write them where you will see them

The outcomes go at the top of the week, not in your head. Each morning,
ask which of the three today's first hour serves. If the answer is none,
the first hour is comfortable work.

## When the week breaks

Illness, a family demand, a customer emergency. The three outcomes can
shrink. They should not vanish into a pile of replacements. Rewrite the
three on the day the week breaks, so the remaining days still have a
point.

## Friday

Mark each outcome done, partly done, or not started. Partly done needs a
reason. Not started needs a decision: drop it, or make it first on
Monday. Carrying it silently into next week is how lists grow and
nothing finishes.
""",
                ),
                lesson(
                    "Closing the Week",
                    "A short review that sets up Monday without becoming a second job.",
                    """
## Twenty minutes

The review is short on purpose. If it takes an evening, you will skip it,
and the next week starts from memory.

## Four questions

- What did a customer do, pay, or refuse?
- What did I finish that someone could receive?
- What admin is now late?
- What will I not carry into next week?

The last question matters as much as the first. A week that ends by
dropping nothing is a week that planned badly.

## Numbers worth keeping

Keep only the numbers that change a decision: conversations held,
offers made, money received, and promises delivered. A dashboard of
twelve figures is another form of comfortable work.

## The point

The operating week is how resilience from Module 2 becomes practical.
The long middle is survived by weeks that still contain the three jobs,
not by waiting to feel motivated again.
""",
                ),
            ],
            quiz(
                6,
                "The Operating Week",
                "Four questions on the three kinds of work, Monday outcomes and the Friday review.",
                [
                    question(
                        "Which three kinds of work does a complete week contain?",
                        [
                            "Branding, networking, and reading",
                            "Selling, making, and admin",
                            "Planning, hiring, and fundraising",
                            "Posting, designing, and researching tools",
                        ],
                        1,
                    ),
                    question(
                        "What should Monday choose?",
                        [
                            "As many tasks as will fit",
                            "Three outcomes: one customer, one making, and one admin",
                            "Only the work you enjoy",
                            "A new product idea",
                        ],
                        1,
                    ),
                    question(
                        "What should happen to an outcome that was not started?",
                        [
                            "Carry it silently into next week",
                            "Drop it, or make it first on Monday",
                            "Add two more outcomes beside it",
                            "Ignore it if the week felt busy",
                        ],
                        1,
                    ),
                    question(
                        "Which numbers are worth keeping?",
                        [
                            "Every figure a dashboard can show",
                            "Only the figures that change a decision, such as conversations, payments and deliveries",
                            "Follower counts",
                            "Hours spent reading about business",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                "Run One Operating Week",
                [
                    "Last week sorted into selling, making, and admin, with the hours for each.",
                    "The minimums you will hold this week for conversations, delivery, and admin.",
                    "This week's three outcomes, written before Monday starts.",
                    "One morning where the first hour served one of those outcomes, and what you did.",
                    "Friday's mark for each outcome: done, partly done, or not started, with the reason.",
                    "The four review questions answered in a few lines.",
                    "One item you decided not to carry into the next week.",
                    "The four numbers you will keep, with this week's figures.",
                ],
            ),
        ),
        module(
            7,
            "Help Without Surrender",
            "Using other people without handing them the business.",
            [
                lesson(
                    "Who Is Worth Asking",
                    "Choosing advisers by what they have done, not by how confident they sound.",
                    """
## Not every opinion is help

People will advise you freely. Confidence is not evidence. Prefer someone
who has sold something, delivered it, and been paid, over someone who
has only commented on businesses.

## What to ask them

Ask about the decision in front of you, not "what would you do with my
life." A useful question is specific: "I charge this, and three people
said it was high. What did you do the first time a customer said that?"

## What to ignore

Ignore advice that skips your customer. "You should raise money," "you
need an app," "post every day" — none of those sentences names the person
who pays you. Advice that cannot survive contact with your actual
customer is entertainment.

## One person who tells the truth

Module 1 asked for one person you can tell the truth to. That person is
not necessarily an adviser. They are the one who will say the week was
thin when you are describing it as busy. Keep that relationship separate
from people who are selling you something.
""",
                ),
                lesson(
                    "Keeping the Decision",
                    "Taking help without letting the last conversation become the plan.",
                    """
## Help ends where the choice begins

A mentor, a parent, a former coach can widen what you see. They do not
live with the result. The decision stays yours, including the decision to
ignore advice that does not fit.

## A way to receive it

- Write the advice in one line.
- Write what you will do.
- If those two differ, write why.

That third line is what stops you nodding in the meeting and drifting
afterwards.

## Conflicting advice

Two good people will disagree. Do not average them. Go back to the
customer and the decision log. The question is which advice produces a
test you can run this week, not which adviser is more impressive.

## Paying for help

A paid expert is sometimes worth it: tax, a contract, a skill you cannot
yet perform. Pay for a defined piece of work. Do not pay someone to
become the person who decides what the business is. That role is not for
sale.
""",
                ),
                lesson(
                    "Small Help, Clearly Bounded",
                    "Borrowing a skill for a task without creating a vague partnership.",
                    """
## Borrow a task, not the business

A friend who can design a one-page offer, a relative who can check an
invoice, a classmate who can sit in on a practice conversation. Each of
those is a task with an end.

## Say the boundary out loud

- What they will do.
- What they will not decide.
- When the help ends.
- Whether any money is involved.

Unspoken expectations are how a favour becomes a dispute. Write the four
lines, even if the person is family.

## Do not collect helpers

Five people half-involved feels like a team and behaves like a delay.
One person, one task, one finish date. If the task repeats every week,
that is a different decision, and it belongs with cost and capacity
(ENT-109), not with a favour.

## Thank them and close it

When the task is done, say so. Leaving help open-ended invites the other
person to keep steering. Closing it cleanly is part of ownership.
""",
                ),
            ],
            quiz(
                7,
                "Help Without Surrender",
                "Four questions on choosing advice, keeping the decision and bounding a favour.",
                [
                    question(
                        "Whose advice is worth preferring?",
                        [
                            "Whoever sounds most confident",
                            "Someone who has sold, delivered, and been paid",
                            "Whoever replies first",
                            "Whoever suggests raising money",
                        ],
                        1,
                    ),
                    question(
                        "What should you write after receiving advice?",
                        [
                            "Only the advice",
                            "The advice, what you will do, and why if those differ",
                            "A thank-you and nothing else",
                            "The adviser's full biography",
                        ],
                        1,
                    ),
                    question(
                        "What do you do when two good advisers disagree?",
                        [
                            "Average their suggestions",
                            "Follow the more impressive one",
                            "Go back to the customer and run a test this week",
                            "Wait until they agree",
                        ],
                        2,
                    ),
                    question(
                        "What belongs in the boundary for a favour?",
                        [
                            "Only a thank-you",
                            "What they will do, what they will not decide, when it ends, and whether money is involved",
                            "A promise that they can steer the business",
                            "An open-ended invitation to help whenever they like",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                "Ask, Decide, Bound",
                [
                    "Two people you asked for help, and why each has or has not done the thing you asked about.",
                    "The specific question you asked, not a general request for life advice.",
                    "One piece of advice you ignored because it did not name your customer, and why.",
                    "The advice in one line, what you did, and why if those differed.",
                    "One case of conflicting advice, and the customer test you used instead of averaging.",
                    "One bounded favour: the task, what they will not decide, the end date, and whether money is involved.",
                    "The sentence you used to close that help when the task was finished.",
                ],
            ),
        ),
        module(
            8,
            "The First-Year Review",
            "Looking back honestly, and choosing what the next year is for.",
            [
                lesson(
                    "What the Year Actually Contained",
                    "Counting the work that happened, not the work you meant to do.",
                    """
## Start with facts

A year review that begins with how it felt will rewrite the year. Start
with what happened:

- How many customer conversations.
- What you sold, and what you failed to sell.
- What you delivered.
- Money in, money out.
- What you said you would stop doing, and whether you stopped.

## Separate effort from result

A hard year can still have taught you nothing if the effort went into
comfortable work. A quiet year can have been useful if you talked to
customers and changed the offer. The question is not "did I try." The
question is "what is different because I did."

## Name the avoided work

Every founder has a task they postponed all year: the price conversation,
the follow-up, the decision to drop an offer. Write it down. The next
year starts there, not with a new idea.

## No speech

This review is for you and, if you choose, the one person who hears the
truth. It is not a post. Performing the review for an audience turns it
back into the image of founding rather than the job.
""",
                ),
                lesson(
                    "What to Keep, Stop, and Change",
                    "Turning the year's facts into three decisions.",
                    """
## Three piles

- **Keep:** what produced a customer, a delivery, or a lesson you used.
- **Stop:** what consumed hours and changed nothing.
- **Change:** what almost worked, and the one alteration worth testing.

If a pile is empty, the review was too kind.

## One change at a time

The temptation after a review is to rebuild everything. That is a new
form of starting over (ENT-113 covers the pivot; this is smaller). Pick
one change for the next quarter. Leave the rest until that change has
had a fair test.

## Stopping is a result

Dropping an offer, a channel, or a weekly habit is progress if the year
showed it does not serve the customer. Quitting the whole attempt is a
different decision, and it deserves the same honesty, not a dramatic
announcement (ENT-103).

## Write the next quarter

Not a five-year plan. The next quarter: who the customer is, what you
will offer, the weekly minimums, and the date you will review again.
""",
                ),
                lesson(
                    "Carrying the Mentality Forward",
                    "Keeping ownership, resilience and vision as practices rather than slogans.",
                    """
## The three modules, as habits

- **Ownership:** the morning question — what would most change this if
  done this week?
- **Resilience:** the leading indicators, and the review date written
  before the hard stretch.
- **Vision:** the filter that tells you what to refuse.

If those three are not on the calendar, the course stayed a set of ideas.

## Identity stays separate

A year in, the business will try to become your name for yourself. Keep
the separation from Module 2. The year can have gone badly without you
being the failure. The year can have gone well without you being
finished.

## The next course is not an escape

Idea validation, risk, time, and the rest of this pathway are useful
when they serve the customer you now understand better. They are not a
reason to pause the conversations. Take the next skill back into the
same week.

## Begin again on Monday

The review ends with the next week's three outcomes. A mentality that
does not change Monday was a reading exercise.
""",
                ),
            ],
            quiz(
                8,
                "The First Year",
                "Four questions on reviewing facts, choosing what to stop, and carrying the habits forward.",
                [
                    question(
                        "Where should a year review start?",
                        [
                            "With how the year felt",
                            "With what happened: conversations, sales, delivery, and money",
                            "With a new idea for next year",
                            "With what other founders posted",
                        ],
                        1,
                    ),
                    question(
                        "What are the three piles?",
                        [
                            "Keep, stop, and change",
                            "Hire, raise, and scale",
                            "Brand, website, and plan",
                            "Hope, wait, and announce",
                        ],
                        0,
                    ),
                    question(
                        "How many changes should the next quarter take on?",
                        [
                            "As many as the review produced",
                            "One, until it has had a fair test",
                            "None, because review is only reflection",
                            "A complete rebuild",
                        ],
                        1,
                    ),
                    question(
                        "What should the review end with?",
                        [
                            "A public post",
                            "The next week's three outcomes",
                            "A new logo",
                            "A promise to feel more motivated",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                "Review the Year and Set Monday",
                [
                    "The year's facts: conversations, sales, failed sales, deliveries, money in, and money out.",
                    "One result that changed because of the work, separate from how hard the year felt.",
                    "The task you postponed all year.",
                    "Three short piles: keep, stop, and change, with at least one item in each.",
                    "The one change for the next quarter, and the date you will test it.",
                    "The next quarter in five lines: customer, offer, weekly minimums, and review date.",
                    "Where ownership, resilience, and the vision filter will sit on next week's calendar.",
                    "Next Monday's three outcomes.",
                ],
            ),
        ),
    ],
    "ENT-102": [
        module(
            4,
            "From Problem to Offer",
            "Turning a problem you have tested into something a person can buy.",
            [
                lesson(
                    "A Problem Is Not Yet an Offer",
                    "The gap between 'people have this difficulty' and 'someone can pay for this'.",
                    """
## What you have after validation

Modules 1 to 3 leave you with evidence: a problem, some conversations,
and a rough sense of whether money could work. That is not yet an offer.
An offer names who it is for, what they receive, what it costs, and how
they get it.

## The missing sentences

Write these before you build anything else:

- This is for ___, who currently ___.
- They receive ___.
- It costs ___, paid ___.
- They get it by ___.

If any blank is a slogan, the offer is not ready. "Busy professionals"
is not a who. "They save time" is not a what.

## Start smaller than the business

The first offer can be a manual version of the eventual product
(ENT-105). A person paying for a done-for-you version tells you more
than a polished description of a future app.

## One offer

Two offers at once split the conversations. Finish one sentence a
customer can accept or refuse.
""",
                ),
                lesson(
                    "Pricing the First Offer",
                    "Choosing a price you can say out loud, and learning from the answer.",
                    """
## A price is part of the offer

An offer without a price is a conversation that never reaches a
decision. The first price will be imperfect. It still has to exist.

## Where to start

Look at what the customer pays now to cope with the problem: money,
hours, or a clumsy substitute. Your price has to make sense beside that
cost, not beside what you wish the business were worth.

## Say it early

Put the price in the same conversation as the offer. Watching the face
after "and it costs" is data. Hiding the price until the end trains you
to avoid the only question that matters.

## Change it with a reason

If three people who match the customer refuse on price, do not
immediately discount. Ask what they expected, and what they pay now.
Change the offer, the customer, or the price — and write down which one
you changed and why.
""",
                ),
                lesson(
                    "Making the Offer Easy to Accept",
                    "Removing the friction that stops a willing customer from saying yes.",
                    """
## Yes needs a next step

A customer who says "interesting" has not bought. The offer needs a
clear next step: pay this way, start on this date, receive this.

## Remove one obstacle

Common obstacles:

- They do not know what happens after they pay.
- The payment method is awkward.
- The start date is vague.
- You asked them to decide too many options at once.

Fix one obstacle, then offer again. Do not redesign the whole business
because the first yes was clumsy.

## Keep the promise small

Promise only what the first delivery can do. A narrow promise kept is
how the second sale happens. A wide promise missed is how the idea dies
with a refund.

## Record the refusals

A no on a clear offer is validation continuing. Write the reason. Ten
clear offers teach more than thirty vague conversations.
""",
                ),
            ],
            quiz(
                4,
                "The First Offer",
                "Four questions on turning a validated problem into a priced offer.",
                [
                    question(
                        "What does an offer have to name?",
                        [
                            "Only the idea",
                            "Who it is for, what they receive, what it costs, and how they get it",
                            "The five-year vision",
                            "The logo and the website",
                        ],
                        1,
                    ),
                    question(
                        "What should the first price sit beside?",
                        [
                            "What you wish the business were worth",
                            "What the customer pays now to cope with the problem",
                            "The highest price a competitor advertises",
                            "Zero, until the product is perfect",
                        ],
                        1,
                    ),
                    question(
                        "When should the price be said?",
                        [
                            "Only after they say they love the idea",
                            "In the same conversation as the offer",
                            "After the product is fully built",
                            "Never, until they ask three times",
                        ],
                        1,
                    ),
                    question(
                        "What has a customer done if they only say the idea is interesting?",
                        [
                            "Bought it",
                            "Not yet taken the next step",
                            "Validated the price",
                            "Agreed to a partnership",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                "Write and Make One Offer",
                [
                    "The four offer sentences, with no slogan in the blanks.",
                    "The first price, and what the customer pays now to cope with the problem.",
                    "One conversation where you said the price in the same breath as the offer, and what they answered.",
                    "If price was refused, whether you changed the offer, the customer, or the price, and why.",
                    "The next step a willing customer takes after yes.",
                    "One obstacle you removed, and the offer you made again.",
                    "The narrow promise the first delivery can actually keep.",
                    "Three refusals of the clear offer, with the reason for each.",
                ],
            ),
        ),
        module(
            5,
            "When to Drop an Idea",
            "Stopping a search that the evidence has already answered.",
            [
                lesson(
                    "Kill Criteria, Written Early",
                    "Deciding in advance what result would end this idea.",
                    """
## Decide before you are tired

If you wait until you are exhausted to ask "should I stop?", the answer
will be about your mood. Write the kill criteria while you still want
the idea to work.

## Examples that can be checked

- Fewer than three of twenty target customers describe the problem
  without being led.
- Nobody who matches the customer will pay the first price.
- The cost to deliver is higher than the price, and no simpler version
  fixes that.

Criteria have to be observable. "If it does not feel right" is not a
criterion.

## A date

Attach a date or a conversation count. An idea with no review point
cannot be dropped. It can only fade, which wastes the months in between
(ENT-103).

## Stopping is a result

Dropping an idea that failed its own test is validation doing its job.
The next search starts with a cleaner question, not with a story about
persistence.
""",
                ),
                lesson(
                    "Sunk Cost Is Not Evidence",
                    "Separating hours already spent from reasons to continue.",
                    """
## The hours are gone

Time already spent cannot be recovered by spending more. The only
question is whether the next conversation is likely to teach you
something the last ten did not.

## Signs you are defending the past

- You add features nobody asked for, to justify the build.
- You change the customer after every refusal, so the idea can never fail.
- You say "I have come too far" as if distance were a result.

## What would change your mind

Write the evidence that would make you continue. If you cannot name it,
you are continuing from attachment. Attachment is understandable. It is
not a market.

## Tell one person the criteria

Tell the person who hears the truth what would make you stop. Saying it
aloud makes the later decision harder to dodge.
""",
                ),
                lesson(
                    "Closing the Search Cleanly",
                    "Ending an idea without pretending the work was wasted.",
                    """
## Write what you learned

Even a dropped idea leaves assets: who the customer was not, what they
pay now, which words they used, which channel reached them. Keep that
page. The next idea should not repeat the same blind conversation.

## Tell the people involved

If anyone paid, deliver or refund. If anyone gave time, say the search
has stopped. Silence spends trust you will need later.

## Do not announce a reinvention

You do not owe the internet a new identity. Close the idea, take a
short pause if you need one, and start the next search from the problem
list, not from a rebrand.

## The next idea is not owed success

A dropped idea does not mean the following one deserves to live. It
gets the same criteria, the same conversation count, and the same
willingness to stop.
""",
                ),
            ],
            quiz(
                5,
                "Dropping an Idea",
                "Four questions on kill criteria, sunk cost and closing a search.",
                [
                    question(
                        "When should kill criteria be written?",
                        [
                            "After you are exhausted",
                            "While you still want the idea to work",
                            "Only after the product launches",
                            "Never, because persistence is the point",
                        ],
                        1,
                    ),
                    question(
                        "Which is a usable kill criterion?",
                        [
                            "If it does not feel right",
                            "Nobody who matches the customer will pay the first price",
                            "If a friend is unimpressed",
                            "If the work is hard",
                        ],
                        1,
                    ),
                    question(
                        "Why are hours already spent a poor reason to continue?",
                        [
                            "Hard work never matters",
                            "Those hours cannot be recovered by spending more; only the next evidence counts",
                            "Ideas should be dropped after one week",
                            "Customers dislike effort",
                        ],
                        1,
                    ),
                    question(
                        "What should a dropped idea leave behind?",
                        [
                            "Nothing, because it failed",
                            "A page of what you learned about the customer, the price and the channel",
                            "A public announcement of a new identity",
                            "A promise that the next idea will succeed",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                "Set the Stop Point",
                [
                    "Three kill criteria for your current idea, each one observable.",
                    "The conversation count or date when you will review them.",
                    "One way you have defended hours already spent, and the evidence that should have counted instead.",
                    "The evidence that would make you continue, written as something a customer does.",
                    "The person you told the criteria to, and when.",
                    "If you dropped an idea, the learning page: who it was not for, what they pay now, and their words.",
                    "Who you told that the search had stopped, and whether anyone was owed a delivery or a refund.",
                ],
            ),
        ),
        module(
            6,
            "Conversations That Stay Honest",
            "Talking about the idea without turning the talk into a pitch.",
            [
                lesson(
                    "Ask About Their Present",
                    "Keeping the conversation on what the customer already does.",
                    """
## The pitch closes the useful part

Once you describe your idea, most people become polite. Politeness is
not evidence. Keep the first part of the conversation on their present:
what they did the last time the problem appeared, what they tried, and
what it cost.

## Questions that stay honest

- When did this last happen?
- What did you do?
- What was annoying about that?
- What have you already paid, in money or time?

Avoid "would you use" and "do you like". Those invite a guess about a
future they have not lived.

## Notice the words they use

Write their words, not your category. If they say "I chase people for
replies" and you write "workflow inefficiency", you have already started
selling your language instead of hearing theirs.

## Stop before you rescue them

If they struggle to describe the problem, do not finish the sentence
with your idea. A problem they cannot describe is weak evidence, and
rescuing it hides that.
""",
                ),
                lesson(
                    "When to Show the Offer",
                    "Separating the learning conversation from the buying conversation.",
                    """
## Two different talks

A learning conversation asks about their present. A buying conversation
makes the offer. Mixing them produces neither honest learning nor a
clean yes or no.

## Earn the switch

Show the offer when you can say, in their words, the problem and the
current workaround. Then: "I am trying a small version of this. It
costs ___. Would you want it?"

## Do not defend the first reaction

If they refuse, ask what they would have needed. Do not explain why
they are wrong. Explanation is the pitch returning.

## Count the two separately

A week of learning conversations and a week of offers are different
work. Log them apart so a pile of pleasant chats cannot pretend to be
demand.
""",
                ),
                lesson(
                    "People Who Are Not the Customer",
                    "Using friends and family without mistaking their support for demand.",
                    """
## Support is not a purchase

People who care about you will encourage the idea. That encouragement
is kindness. It is not evidence that a stranger will pay.

## What friends can still do

They can introduce you to someone who has the problem. They can sit
through a practice conversation. They can tell you when your sentence
is unclear. Ask for those tasks, not for a verdict on the business.

## Family money

If family offers to buy out of support, record it separately. A gift
does not validate the offer. The next conversation still has to be with
someone who has the problem and no reason to protect your feelings.

## Keep the list clean

Mark every conversation: target customer, introducer, or supporter.
Only the first group counts toward the evidence.
""",
                ),
            ],
            quiz(
                6,
                "Honest Conversations",
                "Four questions on asking about the present, showing the offer, and not counting support as demand.",
                [
                    question(
                        "What should the first part of a learning conversation stay on?",
                        [
                            "Your idea and why it is different",
                            "What the person already does when the problem appears",
                            "Whether they like the logo",
                            "Whether they would use it someday",
                        ],
                        1,
                    ),
                    question(
                        "Why write the customer's own words?",
                        [
                            "So the notes look longer",
                            "So you do not replace their description with your sales language",
                            "So you can quote them publicly",
                            "So you avoid asking a price",
                        ],
                        1,
                    ),
                    question(
                        "When do you switch to the offer?",
                        [
                            "At the start, so you do not waste time",
                            "When you can restate their problem and workaround in their words",
                            "Only after the product is finished",
                            "Whenever they seem friendly",
                        ],
                        1,
                    ),
                    question(
                        "How should a friend's encouragement be counted?",
                        [
                            "As a sale",
                            "As support, not as demand",
                            "As proof the price is right",
                            "As a reason to stop interviewing customers",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                "Hold Both Kinds of Conversation",
                [
                    "Five learning conversations, with the last time the problem happened and what they did.",
                    "Their words for the problem, written beside your earlier category for it.",
                    "One conversation where you did not rescue a vague answer, and what that told you.",
                    "Three buying conversations, each showing the offer and the price.",
                    "One refusal, and what they said they would have needed.",
                    "Learning conversations and offers logged separately for one week.",
                    "Every conversation marked as target customer, introducer, or supporter.",
                    "One introduction a friend made, and the target-customer conversation that followed.",
                ],
            ),
        ),
        module(
            7,
            "A Record You Can Use",
            "Keeping evidence in a form that changes the next decision.",
            [
                lesson(
                    "Notes Beat Memory",
                    "Writing the conversation down before the useful detail fades.",
                    """
## Memory edits

By evening, a conversation becomes a summary that agrees with what you
hoped. Write it within the hour: who, their words, what they do now,
what they pay, and whether they were offered anything.

## One page per conversation

Long notes do not get reread. One page, same headings every time. The
heading you skip is usually the one that would have changed your mind.

## Separate fact from interpretation

"They said they chase replies every Friday" is a fact. "They need my
app" is an interpretation. Keep them on different lines. Decisions
should be able to see the fact without your conclusion attached.

## If you did not write it, it did not happen

A conversation you cannot find in the notes cannot count toward a kill
criterion. That rule feels strict. It is what keeps the evidence honest.
""",
                ),
                lesson(
                    "Looking Across the Notes",
                    "Finding the pattern that one conversation cannot show.",
                    """
## After ten conversations

Read the pages together. Look for:

- The problem described in similar words by people who do not know each other.
- The workaround that keeps appearing.
- The price or cost they already carry.
- The people who turned out not to be the customer.

## Do not average away a sharp no

One clear refusal from the right customer can matter more than five
vague maybes. Write the refusal at the top, not in a footnote.

## A weekly synthesis

Once a week, write half a page: what repeated, what surprised you, and
what you will change in the next conversation or the offer. If nothing
changes, the notes are a diary, not research.

## Share the facts, not the hope

If you show the notes to someone, show the facts. Ask them what the
facts suggest. Do not ask them to share your excitement.
""",
                ),
                lesson(
                    "Letting the Record Change the Idea",
                    "Updating the offer when the notes disagree with the original sentence.",
                    """
## The first sentence will be wrong

Validation exists because the starting idea is a guess. The record is
allowed to change the customer, the problem, or the offer. Refusing to
change is how notes become decoration.

## Change one thing

If the notes say the customer is different, change the customer and
talk to the new group. Do not also change the price, the channel and
the name in the same week. You will not know what the next answers mean.

## Keep the old sentence

Strike it through. Do not delete it. The old sentence is how you see
whether you are learning or circling.

## When the record says stop

If the synthesis keeps repeating the kill criteria, the record has done
its job. Use Module 5. Do not collect ten more conversations to avoid
the conclusion already on the page.
""",
                ),
            ],
            quiz(
                7,
                "The Evidence Record",
                "Four questions on notes, synthesis and letting the record change the idea.",
                [
                    question(
                        "When should a conversation be written down?",
                        [
                            "At the end of the month",
                            "Within the hour, before memory edits it",
                            "Only if the person offered to buy",
                            "Only the encouraging conversations",
                        ],
                        1,
                    ),
                    question(
                        "What is the difference between a fact and an interpretation?",
                        [
                            "There is none",
                            "A fact is what they said or did; an interpretation is your conclusion",
                            "A fact is your idea; an interpretation is their refusal",
                            "Facts are only numbers",
                        ],
                        1,
                    ),
                    question(
                        "What should a weekly synthesis produce?",
                        [
                            "A longer diary",
                            "What repeated, what surprised you, and what you will change next",
                            "A public update",
                            "A new logo",
                        ],
                        1,
                    ),
                    question(
                        "How many parts of the idea should change at once?",
                        [
                            "All of them, so progress is faster",
                            "One, so the next answers still mean something",
                            "None, because the first sentence must be defended",
                            "Only the name",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                "Build the Record",
                [
                    "Ten conversation pages with the same headings, each written the same day.",
                    "One page where fact and interpretation are on separate lines.",
                    "A conversation you had not written down, and why it cannot count until it is recorded.",
                    "The half-page synthesis after reading the notes together.",
                    "One sharp refusal written at the top of the synthesis.",
                    "The change you made to the customer, the problem, or the offer, and the old sentence struck through.",
                    "Why you changed only one thing.",
                    "Whether the synthesis has reached a kill criterion, and the decision that follows.",
                ],
            ),
        ),
        module(
            8,
            "Choosing One and Starting",
            "Leaving the search and beginning the work the evidence supports.",
            [
                lesson(
                    "One Idea Gets the Next Month",
                    "Stopping the habit of keeping three ideas half alive.",
                    """
## Half alive is a way of not choosing

Three ideas in parallel feel safer. They also guarantee that none of
them gets the conversations, the offer, or the delivery. Choose one for
the next month.

## The choice uses the record

Pick the idea with the clearest customer, the problem they already
spend on, and an offer you can deliver without a year of building. Not
the idea you like describing most.

## Park the others in writing

Write the parked ideas down, with the reason they wait. Parking is not
abandoning forever. It is refusing to let them interrupt this month.

## Tell yourself the review date

At the end of the month, the same evidence rules apply. Choosing one
idea is not a vow to keep it if the kill criteria are met.
""",
                ),
                lesson(
                    "The First Delivery",
                    "Doing the work for the first customer before improving the system.",
                    """
## Delivery teaches what talk cannot

The first customer shows you the steps you forgot: the message, the
timing, the missing piece, the part they did not value. You cannot
learn that from another interview.

## Do it manually

Deliver by hand if that is faster. A manual delivery that works is a
better foundation than a system built for customers you do not have.

## Watch what they use

Ask what they actually used, not whether they were satisfied. Satisfaction
is polite. Use is evidence.

## Write the delivery steps

After the first one, list the steps in order. That list is the start of
a repeatable offer. Improving it comes after it exists.
""",
                ),
                lesson(
                    "From Validation to a Routine",
                    "Turning the search into the weekly work of a small business.",
                    """
## The search does not end

Even after you choose, you keep talking to customers. What changes is
the balance: fewer exploratory conversations, more offers and deliveries.

## A week after the choice

- Deliver what you sold.
- Make the next offer to the same kind of customer.
- Keep the record.
- Review the kill criteria on the date you set.

## Do not reopen the search every hard day

A refused offer is not a reason to pick up a parked idea. It is a reason
to read the notes and change one thing. Reopening the search is how a
month disappears.

## You are allowed to begin

Validation was never meant to become a permanent stage. When the record
supports one offer, starting is the next piece of evidence. The market
cannot answer an idea you are still only describing.
""",
                ),
            ],
            quiz(
                8,
                "Choosing and Starting",
                "Four questions on picking one idea, delivering by hand and not reopening the search.",
                [
                    question(
                        "Why is keeping three ideas half alive a problem?",
                        [
                            "Ideas must always be pursued together",
                            "None of them gets the conversations, the offer, or the delivery",
                            "Customers prefer more ideas",
                            "It makes the notes shorter",
                        ],
                        1,
                    ),
                    question(
                        "Which idea should get the next month?",
                        [
                            "The one you most enjoy describing",
                            "The one with the clearest customer, a problem they already spend on, and an offer you can deliver",
                            "The one a friend likes best",
                            "The one that needs the longest build",
                        ],
                        1,
                    ),
                    question(
                        "What should the first delivery teach you to ask?",
                        [
                            "Whether they were satisfied",
                            "What they actually used",
                            "Whether they will invest",
                            "Whether the logo worked",
                        ],
                        1,
                    ),
                    question(
                        "What is a refused offer a reason to do?",
                        [
                            "Reopen a parked idea the same day",
                            "Read the notes and change one thing",
                            "Stop talking to customers",
                            "Lower the price without asking why",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                "Choose One Idea and Deliver",
                [
                    "The one idea that gets the next month, and why the record supports it.",
                    "The parked ideas, with the reason each one waits.",
                    "The review date and the kill criteria that still apply.",
                    "The first delivery, done manually if needed, with the steps in order.",
                    "What the customer actually used, not only whether they said they were satisfied.",
                    "The next offer made to the same kind of customer.",
                    "One refused offer, and the single change you made from the notes.",
                    "This week's balance: exploratory conversations, offers, and deliveries.",
                ],
            ),
        ),
    ],
    "ENT-103": [
        module(
            4,
            "Risk You Can Afford",
            "Keeping the downside inside what you can survive.",
            [
                lesson(
                    "Name the Worst Realistic Loss",
                    "Writing the downside in money, time, and reputation before you take it.",
                    """
## Risk is a size, not a mood

Module 1 separated risk from recklessness. The practical question is
smaller: if this goes wrong in the ordinary way, what do you lose?

Write three lines: money, months, and who else is affected. If you
cannot write them, you are not ready to take the risk. You are hoping.

## Ordinary wrong, not disaster fiction

Use the realistic bad case. A first offer that nobody buys. A month of
evenings. A customer who is unhappy and tells two others. Do not only
imagine ruin, and do not only imagine success.

## Who else carries it

If a parent, a partner, or a teammate would absorb the loss, the risk is
not only yours. Say that out loud before you commit their money or their
name.

## Affordable means recoverable

A risk you can afford is one you can recover from and try again. A risk
that ends your ability to study, work, or pay rent is a different
decision, and it needs a smaller first step.
""",
                ),
                lesson(
                    "A Smaller First Step",
                    "Cutting the downside without abandoning the attempt.",
                    """
## Shrink the irreversible part

Keep the learning and reduce what you cannot undo. Sell a manual
version before buying equipment. Take one customer before signing a
lease. Test the price before printing a thousand units.

## Caps you can set

- A money cap for the first month.
- An hours cap that does not erase sleep, study, or the job that pays rent.
- A promise cap: do not sell more than you can deliver.

Write the caps where you will see them. A cap you remember only when
calm is not a cap.

## When the smaller step is enough

If the small version answers the question, do not enlarge it to feel
serious. Serious is surviving the answer. Scale is a later choice,
made with evidence (ENT-105).

## Tell the truth about the cap

If someone asks you to exceed the cap, the answer is no. Crossing it
because the week felt exciting is how an affordable risk becomes one
you cannot carry.
""",
                ),
                lesson(
                    "Personal Runway",
                    "Knowing how long you can continue if the business pays nothing.",
                    """
## Runway is personal first

Business runway is cash in the business. Personal runway is how many
weeks you can live, study, and keep obligations if the business pays
nothing. The second one decides whether you can think clearly.

## Count it plainly

Money you can use, divided by the weekly cost of living and the
obligations you will not drop. Do not count money that belongs to
someone else, and do not count hoped-for sales.

## Protect the floor

The floor is the spending that keeps life stable. Cutting the floor to
fund an untested offer is not commitment. It is moving the risk onto
food, rent, or someone else's patience.

## Review it monthly

Runway changes. A job, a cost, a family need. Recalculate once a month
and write the number. Decisions about price, hours, and whether to
continue should see that number.
""",
                ),
            ],
            quiz(
                4,
                "Affordable Risk",
                "Four questions on naming the downside, shrinking the first step and personal runway.",
                [
                    question(
                        "What should you write before taking a risk?",
                        [
                            "Only the hoped-for upside",
                            "The realistic loss in money, time, and who else is affected",
                            "A motivational sentence",
                            "The best-case revenue",
                        ],
                        1,
                    ),
                    question(
                        "What makes a risk affordable?",
                        [
                            "It feels exciting",
                            "You can recover from the ordinary bad case and try again",
                            "Someone else is impressed",
                            "The upside is very large",
                        ],
                        1,
                    ),
                    question(
                        "What is a useful cap on a first step?",
                        [
                            "Sell as much as possible immediately",
                            "A money cap, an hours cap, and a promise cap you can deliver",
                            "No cap, so the test is serious",
                            "A cap you remember only when calm",
                        ],
                        1,
                    ),
                    question(
                        "What should personal runway exclude?",
                        [
                            "The weekly cost of living",
                            "Money that belongs to someone else, and hoped-for sales",
                            "Obligations you will not drop",
                            "Money you can actually use",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                "Size the Risk",
                [
                    "The realistic downside of your current step, in money, months, and who else is affected.",
                    "Why that downside is or is not recoverable.",
                    "The smaller first step that still answers the question.",
                    "Your money cap, hours cap, and promise cap for this month.",
                    "One request that would have crossed a cap, and the no you gave or will give.",
                    "Personal runway in weeks, with the costs you counted and the money you excluded.",
                    "The floor spending you will not cut to fund an untested offer.",
                    "The date you will recalculate runway.",
                ],
            ),
        ),
        module(
            5,
            "Stopping Without Shame",
            "Ending an attempt because the evidence says so.",
            [
                lesson(
                    "Stopping Is a Decision",
                    "Treating the end of an attempt as a choice, not a collapse.",
                    """
## Fading is not stopping

Module 2 described failing fast as finding out early. Stopping is the
act that follows. Many attempts do not stop. They thin out until
nobody, including the founder, can say whether the thing is alive.

## A stop has a sentence

"I am stopping because ___ , which I said in advance would be the
signal." If you cannot fill the blank, you may be reacting to a bad
week rather than to the criteria.

## Tell the difference

- A bad week: energy is low, the criteria are not met.
- A stop: the criteria are met, even if you still wish it had worked.

Rest belongs to the first. A decision belongs to the second. Mixing
them produces either quitting from fatigue or continuing from guilt.

## Write the date

A stop without a date stays negotiable. Put the date on the decision
log and do not reopen it because a friend was encouraging.
""",
                ),
                lesson(
                    "Shame Is Not Information",
                    "Separating the feeling of failure from the facts of the attempt.",
                    """
## The feeling will be loud

Stopping can feel like a public verdict, especially if sport taught you
that losing is visible. The feeling is real. It is not evidence about
what to do next.

## What shame tries to do

It pushes you to hide the attempt, rewrite the story, or start
something new immediately so nobody sees the gap. Each of those skips
the learning the stop was supposed to buy.

## The facts to keep

What you tried, what customers did, what you spent, and what you would
test differently. Those facts belong to the next attempt. The shame
does not.

## One honest sentence

Practise saying: "That attempt did not work, and I stopped it." No
speech about destiny. The sentence gets easier, and it keeps your
account of yourself accurate.
""",
                ),
                lesson(
                    "What You Owe When You Stop",
                    "Closing promises so a stop does not become someone else's loss.",
                    """
## Customers first

If someone paid, finish the delivery or return the money. A stop that
leaves a customer carrying your unfinished promise is not a clean stop.

## People who helped

Tell anyone who introduced you, lent equipment, or spent time. Thank
them. Say the attempt has ended. Do not leave them recommending
something you no longer offer.

## Records

Keep the notes, the costs, and the criteria. Delete nothing in a burst
of embarrassment. The next attempt needs the record more than it needs
a fresh feeling of starting over.

## A pause is allowed

You do not have to begin the next idea the same week. A short pause
with the record kept is part of recovering. Disappearing without
closing promises is not a pause. It is an unfinished stop.
""",
                ),
            ],
            quiz(
                5,
                "Stopping",
                "Four questions on a clean stop, shame, and the promises a stop still owes.",
                [
                    question(
                        "What is the difference between a bad week and a stop?",
                        [
                            "There is none",
                            "A bad week is low energy; a stop is the criteria being met",
                            "A stop is always announced publicly",
                            "A bad week means the idea has failed",
                        ],
                        1,
                    ),
                    question(
                        "What does shame tend to push you to skip?",
                        [
                            "The feeling itself",
                            "The learning the stop was supposed to buy",
                            "The need to rest",
                            "The customer's payment",
                        ],
                        1,
                    ),
                    question(
                        "What do you owe a customer who already paid?",
                        [
                            "A new idea immediately",
                            "The delivery, or the money back",
                            "Silence until you feel better",
                            "A discount on an unrelated offer",
                        ],
                        1,
                    ),
                    question(
                        "Why keep the notes after a stop?",
                        [
                            "To prove you worked hard",
                            "Because the next attempt needs the record",
                            "Because deleting them is illegal",
                            "To post them",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                "Decide a Clean Stop",
                [
                    "The stop criteria written as a sentence you could say in advance.",
                    "One recent bad week, and whether the criteria were actually met.",
                    "The honest sentence: what you tried, and whether you stopped or faded.",
                    "The facts you would keep for a next attempt, separate from how stopping felt.",
                    "Any customer who paid, and whether delivery or a refund is owed.",
                    "The people who helped, and how you told them or will tell them.",
                    "Where the notes and costs are kept.",
                    "Whether you are taking a pause, and the date the pause ends.",
                ],
            ),
        ),
        module(
            6,
            "Telling the Truth",
            "Saying what happened to customers, family, and yourself.",
            [
                lesson(
                    "Customers Hear the Facts",
                    "Explaining a delay, a miss, or a stop without a performance.",
                    """
## Facts first

If a delivery will be late, say the date and what you will do. Do not
open with a long account of how hard you tried. The customer needs the
consequence for them.

## A usable message

- What happened, in one sentence.
- What it means for them.
- What you will do, and by when.
- What they can do if that is not acceptable.

## Do not bargain with the truth

"Almost finished" when it is not started will be discovered. The second
discovery costs more than the first delay. Say the real state.

## After you have said it

Do the thing you promised in the message. A truthful message followed
by the same miss is worse than silence, because you spent their trust
twice.
""",
                ),
                lesson(
                    "Family and the People Close to You",
                    "Updating the people who carry part of the risk.",
                    """
## They can tell when the story is polished

People close to you usually know the week was hard. A polished version
does not protect them. It isolates you.

## What they need

If they lent money, time, or patience, they need the current state and
the next decision. Not every detail. The state: continuing, changing
one thing, or stopping.

## Do not recruit them into false hope

Asking family to "believe" is not an update. Give them the runway
number and the criteria. Belief is not a plan.

## Choose the moment

Tell them when you are calm enough to answer a question. A late-night
confession and a cheerful denial are both hard to use. A short, daytime
update is kinder.
""",
                ),
                lesson(
                    "The Account You Give Yourself",
                    "Keeping your private description of the business accurate.",
                    """
## Private spin is still spin

You can tell customers the truth and still describe the business to
yourself as "basically working." Check the description against the
week's facts: offers, payments, deliveries.

## Words that hide the state

"Building," "soon," and "getting there" can be accurate. They can also
mean nothing happened. Replace them with the count: conversations,
offers, payments.

## Write it once a week

One private paragraph: what is true, what you are avoiding, and the
next action. If you cannot write it, the account has drifted.

## Accuracy is a risk control

Most unaffordable risks grow in the gap between the private story and
the numbers. Closing that gap early is cheaper than courage later.
""",
                ),
            ],
            quiz(
                6,
                "Telling the Truth",
                "Four questions on customer updates, family updates and the private account.",
                [
                    question(
                        "What should a customer message lead with?",
                        [
                            "How hard you tried",
                            "What happened, what it means for them, and what you will do by when",
                            "A new offer",
                            "An apology with no date",
                        ],
                        1,
                    ),
                    question(
                        "Why is 'almost finished' dangerous when the work has not started?",
                        [
                            "It is too brief",
                            "The customer will discover it, and the second miss costs more trust",
                            "Customers prefer longer messages",
                            "It changes the price",
                        ],
                        1,
                    ),
                    question(
                        "What do people close to you need if they carry part of the risk?",
                        [
                            "A request to believe harder",
                            "The current state and the next decision",
                            "Every private feeling",
                            "Silence until the business succeeds",
                        ],
                        1,
                    ),
                    question(
                        "What should replace 'getting there' in your private account?",
                        [
                            "A stronger slogan",
                            "The counts: conversations, offers, and payments",
                            "A promise to work more hours",
                            "A comparison with another founder",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                "Say the Real State",
                [
                    "One customer message with the four parts: what happened, what it means for them, what you will do, and by when.",
                    "The action you took after that message.",
                    "One place where you were tempted to say 'almost finished', and the real state.",
                    "The update you gave, or will give, to someone close who carries part of the risk.",
                    "The runway number and criteria you included, instead of a request to believe.",
                    "This week's private paragraph: what is true, what you are avoiding, and the next action.",
                    "The counts for conversations, offers, and payments.",
                ],
            ),
        ),
        module(
            7,
            "Risk Over Several Attempts",
            "Carrying what one attempt taught into the next without repeating the same exposure.",
            [
                lesson(
                    "The Next Attempt Is Not a Reset",
                    "Starting again with the record, the caps, and the same honesty.",
                    """
## A new idea is not a clean slate

If the last attempt taught you that you underpriced delivery, or that
you avoided the price conversation, the next attempt inherits that.
Ignoring it is how the same failure arrives wearing a new name.

## Carry three things

- The customer facts that still hold.
- The cap you crossed, or nearly crossed.
- The conversation you avoided.

Write those at the top of the new decision log.

## Do not carry the identity

You are not "someone whose business failed." You are someone starting
a bounded attempt with better information. Module 2's separation still
applies.

## Smaller, not louder

The second attempt should usually be smaller than the first, not a
grander version of the same risk. Evidence earns size.
""",
                ),
                lesson(
                    "Changing the Exposure",
                    "Altering the part of the risk that actually hurt.",
                    """
## Find the exposure

Was the damage money, time, reputation, or a promise you could not
keep? The next design should change that specific exposure.

## Examples

- If money was the problem, lower the starting spend and sell before you buy.
- If time was the problem, cap the hours and protect the job or the study.
- If a promise was the problem, sell less and deliver fully.
- If reputation was the problem, tell people the real state earlier.

## Do not change everything

Changing the customer, the price, the channel and the hours at once
makes the next result unreadable. Change the exposure that hurt, and
keep the rest stable enough to compare.

## Review after the first month

Ask whether the new cap held. If it did not, the design is still wrong,
however motivated the month felt.
""",
                ),
                lesson(
                    "Knowing Your Pattern",
                    "Noticing the risk you personally tend to take twice.",
                    """
## Patterns are personal

One founder overspends. Another overpromises. Another waits too long
to stop. Your pattern is visible in the record of the last attempt, if
you read it without defending it.

## Write the pattern in one line

"I keep ___ when I am ___." For example: "I keep adding promises when
a customer hesitates." That line is more useful than a general vow to
be careful.

## A check before the next yes

Before you agree to a cost, a deadline, or a new offer, read the line.
If the yes matches the pattern, delay it by a day and ask what the
smaller version is.

## Tell the one honest person

Give them the line. Ask them to say it back when they see the pattern
starting. That is a practical use of help, not a request for comfort.
""",
                ),
            ],
            quiz(
                7,
                "Several Attempts",
                "Four questions on carrying lessons forward, changing the exposure and naming a personal pattern.",
                [
                    question(
                        "What should a new attempt inherit?",
                        [
                            "Nothing, because it is a fresh start",
                            "The customer facts, the cap that was threatened, and the conversation you avoided",
                            "Only the old logo",
                            "The same size of risk, so it feels serious",
                        ],
                        1,
                    ),
                    question(
                        "What should the next design change?",
                        [
                            "Everything at once",
                            "The specific exposure that hurt: money, time, reputation, or a broken promise",
                            "Only the name",
                            "Nothing, because experience is enough",
                        ],
                        1,
                    ),
                    question(
                        "Why change one exposure rather than everything?",
                        [
                            "Because change is bad",
                            "So the next result can still be compared and read",
                            "Because customers dislike any change",
                            "Because caps do not matter",
                        ],
                        1,
                    ),
                    question(
                        "What is a useful personal pattern line?",
                        [
                            "I should be more careful",
                            "I keep adding promises when a customer hesitates",
                            "Failure is not an option",
                            "I work best under pressure",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                "Carry the Lesson Forward",
                [
                    "Three things the last attempt taught, written at the top of the new log.",
                    "Why the next attempt is smaller, or the evidence that justifies keeping the same size.",
                    "The exposure that hurt: money, time, reputation, or a promise.",
                    "The one design change that reduces that exposure.",
                    "What you kept stable so the next result can be compared.",
                    "Your pattern line: what you keep doing, and when.",
                    "One upcoming yes you delayed because it matched the pattern.",
                    "The person who will say the pattern back to you, and when you told them.",
                ],
            ),
        ),
        module(
            8,
            "A Habit of Small Honest Failures",
            "Practising cheap failure often enough that a large one is less likely.",
            [
                lesson(
                    "Small Failures on Purpose",
                    "Designing weekly tests that are allowed to fail.",
                    """
## Failure as a weekly event

If the only failure you allow is a large one, you will avoid tests.
A small failure is a test whose bad result you can afford this week.

## What a small failure looks like

- An offer refused.
- A price that was too high for this customer.
- A delivery step that took twice as long.
- A message that got no reply.

Each of those is information if you wrote the expectation first.

## The weekly minimum

Set one test a week that can fail. If every week ends with no refusal
and no surprise, you are probably not asking for a real decision.

## Record the failure the same day

A small failure that is not written down becomes a mood. Write what
you expected, what happened, and the one change.
""",
                ),
                lesson(
                    "Not Collecting Failures",
                    "Using a failed test to change something, rather than to prove you are trying.",
                    """
## A failed test has to move the work

Five refused offers with the same sentence and the same customer are
not five lessons. They are one lesson repeated. Change the customer,
the offer, or the sentence.

## The change is the point

After a failed test, name the change before the next test. If you
cannot name it, you are collecting failures for the feeling of effort.

## Do not dramatise

A refused offer is not a verdict on your character. It is a result.
Treating it as drama makes the next test harder to run, which is how
small failures stop and large ones arrive later.

## Count useful failures

At the end of the month, count tests that changed a decision. That
count matters more than the count of attempts.
""",
                ),
                lesson(
                    "Staying Able to Try Again",
                    "Protecting the conditions that make the next honest test possible.",
                    """
## The conditions

You can try again if you still have runway, a record, a relationship
with the truth, and no unpaid promise hanging over you. Protect those
four more carefully than you protect the current idea.

## After a hard result

Sleep, tell the one honest person the facts, and do not make a large
decision the same night. The next small test can wait until morning.
The caps still hold in the morning.

## The course in one line

Risk is part of the work. Unbounded risk, hidden failure, and a story
that disagrees with the numbers are the parts you can refuse.

## Next week

Put one small test on the calendar, with the expectation written beside
it. That is the habit. The mindset follows the habit, not the other
way around.
""",
                ),
            ],
            quiz(
                8,
                "Small Failures",
                "Four questions on weekly tests, changing after a failure and staying able to try again.",
                [
                    question(
                        "What is a small failure?",
                        [
                            "Any disappointment",
                            "A test whose bad result you can afford this week",
                            "A public collapse",
                            "A reason to stop all tests",
                        ],
                        1,
                    ),
                    question(
                        "When are five identical refusals one lesson?",
                        [
                            "Never, because each refusal is new",
                            "When the sentence and the customer stayed the same",
                            "Only if they happen on one day",
                            "Only if the price was zero",
                        ],
                        1,
                    ),
                    question(
                        "What should follow a failed test?",
                        [
                            "A larger identical test",
                            "One named change before the next test",
                            "A public explanation of your character",
                            "A pause of several months",
                        ],
                        1,
                    ),
                    question(
                        "Which conditions let you try again?",
                        [
                            "A new logo and a louder announcement",
                            "Runway, a record, an honest account, and no unpaid promise",
                            "Forgetting the last attempt",
                            "Waiting until you feel no fear",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                "Run Small Honest Tests",
                [
                    "Four small failures from recent weeks, each with what you expected and what happened.",
                    "This week's test that is allowed to fail, and the expectation written first.",
                    "One repeated failure, and the change of customer, offer, or sentence.",
                    "The change you named before the next test.",
                    "The month's count of tests that changed a decision.",
                    "Your current state on runway, the record, the honest account, and unpaid promises.",
                    "The large decision you did not make on the night of a hard result.",
                    "Next week's test, written on the calendar with its expectation.",
                ],
            ),
        ),
    ],
    "ENT-104": [
        module(
            4,
            "Protecting the Hours",
            "Keeping the hours you already decided were for the work.",
            [
                lesson(
                    "Hours Disappear in Pieces",
                    "Seeing the small interruptions that empty a planned block.",
                    """
## The audit finds the leak

Module 1 asked you to audit time. The next leak is smaller: the planned
hour that becomes six messages, a favour, and a search for a tool.

## Count interruptions for three days

Each time a work block breaks, write what broke it and how long the
return took. Returning often takes longer than the interruption. That
second cost is the one people forget.

## The usual breakers

- Messages answered in the middle of making or selling.
- Other people's urgency that is not a customer deadline.
- Switching to comfortable work when the real task is awkward.

## Protect the return

After an interruption, do not start a new task. Return to the one the
block was for. A block that never returns is not a block. It is a
hope.
""",
                ),
                lesson(
                    "A Door on the Calendar",
                    "Making the important hours visible so they can be defended.",
                    """
## Unmarked time gets taken

If the customer hour is only in your head, anyone can claim it,
including you. Put the selling block and the making block on the
calendar with a name.

## Tell the people who need to know

You do not need an announcement. The people who usually interrupt need
one sentence: "I am unavailable until ___." Then be unavailable.

## Keep the block short enough to keep

A four-hour block you never finish teaches you that the calendar lies.
A ninety-minute block you keep is worth more. Lengthen it after two
weeks of keeping it.

## The calendar is a promise

Breaking your own block for a low-value yes is the same as breaking a
promise to a customer. The customer just happens to be the business.
""",
                ),
                lesson(
                    "Messages in Their Own Block",
                    "Answering people without letting messages run the day.",
                    """
## Messages expand

If messages are always open, they fill every gap and then the gaps
between gaps. Give them two short blocks. Outside those blocks, the
work is the work.

## What can wait

Most messages can wait until the next block. A customer deadline that
is today cannot. Learn the difference by writing, for one week, which
messages actually needed an answer within the hour. The list is usually
short.

## A holding reply

If someone expects speed, one line is enough: "I will reply by ___."
Then reply by then. Speed theatre — answering instantly and poorly —
costs more than a clear later reply.

## Close the block

When the message block ends, stop. Unfinished messages wait for the
next one. Carrying them into the making block is how the making block
vanishes.
""",
                ),
            ],
            quiz(
                4,
                "Protecting Hours",
                "Four questions on interruptions, calendar blocks and message times.",
                [
                    question(
                        "What cost of an interruption is easy to forget?",
                        [
                            "The message itself",
                            "The time it takes to return to the original task",
                            "The calendar colour",
                            "The length of the reply",
                        ],
                        1,
                    ),
                    question(
                        "Why put the work block on the calendar?",
                        [
                            "So it looks busy",
                            "So unmarked time cannot be taken, including by you",
                            "So other people can book it",
                            "So you can skip the audit",
                        ],
                        1,
                    ),
                    question(
                        "What should you do if a long block is never kept?",
                        [
                            "Make it longer",
                            "Shorten it to a length you can keep, then lengthen it later",
                            "Abandon the calendar",
                            "Fill it with messages",
                        ],
                        1,
                    ),
                    question(
                        "Where should messages go?",
                        [
                            "Into every gap",
                            "Into their own short blocks, with a holding reply when speed is expected",
                            "Only after midnight",
                            "Nowhere, because customers can wait forever",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                "Defend the Blocks",
                [
                    "Three days of interruptions: what broke the block, and how long the return took.",
                    "The three most common breakers in your week.",
                    "Selling and making blocks placed on the calendar with names.",
                    "The sentence you used, or will use, to tell one person you are unavailable until a set time.",
                    "A block length you kept for two weeks, or the shorter length you moved to.",
                    "One week of messages marked as needing an answer within the hour, or able to wait.",
                    "The two message blocks, and one time you closed the block instead of carrying messages into the work.",
                ],
            ),
        ),
        module(
            5,
            "The Weekly Review",
            "Using one short review to reallocate the next week's hours.",
            [
                lesson(
                    "Review the Hours You Actually Spent",
                    "Comparing the planned week with the week that happened.",
                    """
## The plan is not the evidence

A review that only restates the plan learns nothing. Write the hours
that actually went to selling, making, admin, and everything else.

## The gap is the point

If you planned six selling hours and spent one, the review starts
there. Ask what took the hours, not whether you meant well.

## Use the same headings every week

Same headings, same length, twenty minutes. A new format every week
becomes a project. The review is a habit, and habits need a fixed shape.

## No punishment

The review is not a verdict on your character. It is the input to next
week's placement. Shame makes people skip the review, which is how the
same gap repeats.
""",
                ),
                lesson(
                    "Reallocate Before You Add",
                    "Moving hours before deciding the week needs more of them.",
                    """
## More hours is the usual wrong answer

When the week fails, the first instinct is to add evenings. Module 3
argued for consistency over intensity. The review is where that
argument becomes a decision.

## Move, then consider adding

First move hours from low-value work to the gap. Only if the minimums
still do not fit do you consider a small, temporary addition. Write
the end date of that addition.

## Name what loses hours

If selling gains two hours, something loses two hours. Write what.
An addition with no named loss is how the week quietly becomes longer.

## Keep one recovery block

A week with no recovery block is a week borrowing from the next one.
Protect at least one block that is not work. That is part of the
allocation, not a reward for finishing.
""",
                ),
                lesson(
                    "One Change for Next Week",
                    "Leaving the review with a single adjustment you can check.",
                    """
## A list of ten changes will not happen

Choose one change: a shorter block, a message rule, a no you did not
give, a minimum you missed. Write it at the top of next week.

## Make it checkable

"Be more focused" cannot be checked. "Messages only at 12:30 and 17:00"
can. The review next week starts by checking that one change.

## If the change failed

Do not stack a second change on top immediately. Ask whether the change
was too vague, too large, or never placed on the calendar. Repair that
before inventing a new system.

## The review serves the customer

End by asking whether the hours that happened made something a customer
could want, told someone it exists, or brought money in. If none of
those moved, next week's one change has to touch one of them.
""",
                ),
            ],
            quiz(
                5,
                "Weekly Review",
                "Four questions on reviewing actual hours, reallocating before adding, and one checkable change.",
                [
                    question(
                        "What should the review compare?",
                        [
                            "This week's plan with an ideal week",
                            "The hours actually spent with the hours planned",
                            "Your week with another founder's week",
                            "Only the hours that felt good",
                        ],
                        1,
                    ),
                    question(
                        "What comes before adding more hours?",
                        [
                            "A new planning system",
                            "Moving hours from low-value work to the gap",
                            "A public commitment to work nights",
                            "Dropping the recovery block",
                        ],
                        1,
                    ),
                    question(
                        "What must be named if selling gains two hours?",
                        [
                            "A new goal",
                            "The work that loses those two hours",
                            "A motivational reason",
                            "A longer review",
                        ],
                        1,
                    ),
                    question(
                        "Which next-week change can be checked?",
                        [
                            "Be more focused",
                            "Messages only at 12:30 and 17:00",
                            "Try harder",
                            "Feel more consistent",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                "Review and Reallocate",
                [
                    "One week's actual hours for selling, making, admin, and everything else, beside the plan.",
                    "The largest gap, and what took those hours.",
                    "The review kept to the same headings and about twenty minutes.",
                    "Hours moved from low-value work before any hours were added.",
                    "If hours were added, the end date of that addition.",
                    "The work that lost hours when another kind of work gained them.",
                    "The recovery block you protected.",
                    "One checkable change for next week, and the customer job it serves.",
                ],
            ),
        ),
        module(
            6,
            "Low-Value Work",
            "Recognising the tasks that fill time without moving the business.",
            [
                lesson(
                    "Comfortable Work Looks Like Progress",
                    "Naming the tasks that feel productive and change nothing a customer sees.",
                    """
## The familiar list

Rewriting the plan, adjusting a page nobody has visited, comparing
tools, redesigning a logo. Each can be real work later. Early on, they
often replace the conversation you are avoiding.

## The customer test

Ask: will a customer notice this week if I do this? If the honest
answer is no, the task needs a reason stronger than comfort. Sometimes
the reason exists — a legal requirement, a delivery already sold. Often
it does not.

## Track it for a week

Mark every task as customer-visible or not. The share of hours in the
second group is the number. You cannot reduce what you have not counted.

## Do not ban the work forever

Some low-visibility work is necessary. The rule is order: customer-
visible work first, then the necessary admin, then the rest if the week
still has room.
""",
                ),
                lesson(
                    "Tools Are Not a Strategy",
                    "Choosing a simple tool and returning to the work.",
                    """
## Switching costs hours

A new tool promises order. Learning it, moving notes, and adjusting the
habit often costs more than the disorder it replaced. Stay with a tool
that already holds the record.

## The test for a new tool

- What decision or delivery is blocked without it?
- What will you stop doing when you adopt it?
- How many hours will the switch take?

If the first answer is "nothing is blocked," do not switch this month.

## One place for the record

Conversations, offers, and payments need one home. Two homes means
neither is trusted. Pick the simpler one and stop improving it until
the customer work is current.

## Return the hour

The hour you did not spend comparing tools goes to the customer block
the same day. Otherwise the decision was only a postponement.
""",
                ),
                lesson(
                    "A Stop Rule for Tinkering",
                    "Ending a task when it has stopped changing the result.",
                    """
## Tinkering has no natural end

A page, a plan, or a spreadsheet can always be improved. Without a stop
rule, improvement becomes the day's work.

## Set the stop before you start

"I will spend forty minutes, then send it" or "I will change only the
price and the next step." When the time or the scope is reached, stop
and use the thing.

## Shipped beats polished

A clear offer sent to five customers beats a refined offer sent to
none. Polish after the replies, when you know what confused people.

## Notice the feeling

Tinkering often starts when the next customer task feels exposing.
Name that, and do the exposing task first. The tinkering can wait, and
usually shrinks.
""",
                ),
            ],
            quiz(
                6,
                "Low-Value Work",
                "Four questions on comfortable work, tools and stopping a task that is only being polished.",
                [
                    question(
                        "What is the customer test for a task?",
                        [
                            "Whether it feels productive",
                            "Whether a customer would notice this week if you did it",
                            "Whether it uses a new tool",
                            "Whether it takes a long time",
                        ],
                        1,
                    ),
                    question(
                        "When should a new tool be adopted?",
                        [
                            "Whenever it looks more organised",
                            "When a decision or delivery is blocked without it",
                            "Every time a review feels dull",
                            "Before any customer conversation",
                        ],
                        1,
                    ),
                    question(
                        "What should happen to the hour not spent comparing tools?",
                        [
                            "It can disappear",
                            "It goes to the customer block the same day",
                            "It goes to another comparison",
                            "It is saved for a future redesign",
                        ],
                        1,
                    ),
                    question(
                        "What beats a refined offer sent to nobody?",
                        [
                            "A longer refinement",
                            "A clear offer sent to a few customers",
                            "A new logo",
                            "A larger tool stack",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                "Cut the Low-Value Hours",
                [
                    "One week of tasks marked customer-visible or not, with the hours in each group.",
                    "Two comfortable tasks you postponed or shortened, and the customer task you did instead.",
                    "The tool that already holds your record, and why you are not switching this month.",
                    "If you considered a new tool, the three test answers.",
                    "The one place conversations, offers, and payments now live.",
                    "A stop rule used on one task: the time or scope, and the moment you stopped.",
                    "One offer or message sent before it felt polished, and the reply you received.",
                ],
            ),
        ),
        module(
            7,
            "Energy, Not Only Hours",
            "Putting the hardest work where your attention actually is.",
            [
                lesson(
                    "Not Every Hour Is Equal",
                    "Matching the demanding work to the hours when you can do it.",
                    """
## Hours on the clock differ

An hour when you are rested is not the same as an hour after a full day
of study, training, or a job. Treating them as equal makes the plan
look possible and the evening useless.

## Find the better hours

For one week, mark when you can do a hard conversation or a careful
piece of making. Those hours are scarce. Put selling and difficult
making there.

## Put lighter work in the tired hours

Admin, filing, and routine messages can live in the lower hours, if
they are real tasks. Do not spend the best hour on messages because
messages are easy to start.

## Do not invent a heroic schedule

If your better hours are early, use early. If they are after training,
use that. Copying someone else's timetable is another form of ignoring
your own audit.
""",
                ),
                lesson(
                    "Sleep, Food, and the Next Day",
                    "Protecting the conditions that make tomorrow's hours usable.",
                    """
## Borrowed energy is expensive

A late night can finish a task and ruin the next morning's customer
conversation. The cost lands on the hours you had reserved for the
harder work.

## A floor for the week

Set a sleep floor and keep it on the nights before customer blocks.
This is not a lifestyle lecture. It is capacity planning. An exhausted
offer is a worse offer.

## Food and movement

You already know the basics from training or from ordinary sense. The
business question is only whether the week contains them. If it does
not, the review should treat that as a capacity problem, not as a
personal failing to hide.

## Say no to the heroic story

Working past the floor to feel committed is intensity. Module 3 already
said intensity fails. The floor is how consistency stays possible.
""",
                ),
                lesson(
                    "When Energy Is Low",
                    "Choosing a smaller useful action instead of abandoning the day.",
                    """
## Low energy is information

Some days the better hours do not arrive. Pretending otherwise produces
sloppy customer work. Notice it early.

## A smaller useful action

On a low day, do the smallest action that still serves a customer: one
follow-up, one delivery step, one invoice. Then stop the hard work.
Do not replace it with three hours of tinkering.

## Do not spend the low day planning a new system

A new system designed while tired rarely survives contact with a normal
week. Keep the existing review. Change the system only on a clear day.

## Tell the truth in the review

Mark the low day. If low days are becoming the pattern, the issue is
capacity or health, not motivation. Adjust the minimums rather than
writing a harsher plan.
""",
                ),
            ],
            quiz(
                7,
                "Energy",
                "Four questions on matching work to attention, protecting the next day and using a low-energy day.",
                [
                    question(
                        "Where should difficult conversations and careful making go?",
                        [
                            "Into whatever hour is left",
                            "Into the hours when your attention is actually available",
                            "Into the message blocks",
                            "Into the weekly review",
                        ],
                        1,
                    ),
                    question(
                        "Why does a late night before a customer block matter?",
                        [
                            "It shows commitment",
                            "The cost lands on the hours reserved for harder work",
                            "Customers prefer late replies",
                            "It replaces the need for a review",
                        ],
                        1,
                    ),
                    question(
                        "What is a useful action on a low-energy day?",
                        [
                            "Designing a new system",
                            "One small customer action, then stopping the hard work",
                            "Three hours of tinkering",
                            "Abandoning the week entirely",
                        ],
                        1,
                    ),
                    question(
                        "What should repeated low days change?",
                        [
                            "The harshness of the plan",
                            "The minimums, because the issue is capacity",
                            "The logo",
                            "The decision to stop reviewing",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                "Match Work to Energy",
                [
                    "One week marked with the hours when hard conversation or careful making was actually possible.",
                    "Where you placed selling and difficult making, and where you placed lighter admin.",
                    "Your sleep floor on the nights before customer blocks, and whether you kept it.",
                    "One task you moved out of a tired hour.",
                    "One low-energy day, the small customer action you took, and what you did not replace it with.",
                    "Whether you avoided designing a new system on that low day.",
                    "If low days are repeating, the minimum you adjusted.",
                ],
            ),
        ),
        module(
            8,
            "A Season You Can Hold",
            "Planning a stretch of weeks that the calendar can actually carry.",
            [
                lesson(
                    "A Season, Not a Perfect Week",
                    "Judging the pace across several weeks, including the imperfect ones.",
                    """
## One good week proves little

Anyone can hold a heroic week. The course is about a pace that survives
a season: exams, travel, a tournament, a family demand.

## Look at four weeks

Add the four reviews. Did the minimums hold in most weeks? Did the
recovery block survive? Did customer work happen even in the messy
weeks? That pattern is the real pace.

## Plan the known collisions

If you already know a hard fortnight is coming, lower the minimums in
writing before it starts. A planned lower pace is consistency. A
collapse you refused to anticipate is intensity breaking.

## Return without a speech

After a collision, return to the minimums. Do not "catch up" by
doubling the next week. Catching up is how the following fortnight
breaks too.
""",
                ),
                lesson(
                    "The Minimums for This Season",
                    "Setting numbers that fit the life you actually have for the next two months.",
                    """
## Minimums must fit the season

A minimum copied from a free summer will fail in a term with exams.
Write the minimums for the next eight weeks, not for an imaginary
empty calendar.

## Three numbers

- Customer conversations or follow-ups per week.
- Delivery promises you can keep.
- One review, kept.

If a number does not fit beside study, training, or work, lower it.
A lower minimum kept is the strategy.

## Write the season end

At eight weeks, review the season the way Module 5 reviewed a week.
Keep, stop, or change one minimum. Do not redesign the whole life at
week three because one week was poor.

## Share the minimums with one person

Tell the honest person the three numbers. A minimum nobody else has
heard is easier to abandon quietly.
""",
                ),
                lesson(
                    "Time Capital After This Course",
                    "Keeping the audit, the blocks, and the review as ordinary practice.",
                    """
## The practices

- Protect the named blocks.
- Review the actual hours once a week.
- Move hours before adding them.
- Put hard work in the better hours.
- Hold a season, not a perfect week.

## When the practice slips

It will. The repair is the next review, not a new identity as someone
who is bad at time. Start the following Monday with the minimums.

## Time serves the offer

Hours are not the product. They are how the offer, the customer, and
the delivery happen. If the hours are orderly and no customer is
involved, return to the customer test.

## Monday again

Place the three blocks, write the three minimums, and begin. The
calendar is the course, continued.
""",
                ),
            ],
            quiz(
                8,
                "A Season",
                "Four questions on judging a pace across weeks, setting seasonal minimums and returning after a slip.",
                [
                    question(
                        "What proves a pace is real?",
                        [
                            "One heroic week",
                            "Whether the minimums held across several ordinary and messy weeks",
                            "A perfect plan",
                            "How tired you feel",
                        ],
                        1,
                    ),
                    question(
                        "What should you do before a known hard fortnight?",
                        [
                            "Promise to catch up afterwards by doubling",
                            "Lower the minimums in writing before it starts",
                            "Stop all customer work without saying so",
                            "Add more evening hours in advance",
                        ],
                        1,
                    ),
                    question(
                        "What makes a minimum usable?",
                        [
                            "It matches someone else's summer",
                            "It fits beside study, training, or work for this season",
                            "It is as high as possible",
                            "It changes every day",
                        ],
                        1,
                    ),
                    question(
                        "What repairs a slipped practice?",
                        [
                            "A new identity and a harsher plan",
                            "The next review, and the minimums on the following Monday",
                            "Abandoning the calendar",
                            "A week of only planning",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                "Set the Season",
                [
                    "Four weekly reviews added together: minimums, recovery, and customer work.",
                    "A known collision in the next two months, and the lower minimums written before it.",
                    "The three minimums for the next eight weeks, and why they fit this season.",
                    "The date the season will be reviewed.",
                    "The person you told the three numbers to.",
                    "One slip, and the Monday minimums you returned to without doubling the week.",
                    "Next Monday's selling block, making block, and review time.",
                ],
            ),
        ),
    ],
    "ENT-105": [
        module(
            4,
            "Users While You Build",
            "Keeping customer conversations beside the smallest version.",
            [
                lesson(
                    "Building in Silence",
                    "Why a prototype nobody sees cannot teach the loop.",
                    """
## The loop needs a user

Module 1 described build, measure, learn. Measurement without a user is
only your opinion of your own work. Someone outside has to try the
smallest version.

## Show it before it is comfortable

Show the crude version to a person who has the problem. Watch where
they hesitate. Their hesitation is the measurement.

## Do not explain it into success

If you have to explain every step, the version is not yet usable, or
you are talking to the wrong person. Write what you had to explain.
That list is the next build, kept small.

## One user is enough to start

You do not need a crowd. One real attempt, watched carefully, beats a
week of private polishing.
""",
                ),
                lesson(
                    "Watching More Than Asking",
                    "Learning from what the user does, not only from what they say afterwards.",
                    """
## People are polite

After a trial, many people say it was fine. Watch what they did. Where
they stopped, what they skipped, what they asked before they could
continue.

## Sit beside the attempt

If you can, watch them use it. Do not help immediately. Help hides the
break. Note the break, then help.

## Ask after, and ask narrowly

"What were you trying to do at that point?" is better than "Did you
like it?" The first question returns a fact. The second returns a
courtesy.

## Change one break

Fix the first break that stopped them. Do not rebuild the whole
prototype because one step was unclear.
""",
                ),
                lesson(
                    "A Conversation Count Beside the Build",
                    "Keeping a minimum of user contact in every build week.",
                    """
## Build weeks erase conversations

A week spent making feels complete and contains no user. Set a minimum:
three people try the current version, or three people react to the
offer, every build week.

## If the minimum is missed

The next week starts with the users, not with more building. Building
without the minimum is how the loop quietly becomes a private project.

## Write what changed because of them

After the three attempts, write the one change you will make. If
nothing changed, say why. Sometimes the version held. Sometimes you
did not watch closely enough.

## The user is not a launch audience

These people are helping you learn. Do not treat the first showing as
a launch, a pitch event, or a test of your confidence. Treat it as
measurement.
""",
                ),
            ],
            quiz(
                4,
                "Users While Building",
                "Four questions on showing a crude version, watching the attempt and keeping a user minimum.",
                [
                    question(
                        "What is missing if you only judge your own prototype?",
                        [
                            "A longer build",
                            "A user outside you",
                            "A better logo",
                            "A launch announcement",
                        ],
                        1,
                    ),
                    question(
                        "What should you write down when a user needs every step explained?",
                        [
                            "That the user was not clever enough",
                            "The list of explanations, as the next small build",
                            "A plan to stop showing the version",
                            "A new product name",
                        ],
                        1,
                    ),
                    question(
                        "What should you watch during a trial?",
                        [
                            "Only the compliment afterwards",
                            "Where they stopped, skipped, or could not continue",
                            "Whether they praised you",
                            "How fast you could explain it",
                        ],
                        1,
                    ),
                    question(
                        "What happens if a build week misses the user minimum?",
                        [
                            "The next week builds more",
                            "The next week starts with users",
                            "The minimum is dropped",
                            "The prototype is launched anyway",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                "Put Users Beside the Build",
                [
                    "The crude version you showed, and why it was small enough to show.",
                    "Three people who tried it, and where each one hesitated.",
                    "The explanations you had to give, listed as the next small build.",
                    "One break you watched without helping immediately.",
                    "The narrow question you asked afterwards, and the answer.",
                    "The one change you made after those attempts.",
                    "This week's user minimum, and whether the next week starts with users if it was missed.",
                ],
            ),
        ),
        module(
            5,
            "Writing the Learning Down",
            "Turning a loop into a record the next loop can use.",
            [
                lesson(
                    "A Loop Without a Note Did Not Finish",
                    "Recording what you expected, what happened, and what you learned.",
                    """
## Memory will tidy the result

After a test, you will remember a cleaner story than the one that
happened. Write three lines the same day: expected, happened, learned.

## Expected comes first

If you write the expectation after the result, the expectation will
move to match. Write it before the user tries the version.

## Learned has to be a sentence

"Interesting" is not a learning. "Two of three users could not find the
price" is a learning. The sentence should be specific enough to change
the next version.

## Keep the notes with the version

Name the version. A learning that cannot be tied to what the user saw
cannot guide the next build.
""",
                ),
                lesson(
                    "One Learning, One Change",
                    "Letting a single result alter the next version.",
                    """
## Do not collect lessons unused

A notebook of learnings that never change the prototype is a diary.
Each loop should produce one change, or a written reason that no change
is needed.

## The change stays small

The learning "they could not find the price" produces a visible price,
not a new product. Match the size of the change to the size of the
evidence.

## If the learning contradicts the idea

Write that down too. A loop that threatens the idea is still a
successful loop. Module 3's pivot decision starts from these sentences,
not from a feeling that the week was discouraging.

## Review the last three learnings

Before a new build, read the last three learned sentences. If the new
build ignores them, you are not looping. You are decorating.
""",
                ),
                lesson(
                    "A Record Someone Else Can Read",
                    "Writing the loop clearly enough that you can trust it next month.",
                    """
## Future you is a stranger

In a month you will not remember why the version changed. The record
has to carry the reason.

## The minimum record

- Version name and date.
- Who tried it.
- Expected, happened, learned.
- The change made.

## Do not polish the record

A rough note written the same day is worth more than a clean report
written a week later. Clean it only enough to be readable.

## Use it in the pivot conversation

When you decide whether to pivot or persevere, put the records on the
table. A decision made from memory will favour the story you prefer.
""",
                ),
            ],
            quiz(
                5,
                "Written Learning",
                "Four questions on recording a loop, changing one thing and keeping a readable record.",
                [
                    question(
                        "When should the expectation be written?",
                        [
                            "After the result, so it can be accurate",
                            "Before the user tries the version",
                            "Only if the test succeeds",
                            "At the end of the month",
                        ],
                        1,
                    ),
                    question(
                        "Which sentence is a learning?",
                        [
                            "Interesting",
                            "Two of three users could not find the price",
                            "It felt promising",
                            "We worked hard",
                        ],
                        1,
                    ),
                    question(
                        "What should each loop produce?",
                        [
                            "A larger prototype regardless",
                            "One change, or a written reason that no change is needed",
                            "A public update",
                            "A new idea",
                        ],
                        1,
                    ),
                    question(
                        "Why keep the record readable?",
                        [
                            "So it can be posted",
                            "So next month you can see why the version changed",
                            "So the notes look finished",
                            "So you can avoid watching users",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                "Write the Loop",
                [
                    "Three loops, each with expected, happened, and learned, written the same day.",
                    "The expectation written before each user tried the version.",
                    "Each learning as a specific sentence, tied to a named version.",
                    "The one change, or the written reason no change was needed, after each loop.",
                    "One learning that threatened the idea, and how you recorded it.",
                    "The last three learned sentences, read before the next build.",
                    "The minimum record for one version: date, who tried it, the three lines, and the change.",
                ],
            ),
        ),
        module(
            6,
            "Vanity Measures",
            "Keeping only the measures that change the next decision.",
            [
                lesson(
                    "A Number That Cannot Change a Decision",
                    "Spotting measures that rise while the business stays still.",
                    """
## Vanity is about use, not about size

A number is vanity when it can grow without telling you whether to
change the offer, the customer, or the version. Followers, page views,
and compliments often behave this way.

## Ask what you would do differently

If the number went up, what decision would change? If the answer is
none, stop collecting it for now. Collection is not measurement.

## Prefer behaviour

Did they finish the task? Did they pay? Did they come back? Did they
recommend it to someone with the same problem? Those behaviours can
change what you build next.

## Compliments are not a measure

"Looks great" does not say whether the problem moved. Thank them and
ask what they did next.
""",
                ),
                lesson(
                    "A Few Measures for This Loop",
                    "Choosing two or three numbers that belong to the current question.",
                    """
## The measure follows the question

If the question is "can they complete the task?", measure completion.
If the question is "will they pay?", measure payment. Do not measure
everything because a dashboard allows it.

## Two or three

More than three measures splits attention and invites you to quote the
one that looks best. Choose the few that answer this loop.

## Write the threshold

Before the loop, write what result would count as encouraging and what
result would count as a problem. A threshold written afterwards will
move.

## Drop a measure when the question changes

When the loop's question changes, retire the old measure. Carrying
every past number makes the review a museum.
""",
                ),
                lesson(
                    "Reporting Honestly to Yourself",
                    "Reading the weak measure, not only the flattering one.",
                    """
## You will want the good number

If completions rose and payments did not, the payment number is the
one the decision needs. Write it first in the review.

## No blended score

Do not average a strong vanity number with a weak behaviour number.
The blend hides the result you need to face.

## Share the weak number

If you tell someone how the loop went, include the measure that
disappointed you. A report that omits it is a pitch.

## Change or stop measuring

If a measure has not changed a decision in three loops, drop it. The
time goes back to users.
""",
                ),
            ],
            quiz(
                6,
                "Vanity Measures",
                "Four questions on measures that change decisions, choosing a few, and reporting the weak number.",
                [
                    question(
                        "When is a number vanity?",
                        [
                            "When it is small",
                            "When it can grow without changing a decision about the offer, customer, or version",
                            "When it counts payments",
                            "When a user can see it",
                        ],
                        1,
                    ),
                    question(
                        "What should the measure follow?",
                        [
                            "Whatever a dashboard can show",
                            "The question this loop is asking",
                            "The number that looks best",
                            "A competitor's public figures",
                        ],
                        1,
                    ),
                    question(
                        "When should the threshold be written?",
                        [
                            "After the result is known",
                            "Before the loop",
                            "Only if the result is good",
                            "Never, because thresholds bias the test",
                        ],
                        1,
                    ),
                    question(
                        "Which number should the review write first?",
                        [
                            "The most flattering one",
                            "The weak measure the decision needs",
                            "The blended average",
                            "The follower count",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                "Measure What Changes a Decision",
                [
                    "Three numbers you have been watching, marked as able or unable to change a decision.",
                    "The question this loop is asking.",
                    "The two or three behaviour measures that answer it.",
                    "The threshold written before the loop.",
                    "The result, with the weak measure written first.",
                    "One compliment you did not count as a measure, and what the person did next.",
                    "A measure you dropped because it had not changed a decision.",
                ],
            ),
        ),
        module(
            7,
            "The Second Loop",
            "Running the next loop without restarting the whole idea.",
            [
                lesson(
                    "The Second Loop Starts From the Record",
                    "Using the last learning as the brief for the next small build.",
                    """
## Do not reopen the whole idea

The second loop is not a new beginning. It starts from the learned
sentence. If that sentence was about a missing price, the next version
shows the price. It does not add three new features.

## Write the brief in one line

"This loop tests whether ___." If the line needs a paragraph, the loop
is too wide.

## Same kind of user

Show the new version to the same kind of person, or you cannot compare.
A different audience makes the second result a new first loop.

## Keep the measure

Unless the question changed, keep the measure and the threshold. A
changed measure hides whether the change helped.
""",
                ),
                lesson(
                    "When the Second Loop Disagrees",
                    "Handling a result that does not match the hope from the first loop.",
                    """
## Disagreement is normal

The first loop can look encouraging because the users were friends, or
because you helped them through. The second loop, watched more
carefully, may disagree. Believe the careful loop.

## Do not average them into comfort

Write both results. Say which one you trust more, and why. Usually the
one with less help and a clearer measure.

## A disagreement is not yet a pivot

One conflicting loop means run a third with the same question, or fix
the way you watched. Pivot only when the record, not the mood, says
the question itself was wrong (Module 3).

## Tell the truth in the note

"The second loop did not repeat the first" is a complete learned
sentence. Do not soften it into "mixed feedback."
""",
                ),
                lesson(
                    "Stopping the Loop From Becoming Endless",
                    "Knowing when another small loop is learning and when it is delay.",
                    """
## Loops can become a hiding place

Another version, another tweak, another test with no threshold. The
method is meant to force a decision, not to postpone one.

## Set a loop limit for this question

For example: three loops on whether users can complete the task. After
the third, decide. If they can, move to the payment question. If they
cannot, change the version more substantially or stop.

## A decision is part of the method

Build, measure, learn, then decide. Leaving the decide step out turns
lean into permanent prototyping.

## Write the decision

Persevere with the next question, change one major piece, or stop.
Date it. The second loop has done its job when that sentence exists.
""",
                ),
            ],
            quiz(
                7,
                "The Second Loop",
                "Four questions on starting from the record, trusting the careful loop and deciding after a limit.",
                [
                    question(
                        "Where should the second loop start?",
                        [
                            "From a new idea",
                            "From the learned sentence of the last loop",
                            "From a full rebuild",
                            "From a launch plan",
                        ],
                        1,
                    ),
                    question(
                        "Why show the new version to the same kind of user?",
                        [
                            "Because new users are harder to find",
                            "So the result can be compared with the first loop",
                            "Because friends are more honest",
                            "Because measures do not matter",
                        ],
                        1,
                    ),
                    question(
                        "What should you do if the second loop disagrees with the first?",
                        [
                            "Average them into a comfortable story",
                            "Write both, trust the more careful loop, and do not pivot from one conflict alone",
                            "Ignore the second loop",
                            "Launch immediately",
                        ],
                        1,
                    ),
                    question(
                        "What does a loop limit force?",
                        [
                            "More tweaking",
                            "A decision: persevere, change one major piece, or stop",
                            "A larger feature list",
                            "A pause with no record",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                "Run the Second Loop",
                [
                    "The learned sentence from the first loop, used as the brief.",
                    "The one-line question for the second loop.",
                    "Who tried the new version, and why they are the same kind of user.",
                    "The measure and threshold, kept or changed with a reason.",
                    "Both results if they disagreed, and which loop you trust more.",
                    "The learned sentence that does not soften a disagreement.",
                    "The loop limit for this question.",
                    "The dated decision: persevere, change one major piece, or stop.",
                ],
            ),
        ),
        module(
            8,
            "After the Method Has Answered",
            "Moving from loops to a repeatable offer once the question is settled.",
            [
                lesson(
                    "The Question the Loop Was For",
                    "Recognising that a settled question should stop being retested.",
                    """
## Loops answer questions

Once users can complete the task and some of them pay, retesting the
same question every week is delay. The method answered. The work
changes.

## Write the answer

"Users like ___ can complete ___, and ___ of them paid ___." If you
cannot write that, the question is not settled. If you can, stop
running the same loop.

## New questions get new loops

Delivery time, a second customer type, a higher price — each can have
its own loop. Do not mix a new question into an old one and call the
result unclear.

## Celebrate the answer quietly

A settled question is progress. Mark it in the record. Then start the
next real question, or start repeating the delivery.
""",
                ),
                lesson(
                    "From Prototype to Repeatable Delivery",
                    "Doing the same small offer the same way for the next customers.",
                    """
## Repeatability is the next test

A prototype that worked once with you watching may fail when you are
not in the room. Write the steps and let the next customer follow them.

## Count the repeats

Three deliveries done the same way teach you where the steps break.
Change the steps, not the whole offer, unless the record says the offer
itself is wrong.

## Keep a light loop

Repeatability does not mean never learning again. It means the default
is delivery, and a loop is opened for a named question.

## Do not rebuild for pride

If customers are paying and receiving the result, a rebuild for a
cleaner version needs a reason. Pride is not that reason.
""",
                ),
                lesson(
                    "The Method as a Habit",
                    "Keeping build, measure, learn, and decide available without living inside them.",
                    """
## The habit

When a question is open, run a small loop, write the learning, and
decide. When a question is settled, deliver. That alternation is the
method in ordinary weeks.

## Warning signs

- Building with no user.
- Measuring with no threshold.
- Learning with no change.
- Deciding with no record.

Any one of those means the habit has slipped. Repair that step before
adding a new tool or a new plan.

## Lean is not the whole business

Customers, price, time, and delivery still matter. The method serves
those. It does not replace them.

## Next week

Name the current question, or write "settled" and name the delivery
you will repeat. One of those two sentences should start the week.
""",
                ),
            ],
            quiz(
                8,
                "After the Answer",
                "Four questions on settling a question, repeating delivery and keeping the method as a habit.",
                [
                    question(
                        "What should you do once a loop's question is settled?",
                        [
                            "Retest the same question every week",
                            "Write the answer and stop running that same loop",
                            "Throw away the record",
                            "Rebuild the prototype for pride",
                        ],
                        1,
                    ),
                    question(
                        "What is the next test after a prototype works once?",
                        [
                            "A public launch",
                            "Whether the delivery can be repeated the same way",
                            "A new product name",
                            "A larger feature set",
                        ],
                        1,
                    ),
                    question(
                        "When should a loop be opened again?",
                        [
                            "Whenever the week feels dull",
                            "For a named new question",
                            "Only after a full rebuild",
                            "Never, once delivery starts",
                        ],
                        1,
                    ),
                    question(
                        "Which is a warning that the habit has slipped?",
                        [
                            "Writing the learning down",
                            "Building with no user",
                            "Setting a threshold",
                            "Deciding from the record",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                "Close the Loop and Deliver",
                [
                    "The question that is settled, written as an answer with the evidence.",
                    "Or the reason the question is not yet settled.",
                    "The next named question, if there is one.",
                    "The delivery steps written so a customer can follow them without you in the room.",
                    "Three repeats, and the step that broke.",
                    "The change to the steps, not the whole offer, unless the record required more.",
                    "A check of the four warning signs.",
                    "Next week's opening sentence: the current question, or the delivery you will repeat.",
                ],
            ),
        ),
    ],
    "ENT-106": [
        module(
            4,
            "Competitors as Research",
            "Using other offers to understand the customer, not to copy them.",
            [
                lesson(
                    "What a Competitor Reveals",
                    "Reading another offer as evidence about the customer's current choice.",
                    """
## They already chose something

Module 2 said the customer is already solving the problem somehow. A
competitor is often that something. Studying them tells you what the
customer currently accepts, pays, and complains about.

## Look at the offer, not the brand

What do they promise? What do they charge? How does the customer get
it? How long does it take? Those four facts matter more than their
colours or their slogan.

## Read the complaints

Public complaints, if you can find them, are customers describing the
gap. Write the complaint in the customer's words. Do not translate it
into your product idea yet.

## You are not behind

A competitor existing does not mean the market is closed. It means the
customer already spends attention or money. Your research question is
whether they are poorly served, not whether you are first.
""",
                ),
                lesson(
                    "A Comparison With a Purpose",
                    "Comparing only the points that affect your customer's decision.",
                    """
## Comparison without a decision is collecting

List three alternatives the customer actually uses. For each, write
price, promise, speed, and the main complaint. Stop there unless a
decision needs another column.

## Include doing nothing

Doing nothing, or coping badly, is often the real alternative. If most
people simply live with the problem, your competition is inertia, and
the research should ask why changing feels unnecessary.

## Do not mystery-shop into copying

You may buy or try a competitor's offer to understand the experience.
The point is the customer's path, not a template for your own. Copying
the visible parts usually copies the complaints too.

## Update the size of the gap

After the comparison, write one sentence: the gap is ___. If you cannot,
you do not yet know why a customer would switch.
""",
                ),
                lesson(
                    "Talking to People Who Already Pay",
                    "Asking current customers of an alternative why they stay.",
                    """
## Staying is a choice

People who already pay a competitor have a reason. Ask what would make
them leave, and what keeps them. Their answer is better research than
your comparison table alone.

## Do not attack the alternative

If you criticise what they currently use, they will defend it. Ask what
it does well and where it wastes their time. Respect for their current
choice keeps the conversation honest.

## Separate switchers from loyal users

Some people switch often. Some never do. Mark which one you are talking
to. A switcher's complaint is not automatically the loyal user's
complaint.

## Feed it back into the decision

The research is done when it changes who you talk to next, or what you
offer. A folder of competitor notes that changes nothing is unfinished
research.
""",
                ),
            ],
            quiz(
                4,
                "Competitor Research",
                "Four questions on reading competitors as customer evidence.",
                [
                    question(
                        "What does a competitor often represent?",
                        [
                            "A brand to copy",
                            "The way the customer currently handles the problem",
                            "Proof that you should stop",
                            "A source of slogans",
                        ],
                        1,
                    ),
                    question(
                        "Which facts matter more than colours and slogans?",
                        [
                            "Office location and founding year",
                            "Promise, price, how the customer gets it, and how long it takes",
                            "Follower counts",
                            "The founder's biography",
                        ],
                        1,
                    ),
                    question(
                        "Why include doing nothing as an alternative?",
                        [
                            "Because it is polite",
                            "Because inertia is often the real competition",
                            "Because competitors do not matter",
                            "Because price never matters",
                        ],
                        1,
                    ),
                    question(
                        "When is competitor research finished?",
                        [
                            "When the folder is full",
                            "When it changes who you talk to next or what you offer",
                            "When you have copied the offer",
                            "When a competitor notices you",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                "Research the Alternatives",
                [
                    "Three alternatives the customer actually uses, including doing nothing if that is common.",
                    "For each, the promise, price, path, and time.",
                    "Complaints written in the customer's words.",
                    "One sentence naming the gap.",
                    "Two conversations with people who already pay an alternative: why they stay, and what would make them leave.",
                    "Each person marked as a frequent switcher or a loyal user.",
                    "The decision that changed because of this research.",
                ],
            ),
        ),
        module(
            5,
            "Segments That Differ",
            "Splitting the audience only where the difference changes the offer.",
            [
                lesson(
                    "A Segment Is a Difference That Matters",
                    "Grouping people only when they need a different conversation or offer.",
                    """
## Not every difference is a segment

Age, city, or job title can describe people and still not change what
you should offer. A segment is useful when two groups need different
words, a different price, or a different channel.

## Look for the job they are doing

Two people with the same job title may want different outcomes. One
wants speed. One wants certainty. If the offer would have to change,
they are different segments for your purpose.

## Start with two

Do not invent six segments from a spreadsheet. Find two groups whose
conversations already sound different. Research those. Add a third only
when the notes force it.

## Write the difference

"Group A wants ___. Group B wants ___." If the blanks are the same,
you do not have two segments. You have one audience described twice.
""",
                ),
                lesson(
                    "Talking to One Segment at a Time",
                    "Keeping interviews clean enough that the notes can be compared.",
                    """
## Mixed interviews blur the notes

If one conversation is with a busy parent and the next is with a
procurement officer, do not merge the notes into "customers said."
Label the segment on every page.

## Enough conversations in each

One conversation does not describe a segment. Aim for several in the
group you are currently testing before you decide the group is real.

## The offer may fit only one

You may discover that your offer fits one segment and not the other.
That is a successful piece of research. Narrowing is a result, not a
failure of ambition.

## Do not chase both at once

Early on, serve the segment whose problem is sharper and whose path to
a conversation is clearer. The other segment can wait in the notes.
""",
                ),
                lesson(
                    "When a Segment Is Too Small",
                    "Checking that the group is reachable and large enough to matter.",
                    """
## A sharp problem in a tiny group

A segment can have a real problem and still be too hard to reach, or
too small to support the hours you will spend. Research should ask
both: is the problem real, and can you find these people repeatedly?

## Reach is practical

Where do they already gather? Who introduces them? If you cannot name
a repeatable way to meet the next ten, the segment is not yet usable.

## Do not inflate the group

Calling everyone with a vague interest a segment makes the market look
larger and the conversations less useful. Keep the definition tight
enough that a stranger could tell who belongs.

## Record the decision

Write which segment you will research next month, and which you are
parking. A parked segment is not deleted. It is not allowed to dilute
this month's conversations.
""",
                ),
            ],
            quiz(
                5,
                "Segments",
                "Four questions on useful segments, separate interviews and reach.",
                [
                    question(
                        "When is a difference a useful segment?",
                        [
                            "Whenever two people have different job titles",
                            "When the groups need a different conversation, price, or channel",
                            "Whenever a spreadsheet has another column",
                            "When the market should look larger",
                        ],
                        1,
                    ),
                    question(
                        "How many segments should you start with?",
                        [
                            "As many as you can name",
                            "Two whose conversations already sound different",
                            "None, because segments delay research",
                            "Six, so none is missed",
                        ],
                        1,
                    ),
                    question(
                        "What should every interview page carry?",
                        [
                            "A slogan",
                            "The segment label",
                            "The competitor's logo",
                            "A promise to serve everyone",
                        ],
                        1,
                    ),
                    question(
                        "What makes a segment usable?",
                        [
                            "A clever name",
                            "A real problem and a repeatable way to meet the next people in it",
                            "A large vague audience",
                            "Interest from friends",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                "Split the Audience Carefully",
                [
                    "Two groups whose conversations sound different, with what each wants.",
                    "One difference you decided was not a segment, and why.",
                    "Interview pages labelled with the segment.",
                    "Several conversations in the segment you are testing.",
                    "Whether the offer fits one segment better, and the narrowing you chose.",
                    "The repeatable way you will meet the next ten people in that segment.",
                    "The segment you are parking this month, and why.",
                ],
            ),
        ),
        module(
            6,
            "From Notes to a Decision",
            "Turning research into one change you will make next week.",
            [
                lesson(
                    "Research Ends in a Decision",
                    "Refusing to let notes pile up without a choice attached.",
                    """
## Module 1 asked for a decision

Research with no decision attached becomes a hobby. After a round of
conversations, write the decision the research was meant to inform:
who to serve, what to offer, what to charge, or whether to stop.

## One decision

If the notes seem to support four decisions, pick the one that blocks
the others. Usually it is who the customer is. Price can wait until
that is stable.

## The decision can be "not yet"

"Not yet, because ___" is a decision if the blank names the missing
evidence and the date you will have it. "Not yet" with no blank is
delay.

## Put the decision on the notes

Write it at the top of the synthesis. A decision kept only in your
head will be reopened by the next interesting conversation.
""",
                ),
                lesson(
                    "A One-Page Synthesis",
                    "Compressing the research so the decision can see it.",
                    """
## One page

Who you talked to. What repeated. What surprised you. What you still
do not know. The decision. If it does not fit on one page, you are
including notes that the decision does not need.

## Repeated beats vivid

A vivid story from one conversation is memorable and may be unusual.
The synthesis leads with what repeated across people who do not know
each other.

## Surprises stay visible

Write the surprise even if it weakens the idea. A synthesis that only
confirms the starting belief was not research.

## Date it

A synthesis without a date will be treated as current long after the
market or your offer has moved. Date the page.
""",
                ),
                lesson(
                    "The Next Week Follows the Page",
                    "Making sure the calendar matches the decision.",
                    """
## A decision that does not change the week is a slogan

If the synthesis says the customer is a different group, next week's
conversations are with that group. If it says the price is wrong, the
next offers use the new price. Check the calendar against the page.

## Tell one person the decision

Say the decision and the reason in a few sentences. If you cannot, the
synthesis is not clear enough yet.

## Reopen only with new evidence

A later conversation can reopen the decision. A later mood cannot.
Write what new evidence would be enough.

## Keep the old page

Do not overwrite last month's synthesis. The stack of pages is how you
see whether research is moving or circling.
""",
                ),
            ],
            quiz(
                6,
                "Research Decisions",
                "Four questions on ending research in a decision, synthesising one page and matching the week to it.",
                [
                    question(
                        "What should a round of research end with?",
                        [
                            "More notes",
                            "A decision about who to serve, what to offer, what to charge, or whether to stop",
                            "A longer questionnaire",
                            "A competitor logo board",
                        ],
                        1,
                    ),
                    question(
                        "What belongs at the front of the synthesis?",
                        [
                            "The most vivid single story",
                            "What repeated across people who do not know each other",
                            "The starting belief",
                            "A list of tools used",
                        ],
                        1,
                    ),
                    question(
                        "What does 'not yet' need in order to be a decision?",
                        [
                            "A hopeful tone",
                            "The missing evidence and the date you will have it",
                            "A larger sample with no date",
                            "Agreement from friends",
                        ],
                        1,
                    ),
                    question(
                        "How do you know the decision was real?",
                        [
                            "It sounded clear",
                            "Next week's calendar matches it",
                            "It was kept private",
                            "It did not change any conversation",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                "Turn Notes into One Decision",
                [
                    "The decision this round of research was meant to inform.",
                    "The one-page synthesis: who, what repeated, what surprised you, what you still do not know, and the decision.",
                    "The date on the page.",
                    "If the decision is not yet, the missing evidence and the date.",
                    "Next week's calendar checked against the page.",
                    "The few sentences you used to tell one person the decision.",
                    "The new evidence that would be enough to reopen it.",
                    "Last month's synthesis kept, not overwritten.",
                ],
            ),
        ),
        module(
            7,
            "Research You Can Repeat",
            "A monthly habit that stays cheap enough to continue.",
            [
                lesson(
                    "A Small Monthly Round",
                    "Keeping research alive without turning it into a second business.",
                    """
## Module 3 asked for a habit

A large study once a year goes stale. A small round every month stays
useful: a handful of conversations, a look at complaints, and a
synthesis.

## Set the monthly minimum

For example: five conversations with the current segment, and one
page. If the month misses the minimum, the next month starts with
research, not with a new campaign.

## Keep it cheap

Use the channel that already reaches the segment. Do not buy a tool or
a panel for a question five conversations can answer.

## The habit serves a decision

Each month's round should name the decision it might change. Research
with no possible decision is tourism.
""",
                ),
                lesson(
                    "Questions That Stay Fresh",
                    "Updating the interview questions when the offer changes.",
                    """
## Old questions answer an old offer

If the offer changed, the questions should change. Asking only about
the original problem can miss the new objection.

## Keep a core

Keep three questions stable so months can be compared: what they do
now, what it costs them, and what would make them switch. Add one
question that belongs to this month's decision.

## Retire a question

If a question has produced the same answer for two months and no
decision depends on it, retire it. The conversation has room for
something you do not yet know.

## Write the questions down

A conversation from memory drifts into a pitch. The written questions
keep the monthly round comparable.
""",
                ),
                lesson(
                    "When the Habit Slips",
                    "Restarting research without pretending the gap did not happen.",
                    """
## Notice the gap

If two months pass with no conversations, say so on the synthesis.
Do not backfill imaginary notes. Restart with the minimum round.

## Find the reason

Usually the habit slipped because building or selling felt more urgent,
or because the last answers were uncomfortable. Write the reason. The
repair depends on it.

## Lower the minimum if life changed

If the season is heavier, lower the monthly number rather than
abandoning the habit. Two honest conversations beat a promised ten
that never happen.

## Tell the truth in the decision

A decision made during a research gap should say that the latest
evidence is old. Acting on stale notes as if they were fresh is how
research becomes decoration.
""",
                ),
            ],
            quiz(
                7,
                "Repeatable Research",
                "Four questions on a monthly round, fresh questions and restarting after a gap.",
                [
                    question(
                        "What keeps research useful after the first study?",
                        [
                            "A larger study once a year",
                            "A small monthly round with a synthesis",
                            "A new tool",
                            "Rereading the first notes only",
                        ],
                        1,
                    ),
                    question(
                        "Which questions should stay stable so months can be compared?",
                        [
                            "Whatever comes to mind",
                            "What they do now, what it costs them, and what would make them switch",
                            "Only questions about your brand",
                            "Questions friends find easy",
                        ],
                        1,
                    ),
                    question(
                        "What should you do after two months with no conversations?",
                        [
                            "Backfill notes from memory",
                            "Say the gap happened and restart with the minimum round",
                            "Treat the old notes as fresh",
                            "Stop researching permanently",
                        ],
                        1,
                    ),
                    question(
                        "What should a decision say if it is made during a research gap?",
                        [
                            "That the evidence is current",
                            "That the latest evidence is old",
                            "That research no longer matters",
                            "That friends confirmed it",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                "Keep a Monthly Round",
                [
                    "This month's minimum: how many conversations, and the one-page synthesis.",
                    "The decision this month's round might change.",
                    "The three stable questions, and the one question added for this month.",
                    "A question you retired, and why.",
                    "The written question list used in the conversations.",
                    "Any research gap, stated honestly, with the reason it happened.",
                    "The lowered minimum if this season is heavier.",
                    "If a decision used old evidence, the sentence that says so.",
                ],
            ),
        ),
        module(
            8,
            "Research Used to Delay",
            "Noticing when more research is avoiding a decision.",
            [
                lesson(
                    "The Signs of Delay",
                    "Telling useful uncertainty from a reluctance to choose.",
                    """
## Useful uncertainty

You do not yet know who the customer is, or whether they pay. More
conversations are the work.

## Delay

You already have repeated answers, and you commission another round
because the decision would require a price, a no, or a start. The
research is real activity and still a delay.

## A test

If the next ten conversations are unlikely to change the decision,
the research is finished for now. Write the decision.

## Ask someone else

Show the synthesis to the honest person. Ask: "Is there a decision
this page already supports?" If they can see it and you are still
researching, you are probably delaying.
""",
                ),
                lesson(
                    "Starting With Imperfect Research",
                    "Acting when the notes are good enough, and keeping the habit afterwards.",
                    """
## Good enough

Good enough means the repeated answers point the same way, the gap is
named, and the remaining unknowns can be learned by offering. It does
not mean every question is closed.

## Offer as research

Once you offer, the market answers questions interviews cannot: will
they pay, and will they use it? Refusing to offer until research feels
complete avoids the only evidence that remains.

## Keep one eye on the notes

Starting does not end research. It changes the mix. Fewer exploratory
conversations, more notes from real offers and deliveries.

## Write what you will not research further

List the questions you are closing for this month. Closing them is
what frees the week for the offer.
""",
                ),
                lesson(
                    "Research in the Rest of the Pathway",
                    "Carrying the habit into pricing, positioning, and the business model.",
                    """
## The habit travels

Later courses ask what to charge, how to describe the value, and how
money arrives. Those decisions still need the customer's words and the
monthly round. Do not leave research behind as a finished chapter.

## Do not restart from zero

When a later decision needs evidence, start from the syntheses you
already have. Repeating the first interviews wastes the record.

## The standard stays

A decision, a date, a page, and a week that matches the page. That
standard is the course.

## Next month

Book the monthly round before the month starts. Research that depends
on leftover time does not happen.
""",
                ),
            ],
            quiz(
                8,
                "Research and Delay",
                "Four questions on spotting delay, acting on good-enough research and keeping the habit.",
                [
                    question(
                        "When is more research a delay?",
                        [
                            "Whenever you talk to customers",
                            "When repeated answers already support a decision you are avoiding",
                            "When a conversation is uncomfortable",
                            "When the synthesis is one page",
                        ],
                        1,
                    ),
                    question(
                        "What does good-enough research mean?",
                        [
                            "Every question is closed",
                            "Repeated answers point the same way, and remaining unknowns can be learned by offering",
                            "Friends agree",
                            "The notes fill a folder",
                        ],
                        1,
                    ),
                    question(
                        "What can an offer learn that an interview cannot?",
                        [
                            "The customer's job title",
                            "Whether they will pay and use it",
                            "The competitor's colours",
                            "A better slogan",
                        ],
                        1,
                    ),
                    question(
                        "What should you do before the month starts?",
                        [
                            "Wait for leftover time",
                            "Book the monthly research round",
                            "Delete the old syntheses",
                            "Restart every interview from zero",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                "Decide or Keep Researching",
                [
                    "The repeated answers you already have.",
                    "Whether another ten conversations are likely to change the decision, and why.",
                    "The honest person's answer to whether the page already supports a decision.",
                    "The decision you made, or the missing evidence if research is still useful.",
                    "The first offer made as research, and what it taught that interviews had not.",
                    "The questions you closed for this month.",
                    "The later decision that reused an existing synthesis instead of starting from zero.",
                    "The date the next monthly round is booked.",
                ],
            ),
        ),
    ],
    "ENT-107": [
        module(
            4,
            "Proof Instead of Claims",
            "Giving the customer something they can check.",
            [
                lesson(
                    "A Claim Is Not Evidence",
                    "Separating what you say the offer does from what a customer can verify.",
                    """
## Customers have heard claims

"Better," "faster," and "easier" are claims. Module 1 said nobody wants
your product; they want the pain reduced. A claim asks them to trust
you. Proof lets them check.

## Kinds of proof you can actually offer

- A short demonstration.
- A before-and-after from a real delivery, with permission.
- A clear description of what they will have at the end.
- A small paid trial.

## Do not invent proof

A made-up testimonial or a result you did not deliver is not proof. It
is a risk to the only asset that makes the next sale possible.

## Put proof next to the claim

If you say the delivery takes two days, show the steps that make two
days believable. A claim with no neighbouring proof is decoration.
""",
                ),
                lesson(
                    "The First Proof Is a Delivery",
                    "Using the first real result as the evidence later customers can see.",
                    """
## Before the first delivery

Be honest that you are early. Offer a narrow promise and a fair price.
Do not borrow proof from someone else's business.

## After the first delivery

Write what the customer had before, what you did, and what they had
after. Ask permission before you show any of it to anyone else.

## One real result

One permitted, specific result beats five vague compliments. Specific
means the starting point, the work, and the outcome, in language the
next customer recognises.

## If the result was mixed

Say so in your own notes. Do not publish a mixed result as a clean
success. You can still learn from it. You cannot use it as proof.
""",
                ),
                lesson(
                    "Proof the Customer Can Repeat",
                    "Making the evidence checkable without you in the room.",
                    """
## They should be able to see it

A demonstration they can watch, a sample they can hold, or a first step
they can try. Proof that depends on your explanation alone is still a
claim.

## Keep it short

Proof that takes an hour to inspect will not be inspected. One page, or
a few minutes. The customer is deciding whether to continue, not
studying your whole method.

## Invite a question

"What would you need to see to believe this?" Their answer tells you
which proof is missing. Build that proof, not a louder claim.

## Update proof as delivery improves

Old proof that no longer matches the current offer will be discovered.
Retire it. Current proof only.
""",
                ),
            ],
            quiz(
                4,
                "Proof",
                "Four questions on claims, first deliveries and checkable evidence.",
                [
                    question(
                        "What does a claim ask the customer to do?",
                        [
                            "Check a result",
                            "Trust you without evidence",
                            "Compare prices",
                            "Ignore the pain",
                        ],
                        1,
                    ),
                    question(
                        "Which is usable proof?",
                        [
                            "A made-up testimonial",
                            "A permitted before-and-after from a real delivery",
                            "A louder slogan",
                            "A competitor's result presented as yours",
                        ],
                        1,
                    ),
                    question(
                        "What should you do with a mixed result?",
                        [
                            "Publish it as a clean success",
                            "Keep it in your notes and not use it as proof",
                            "Hide the delivery entirely",
                            "Raise the price",
                        ],
                        1,
                    ),
                    question(
                        "What question tells you which proof is missing?",
                        [
                            "Do you like it?",
                            "What would you need to see to believe this?",
                            "Would you recommend me?",
                            "Is the logo clear?",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                "Replace a Claim with Proof",
                [
                    "Three claims in your current offer, rewritten as something a customer can check.",
                    "The proof you can offer now, without inventing a result.",
                    "If you have delivered, the before, the work, and the after, with permission noted.",
                    "A mixed result kept in your notes and not published as success.",
                    "A short demonstration or sample a customer can inspect without a long explanation.",
                    "One customer's answer to what they would need to see.",
                    "Any old proof you retired because the offer has changed.",
                ],
            ),
        ),
        module(
            5,
            "The Customer's Words",
            "Describing the value in the language the customer already uses.",
            [
                lesson(
                    "Your Words Are Not Their Words",
                    "Catching the jargon that makes a clear offer sound foreign.",
                    """
## Jargon feels precise and lands badly

You may call it a workflow, a framework, or a solution. The customer
may say they waste Friday chasing replies. Module 2 asked you to write
the proposition in a usable sentence. That sentence should survive
being read aloud to the customer.

## Collect their phrases

From interviews, list the phrases they repeat. Build the proposition
from those phrases. If your sentence uses none of them, it is still
your sentence.

## Read it back

Say the sentence to someone in the segment. Ask them to repeat what
they think you offer. If they repeat your jargon, or cannot repeat it,
rewrite.

## Keep one sentence

A paragraph of careful language is still hard to carry. One sentence
in their words, then proof.
""",
                ),
                lesson(
                    "Words That Promise Too Much",
                    "Removing guarantees the delivery cannot keep.",
                    """
## Strong words create a debt

"Always," "guaranteed," and "never" are promises. If the delivery
depends on the customer, the calendar, or a supplier, those words are
debts you may not be able to pay.

## Say the real boundary

"Usually within two days, if you send the files by noon" is weaker
marketing and stronger trust. The boundary is part of the proposition.

## Ask what they heard

After you say the sentence, ask what they think is included. If they
heard more than you will deliver, the sentence is too loose.

## Repair before the sale

Tighten the words before they pay. Repairing after a disappointed
customer is slower and more expensive.
""",
                ),
                lesson(
                    "Different Listeners, Same Promise",
                    "Changing the example without changing what is offered.",
                    """
## Module 2 allowed different tellings

A customer, a parent paying for them, and a partner may need different
examples. They should not hear different promises.

## Write the promise once

Keep one promise sentence. Under it, write the example each listener
needs. If the promise itself changes between tellings, you no longer
know what you sell.

## Check with both

If two listeners are involved in the purchase, both should be able to
repeat the same promise. A sale that depends on two incompatible
understandings will break at delivery.

## Retire a telling that drifts

If one version of the pitch keeps creating the wrong expectation, stop
using it, even if it gets more nods.
""",
                ),
            ],
            quiz(
                5,
                "Customer Language",
                "Four questions on using the customer's words, keeping promises deliverable and holding one promise.",
                [
                    question(
                        "What should the proposition sentence use?",
                        [
                            "The most professional jargon",
                            "Phrases the customer already repeats",
                            "The longest possible description",
                            "A competitor's slogan",
                        ],
                        1,
                    ),
                    question(
                        "Why are words like 'always' and 'guaranteed' risky?",
                        [
                            "They are too short",
                            "They create a debt the delivery may not be able to pay",
                            "Customers dislike clear promises",
                            "They lower the price",
                        ],
                        1,
                    ),
                    question(
                        "What should you ask after saying the sentence?",
                        [
                            "Whether they were impressed",
                            "What they think is included",
                            "Whether they like the name",
                            "Whether they know your competitors",
                        ],
                        1,
                    ),
                    question(
                        "What may change when you speak to a different listener?",
                        [
                            "The promise itself",
                            "The example, while the promise stays the same",
                            "The price, without saying so",
                            "What delivery includes",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                "Say It in Their Words",
                [
                    "Phrases customers repeated in interviews.",
                    "The proposition rewritten with those phrases.",
                    "One person who repeated what they thought you offer, and the rewrite if they could not.",
                    "Any absolute promise you removed, and the real boundary you wrote instead.",
                    "What a customer thought was included, and whether that matched delivery.",
                    "The one promise sentence, with a different example for two listeners.",
                    "A telling you retired because it created the wrong expectation.",
                ],
            ),
        ),
        module(
            6,
            "When the Test Fails",
            "Rewriting the proposition after customers do not recognise it.",
            [
                lesson(
                    "A Failed Test Is Specific",
                    "Naming which part of the proposition the customer did not accept.",
                    """
## Module 3 tested the proposition

When a test fails, do not rewrite everything. Ask which part failed:
they did not recognise the problem, they did not believe the result,
they did not accept the price, or they did not trust the delivery.

## Write the failed part

"They agreed the problem is real and did not believe we could deliver
in two days." That sentence tells you what to change. "It didn't land"
does not.

## Do not add volume

Saying the same proposition louder is not a rewrite. If they heard it
and did not accept it, the next version has to change the part that
failed.

## Keep the old sentence

Strike it through and keep it. You need to see whether the rewrite is
actually different.
""",
                ),
                lesson(
                    "Change One Part",
                    "Rewriting only the failed part so the next test can be read.",
                    """
## One change

Change the problem wording, the promised result, the proof, or the
price. Not all four. The next conversations should tell you whether
that change mattered.

## Test with the same segment

If you change the proposition and the audience at once, the result is
unreadable. Hold the segment steady.

## A fair number of conversations

One confused person is not a failed proposition. Several people in the
segment, hearing the same sentence, are a test. Write how many you
will ask before you rewrite again.

## If the rewrite also fails

Then the problem may be the offer, not the sentence. Take that back to
the offer and the delivery, not to a third slogan.
""",
                ),
                lesson(
                    "Knowing When the Proposition Is Good Enough",
                    "Stopping the rewrite when customers can repeat it and act.",
                    """
## The signs

People in the segment can repeat the promise. They ask about the next
step rather than about what you mean. Some of them take that step.

## Good enough is not permanent

The proposition can be rewritten later if the offer or the segment
changes. Good enough means you stop polishing and start offering.

## Do not wait for universal agreement

Some people will not want it. That is not a failed proposition. A
proposition fails when the right people cannot tell what it is, or do
not believe it.

## Write the version you will use

Date it. Use that version in every telling until a new test says
otherwise.
""",
                ),
            ],
            quiz(
                6,
                "Failed Tests",
                "Four questions on naming the failed part, changing one thing and stopping the rewrite.",
                [
                    question(
                        "What should you write after a failed test?",
                        [
                            "It didn't land",
                            "Which part failed: problem, belief, price, or trust in delivery",
                            "A louder version of the same sentence",
                            "A new audience immediately",
                        ],
                        1,
                    ),
                    question(
                        "Why change only one part?",
                        [
                            "Because rewriting is slow",
                            "So the next test can show whether that change mattered",
                            "Because customers dislike any change",
                            "Because price never matters",
                        ],
                        1,
                    ),
                    question(
                        "What is not a failed proposition?",
                        [
                            "The right people cannot tell what it is",
                            "Some people do not want it",
                            "The right people do not believe it",
                            "Nobody can repeat the promise",
                        ],
                        1,
                    ),
                    question(
                        "What are signs the proposition is good enough?",
                        [
                            "You are tired of rewriting",
                            "People in the segment can repeat it, ask about the next step, and some take it",
                            "Everyone agrees",
                            "The sentence uses impressive words",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                "Rewrite After a Failed Test",
                [
                    "The failed part, named specifically.",
                    "The old sentence, kept and struck through.",
                    "The one part you changed.",
                    "The segment held steady during the retest.",
                    "How many people heard the new sentence, and what they repeated.",
                    "Whether the rewrite failed again, and whether the problem is now the offer rather than the sentence.",
                    "The dated version you will use until a new test says otherwise.",
                ],
            ),
        ),
        module(
            7,
            "One Proposition Everywhere",
            "Keeping the same promise in every place the customer meets you.",
            [
                lesson(
                    "Drift Across Channels",
                    "Noticing when a message, a page, and a conversation promise different things.",
                    """
## Drift happens quietly

The conversation says one thing. A message shortens it into something
else. A page adds a promise you do not deliver. The customer meets all
three and trusts none.

## Collect the tellings

Write the proposition as it currently appears in each place. Put them
side by side. Circle every promise that is not in the dated sentence.

## Remove the extra promises

Cut anything the delivery does not keep. A shorter consistent promise
beats a generous inconsistent one.

## Check once a month

Channels drift again. A monthly side-by-side is enough. It belongs in
the same review as the offer.
""",
                ),
                lesson(
                    "Short Forms of the Same Promise",
                    "Making a shorter version that does not become a different offer.",
                    """
## Short is allowed

A subject line or a spoken introduction can be shorter than the full
sentence. It cannot add a result, a speed, or a price the full sentence
does not contain.

## Write the short form on purpose

Do not improvise a shorter version in the moment. Write it, and check
it against the dated promise.

## If the short form confuses people

Lengthen it until they can repeat the promise. Clarity beats brevity.

## One owner

You own the sentence. If someone else writes a message for you, they
get the dated sentence and the short form. They do not invent a third.
""",
                ),
                lesson(
                    "When the Offer Changes",
                    "Updating every telling on the same day.",
                    """
## A change that updates only one place creates drift

If the price, the timing, or the result changes, update the sentence,
the short form, and every place the customer sees them, on the same
day.

## Tell current customers

If the change affects people already promised something, tell them
before they discover it. The proposition includes keeping faith with
what they were told.

## Retire the old sentence

Mark it retired with the date. Do not leave it where a customer can
still find it.

## The test after a change

Ask two customers to repeat the new promise. If they repeat the old
one, the update did not reach them.
""",
                ),
            ],
            quiz(
                7,
                "One Proposition",
                "Four questions on drift, short forms, and updating every telling together.",
                [
                    question(
                        "What is proposition drift?",
                        [
                            "A sentence that is too short",
                            "Different places promising different things",
                            "A customer asking a question",
                            "A price that is written down",
                        ],
                        1,
                    ),
                    question(
                        "What may a short form not do?",
                        [
                            "Be shorter than the full sentence",
                            "Add a result, speed, or price the full promise does not contain",
                            "Be written down in advance",
                            "Be checked against the dated promise",
                        ],
                        1,
                    ),
                    question(
                        "When should every telling be updated?",
                        [
                            "Whenever you remember, over several weeks",
                            "On the same day the offer changes",
                            "Only after customers complain",
                            "Only on the page, not in conversation",
                        ],
                        1,
                    ),
                    question(
                        "What shows the update reached people?",
                        [
                            "You changed the page",
                            "Two customers can repeat the new promise",
                            "The old sentence is still findable",
                            "A new slogan exists",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                "Make Every Telling Match",
                [
                    "The proposition as it currently appears in each place the customer meets you.",
                    "Every extra promise circled and removed.",
                    "The written short form, checked against the dated promise.",
                    "One short form you lengthened because people could not repeat the promise.",
                    "If the offer changed, the same-day updates to every telling.",
                    "What you told current customers, if the change affected them.",
                    "The old sentence marked retired with the date.",
                    "Two customers repeating the current promise.",
                ],
            ),
        ),
        module(
            8,
            "A Promise You Can Deliver",
            "Keeping the proposition inside what this month's delivery can do.",
            [
                lesson(
                    "Delivery Sets the Ceiling",
                    "Letting the current ability to deliver limit the promise.",
                    """
## The proposition cannot outrun delivery

A sentence that sells more than this month can deliver borrows trust
from the future. Module 1's pain is real. The promise still has to be
one you can keep now.

## Write the delivery beside the promise

For each part of the promise, write the step that makes it true. If a
part has no step, remove it from the promise.

## Capacity is part of the promise

If you can deliver three a week, do not promise a volume you cannot
reach. Saying "limited this month" is honest. Taking the orders and
missing them is not.

## Review after the first deliveries

If delivery took longer than the promise, change the promise or the
steps before the next sale. Do not hope the next one will be faster.
""",
                ),
                lesson(
                    "Saying No When You Cannot Keep It",
                    "Refusing work the current proposition does not cover.",
                    """
## A request outside the promise

Customers will ask for extras. If the extra is outside the dated
promise, say so. You can offer it later as a separate piece. You
should not silently absorb it and then miss the original promise.

## Scope belongs in the proposition

What is included, and what is not, in one line each. Customers are
relieved by a clear edge. They are angered by an edge they discover
late.

## A no protects the proof

Every kept promise becomes proof. Every missed promise spends it.
Refusing the wrong work is how proof stays usable.

## Record the requests

The extras people ask for are research. Keep the list. It may become
a later offer. It is not automatically part of this one.
""",
                ),
                lesson(
                    "The Proposition as a Working Tool",
                    "Using the sentence in ordinary weeks, not only at the start.",
                    """
## Use it

The dated sentence guides the conversation, the message, the delivery,
and the no. If a week of selling happens without it, the course stayed
theoretical.

## Review it monthly

Once a month, read the sentence against the last deliveries. Keep it,
or change one part and update every telling.

## The standard

Customer's words. Proof they can check. One promise. A delivery that
can keep it. That is a value proposition you can use.

## Next sale

Before the next offer, read the sentence aloud. If you cannot deliver
it this month, change the sentence before you speak.
""",
                ),
            ],
            quiz(
                8,
                "A Deliverable Promise",
                "Four questions on matching the promise to delivery, refusing extra work and reviewing the sentence.",
                [
                    question(
                        "What sets the ceiling of the proposition?",
                        [
                            "The strongest claim you can write",
                            "What this month's delivery can actually keep",
                            "A competitor's promise",
                            "What the customer hopes",
                        ],
                        1,
                    ),
                    question(
                        "What should you do with a part of the promise that has no delivery step?",
                        [
                            "Leave it, because it sounds strong",
                            "Remove it from the promise",
                            "Explain it more loudly",
                            "Add it to the price",
                        ],
                        1,
                    ),
                    question(
                        "What should you do when a customer asks for work outside the promise?",
                        [
                            "Silently absorb it",
                            "Say it is outside the promise, and record the request",
                            "Change the promise after they have paid",
                            "Ignore the request and the original delivery",
                        ],
                        1,
                    ),
                    question(
                        "What should you do before the next offer?",
                        [
                            "Invent a stronger claim",
                            "Read the sentence and change it if you cannot deliver it this month",
                            "Avoid repeating the price",
                            "Add every extra customers have requested",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                "Keep the Promise Deliverable",
                [
                    "The dated promise, with the delivery step beside each part.",
                    "Any part removed because no step made it true.",
                    "This month's capacity, and how the promise stays inside it.",
                    "One delivery that took longer than promised, and the change you made before the next sale.",
                    "What is included and what is not, in one line each.",
                    "One request you refused because it was outside the promise.",
                    "The list of extras people asked for, kept as research.",
                    "The monthly check of the sentence against the last deliveries.",
                ],
            ),
        ),
    ],
    "ENT-108": [
        module(
            4,
            "Customer Money First",
            "Funding the next step with payment from the people you serve.",
            [
                lesson(
                    "Revenue Is a Form of Funding",
                    "Seeing a customer payment as capital that does not take ownership or create a debt.",
                    """
## Before you look outward

Modules 2 and 3 covered debt and equity. Before either, ask whether a
customer can pay for the next step. A deposit, a pre-sale, or a first
invoice funds the work without a lender or an investor.

## Why it is different

Customer money arrives because someone wants the result. It tests the
offer at the same time as it funds it. Debt and equity can fund an
offer nobody has agreed to buy.

## What you can ask for

A deposit before delivery, payment on delivery, or a small prepaid
package. The ask has to match what you can deliver. Taking money for
work you cannot schedule is a promise problem, not a funding success.

## Record it separately

Keep customer funding visible in the cash notes. If the business only
moves when a customer pays, that is information for any later funding
conversation.
""",
                ),
                lesson(
                    "Pre-Selling Without Overpromising",
                    "Taking money early only for a result you can describe and deliver.",
                    """
## Pre-selling is a promise

A customer who pays early is trusting a date and a result. Write both
before you ask. If either is vague, you are not ready to take the money.

## A small first batch

Sell a number you can deliver in the time you named. Stop when that
number is reached. A waitlist you cannot serve is not funding. It is a
queue of disappointed people.

## What to do with the money

Spend it on the delivery you sold, not on a wider idea. Mixing pre-sale
money into unrelated costs is how a funded delivery becomes an
unfinished one.

## If you cannot deliver

Tell the customer early and return the money. A refund protects the
chance to sell again. Silence spends it.
""",
                ),
                lesson(
                    "When Customer Money Is Not Enough",
                    "Knowing the gap without treating outside money as the first answer.",
                    """
## Name the gap

After customer payments and your own affordable contribution, write
what is still missing and what it would buy. A gap with no named
purchase is not yet a funding need.

## Delay the cost if you can

Some costs can wait until more customers pay. Waiting is slower and
often safer. Write which costs can wait and which cannot.

## Outside money has a price

Debt has to be repaid. Equity changes who decides. Customer money does
neither, which is why the gap should be real before you pay either
price (Modules 2 and 3).

## Do not hide a weak offer behind funding

If customers are not paying, more capital can postpone the evidence.
Fix the offer, or shrink the cost, before you borrow or sell a share.
""",
                ),
            ],
            quiz(
                4,
                "Customer Money",
                "Four questions on customer payments as funding, pre-selling and naming a real gap.",
                [
                    question(
                        "Why is customer money different from debt or equity?",
                        [
                            "It never has to be recorded",
                            "It arrives because someone wants the result, and it tests the offer",
                            "It does not have to be delivered",
                            "It is always larger",
                        ],
                        1,
                    ),
                    question(
                        "What must be written before you take a pre-sale?",
                        [
                            "A wider vision",
                            "The date and the result",
                            "A promise to serve everyone who asks",
                            "An investor update",
                        ],
                        1,
                    ),
                    question(
                        "What should pre-sale money be spent on?",
                        [
                            "Unrelated costs",
                            "The delivery that was sold",
                            "A new logo",
                            "Personal spending with no record",
                        ],
                        1,
                    ),
                    question(
                        "What should you do if customers are not paying?",
                        [
                            "Raise money to postpone the evidence",
                            "Fix the offer or shrink the cost before borrowing or selling a share",
                            "Stop recording cash",
                            "Promise a larger result",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                "Fund the Next Step from Customers",
                [
                    "The next step, and whether a customer payment could fund it.",
                    "The deposit, pre-sale, or invoice you asked for, with the date and the result written first.",
                    "The number of early sales you can deliver, and where you stopped.",
                    "Where the customer money was spent.",
                    "The remaining gap, and the named purchase it would buy.",
                    "Which costs can wait until more customers pay.",
                    "Evidence that the offer is weak, if customers are not paying, and the fix or shrink you chose.",
                ],
            ),
        ),
        module(
            5,
            "Who Gets to Decide",
            "Seeing how funding changes control of the business.",
            [
                lesson(
                    "Control Is Part of the Price",
                    "Counting decision rights as well as money.",
                    """
## Money is not the only term

A loan can restrict what you spend. An investor can require a say in
major decisions. Even a generous relative can expect a voice. Write the
control term beside the amount.

## Decisions that matter

Who you serve, what you charge, whether you take on debt, and whether
you stop. If funding requires someone else's approval for those, the
price is higher than the interest rate or the percentage.

## Ask before you celebrate

"What decisions would I no longer make alone?" Ask it of any offer of
money. A vague "we will stay involved" is a control term. Get it in
writing or decline.

## Your own money has control too

Spending your savings is a decision. It does not give a stranger a
vote. It does reduce your runway. Count that, and do not pretend
self-funding is free.
""",
                ),
                lesson(
                    "Promises You Make to Get Money",
                    "Reading the obligations that come with a loan or an investment.",
                    """
## Obligations outlive the excitement

Repayment dates, reporting, personal guarantees, and approval rights
remain after the money is spent. List them before you accept.

## A personal guarantee

If you guarantee a loan personally, the business risk becomes a
personal risk. That can be unaffordable even when the business case
looks tidy (ENT-103).

## Reporting is work

Investors and lenders may require updates. Those hours come from the
same week as customers. Count them.

## If you do not understand a term

Do not sign. Ask someone qualified, and pay for that advice if needed.
A term you cannot explain is a term you cannot price.
""",
                ),
                lesson(
                    "Keeping a Decision You Can Live With",
                    "Choosing funding only when the control terms fit the business you want.",
                    """
## Fit with the life and the size

Module 3 of ENT-101 asked how big the business needs to be. Funding
that forces a size or a pace you do not want is the wrong funding,
even if the amount is attractive.

## Write the walk-away line

Before any conversation, write the control terms you will not accept.
If the offer crosses the line, decline. Deciding the line afterwards
lets the amount do the deciding.

## A smaller path can be the controlled path

Customer money and slower growth may leave you in charge of the
decisions that matter. That is a legitimate choice, not a failure to
be ambitious.

## Review after the money arrives

If you do take funding, reread the terms in the first month. Control
lost on paper becomes real at the first disagreement. Know what you
signed.
""",
                ),
            ],
            quiz(
                5,
                "Control",
                "Four questions on decision rights, obligations and the walk-away line.",
                [
                    question(
                        "What should be written beside the amount of any funding?",
                        [
                            "Only the interest rate",
                            "The control term: which decisions you would no longer make alone",
                            "The hoped-for valuation",
                            "A slogan",
                        ],
                        1,
                    ),
                    question(
                        "Why does a personal guarantee matter?",
                        [
                            "It is only a formality",
                            "It can turn business risk into personal risk",
                            "It removes the need to repay",
                            "It gives the customer a vote",
                        ],
                        1,
                    ),
                    question(
                        "What should you do with a term you cannot explain?",
                        [
                            "Sign and ask later",
                            "Not sign until someone qualified explains it",
                            "Ignore it if the amount is large",
                            "Assume it is standard",
                        ],
                        1,
                    ),
                    question(
                        "When should the walk-away line be written?",
                        [
                            "After the offer arrives",
                            "Before the conversation",
                            "Only if you decline",
                            "Never, because terms are always negotiable later",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                "Price the Control",
                [
                    "Any offer of money, with the amount and the control term side by side.",
                    "The decisions you would no longer make alone.",
                    "The obligations: repayment, reporting, guarantees, and approvals.",
                    "Whether a personal guarantee would put rent, study, or savings at risk.",
                    "The hours reporting would take.",
                    "A term you did not understand, and who explained it or why you did not sign.",
                    "Your walk-away line, written before the conversation.",
                    "The choice you made, and whether it fits the size of business you actually want.",
                ],
            ),
        ),
        module(
            6,
            "A Simple Cash Plan",
            "Seeing money in and money out over the next few months.",
            [
                lesson(
                    "Cash Is Not the Same as Hope",
                    "Planning from money you have and payments you can reasonably expect.",
                    """
## A cash plan is a calendar of money

For each of the next three months, write money you have, money you
expect from named customers, and money that must go out. Hope is not
an expected payment.

## Named customers only

Count a payment only if a person has agreed, or if you have a written
reason from past behaviour. "Sales will pick up" is not a line.

## Costs that do not wait

Rent for a tool, a supplier, a repayment. Mark the costs that arrive
whether or not a customer pays. Those decide whether a slow month is
survivable.

## The lowest point

Find the week where cash is lowest. That week, not the average month,
is the one the plan has to survive.
""",
                ),
                lesson(
                    "A Slow Month on Paper",
                    "Testing the plan against fewer payments than you hope for.",
                    """
## Write the slow version

Cut expected customer money by a third, or remove the least certain
payment. See whether the must-pay costs still fit.

## What you would delay

In the slow version, list the spending you would pause. If the list is
empty, the slow month has no plan. It has a wish.

## Do not use new funding to hide the slow version

If the slow month fails, the first response is lower costs or faster
customer payment, not an automatic search for a loan.

## Update monthly

A cash plan older than a month is a memory. Refresh it when a payment
arrives or a cost changes.
""",
                ),
                lesson(
                    "Separating Business Money",
                    "Keeping the cash plan visible by not mixing it with personal spending.",
                    """
## Mixing hides the truth

If business money and personal money share one pool, you cannot see
whether the business paid for itself. Separate them, even if the
separation is two labelled records.

## Pay yourself on purpose

If you take money out, write it as a line. An unrecorded withdrawal
makes the cash plan lie.

## Do not fund personal gaps from customer deposits

A deposit belongs to a delivery. Spending it on a personal bill is how
a funded order becomes a debt to the customer.

## The plan is a tool

Use it before a spending decision, not only after a shortage. If the
plan says the lowest week breaks, do not make the purchase.
""",
                ),
            ],
            quiz(
                6,
                "Cash Plan",
                "Four questions on expected payments, the slow month and separating money.",
                [
                    question(
                        "What may be counted as expected money?",
                        [
                            "A hope that sales will pick up",
                            "A payment from a named customer who has agreed, or a written reason from past behaviour",
                            "Any amount you need",
                            "A possible loan you have not been offered",
                        ],
                        1,
                    ),
                    question(
                        "Which week matters most in the plan?",
                        [
                            "The average week",
                            "The week where cash is lowest",
                            "The first week only",
                            "The week with the most hopeful sales",
                        ],
                        1,
                    ),
                    question(
                        "What is the first response if the slow month fails?",
                        [
                            "An automatic search for a loan",
                            "Lower costs or faster customer payment",
                            "Ignoring the must-pay costs",
                            "Mixing in personal money without a record",
                        ],
                        1,
                    ),
                    question(
                        "Why separate business money from personal money?",
                        [
                            "Because records are decorative",
                            "So you can see whether the business paid for itself",
                            "Because deposits are personal income",
                            "So withdrawals need not be written down",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                "Write the Cash Plan",
                [
                    "Three months of money in hand, named expected payments, and must-pay costs.",
                    "The week where cash is lowest.",
                    "The slow version, with the least certain payment removed.",
                    "The spending you would pause in the slow version.",
                    "The first response if the slow version fails.",
                    "How business money and personal money are separated.",
                    "Any money taken out, written as a line.",
                    "One purchase you delayed because the lowest week could not carry it.",
                ],
            ),
        ),
        module(
            7,
            "When Not to Raise",
            "Declining outside money that the business has not earned the right to use.",
            [
                lesson(
                    "Raising to Avoid a Decision",
                    "Noticing when funding is being asked to replace evidence.",
                    """
## The uncomfortable decision

Sometimes the business needs a lower cost, a clearer offer, or a stop.
Raising money can postpone all three. If the honest next step is one
of those, funding is the wrong tool.

## Questions before any raise

- Have customers paid?
- Does the cash plan survive a slow month without this money?
- What decision am I avoiding by looking for money?

If the third answer is a real decision, make that decision first.

## Interest is not validation

Someone willing to lend or invest is not proof that customers will pay.
Their incentive is different from the customer's.

## Write the refusal

If you decline, write why. The reason protects you when the same offer
returns in a harder month.
""",
                ),
                lesson(
                    "Too Early for the Terms",
                    "Seeing when the business cannot yet carry the obligations.",
                    """
## Early businesses break fixed obligations

A repayment schedule assumes money coming in. If payments are irregular,
a fixed repayment can force a bad decision: cutting delivery, taking
worse customers, or borrowing again.

## Match the obligation to the evidence

If you cannot yet see a slow month being survived, do not add a fixed
repayment. If you cannot explain the business in one page, do not sell
a share on a story.

## Advice that skips this

"Just raise" skips the cash plan and the customer evidence. Treat it as
incomplete advice.

## Waiting is a funding decision

Choosing to wait, keep costs low, and sell is a funding route. It does
not need an apology.
""",
                ),
                lesson(
                    "A No You Can Explain",
                    "Declining money without burning the relationship or the facts.",
                    """
## A clear no

Thank them. Say the business is not at the point where this money and
these terms fit. Do not invent a softer reason that invites the same
offer next week.

## Keep the facts private if needed

You do not owe every detail. You do owe honesty about the decision.

## Leave the door accurate

If you might talk later, say what would need to be true: customer
payments, a cash plan, a use for the money. Do not say "maybe" with
nothing behind it.

## After the no

Return to the cash plan and the next customer payment. A declined
raise should change the week's work, or it was only a conversation.
""",
                ),
            ],
            quiz(
                7,
                "When Not to Raise",
                "Four questions on funding as delay, obligations the business cannot carry, and a clear no.",
                [
                    question(
                        "When is raising money the wrong tool?",
                        [
                            "Whenever a customer pays",
                            "When it postpones a lower cost, a clearer offer, or a stop",
                            "Whenever costs exist",
                            "Whenever someone offers advice",
                        ],
                        1,
                    ),
                    question(
                        "Why is a willing investor not validation?",
                        [
                            "Investors never help",
                            "Their incentive is different from a customer's payment",
                            "Only loans count as validation",
                            "Validation requires a large amount",
                        ],
                        1,
                    ),
                    question(
                        "Why can a fixed repayment be dangerous early?",
                        [
                            "Repayments are always small",
                            "Irregular customer payments may not match a fixed schedule",
                            "Lenders never require repayment",
                            "Cash plans are unnecessary",
                        ],
                        1,
                    ),
                    question(
                        "What should a clear no include?",
                        [
                            "A vague maybe",
                            "That the money and terms do not fit yet, and what would need to be true later",
                            "Every private detail",
                            "A promise to accept next week",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                "Decide Whether to Take Money",
                [
                    "The three questions answered: customer payments, slow-month survival, and the decision funding might be avoiding.",
                    "Any decision you made before looking for money.",
                    "Why a willing lender or investor is not the same as a paying customer.",
                    "Whether payments are regular enough for a fixed obligation.",
                    "The one-page explanation of the business, or the reason you would not sell a share yet.",
                    "A no you gave or would give, in the words you used.",
                    "What would need to be true before a later conversation.",
                    "The cash-plan or customer action you took after the decision.",
                ],
            ),
        ),
        module(
            8,
            "Choosing the Route",
            "Writing the funding choice and the limits that come with it.",
            [
                lesson(
                    "One Route for This Season",
                    "Picking customer money, savings, debt, or equity for the current gap.",
                    """
## A season, not a lifetime

The route can change later. For this season, pick the route that funds
the named gap with terms you can carry. Write it in one sentence.

## Prefer the route that keeps the decision

If customer money can fund the gap, use it. If it cannot, use savings
only inside the runway floor. Debt or equity come after those, and only
with the control terms written down.

## Do not combine routes casually

A deposit plus a loan plus a relative's investment is three sets of
promises. If you combine, list every promise. Most early businesses
should not.

## Date the choice

A funding choice without a review date drifts. Review it when the cash
plan is refreshed.
""",
                ),
                lesson(
                    "The Limits That Travel With the Route",
                    "Writing the caps on spending, promises, and control.",
                    """
## Limits make the route real

- How much can be spent.
- What it can be spent on.
- Which decisions stay yours.
- When you will stop and review.

## Put the limits where spending happens

A limit in a notebook you never open is not a limit. Put it beside the
cash plan.

## Crossing a limit is a new decision

If a cost would cross the cap, stop and decide again. Do not cross it
and explain afterwards.

## Tell the people involved

If a lender, investor, or family member is part of the route, they
should hear the same limits you wrote. A private limit and a public
promise will collide.
""",
                ),
                lesson(
                    "Funding After the Choice",
                    "Living with the route without reopening it every anxious week.",
                    """
## Anxiety reopens funding

A slow week will make every other route look attractive. Reopen the
choice only when the cash plan or the customer evidence changes, not
when the week feels tight.

## The work stays the work

Whatever the route, customers, delivery, and the cash plan remain the
weekly jobs. Funding does not replace them.

## If the route fails

If customer money does not arrive, or a cost breaks the cap, use the
review date early. Choose again with the new facts. Do not silently
slide into a route you already declined.

## The standard

A named gap, a chosen route, written limits, and a review date. That
is a funding decision. Everything else is a mood about money.
""",
                ),
            ],
            quiz(
                8,
                "The Funding Route",
                "Four questions on choosing one route, writing limits and not reopening the choice from anxiety.",
                [
                    question(
                        "Which route should be preferred if it can fund the gap?",
                        [
                            "Equity, because it feels ambitious",
                            "Customer money",
                            "Any combination of routes",
                            "A personal guarantee",
                        ],
                        1,
                    ),
                    question(
                        "What makes a funding limit real?",
                        [
                            "Remembering it when calm",
                            "Putting it beside the cash plan, where spending happens",
                            "Keeping it private from everyone involved",
                            "Crossing it and explaining later",
                        ],
                        1,
                    ),
                    question(
                        "When should the funding choice be reopened?",
                        [
                            "Whenever a week feels tight",
                            "When the cash plan or the customer evidence changes",
                            "Whenever another route is offered",
                            "Every Monday",
                        ],
                        1,
                    ),
                    question(
                        "What are the parts of a funding decision?",
                        [
                            "A mood, a hope, and a conversation",
                            "A named gap, a chosen route, written limits, and a review date",
                            "A large amount and a vague plan",
                            "A slogan about growth",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                "Write the Route and the Limits",
                [
                    "The named gap for this season.",
                    "The one-sentence route, and why it was preferred.",
                    "Every promise, if more than one source of money is involved.",
                    "The limits: amount, allowed spending, decisions that stay yours, and the review date.",
                    "Where those limits sit beside the cash plan.",
                    "One cost you stopped because it would have crossed a cap.",
                    "The people who heard the same limits.",
                    "The condition that would make you reopen the choice.",
                ],
            ),
        ),
    ],
    "ENT-109": [
        module(
            4,
            "Pricing a Solo Business",
            "Setting a price that pays for the hours only you can give.",
            [
                lesson(
                    "Your Hours Are the Inventory",
                    "Seeing that a solo business sells time as well as a result.",
                    """
## There is no spare team

Module 2 covered wearing every hat. Pricing has to include the hours
of selling, making, admin, and the gaps between jobs. A price that
only covers the visible making hour will quietly exhaust you.

## Count the hidden hours

For the last delivery, write the making hours and the hidden hours:
messages, revisions, travel, invoicing. The price has to live with the
total.

## A floor price

Below a certain price, the work costs more attention than it returns.
Write your floor. A job under the floor needs a smaller scope, not a
hope that it will be quick.

## Say the price with the scope

A price without a scope invites unpaid extras. The offer sentence
includes what the price covers.
""",
                ),
                lesson(
                    "Revisions and Unpaid Work",
                    "Putting a limit on changes so one customer does not consume the week.",
                    """
## Unpaid work hides in revisions

"Just one more change" repeated five times is a second job. Decide how
many revision rounds the price includes, and say so before the work
starts.

## A change outside the scope

If the customer asks for something new, price it or decline it. Doing
it free because the conversation is awkward teaches the next request.

## Track the extras for a month

Write every unpaid extra and the time it took. The total is usually
larger than it felt. Adjust the scope or the price from that total.

## Kindness is not unlimited hours

You can be respectful and still hold the scope. A clear limit is fairer
than a resentful yes.
""",
                ),
                lesson(
                    "Raising a Price You Have Outgrown",
                    "Changing the price when the work, the proof, or the demand has changed.",
                    """
## A first price can expire

If deliveries are full, the work takes longer than priced, or the
result is stronger than when you started, the old price may be a habit
rather than a decision.

## Raise it for new customers first

Tell existing customers with notice if their price will change. Do not
surprise them mid-delivery.

## Expect some refusals

A price rise that nobody refuses may still be too low. A few refusals
are information, not a disaster. Watch whether the right customers
still buy.

## Write the reason

"I raised the price because the delivery now includes ___ and takes
___ hours." A reason keeps you from discounting the moment someone
hesitates.
""",
                ),
            ],
            quiz(
                4,
                "Solo Pricing",
                "Four questions on hidden hours, revision limits and raising a price.",
                [
                    question(
                        "What must a solo price cover besides the visible making hour?",
                        [
                            "Only advertising",
                            "Selling, admin, messages, and the gaps between jobs",
                            "A future team",
                            "A competitor's price exactly",
                        ],
                        1,
                    ),
                    question(
                        "What should happen to a job priced under your floor?",
                        [
                            "Take it and hope it is quick",
                            "Offer a smaller scope, or decline",
                            "Add unpaid extras",
                            "Hide the price",
                        ],
                        1,
                    ),
                    question(
                        "How should revisions be handled?",
                        [
                            "Unlimited, to be kind",
                            "A stated number of rounds, with new requests priced or declined",
                            "Decided after the customer is unhappy",
                            "Never mentioned",
                        ],
                        1,
                    ),
                    question(
                        "What should you do when you raise a price?",
                        [
                            "Surprise existing customers mid-delivery",
                            "Give notice, write the reason, and expect some refusals",
                            "Raise it only if nobody will refuse",
                            "Lower the scope without saying so",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                "Price the Real Hours",
                [
                    "The last delivery's making hours and hidden hours.",
                    "Your floor price, and one job you resized or declined because it fell under the floor.",
                    "The scope that the price covers.",
                    "The revision rounds included, stated before the work started.",
                    "A month of unpaid extras and the time they took.",
                    "The scope or price change that followed.",
                    "If you raised a price, the reason, the notice to existing customers, and the refusals.",
                ],
            ),
        ),
        module(
            5,
            "Scope You Can Defend",
            "Holding the edge of the offer when the week is full.",
            [
                lesson(
                    "Write the Edge",
                    "Stating what is included and what is not before work begins.",
                    """
## An unwritten edge moves

If the scope lives only in the conversation, memory will favour whoever
wants more. Write what is included, what is not, and what happens if
the customer wants more.

## Send it before you start

The customer should see the edge before paying or before the first
delivery step. A scope revealed at the end feels like a trick.

## Use their words

The scope should describe the result they asked for, not your internal
process. They need to recognise the job.

## Keep a copy

When a request arrives, read the scope before you answer. Answering
from memory is how the edge moves.
""",
                ),
                lesson(
                    "The Awkward Request",
                    "Answering a request that sits just outside the scope.",
                    """
## Pause

Do not answer in the moment if the request is new. Say you will confirm
whether it is included. Then read the scope.

## Three honest answers

- It is included. Do it.
- It is not included. Offer a price or a later date.
- It is unclear. Tighten the scope so the next request is clearer.

## Do not trade scope for approval

Doing the extra to avoid a difficult reply spends next week's hours.
The customer learns that the edge is flexible. So do you.

## Record the answer

Write what you decided. The next similar request should get the same
answer, unless you have deliberately changed the offer.
""",
                ),
                lesson(
                    "When You Are the One Who Breaks Scope",
                    "Noticing extras you add yourself, and stopping the habit.",
                    """
## Founders add extras too

You may add work because you want the customer to be impressed, or
because stopping feels incomplete. Those extras are still unpaid hours.

## Ask whether the promise requires it

If the dated promise does not require the extra, it is optional. Optional
work belongs after the promised work, and only if the week has room.

## A finished delivery is the standard

Impressing someone with unpaid extras trains them to expect the extras.
A kept promise is the professional result.

## Review your own extras monthly

Count the hours you added without being asked. If the number is high,
the scope is not the problem. The habit is.
""",
                ),
            ],
            quiz(
                5,
                "Scope",
                "Four questions on writing the edge, answering an extra request and not adding unpaid work yourself.",
                [
                    question(
                        "When should the customer see the scope?",
                        [
                            "At the end of the delivery",
                            "Before paying or before the first delivery step",
                            "Only if they ask",
                            "After the first complaint",
                        ],
                        1,
                    ),
                    question(
                        "What should you do when a new request arrives?",
                        [
                            "Agree immediately to be helpful",
                            "Pause, read the scope, and give one of the three honest answers",
                            "Do it free and raise the price later",
                            "Ignore the message",
                        ],
                        1,
                    ),
                    question(
                        "Why is doing an extra to avoid a difficult reply costly?",
                        [
                            "It takes no time",
                            "It spends next week's hours and teaches that the edge is flexible",
                            "Customers dislike clear limits",
                            "It improves the scope",
                        ],
                        1,
                    ),
                    question(
                        "What is the professional result?",
                        [
                            "Unpaid extras that impress",
                            "A kept promise",
                            "A scope that changes every week",
                            "Never saying no",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                "Hold the Scope",
                [
                    "The written scope: included, not included, and what happens if they want more.",
                    "Proof the customer saw it before the work started.",
                    "One awkward request, the pause, and the answer you gave.",
                    "The record of that answer for the next similar request.",
                    "A place where the scope was unclear, and the tighter wording.",
                    "Hours you added without being asked, and whether the promise required them.",
                    "The monthly count of your own extras.",
                ],
            ),
        ),
        module(
            6,
            "A Week One Person Can Deliver",
            "Fitting sales, delivery, and admin into a week that can repeat.",
            [
                lesson(
                    "Capacity Is a Number",
                    "Counting how many deliveries a week can hold.",
                    """
## Guessing capacity overbooks the week

Write how many deliveries fit beside selling and admin. Use the real
hours from Module 4, not the hours you wish you had.

## Leave a gap

A week filled to the last hour breaks when one customer needs a
correction. Leave a gap on purpose. The gap is capacity, not laziness.

## Stop selling at the cap

When the week is full, the next customer gets a later date. Taking the
work anyway spends the gap and then the sleep.

## Publish the date you can actually start

A start date you can keep is part of the offer. An optimistic date is
a future apology.
""",
                ),
                lesson(
                    "Batch the Hats",
                    "Grouping similar work so switching does not eat the day.",
                    """
## Switching is expensive

Selling, making, and admin each need a different attention. Switching
every twenty minutes makes all three slower.

## A simple batch

One block for customer messages and offers. One block for delivery.
One short block for invoices and records. Not perfect. Repeatable.

## Delivery days

If making requires focus, give it a protected block. Do not place a
sales call in the middle of it unless the customer deadline requires
that.

## Admin does not get the best hour

Use the lower-energy hour for admin, as ENT-104 described. The best
hour goes to the hat that needs judgement.
""",
                ),
                lesson(
                    "A Full Week Without Drama",
                    "Handling a full week by changing dates, not by abandoning the limits.",
                    """
## Full is allowed

A full week is a successful solo week if the deliveries fit. It becomes
a problem only when you add more.

## The sentence for a new request

"I can start on ___." If that date is too late for them, they can
decline. That is a clean outcome.

## Do not borrow from next week

Starting next week's delivery early to look available fills the gap
you needed. Next week arrives with less room.

## Review the cap monthly

If you consistently finish early, raise the cap slightly. If you
consistently spill, lower it. The cap follows the evidence.
""",
                ),
            ],
            quiz(
                6,
                "Solo Capacity",
                "Four questions on counting capacity, batching work and handling a full week.",
                [
                    question(
                        "What should the weekly delivery cap be based on?",
                        [
                            "The hours you wish you had",
                            "The real hours left after selling and admin",
                            "How many requests arrive",
                            "A competitor's pace",
                        ],
                        1,
                    ),
                    question(
                        "Why leave a gap in the week?",
                        [
                            "To look less busy",
                            "So one correction does not break the week",
                            "So admin can take the best hour",
                            "So you can avoid selling",
                        ],
                        1,
                    ),
                    question(
                        "What does batching reduce?",
                        [
                            "The need for a price",
                            "The cost of switching between selling, making, and admin",
                            "The need for a scope",
                            "Customer messages entirely",
                        ],
                        1,
                    ),
                    question(
                        "What should a new request receive when the week is full?",
                        [
                            "A promise to start immediately",
                            "The date you can actually start",
                            "Unpaid early work borrowed from next week",
                            "Silence",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                "Set a Deliverable Week",
                [
                    "The weekly delivery cap, with the hours it is based on.",
                    "The gap you left on purpose.",
                    "One request that received a later start date because the week was full.",
                    "The batches for messages, delivery, and admin.",
                    "Where the best hour went.",
                    "One time you did not borrow from next week to look available.",
                    "The monthly review of the cap, and whether you raised or lowered it.",
                ],
            ),
        ),
        module(
            7,
            "Buying Help Without Hiring",
            "Paying for a task without taking on an employee.",
            [
                lesson(
                    "A Task, Not a Role",
                    "Buying a defined piece of work when the week cannot hold it.",
                    """
## Hire the task

Module 2 said to know when to buy help. Buy a task with a finish:
bookkeeping for the month, a repair, a design of one page. Do not buy
a vague "someone to help with the business."

## Write the task

What done looks like, the date, the price, and what they will not
decide. If you cannot write those, you are not ready to pay.

## Keep the customer relationship

If the task touches a customer, decide what the customer will see. A
helper who speaks for you without a brief can change the promise.

## Pay for done

Agree the price for the finished task, not an open hour count, unless
the task truly cannot be defined. Open hours expand.
""",
                ),
                lesson(
                    "The Cost Against Your Hours",
                    "Checking that bought help actually returns time.",
                    """
## Help that creates management

If briefing, checking, and correcting takes as long as doing the task,
you have not bought time. You have bought a second job.

## A simple test

After the task, write the hours you spent managing it and the hours it
returned. If the return is small, do not buy that task again, or write
a clearer brief.

## Buy the repeating drain

The best task to buy is the one that repeats and does not need your
judgement. Keep the judgement. Buy the repetition.

## Do not buy help to avoid a decision

If the real problem is too many offers or a weak price, a helper will
not fix it. They will make the confusion busier.
""",
                ),
                lesson(
                    "Ending the Help Cleanly",
                    "Closing a paid task so it does not become an unspoken job.",
                    """
## Done means done

When the task is finished, say so and pay as agreed. Do not let the
helper drift into the next task without a new brief and a new price.

## Keep the records

What they did, what it cost, and whether you would buy it again. The
next busy month should not start from memory.

## No accidental employment

Regular hours, set duties, and ongoing control can become employment
with legal duties. If help is becoming regular, get proper advice
before it grows. Do not improvise a job.

## Solo remains a choice

Buying a task does not mean you have failed to stay small. It means
the week has a cap. Staying small can include paid tasks.
""",
                ),
            ],
            quiz(
                7,
                "Buying Help",
                "Four questions on buying a defined task, checking that it returns time and closing it cleanly.",
                [
                    question(
                        "What should you buy?",
                        [
                            "A vague role helping with the business",
                            "A defined task with a finish, a date, and a price",
                            "Open hours with no brief",
                            "Someone to make the business decisions",
                        ],
                        1,
                    ),
                    question(
                        "When has help failed to return time?",
                        [
                            "When the task was finished",
                            "When briefing, checking, and correcting took as long as doing it",
                            "When the price was written down",
                            "When the customer did not see the helper",
                        ],
                        1,
                    ),
                    question(
                        "Which task is usually best to buy?",
                        [
                            "The judgement you should keep",
                            "A repeating drain that does not need your judgement",
                            "A decision about price",
                            "An unclear offer",
                        ],
                        1,
                    ),
                    question(
                        "What should happen when a paid task is finished?",
                        [
                            "The helper drifts into the next task",
                            "You say it is done, pay as agreed, and write a new brief before any further work",
                            "You avoid keeping a record",
                            "You promise ongoing hours casually",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                "Buy One Defined Task",
                [
                    "The repeating drain you considered buying.",
                    "The brief: done, date, price, and what they will not decide.",
                    "What the customer would see, if the task touched a customer.",
                    "Hours spent managing the help, and hours returned.",
                    "Whether you would buy that task again, and why.",
                    "The close: done, paid, and not drifted into a new task.",
                    "The record kept for the next busy month.",
                    "Whether the help is becoming regular enough to need proper advice.",
                ],
            ),
        ),
        module(
            8,
            "A Business That Can Pause",
            "Designing the solo business so illness, travel, or a hard season does not destroy it.",
            [
                lesson(
                    "A Pause Is Part of the Design",
                    "Planning for weeks when you cannot deliver.",
                    """
## Solo means the business stops when you stop

If you are ill, travelling, or in exams, delivery stops unless you
planned the pause. Pretending otherwise creates broken promises.

## Write the pause rule

How much notice customers get, which work can wait, and which promises
you will not take on before a known absence. Put the rule beside the
scope.

## Do not book through the pause

If you know a hard fortnight is coming, stop taking start dates that
fall inside it. A pause planned in advance is professional.

## Tell people early

Customers can accept a later date. They cannot accept silence after a
missed promise.
""",
                ),
                lesson(
                    "What Must Be Written Down",
                    "Keeping the business understandable if you are unavailable for a short time.",
                    """
## If only you know it, it is fragile

Where the customer list lives, what was promised, what has been paid,
and what is unfinished. Write those in one place.

## A short handover note

Not for a team. For you, returning, or for one trusted person if a
customer must be told of a delay. The note says what is open and what
to say.

## Passwords and payments

Keep access recoverable. A pause that locks you out of your own
records becomes a longer pause.

## Update the note monthly

An old note is a false comfort. Refresh it when a customer or a promise
changes.
""",
                ),
                lesson(
                    "Returning After a Pause",
                    "Restarting without overbooking the first week back.",
                    """
## The first week back is not a normal week

Clear the messages, confirm the open promises, and deliver the oldest
commitment first. Do not take new work until the open promises are
scheduled.

## Do not double the cap

Catching up by doubling the week repeats the break. Use the normal cap
and give later dates.

## Tell customers the restart date

One message: you are back, and their delivery date. Then keep it.

## The solo standard

A price that covers the hours, a scope you can defend, a weekly cap, help
bought as a task, and a pause the business can survive. That is a
playbook you can run.
""",
                ),
            ],
            quiz(
                8,
                "A Pause",
                "Four questions on planning a pause, writing the business down and returning without overbooking.",
                [
                    question(
                        "Why does a solo business need a pause rule?",
                        [
                            "Because pauses never happen",
                            "Because delivery stops when you stop, unless the pause is planned",
                            "Because customers prefer silence",
                            "Because scope does not matter during illness",
                        ],
                        1,
                    ),
                    question(
                        "What should you do before a known absence?",
                        [
                            "Take as many start dates as possible",
                            "Stop taking start dates that fall inside the absence",
                            "Hide the absence",
                            "Promise faster delivery",
                        ],
                        1,
                    ),
                    question(
                        "What belongs in one place?",
                        [
                            "Only the logo files",
                            "Customer list, promises, payments, and unfinished work",
                            "A vague intention to remember",
                            "Passwords stored nowhere",
                        ],
                        1,
                    ),
                    question(
                        "What should the first week back not do?",
                        [
                            "Confirm open promises",
                            "Double the cap to catch up",
                            "Deliver the oldest commitment first",
                            "Tell customers the restart date",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                "Design the Pause",
                [
                    "The pause rule: notice, what can wait, and which promises you will not take before a known absence.",
                    "A known absence, and the start dates you refused because of it.",
                    "The one place that holds customers, promises, payments, and unfinished work.",
                    "The short handover note.",
                    "How access to records and payments can be recovered.",
                    "The first week back: open promises scheduled before any new work.",
                    "The normal cap kept after the pause, without doubling.",
                    "The restart message sent to customers, with dates you can keep.",
                ],
            ),
        ),
    ],
    "ENT-110": [
        module(
            4,
            "Who Pays and When",
            "Deciding when money arrives, not only how much.",
            [
                lesson(
                    "Timing Is Part of the Model",
                    "Seeing that a business can be profitable on paper and still run out of cash.",
                    """
## Module 2 separated cash from profit

A model that earns a margin can still fail if the money arrives after
the costs. Who pays, and when, is part of the design, not a detail for
later.

## Write the timing

For one sale, write when you pay the costs and when the customer pays
you. If the costs come first, the model needs cash to bridge the gap,
or a different timing.

## Common timings

Payment in advance, payment on delivery, payment after an invoice
period. Each one changes the cash plan (ENT-108). Choose deliberately.

## Do not copy a timing you cannot carry

A long invoice period may be normal in some markets and impossible for
a small business with no reserve. The model's timing has to fit your
cash, not only the customer's habit.
""",
                ),
                lesson(
                    "Deposits and Advance Payment",
                    "Using earlier payment to fund the delivery.",
                    """
## Advance payment funds the work

A deposit or full payment in advance means the customer's money arrives
before the cost. That can make a small model possible.

## The promise has to be clear

Advance payment is fair when the result and the date are clear. It is
not fair when you are still unsure you can deliver.

## A deposit is not profit

Until the delivery is done, the deposit is owed work. Spending it as
if the job were finished creates a hole when the costs arrive.

## Say the timing in the offer

The customer should know when they pay before they agree. A surprise
invoice term is a bad start to the model.
""",
                ),
                lesson(
                    "When the Customer Pays Late",
                    "Designing the model so a late payment does not stop the next delivery.",
                    """
## Late payment is common

Some customers pay after the agreed day. If the model has no room for
that, one late payment stops the next job.

## A simple rule

Write when you remind, when you pause new work for that customer, and
when you stop delivery. A rule decided in the moment becomes a favour.

## Do not fund lateness from the next customer

Using the next customer's deposit to cover a late payment hides the
problem and creates a second one.

## Change the timing if lateness is the pattern

If most customers pay late, the model may need a deposit or a shorter
invoice period. Hope is not a collection process.
""",
                ),
            ],
            quiz(
                4,
                "Payment Timing",
                "Four questions on when money arrives, advance payment and late payment.",
                [
                    question(
                        "Why is payment timing part of the model?",
                        [
                            "Because profit and cash always arrive together",
                            "Because costs can arrive before the customer pays",
                            "Because timing never affects a small business",
                            "Because invoices are optional",
                        ],
                        1,
                    ),
                    question(
                        "When is advance payment fair?",
                        [
                            "Whenever you need cash",
                            "When the result and the date are clear",
                            "When the delivery is still undefined",
                            "When the customer has not agreed",
                        ],
                        1,
                    ),
                    question(
                        "What is a deposit before delivery?",
                        [
                            "Profit you can spend freely",
                            "Money tied to work still owed",
                            "A gift",
                            "A reason to skip the cash plan",
                        ],
                        1,
                    ),
                    question(
                        "What should you not do when one customer pays late?",
                        [
                            "Follow the written reminder rule",
                            "Cover it with the next customer's deposit",
                            "Pause new work for that customer if the rule says so",
                            "Consider a deposit if lateness is the pattern",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                "Write When Money Arrives",
                [
                    "For one sale, when costs are paid and when the customer pays.",
                    "The gap, if costs come first, and how the model bridges it.",
                    "The timing you chose, and why it fits your cash.",
                    "The offer sentence that tells the customer when they pay.",
                    "How deposits are treated as owed work, not as profit.",
                    "The late-payment rule: remind, pause, and stop.",
                    "One late payment handled without using the next customer's deposit.",
                    "Any timing change made because lateness was the pattern.",
                ],
            ),
        ),
        module(
            5,
            "Costs That Grow With Each Sale",
            "Knowing what one more sale actually costs.",
            [
                lesson(
                    "Fixed and Variable",
                    "Separating costs that stay the same from costs that rise with each sale.",
                    """
## Two kinds of cost

Some costs arrive whether you sell or not: a tool subscription, a
monthly fee. Some rise when you sell: materials, payment fees,
delivery time, a helper's task.

## One more sale

Write the extra cost of one more sale. If that cost is close to the
price, the model does not have room, however busy you are.

## Time is a cost

For a solo business, your hours rise with each sale. Count them, even
if no invoice arrives for them (ENT-109).

## Do not ignore small fees

Payment fees and small materials look minor and repeat on every sale.
Include them. A model that ignores them looks healthier than it is.
""",
                ),
                lesson(
                    "The Contribution of One Sale",
                    "Seeing what one sale leaves after the costs that sale caused.",
                    """
## Price minus the variable cost

What remains after the costs of that sale is what can pay the fixed
costs and you. If nothing remains, more sales make the hole larger.

## A simple line

Price, variable cost, remainder. Do that for the current offer. If you
sell more than one offer, do it for each. Averages hide the weak one.

## Discounts change the line

A discount lowers the price and usually leaves the variable cost where
it was. Write the discounted line before you offer the discount.

## If the remainder is thin

Raise the price, lower the variable cost, or change the offer. Selling
harder does not repair a sale that contributes nothing.
""",
                ),
                lesson(
                    "When Growth Makes the Model Worse",
                    "Noticing a model that loses more as it sells more.",
                    """
## More sales can hurt

If each sale contributes nothing, or if growth forces a cost that the
price does not cover, a busier month is a worse month.

## Watch the busy month

Compare a quiet month and a busy month. If the busy month left less
cash, the model is growing in the wrong direction.

## Capacity costs

A sale that forces you to buy help, rush delivery, or refund a mistake
has a higher variable cost than the quiet sale. Count the busy version,
not only the ideal one.

## Fix the sale before chasing volume

The model is ready for more sales when one sale leaves a remainder and
the busy version still does. Until then, volume is not the goal.
""",
                ),
            ],
            quiz(
                5,
                "Variable Costs",
                "Four questions on the cost of one more sale, the remainder and growth that makes the model worse.",
                [
                    question(
                        "What is a variable cost?",
                        [
                            "A cost that arrives even if you sell nothing",
                            "A cost that rises when you make another sale",
                            "Only a large annual fee",
                            "A cost you can ignore if it is small",
                        ],
                        1,
                    ),
                    question(
                        "What does one sale need to leave?",
                        [
                            "Only more work",
                            "A remainder after the costs that sale caused",
                            "A discount",
                            "A larger fixed cost",
                        ],
                        1,
                    ),
                    question(
                        "What does a discount usually do?",
                        [
                            "Lowers the variable cost by the same amount",
                            "Lowers the price while the variable cost often stays",
                            "Removes payment fees",
                            "Improves the remainder",
                        ],
                        1,
                    ),
                    question(
                        "When is the model ready for more sales?",
                        [
                            "When you are busy",
                            "When one sale leaves a remainder and the busy version still does",
                            "When fixed costs are ignored",
                            "When discounts are frequent",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                "Cost One More Sale",
                [
                    "Fixed costs and variable costs, listed separately.",
                    "The extra cost of one more sale, including fees, materials, and your hours.",
                    "Price, variable cost, and remainder for each current offer.",
                    "The discounted line, if you offer a discount.",
                    "A quiet month and a busy month compared for cash left.",
                    "Any busy-month cost the ideal sale ignored.",
                    "The repair you chose if the remainder was thin: price, cost, or offer.",
                    "Whether the model is ready for more sales, and the evidence.",
                ],
            ),
        ),
        module(
            6,
            "One Page for the Model",
            "Explaining how the business makes money so a customer and a partner can both follow it.",
            [
                lesson(
                    "If You Cannot Say It, You Cannot Run It",
                    "Writing the model in plain sentences.",
                    """
## A model that needs a speech is not ready

Module 1 named the questions: who pays, for what, how much, and how
often. Answer them in plain sentences on one page.

## The page

- Who pays.
- What they get.
- The price and when they pay.
- What one sale costs.
- What has to be true for a month to work.

## Read it aloud

If you stumble, the model is still a cloud. Rewrite until a stranger
could repeat it.

## Keep it current

When the price or the timing changes, change the page the same day.
An old page is how you start explaining a business you no longer run.
""",
                ),
                lesson(
                    "Two Readers",
                    "Checking that a customer and a helper hear the same model.",
                    """
## The customer hears the offer

They need to understand what they pay and what they get. They do not
need your fixed costs. If the customer cannot repeat the offer, the
model is not yet sellable.

## A partner or helper hears the workings

Someone helping you needs the cost and the timing as well. If you
cannot explain those, you cannot brief help safely.

## Same model, different depth

Do not invent a second model for the second reader. Add depth. The
price, the timing, and the result stay the same.

## Ask both to repeat it

One customer and one helper. If either repeats something you do not
do, the page is wrong or the telling drifted.
""",
                ),
                lesson(
                    "The Page as a Decision Tool",
                    "Using the model page before changing price, cost, or timing.",
                    """
## Change the page before the business

If you want to change the price, rewrite the page first and read the
month line. If the month no longer works, the change is not ready.

## One change at a time

Change price, or cost, or timing. Then run the month. Changing all
three makes the result unreadable (the same rule as the rest of this
pathway).

## Keep the old page

Strike the old version and keep it. You need to see what you changed
when the month behaves differently.

## The page is not a pitch deck

It is a working description. If it starts collecting slogans, cut them
until the sentences are checkable again.
""",
                ),
            ],
            quiz(
                6,
                "The Model Page",
                "Four questions on writing the model plainly, serving two readers and changing one part at a time.",
                [
                    question(
                        "What belongs on the one-page model?",
                        [
                            "Slogans and a long story",
                            "Who pays, what they get, price and timing, cost of one sale, and what a month needs",
                            "Only the vision",
                            "A list of competitors",
                        ],
                        1,
                    ),
                    question(
                        "What does the customer need to be able to repeat?",
                        [
                            "Your fixed costs",
                            "What they pay and what they get",
                            "Your helper's brief",
                            "The cash plan in full",
                        ],
                        1,
                    ),
                    question(
                        "What should you do before changing the price?",
                        [
                            "Announce it and see",
                            "Rewrite the page and read whether the month still works",
                            "Change the timing and the cost at the same time",
                            "Throw away the old page",
                        ],
                        1,
                    ),
                    question(
                        "Why keep the old page?",
                        [
                            "To show how the business used to sound",
                            "To see what changed when the month behaves differently",
                            "Because pages should never be updated",
                            "To use as a slogan",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                "Write the Model on One Page",
                [
                    "The one-page model in plain sentences.",
                    "A stranger's or helper's repeat of the page.",
                    "One customer repeating what they pay and what they get.",
                    "The deeper version a helper needs, with the same price, timing, and result.",
                    "Any drift either reader repeated, and the correction.",
                    "A proposed change written on the page before it was made.",
                    "The old page kept and struck through.",
                    "Slogans removed until the sentences were checkable.",
                ],
            ),
        ),
        module(
            7,
            "A Slow Month",
            "Checking that the model survives a month with fewer sales.",
            [
                lesson(
                    "Design for the Slow Month",
                    "Using a weaker month as the test, not the best month.",
                    """
## The best month flatters the model

A model that works only in the best month is not yet durable. Write
the slow month: fewer sales, same fixed costs, and the cash timing.

## Choose a realistic slow month

Not zero, unless zero is realistic. Use a month you have actually had,
or half of a normal month if you are early and have no history.

## What breaks first

Cash, delivery capacity, or your own hours. Name the first break. That
is the weakness to repair.

## Do not wait for the slow month to arrive

The test is on paper first. A repair made before the slow month is
cheaper than one made during it.
""",
                ),
                lesson(
                    "Reserves and Cuts",
                    "Deciding what the slow month will use, and what it will stop.",
                    """
## A reserve is a choice

Setting aside money from better months is how a slow month stays calm.
Write the reserve target, even if you are not there yet.

## A cut list

The costs you would pause in a slow month, in order. If the list is
empty, the slow month has no plan.

## Protect delivery

Cut comfort before you cut the ability to deliver what customers
already paid for. A slow month that breaks delivery creates the next
slow month.

## Review the reserve monthly

If you used it, write that down. A reserve that is quietly spent on a
normal month will not be there when the slow month comes.
""",
                ),
                lesson(
                    "What a Slow Month Teaches",
                    "Reading a weak month as information about the model.",
                    """
## A slow month is a measurement

Which offer still sold? Which cost was heavier than the page said?
Which customers paid late? Write those. They are model facts.

## Do not change everything in the panic

After the month, change one part: price, cost, timing, or the offer.
Then watch the next month.

## Tell the truth about the month

A slow month described as "fine" cannot teach the next decision. Write
the numbers.

## Durability is the aim

Module 3 talked about durability. A model that survives a slow month
without a panic change is more durable than one that only shines when
sales are easy.
""",
                ),
            ],
            quiz(
                7,
                "Slow Month",
                "Four questions on testing the slow month, reserves and reading a weak month.",
                [
                    question(
                        "Which month should test the model?",
                        [
                            "Only the best month",
                            "A realistic slow month",
                            "A month with no fixed costs",
                            "A month you invent as perfect",
                        ],
                        1,
                    ),
                    question(
                        "What should a slow-month cut list protect?",
                        [
                            "Comfort spending first",
                            "The ability to deliver what customers already paid for",
                            "Every current cost",
                            "A new tool",
                        ],
                        1,
                    ),
                    question(
                        "What should you do with a reserve during a normal month?",
                        [
                            "Spend it quietly",
                            "Leave it for the slow month, and record any use",
                            "Ignore it",
                            "Treat it as profit to withdraw",
                        ],
                        1,
                    ),
                    question(
                        "After a slow month, how many parts of the model should change at once?",
                        [
                            "All of them",
                            "One",
                            "None, if the month is described as fine",
                            "Only the slogan",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                "Stress the Slow Month",
                [
                    "The realistic slow month: sales, fixed costs, and payment timing.",
                    "What breaks first: cash, capacity, or hours.",
                    "The repair made on paper before that month arrives.",
                    "The reserve target, and the current amount.",
                    "The cut list, in order, with delivery protected.",
                    "Any reserve used, written down.",
                    "The slow month's facts: what still sold, which cost was heavier, and who paid late.",
                    "The one change made after the month, and the numbers written without softening.",
                ],
            ),
        ),
        module(
            8,
            "Changing One Part",
            "Altering the model without breaking the parts that already work.",
            [
                lesson(
                    "Find the Part That Is Failing",
                    "Changing the model at the weak point, not everywhere at once.",
                    """
## Name the weak part

Price, timing, variable cost, the offer, or the customer. The records
from the previous modules should point to one. If they point to
several, pick the one that breaks the slow month.

## Do not rebuild a working model

If customers pay, delivery holds, and a slow month is survivable, a
rebuild is a risk without a question. Improve one part only when the
record asks.

## Write the expected effect

"If I change ___, the remainder on one sale should ___." Check that
after a month.

## Keep delivery stable during the change

Customers already promised a result should still receive it. A model
change is not a reason to miss an open promise.
""",
                ),
                lesson(
                    "A Trial of the New Part",
                    "Testing the change with a few sales before making it the model.",
                    """
## A few sales

Try the new price, timing, or cost on a few new sales. Do not switch
every customer on the first day unless the old part is already failing.

## Same page, marked as a trial

Write the trial on the model page so you do not forget which sales
used the new part.

## Compare

Did the remainder improve? Did customers still buy? Did cash timing
get safer? If not, the change did not work, and the old part returns.

## Then update the page

If the trial holds, update the one-page model and retire the old part.
Tell current customers if their terms change.
""",
                ),
                lesson(
                    "The Model as a Habit",
                    "Keeping timing, cost, the page, and the slow-month test in ordinary months.",
                    """
## The monthly check

Read the page. Check one sale's remainder. Check the cash timing.
Ask whether a slow month would still hold. Twenty minutes.

## Warning signs

- You cannot say when the customer pays.
- One sale leaves nothing.
- The page is out of date.
- A slow month would break delivery.

Any one of those is the next change. Do not add a new offer until that
sign is dealt with.

## The course in one line

A business model is how money arrives, what a sale leaves, and whether
a weak month can be survived. Write it, test it, and change one part
when the record says so.

## Next month

Put the twenty-minute check on the calendar. A model nobody rereads
drifts back into a hope.
""",
                ),
            ],
            quiz(
                8,
                "Changing the Model",
                "Four questions on changing one weak part, trialling it and keeping the monthly check.",
                [
                    question(
                        "Which part of the model should change first?",
                        [
                            "Every part, so the change feels complete",
                            "The one the records show is breaking the slow month",
                            "The slogan",
                            "A part that is already working",
                        ],
                        1,
                    ),
                    question(
                        "How should a new price or timing be introduced?",
                        [
                            "To every customer on the first day, always",
                            "As a trial on a few new sales, unless the old part is already failing",
                            "Without writing it on the model page",
                            "By missing an open promise",
                        ],
                        1,
                    ),
                    question(
                        "What happens if the trial does not improve the remainder or the timing?",
                        [
                            "Keep it because change is good",
                            "Return to the old part",
                            "Change two more parts immediately",
                            "Stop reading the page",
                        ],
                        1,
                    ),
                    question(
                        "What does the monthly check include?",
                        [
                            "A new offer, regardless of warning signs",
                            "The page, one sale's remainder, cash timing, and whether a slow month would hold",
                            "Only the best month",
                            "A slogan review",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                "Change One Part of the Model",
                [
                    "The weak part named from the records.",
                    "The expected effect of changing it.",
                    "Open promises kept stable during the change.",
                    "The trial on a few new sales, marked on the model page.",
                    "The comparison: remainder, whether customers still bought, and cash timing.",
                    "Whether the old part returned or the page was updated.",
                    "What current customers were told, if their terms changed.",
                    "The monthly check booked, with any warning sign written down.",
                ],
            ),
        ),
    ],
    "ENT-111": [
        module(
            4,
            "A Watch List You Can Keep",
            "Following a few competitors on a schedule, instead of checking them every day.",
            [
                lesson(
                    "Name the Few You Will Watch",
                    "Choosing the alternatives that actually take your customer.",
                    """
## A short list

Module 1 asked who you are really competing with, including doing nothing
and the workaround the customer already uses. A watch list is that answer
written down, and kept short enough to review.

Three names is usually enough: the closest paid alternative, the free or
manual substitute, and one newer offer your customers have mentioned.
A list of twelve becomes a daily habit, which Module 3 already named as
the failure mode.

## What earns a place

Add a competitor only if a customer could choose them instead of you
this month. A famous company in a different segment does not belong on
the list just because it is well known. Neither does a business you
dislike.

## Write why they are there

Beside each name, one sentence: who they serve, and why a customer of
yours might pick them. If you cannot write that sentence, you are
watching them out of curiosity.

## Leave the rest alone

New names will appear. Put them on a waiting line. Promote one onto the
list only when a customer mentions it, or when it starts taking the same
job you do. Curiosity is not a reason to widen the list.
""",
                ),
                lesson(
                    "What to Record, and What to Ignore",
                    "Keeping facts that could change a decision, and dropping the noise.",
                    """
## Four facts

For each name on the list, record only:

- Who they say they serve.
- What they charge, and what that price includes.
- How a customer reaches them.
- One thing a customer of theirs praised or complained about.

That is enough to see a change. A folder of screenshots is not a record.

## Ignore the announcements

A new logo, a funding post, a hire, a conference talk: Module 3 already
said most of these do not need a response. Do not add them to the watch
list. If a change does not alter price, offer, customer, or the way
people buy, it stays off the page.

## Date every line

A price with no date is a rumour. Write the date you checked. Next month
you can see what actually moved, instead of arguing with a memory of
what they used to charge.

## One source is not proof

A homepage claim is what they want believed. A review, a customer
conversation, or a public price page is closer to what they deliver.
When the two disagree, write both and believe the second.
""",
                ),
                lesson(
                    "A Review, Not a Refresh",
                    "Looking at the list on a set day, then going back to your own customer.",
                    """
## Once a month is enough

Pick one morning a month. Open the list, check the four facts, and write
what changed. Then close it. Checking between those days is how the
obsession in Module 3 starts again.

If nothing changed, write "no change" and stop. A blank month is a
useful result. It means your week belongs to your customer.

## A change needs a sentence

If something moved, write one sentence: does this change what your
customer expects, or only what the competitor announced? A price cut in
your segment can matter. A rebrand usually does not.

Do not rebuild your offer the same afternoon. Take the sentence to the
next customer conversation and ask whether they noticed.

## Your own standard stays the test

The question from Module 3 still decides the work: how well is this
problem solved for this customer, and can you solve it better? The watch
list serves that question. It does not replace it.

## Stop when the page is done

The review ends when the page is updated. It does not end when you feel
informed. Feeling informed is what scrolling is for, and scrolling is
not competitive analysis.
""",
                ),
            ],
            quiz(
                4,
                "The Watch List",
                "Four questions on who belongs on a watch list, what to record, and how often to look.",
                [
                    question(
                        "How many competitors usually belong on a watch list?",
                        [
                            "Every company in the industry",
                            "About three alternatives a customer could choose this month",
                            "Only the largest company in the country",
                            "None, because watching anyone is obsession",
                        ],
                        1,
                    ),
                    question(
                        "Which fact belongs on the watch list?",
                        [
                            "A competitor's new logo",
                            "What they charge, and what that price includes",
                            "A conference talk they gave",
                            "How many people liked their announcement",
                        ],
                        1,
                    ),
                    question(
                        "How often should the list be reviewed?",
                        [
                            "Every morning",
                            "Whenever a competitor posts",
                            "Once a month, on a set day",
                            "Only after a customer leaves",
                        ],
                        2,
                    ),
                    question(
                        "What should you write if nothing changed?",
                        [
                            "A new strategy",
                            "No change, and then stop",
                            "A longer list of competitors",
                            "A reply to their latest post",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                "Keep a Short Watch List",
                [
                    "Three alternatives a customer could choose instead of you, each with one sentence on why they are on the list.",
                    "For each name, the four facts: who they serve, price and what it includes, how customers reach them, and one praise or complaint.",
                    "The date you checked each fact.",
                    "One announcement you deliberately left off the list, and why.",
                    "The monthly review day written on a calendar.",
                    "The result of one review: either no change, or the one sentence on whether a change affects your customer.",
                ],
            ),
        ),
        module(
            5,
            "What the Alternative Costs",
            "Comparing price and offer as facts, without matching a competitor by reflex.",
            [
                lesson(
                    "Price Is Only Half the Offer",
                    "Reading what the customer pays and what they actually receive.",
                    """
## The number is incomplete

A competitor at a lower price is not automatically cheaper for the
customer. The price includes a quantity, a time, a level of help, and
whatever the customer must do themselves. Module 1 asked you to record
how the price is structured. This lesson uses that record.

Write two columns: what the customer pays, and what they get without
extra work. A cheap offer that leaves the hard part with the customer
can lose to a dearer offer that finishes the job.

## Hidden costs the customer feels

- Time spent learning the tool.
- A second purchase required to make the first one useful.
- Waiting, travel, or chasing a reply.
- Risk that the work has to be redone.

These are part of the alternative's cost even when they are not on the
invoice. Ask a customer who has used the alternative. Their words beat
your guess (ENT-106).

## Your own offer, same two columns

Do the same for yourself. If you cannot say what the customer receives
for the price, the comparison is not ready. Fix your own page before
you study theirs (ENT-107).

## Do not publish their price as your strategy

Knowing their number is research. Copying it is not a position. The
next lesson is about when a price difference is worth answering.
""",
                ),
                lesson(
                    "When a Lower Price Matters",
                    "Telling a real price expectation from a discount you do not need to match.",
                    """
## Ask who noticed

A lower price matters when your customer now expects that number, or
when they can get the same finished job for less. It does not matter
because the competitor announced a sale to a different segment.

Talk to two customers or prospects. If neither mentions price, the
comparison is not yet your problem.

## Match, hold, or narrow

You have three honest moves:

- **Hold**, if your customer is buying the finished job and not the
  lowest number.
- **Narrow**, if you can serve a smaller group that values what you
  include.
- **Change the offer**, if the customer is right that they are paying
  for something they do not need.

Matching the price and keeping every cost is not on that list. That
move spends the margin and teaches the customer to wait for the next cut
(ENT-207).

## A temporary price is not a new market

A launch discount ends. Write the date it ends. If your customers are
comparing you with a price that will not last, wait for the ordinary
price before you decide anything.

## Write the decision

One sentence: what you will do, and what you will not do. If the
sentence is "we will see", you have not decided.
""",
                ),
                lesson(
                    "Compare the Job, Not the Feature List",
                    "Judging competitors by whether the customer's problem gets solved.",
                    """
## Features invite copying

Module 2 warned against adding every feature a competitor shows. A
feature list is easy to collect and a poor guide to the purchase. The
customer is buying a finished job: the problem gone, by a date, with a
result they can recognise.

Compare jobs. Does their offer finish the job your customer has? Does
yours? Where does each one leave work behind?

## One customer, one job

Do the comparison for the customer you actually serve, not for a general
buyer. A feature that delights a large company can be clutter for the
person who wanted a simple result.

## Where you are weaker, say so

If the alternative finishes part of the job better, write that down.
Hiding it does not make it false. The useful response is either to close
that gap for your customer, or to be plainly better at the part they
care about most.

## The comparison ends in a choice

After the page is written, choose one action for the next two weeks:
keep the offer, change one part of it, or talk to three customers about
the gap. A comparison that produces no action was a hobby.
""",
                ),
            ],
            quiz(
                5,
                "The Alternative's Cost",
                "Four questions on comparing price, offer and the job the customer needs done.",
                [
                    question(
                        "Why is a lower competitor price not automatically cheaper for the customer?",
                        [
                            "Customers never notice price",
                            "The price includes what they receive, and the work left for them to do",
                            "Lower prices are always temporary",
                            "Competitors hide their real prices",
                        ],
                        1,
                    ),
                    question(
                        "When does a lower price deserve a response?",
                        [
                            "Whenever any competitor announces a sale",
                            "When your customer now expects that number, or can get the same finished job for less",
                            "When the competitor is larger than you",
                            "When you feel behind",
                        ],
                        1,
                    ),
                    question(
                        "Which move is not an honest response to a lower price?",
                        [
                            "Holding your price because the customer is buying the finished job",
                            "Narrowing to a smaller group",
                            "Matching the price while keeping every cost",
                            "Changing an offer that includes something the customer does not need",
                        ],
                        2,
                    ),
                    question(
                        "What should a feature comparison be replaced with?",
                        [
                            "A longer feature list",
                            "A comparison of whether the customer's job gets finished",
                            "A copy of the competitor's homepage",
                            "A daily price check",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                "Compare the Alternative's Cost",
                [
                    "One competitor's price, and what the customer receives for it.",
                    "The hidden costs you found by asking someone who has used that alternative.",
                    "The same two columns for your own offer.",
                    "Whether any of your customers mentioned price, and what they said.",
                    "Your decision: hold, narrow, or change one part of the offer, in one sentence.",
                    "One place the alternative finishes the job better, written without softening it.",
                    "The action you will take in the next two weeks.",
                ],
            ),
        ),
        module(
            6,
            "Why Customers Stay",
            "Learning what keeps a customer with an alternative, and what would make a fair switch possible.",
            [
                lesson(
                    "Staying Is Often Easier Than Switching",
                    "Seeing inertia, habit and unfinished setup as part of the competition.",
                    """
## The customer already has a way

Many customers are not loyal to a competitor. They are used to a
routine. Changing means learning something new, moving records, telling
other people, and risking a worse week. That cost is real even when
your offer is better.

If your pitch ignores the cost of switching, the customer hears a
request to make their life harder in exchange for a promise.

## Name the switching costs

Ask a customer who stayed with the alternative:

- What would they have to move?
- What would they have to learn?
- Who else would be affected?
- What could go wrong in the first week?

Write their answers. Do not replace them with what you wish the costs
were.

## Your job is to lower the cost, not to mock the habit

A customer who stays is not foolish. Make the first week smaller: a
trial on one part of the job, a clear handover, a person they can ask.
Module 2 called this a difference they can tell before they buy.

## Do not attack the alternative to create urgency

Saying the other option is foolish puts the customer on the defensive.
Describe the switch in practical steps. The customer can then decide
whether the better result is worth those steps.
""",
                ),
                lesson(
                    "Ask People Who Already Chose",
                    "Learning the real reason a customer picked, or stayed with, someone else.",
                    """
## The stated reason and the real one

People often say they chose on price or quality. Ask what happened the
last time they needed the job done. The story usually contains the real
reason: speed, a person who answered, a habit, or fear of a worse
option.

## Two conversations

Talk to one person who uses the alternative, and one who left it. The
first tells you what holds people. The second tells you what finally
made a switch worth the trouble. You need both before you change your
offer.

## Questions that stay honest

- What were you using before?
- What made you stay as long as you did?
- What happened that made a change possible?
- What was harder than you expected in the first month?

Do not ask "would you switch to us?" That question invites politeness,
not evidence (ENT-102).

## Write the words they used

Record the phrases, not your summary. Later, when you describe the
switch, use their language. Your own language tends to describe the
product you built, not the risk they felt.
""",
                ),
                lesson(
                    "A Fair Reason to Switch",
                    "Offering a change only where your difference is worth the customer's trouble.",
                    """
## The switch has to pay for itself

If the customer must spend a week changing, the improvement has to be
larger than a small preference. "Slightly nicer" does not pay for a
painful move. A result they cannot get today might.

## One reason, said plainly

Pick the single reason a specific customer would switch. Not five.
If you need five reasons, you do not yet have one that is strong enough.

Say it in their words: what becomes easier, by when, and what you will
do in the first week so the switch does not stall.

## Keep the customers you already have

This lesson is about people who use an alternative. It is also a warning
about your own customers. If switching away from you is hard only
because leaving is painful, that is not loyalty. Make staying worthwhile
by finishing the job (ENT-208 covers keeping customers).

## Test the reason

Offer the switch to three people who currently use the alternative.
Count how many take a small first step, not how many say it sounds good.
The first step is the evidence.
""",
                ),
            ],
            quiz(
                6,
                "Why Customers Stay",
                "Four questions on switching costs, honest conversations, and a fair reason to change.",
                [
                    question(
                        "Why might a customer stay with a weaker alternative?",
                        [
                            "They never compare offers",
                            "Switching costs time, learning and risk, even when another offer is better",
                            "Price is the only thing they consider",
                            "Competitors always deliver more",
                        ],
                        1,
                    ),
                    question(
                        "Which question is most likely to produce evidence?",
                        [
                            "Would you switch to us?",
                            "What happened the last time you needed this job done?",
                            "Do you agree our product is better?",
                            "Can you introduce us to your manager?",
                        ],
                        1,
                    ),
                    question(
                        "What makes a reason to switch fair?",
                        [
                            "It lists every feature you have",
                            "The improvement is large enough to be worth the customer's trouble",
                            "It criticises the competitor",
                            "It offers the lowest price in the market",
                        ],
                        1,
                    ),
                    question(
                        "What counts as evidence that the reason works?",
                        [
                            "Three people said it sounds good",
                            "How many of three people took a small first step",
                            "A competitor lowered their price",
                            "You posted the reason publicly",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                "Find Why Customers Stay",
                [
                    "The switching costs named by a customer who stayed with an alternative.",
                    "Notes from one person who still uses the alternative, in their words.",
                    "Notes from one person who left it, including what made the change possible.",
                    "The single reason a specific customer would switch, written in their language.",
                    "What you will do in the first week so the switch does not stall.",
                    "The result of offering that first step to three people: who took it, and who did not.",
                ],
            ),
        ),
        module(
            7,
            "One Difference You Can Deliver",
            "Choosing a competitive position you can actually keep this month.",
            [
                lesson(
                    "A Position Is a Promise You Can Keep",
                    "Turning differentiation into something the customer receives every time.",
                    """
## Different on paper is not a position

Module 2 said differentiation means being different in a way a specific
customer cares about. A position fails when the difference lives in the
description and not in the delivery. Customers notice the second week,
not the slogan.

Write the difference as a promise: for this customer, we do this part
of the job in this way, every time.

## Test it against a busy week

If the promise only holds when you have spare time, it is not yet a
position. Ask what happens in a full week. If the answer is "we try",
narrow the promise until a full week can keep it (ENT-109).

## One promise, not a collection

Several small differences blur into "we are generally nice". Choose the
one the customer would miss if you stopped. The others can remain as
ordinary good work, without being the reason to choose you.

## Say what you will not do

A position includes a refusal. If you promise speed, you may have to
refuse work that needs a long custom process. Write the refusal beside
the promise so a busy week does not quietly drop it.
""",
                ),
                lesson(
                    "Prove It in the Delivery",
                    "Making the difference visible in the work, not only in the pitch.",
                    """
## The customer checks the work

Before they buy, they hear the promise. After they buy, they check
whether it happened. The proof is a date kept, a reply sent, a result
they can see, or a step you removed.

Pick the proof that matches the promise. If you promise a reply the
same day, the proof is the reply, not a paragraph about being
responsive.

## Make the proof easy to notice

Customers do not audit you. Show the proof in the place they already
look: the handover note, the invoice line, the finished file. A
difference they have to hunt for does not help the next purchase.

## When you miss it, say so

A missed promise that you name and repair does less damage than a
missed promise you hope they overlook. Write what you will do if the
promise slips. That sentence is part of the position.

## Do not add a second promise to cover a weak first one

If the delivery is uneven, fix the delivery. A new claim on top of a
missed one teaches the customer to trust neither.
""",
                ),
                lesson(
                    "Hold the Position for a Month",
                    "Giving one difference enough time to be recognised.",
                    """
## Recognition needs repetition

A customer rarely notices a difference the first time they hear it.
Module 3 of ENT-201 makes the same point about a brand: saying the same
thing, the same way, for long enough. A position changed every fortnight
never gets that chance.

## What you may change

You may fix delivery. You may clarify the sentence. You may not swap
the promise because a competitor announced something else, or because
one prospect asked for a different shape of work.

## The month-end questions

- Did we keep the promise on the work we delivered?
- Did any customer mention the difference without being prompted?
- Did we refuse the work the position says we refuse?
- Is the promise still one a full week can keep?

If the answers are mostly yes, keep it another month. If delivery
failed, repair delivery before you rewrite the position.

## Write the position where you will see it

One line, on the page you use to plan the week. A position that lives
only in a strategy document does not survive a busy Tuesday.
""",
                ),
            ],
            quiz(
                7,
                "A Deliverable Position",
                "Four questions on keeping one competitive difference in the actual work.",
                [
                    question(
                        "When does a difference become a position?",
                        [
                            "When it is written in the slogan",
                            "When the customer receives it every time, including in a full week",
                            "When a competitor does not mention it",
                            "When it lists several advantages",
                        ],
                        1,
                    ),
                    question(
                        "Why should a position include a refusal?",
                        [
                            "Refusals make the brand sound exclusive",
                            "Without a refusal, a busy week quietly drops the promise",
                            "Customers prefer businesses that say no to everyone",
                            "A refusal replaces the need to deliver",
                        ],
                        1,
                    ),
                    question(
                        "What is the proof of a same-day reply promise?",
                        [
                            "A paragraph about being responsive",
                            "The reply itself",
                            "A new feature",
                            "A lower price",
                        ],
                        1,
                    ),
                    question(
                        "What should you do if delivery failed during the month?",
                        [
                            "Rewrite the position immediately",
                            "Repair the delivery before rewriting the position",
                            "Add a second promise",
                            "Stop mentioning the difference",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                "Keep One Difference for a Month",
                [
                    "The position written as one promise to a specific customer.",
                    "The refusal that protects that promise.",
                    "The proof a customer can notice without hunting for it.",
                    "What you will do if the promise slips.",
                    "Where the one-line position sits in your weekly plan.",
                    "After deliveries in the period, whether the promise was kept.",
                    "Whether any customer mentioned the difference without being prompted.",
                    "The month-end decision: keep the position, or repair delivery first.",
                ],
            ),
        ),
        module(
            8,
            "The Monthly Field Review",
            "Closing the competitive work as a habit that stays in proportion.",
            [
                lesson(
                    "One Page for the Field",
                    "Putting the watch list, the comparison and the position on a single page.",
                    """
## What the page holds

Competitive analysis becomes useful when it fits on one page you can
reread in ten minutes:

- The three names on the watch list, with the date last checked.
- Any change that affects your customer.
- The cost of the main alternative, including the work left to the
  customer.
- The one reason a customer would switch, or stay.
- Your position, and whether last month's deliveries kept it.

If a note does not fit one of those lines, it does not belong on the
page.

## The page is for a decision

After you update it, the only question is whether this month's work
changes. Most months the answer is no. Write "no change" and return to
customers. A review that always produces a new project is the obsession
problem wearing a better name.

## Keep old pages

Do not overwrite last month. A short stack shows whether you are
reacting to noise or to a real shift. Three months of "no change" is
evidence that the field is stable enough to ignore between reviews.

## Share the page only if someone else delivers the work

If you work alone, the page is for you. If someone else talks to
customers, they should see the position line. They do not need the
competitor notes.
""",
                ),
                lesson(
                    "When the Field Actually Changed",
                    "Responding only to a shift that changes the customer's choice.",
                    """
## Three changes that can matter

Module 3 named the serious ones. In this review, act only if:

- A price change resets what your customer expects to pay.
- A new alternative finishes the same job in a way your customers have
  started to mention.
- Customers can no longer get the job done the old way, so the
  substitute disappears.

Everything else waits for next month's page.

## Respond with the smallest change

If a response is required, change one thing: the offer, the first-week
switch, or the sentence that states your position. Do not relaunch the
business because the field moved. ENT-113 is the course for a real
change of direction. Most competitive responses are smaller than that.

## Tell the truth about what you do not know

If customers have not mentioned the change, write "not yet seen in
conversations". Do not invent a market reaction. The next three
customer conversations are the check.

## Set a review date for the response

If you changed something, write the date you will look at the result.
A response with no review date becomes another permanent habit you
never tested.
""",
                ),
                lesson(
                    "Back to Your Own Standard",
                    "Ending the course by returning attention to the customer's problem.",
                    """
## The field is context

Competitors, substitutes and switching costs explain the choice the
customer faces. They do not decide your week. The work that improves
the business is still the job you do for the customer, kept to the
position you chose.

## A standing rule

Check the field once a month. Talk to customers every week. If those
two rhythms reverse, the course has not been applied, however detailed
the watch list is.

## What to keep from this course

- A short list, not a feed.
- Price read together with the finished job.
- The cost of switching, in the customer's words.
- One difference a full week can deliver.
- A monthly page that is allowed to say "no change".

## What to stop

Stop explaining your offer by starting with someone else's. Start with
the problem, the customer, and the result you deliver. The competitor
can be named if the customer asks. They do not need to open the
conversation.
""",
                ),
            ],
            quiz(
                8,
                "The Field Review",
                "Four questions on the monthly page, a real change in the field, and keeping attention on the customer.",
                [
                    question(
                        "What should the monthly field page be allowed to say?",
                        [
                            "A new project every month",
                            "No change",
                            "A full rewrite of the offer",
                            "A daily competitor diary",
                        ],
                        1,
                    ),
                    question(
                        "Which change can justify a response?",
                        [
                            "A competitor's new logo",
                            "A price change that resets what your customer expects to pay",
                            "A hire announced online",
                            "A conference appearance",
                        ],
                        1,
                    ),
                    question(
                        "If customers have not mentioned a competitor's change, what should the page say?",
                        [
                            "The market has reacted",
                            "Not yet seen in conversations",
                            "We must match them today",
                            "The watch list should double",
                        ],
                        1,
                    ),
                    question(
                        "Which rhythm belongs to this course?",
                        [
                            "Check the field every day and talk to customers once a month",
                            "Check the field once a month and talk to customers every week",
                            "Check the field only when a customer leaves",
                            "Stop talking to customers once the watch list exists",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                "Run the Monthly Field Review",
                [
                    "The one-page field review: watch list, any customer-facing change, alternative cost, switch reason, and position.",
                    "Last month's page kept beside this month's.",
                    "The decision: no change, or the one smallest response.",
                    "If you responded, the review date for that response.",
                    "Whether customers have mentioned the change, in their words or as not yet seen.",
                    "The standing rule written down: field once a month, customers every week.",
                    "One offer sentence rewritten so it starts with the customer's problem rather than a competitor.",
                ],
            ),
        ),
    ],
    "ENT-112": [
        module(
            4,
            "The Hours That Still Count",
            "Keeping the work that moves the business, after the extra hours have stopped helping.",
            [
                lesson(
                    "Separate Motion From Progress",
                    "Telling a full day from a day that changed the business.",
                    """
## A full day can still be empty

Module 1 showed that more hours eventually produce less, and then
produce harm. The practical problem is recognising that point while the
day still feels busy. Busy is not the same as useful.

At the end of a day, write two lines: what you finished, and what
changed for a customer or for cash. If the second line is empty several
days running, the hours have moved into the diminishing zone.

## Three kinds of hour

- **Delivery.** Work a customer is waiting for.
- **Finding the next customer.** Conversations, offers, follow-up.
- **Keeping the business able to continue.** Invoices, a simple record,
  rest.

Hours that fit none of these need a reason. Research that never ends,
redesigning a page nobody has questioned, and answering messages that
could wait are the usual leaks (ENT-104).

## Count finished work, not open tabs

A day with six things started and none finished often feels productive.
Choose one delivery task and one customer task, and finish both before
opening a third. The finish is what the business can use.

## The test is repeatable

If you could not repeat today's pace next week, today borrowed from
next week. That loan comes due as errors, a short temper, or a day you
cannot work. Module 1 already counted those costs.
""",
                ),
                lesson(
                    "Protect the Two Hours That Matter",
                    "Giving the important work a place before the day fills with requests.",
                    """
## Put them first

The hours that still count are easy to postpone because nobody is
waiting in the doorway. A customer message feels urgent. The offer you
need to send does not. If the urgent items go first every day, the
useful hours never arrive.

Block two hours at the start of the working day for the one task that
changes the business. Messages wait until that block ends, unless a
delivery is actually due today.

## Write the task the night before

"Work on the business" is not a task. "Send the offer to the two people
who asked" is. A vague block gets filled by whatever is nearest.

## Defend the block once

If you break the block, write what broke it. After a week, the pattern
is visible: a particular person, a particular kind of message, or your
own habit of checking. Fix that one leak. Do not redesign the whole day.

## Stop when the block ends

The block is not a contest to see how long you can stay. When it ends,
stand up. The rest of the day can hold the other work. Stretching the
block into the evening is how the fallacy returns.
""",
                ),
                lesson(
                    "A Shorter Day That Still Delivers",
                    "Measuring the week by what was delivered, not by how late it ran.",
                    """
## Choose a finish time

Module 2 asked for a finish time because the work never ends by itself.
Keep that time on the days when the useful work is done. Staying later
to look committed trains you to start later and drift.

## What a shorter day must still contain

- The customer delivery that was promised.
- The one task that finds or keeps a customer.
- The record of money in and money owed.

If those three happened, the day can end. Extra hours after that point
rarely add a fourth result worth the cost.

## Tell people the hours

Customers and family cannot respect a finish time they do not know.
Say when you reply, and when you do not. The boundary from Module 2
only works if it is spoken.

## Review the week by results

On the last working day, list what was delivered and what was sold.
Beside it, write the days that ran past the finish time. If the late
days did not produce more deliveries or sales, shorten the next week.
The record is the argument, not a feeling of guilt.
""",
                ),
            ],
            quiz(
                4,
                "Hours That Count",
                "Four questions on useful hours, protected blocks, and ending the day by results.",
                [
                    question(
                        "What shows that a busy day may not have helped the business?",
                        [
                            "You opened many tabs",
                            "Nothing changed for a customer or for cash",
                            "You answered every message",
                            "You worked past the finish time",
                        ],
                        1,
                    ),
                    question(
                        "When should the two important hours sit?",
                        [
                            "After every message has been answered",
                            "At the start of the working day",
                            "Only at the weekend",
                            "Whenever inspiration arrives",
                        ],
                        1,
                    ),
                    question(
                        "Which task belongs in the morning block?",
                        [
                            "Work on the business",
                            "Send the offer to the two people who asked",
                            "Check what competitors posted",
                            "Redesign the page with no customer question behind it",
                        ],
                        1,
                    ),
                    question(
                        "When can the working day end?",
                        [
                            "Only after midnight",
                            "When promised delivery, one customer task, and the money record are done",
                            "When you feel guilty enough",
                            "When every possible improvement is finished",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                "Protect the Hours That Count",
                [
                    "Five days of two lines: what you finished, and what changed for a customer or for cash.",
                    "The two-hour block placed at the start of the day, with the specific task written the night before.",
                    "What broke the block, if anything did, across one week.",
                    "The finish time, and who you told.",
                    "The week reviewed by deliveries and sales, beside the days that ran late.",
                    "One leak you will fix next week.",
                ],
            ),
        ),
        module(
            5,
            "Extra Hours Are a Decision",
            "Treating overtime as a choice with a cost, not as proof of seriousness.",
            [
                lesson(
                    "Name Who Asked for the Extra Hour",
                    "Seeing whether the overtime came from a promise, a fear, or a habit.",
                    """
## Not every late hour is the same

Some extra hours are a real deadline you accepted. Some are a message
you answered because silence felt rude. Some are you, staying because
stopping felt like laziness. Module 1 described the culture that praises
the third kind. This lesson asks you to tell them apart.

When you stay late, write the reason in one line before you continue.
If you cannot write it, stop.

## A promise you made

If you promised a delivery today, finish it. Then write why the promise
landed on a day that could not hold it. The fix is the next promise,
not a permanent later finish time.

## A fear of disappointing someone

Module 2 covered boundaries with customers. An extra hour spent to
avoid a mildly disappointed reply teaches the other person that your
evening is available. Reply in the hours you stated. A calm reply
tomorrow is better work than a tired reply tonight.

## A habit

If the reason is "I always do this", the hour is not required by the
business. Leave the work on the list for the morning block. Work left
on purpose is not the same as work abandoned.
""",
                ),
                lesson(
                    "Price the Extra Hour",
                    "Counting what the late hour costs the next day.",
                    """
## The hour is not free because you did not invoice it

A late hour often removes a good hour tomorrow: slower decisions, a
missed detail, a shorter temper with a customer. Module 1 called worse
decisions the largest cost. Put that cost next to whatever the late
hour produced.

## A simple comparison

Write what the late hour finished, and what the next morning lost. If
the morning lost a customer conversation or a delivery error, the late
hour was expensive even if the task got done.

## When an extra hour is worth it

Rarely: a delivery already promised for tomorrow morning, or a problem
that will cost a customer money overnight. Those hours should be
unusual enough that you remember them. If they happen every week, the
week is planned badly.

## Do not repay the hour with another late night

If you worked late, the next day starts at the usual time and ends at
the usual time. Repaying tiredness with more tiredness is how a single
deadline becomes a season.
""",
                ),
                lesson(
                    "Decide the Week's Capacity in Advance",
                    "Accepting only the work the week can hold without borrowing nights.",
                    """
## Capacity is a number

ENT-109 asked a solo business to count what one person can deliver.
Do the same before you say yes. If the week already holds its
deliveries, a new yes spends a night or displaces a promise.

## Say the date, not just the yes

When you accept work, give the day it will be done. A yes with no date
becomes an evening. A date forces you to look at the week.

## If the week is full, the answer is a later date

A later date is a complete answer. It is not a failure of hustle.
Customers can plan around a date. They cannot plan around a founder who
says yes and then disappears into exhaustion.

## Review the yeses on Friday

List every yes from the week and whether it fitted inside the finish
time. Any yes that required a late night gets a note: was the date
wrong, or was the boundary soft? Fix that cause before Monday.
""",
                ),
            ],
            quiz(
                5,
                "Extra Hours",
                "Four questions on why overtime happens, what it costs, and how to size the week.",
                [
                    question(
                        "What should you write before continuing a late hour?",
                        [
                            "A longer task list",
                            "The reason, in one line",
                            "An apology to yourself",
                            "A new finish time for every future day",
                        ],
                        1,
                    ),
                    question(
                        "Why is a late hour not free?",
                        [
                            "It always breaks a law",
                            "It can remove a good hour the next day through slower decisions or errors",
                            "Customers refuse work done in the evening",
                            "It never finishes the task",
                        ],
                        1,
                    ),
                    question(
                        "What should a yes include?",
                        [
                            "A promise to reply at any hour",
                            "The day the work will be done",
                            "A discount for the inconvenience",
                            "No date, so the customer stays flexible",
                        ],
                        1,
                    ),
                    question(
                        "If the week is already full, what is a complete answer?",
                        [
                            "Yes, and you will find the hours tonight",
                            "A later date",
                            "Silence",
                            "A lower price",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                "Decide the Extra Hours",
                [
                    "Each late hour from one week, with the reason written in one line.",
                    "For one late hour, what it finished and what the next morning lost.",
                    "The week's capacity written as a number of deliveries.",
                    "Every yes from the week, with the date you gave.",
                    "Any yes that required a late night, and whether the date or the boundary was the cause.",
                    "The change you will make before the next Monday.",
                ],
            ),
        ),
        module(
            6,
            "Recovery Inside the Week",
            "Putting rest into the working week before exhaustion becomes the plan.",
            [
                lesson(
                    "Tiredness and Burnout Are Different",
                    "Using rest early, and recognising when rest is no longer enough.",
                    """
## Tiredness can wait for a night

Module 3 drew the line: ordinary tiredness eases after rest. Burnout
does not. This lesson is about using rest while the problem is still
tiredness, so the harder state is less likely to arrive.

If a night of sleep and a quieter day restore you, take them. Waiting
until you cannot work is not discipline.

## Signs you are past ordinary tiredness

Module 3 listed exhaustion that rest does not fix, cynicism about the
work, and a drop in what you can actually do. If those are present,
this lesson is not the treatment. The getting-help lesson in Module 3
is. Tell someone you trust, and speak to a qualified professional or a
local health service. Do not try to coach yourself through that alone.

## Rest is scheduled, not leftover

If rest happens only when nothing else remains, it will not happen.
Put one quieter evening and one block with no business messages into
the week before the week starts.

## Recovery is part of delivery

A founder who returns able to decide is protecting the customer too.
Tired delivery creates rework. The rest is not taken from the business.
It is what keeps the next delivery sound.
""",
                ),
                lesson(
                    "A Week With Edges",
                    "Giving the week a start, a finish, and one protected pause.",
                    """
## Edges make rest possible

A week with no edges has no place for recovery. Set the first working
hour, the finish time, and one half-day or evening that is not a
spillover from unfinished work.

## The pause is not a reward

Do not make the pause conditional on finishing everything. The work
will not be finished. The pause happens because the week needs it, the
same way a delivery date happens because a customer needs it.

## Keep the pause boring

A pause filled with business messages is not a pause. Tell people the
hours you are away. If a true emergency channel is needed, define what
counts as an emergency before the week starts. Most messages will not
qualify.

## If the pause is missed, do not cancel the next one

Write why it was missed. Move the next pause rather than deciding that
pauses do not work. One missed rest is a scheduling problem. A month
without one is the hustle fallacy again.
""",
                ),
                lesson(
                    "Return Without Catching Up in One Day",
                    "Coming back from rest without punishing yourself with a double day.",
                    """
## The catch-up trap

After a pause, the inbox looks larger. The reflex is to work a double
day and "get even". That spends the recovery you just took, and teaches
you that rest creates a debt.

## Start with the promised work

On the first day back, do the deliveries that have dates. Leave the
messages that can wait until the usual reply hours. A larger inbox is
not an emergency unless a customer is blocked.

## Do not apologise for the pause

If you told people your hours, you do not owe a story about why you
were away. A short reply in working hours is enough.

## Check the following week

If every return turns into two late nights, the pause is too short or
the week before it is overloaded. Adjust the capacity, not the idea of
rest. Module 5's Friday review is the place to see that pattern.
""",
                ),
            ],
            quiz(
                6,
                "Recovery in the Week",
                "Four questions on rest, burnout signs, protected pauses, and returning to work.",
                [
                    question(
                        "What should you do if rest no longer restores you and the Module 3 signs are present?",
                        [
                            "Work through it quietly",
                            "Tell someone you trust and speak to a qualified professional or local health service",
                            "Add more hours until the feeling passes",
                            "Cancel every customer",
                        ],
                        1,
                    ),
                    question(
                        "When should a pause happen?",
                        [
                            "Only after every task is finished",
                            "Because the week needs it, even though the work is not finished",
                            "Only after a profitable month",
                            "Whenever a customer cancels",
                        ],
                        1,
                    ),
                    question(
                        "What should the first day back start with?",
                        [
                            "A double day to catch up",
                            "The deliveries that have dates",
                            "An apology to every contact",
                            "A new offer to everyone",
                        ],
                        1,
                    ),
                    question(
                        "If every return from rest becomes two late nights, what should change?",
                        [
                            "The idea of rest",
                            "The week's capacity",
                            "The customer's expectations of instant replies",
                            "The finish time, by making it later",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                "Put Recovery in the Week",
                [
                    "The week's first hour, finish time, and one protected pause, written before the week starts.",
                    "What you told people about the hours you are away.",
                    "Whether the pause stayed free of business messages.",
                    "If the pause was missed, why, and where the next one moved.",
                    "The first day back: which dated deliveries you did, and which messages waited.",
                    "Whether the return created late nights, and the capacity change if it did.",
                    "A note that if rest no longer restores you, you will use the help route from Module 3 rather than more hours.",
                ],
            ),
        ),
        module(
            7,
            "Growth Without Extra Hours",
            "Taking on more work only when the business can carry it without costing your health.",
            [
                lesson(
                    "More Customers Are Not Automatically Growth",
                    "Seeing when new work only adds hours to the same person.",
                    """
## Growth that spends the founder

Module 3 said sustainable growth means growing the business's capacity,
not your hours. A new customer who is served by staying later is not
growth. It is the same business, with a shorter fuse.

Before you accept a jump in work, write who will deliver it. If the
only answer is you, after the finish time, the business cannot carry
it yet.

## Signs the limit is close

- Deliveries slip unless evenings are used.
- Replies get shorter and less accurate.
- You stop doing the customer conversations that bring the next sale.
- Rest is the first thing cancelled.

Any one of these means the next sale should wait, or the way the work
is done should change.

## Turning work away can be the growth decision

Saying "not this month" protects the customers you already have. A
business that keeps every promise is easier to grow later than one that
grows by breaking them.

## Write the limit

Put a number on the week: how many deliveries, or how many customer
hours, you can do inside the finish time. New work is checked against
that number.
""",
                ),
                lesson(
                    "Change the Work Before You Add Hours",
                    "Reducing the effort of delivery so more can be done inside the same week.",
                    """
## Look for repeated work

If each customer requires you to rebuild the same steps, the limit is
the method, not the market. Write the steps once. A checklist, a
template, or a standard handover can return hours without asking you
to stay later (ENT-109).

## Stop doing work the customer did not buy

Founders add favours because they are nearby: extra revisions, extra
calls, extra files. Each favour is an hour. If it is not in the offer,
either put it in the price or stop doing it.

## A smaller offer can carry more customers

If the current offer needs too many of your hours, narrow it. A
clearer, smaller delivery can serve more people inside the same week
and still keep the promise.

## Tools come after the steps

A new tool does not create capacity if the steps are unclear. Write
the steps, remove the favours, then decide whether a tool saves a real
hour. Buying a tool and keeping the old habits changes nothing.
""",
                ),
                lesson(
                    "Help That Does Not Become Another Job",
                    "Buying a defined piece of work without taking on the hours of managing a team.",
                    """
## Help is for a named task

ENT-109 covered buying help without hiring. Use that here. If delivery
is at the limit, the first help is one task with a clear finish: bookkeeping
for the month, a set of files prepared, a delivery step you have written
down.

## Count your hours too

Help that needs you to explain everything twice can cost more hours
than it saves. Write the task so someone else can finish it. If you
cannot write it, you are not ready to hand it over.

## Do not fill the saved hours with more late work

If help returns four hours, those hours go to customers, to the money
record, or to rest. They do not become four new projects. Otherwise
the limit moves and the exhaustion stays.

## Review after one month

Did the help finish the task? Did your week end on time more often?
If not, change the task or stop the help. Help is a capacity tool, not
a badge of seriousness.
""",
                ),
            ],
            quiz(
                7,
                "Growth and Capacity",
                "Four questions on when more work is not growth, and how to add capacity without extra hours.",
                [
                    question(
                        "When is a new customer not growth?",
                        [
                            "When they pay on time",
                            "When they can be served only by working past the finish time",
                            "When they ask questions",
                            "When they found you through a referral",
                        ],
                        1,
                    ),
                    question(
                        "What should you check a new sale against?",
                        [
                            "How motivated you feel",
                            "The number of deliveries the week can hold inside the finish time",
                            "What a competitor accepted",
                            "The number of unread messages",
                        ],
                        1,
                    ),
                    question(
                        "What should come before buying a tool?",
                        [
                            "A longer working day",
                            "Writing the repeated steps and removing favours the customer did not buy",
                            "Hiring a full team",
                            "Lowering the price",
                        ],
                        1,
                    ),
                    question(
                        "Where should hours returned by help go?",
                        [
                            "Into new projects that fill the evening",
                            "To customers, the money record, or rest",
                            "Into watching competitors",
                            "Into rewriting the brand",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                "Grow Only Inside Capacity",
                [
                    "The weekly limit written as a number of deliveries or customer hours.",
                    "Any sign that the limit is already close.",
                    "One repeated delivery written as steps.",
                    "One favour you will stop, or put into the price.",
                    "If help is needed, the one named task and the hours it should return.",
                    "Where any returned hours went.",
                    "A sale you delayed or declined because the week was full, if that happened.",
                ],
            ),
        ),
        module(
            8,
            "A Pace You Can Review",
            "Closing the course with a monthly check that the pace is still one a person can hold.",
            [
                lesson(
                    "The Monthly Pace Check",
                    "Reviewing hours, finish times, rest and delivery on one page.",
                    """
## Four numbers

Once a month, write:

- How many days ran past the finish time.
- How many protected pauses actually happened.
- How many deliveries were late.
- How many customer conversations you held.

The first two describe the pace. The second two describe whether the
pace is still serving the business.

## Read them together

Late deliveries with late nights mean the week is overloaded. On-time
deliveries with late nights mean the work fits only because rest is
being spent. On-time deliveries with the finish time kept is the pace
this course is for.

## Do not average away a bad week

A calm month with one week of collapse is not a calm month. Write the
worst week separately. That week is the one that predicts burnout, not
the average.

## The check takes twenty minutes

If the review becomes a long self-criticism, it will be skipped. Four
numbers, the worst week, and one change. Then stop.
""",
                ),
                lesson(
                    "Change One Cause",
                    "Fixing the single reason the pace slipped, instead of promising to try harder.",
                    """
## Trying harder is the fallacy

If the month slipped, the response is not a vow to be more disciplined.
Module 1 already rejected that story. Find the cause: too many yeses,
a missing finish time, favours outside the offer, or a pause that never
made it onto the calendar.

## One change for next month

Pick the cause that appears most often and change only that. A new
finish time, a lower weekly limit, or one favour removed. Several
changes at once make it impossible to see what helped.

## Tell the people the change affects

If reply hours change, say so. If a customer will get a later date,
say so before the date slips. A private resolution that nobody hears
does not survive the first request.

## Write the change on the same page

The pace page holds the numbers and the one change. Next month, the
first question is whether that change happened, not whether you feel
better about hustle.
""",
                ),
                lesson(
                    "Keep the Pace After This Course",
                    "Leaving with a rule that still works in a busy month.",
                    """
## The rule

Work inside the finish time. Keep the weekly limit. Take the pause.
Check the four numbers once a month. If rest stops working, use the
help route from Module 3. That is the whole practice.

## Busy months are the test

The rule is easy in a quiet week. In a busy month, keep the finish
time and lower the number of new yeses. Do not keep the yeses and drop
the finish time. Dropping the finish time is how a busy month becomes
an unhealthy season.

## Other people's urgency is not your pace

Customers, friends and the culture around startups will all suggest
that more hours are the answer. Thank them, and look at your page. The
page knows whether the hours are still producing deliveries.

## What you are protecting

You are protecting the ability to keep going: to decide well, to
deliver what you promised, and to still be here next year. The
business needs that more than it needs one more late night.
""",
                ),
            ],
            quiz(
                8,
                "A Reviewable Pace",
                "Four questions on the monthly pace check, changing one cause, and keeping the rule in a busy month.",
                [
                    question(
                        "Which pair describes whether the pace is healthy?",
                        [
                            "Followers and likes",
                            "Days past the finish time, and whether protected pauses happened",
                            "Hours spent and messages sent",
                            "Competitor prices and logo changes",
                        ],
                        1,
                    ),
                    question(
                        "Why write the worst week separately?",
                        [
                            "Averages can hide the week that predicts burnout",
                            "Worst weeks should be deleted from the record",
                            "Only the best week matters",
                            "Customers ask for the worst week",
                        ],
                        0,
                    ),
                    question(
                        "If the month slipped, what is the response this course rejects?",
                        [
                            "Changing one cause",
                            "A vow to try harder",
                            "Lowering the weekly limit",
                            "Telling customers the new reply hours",
                        ],
                        1,
                    ),
                    question(
                        "In a busy month, what should you keep?",
                        [
                            "Every new yes, even if the finish time goes",
                            "The finish time, while lowering new yeses",
                            "Late nights, as proof of seriousness",
                            "The pause, only if every task is done",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                "Review the Pace",
                [
                    "The monthly page: days past the finish time, pauses that happened, late deliveries, and customer conversations.",
                    "The worst week written separately from the month.",
                    "The one cause of any slip.",
                    "The one change for next month, written on the same page.",
                    "Who you told, if the change affects reply hours or delivery dates.",
                    "The rule you will keep in a busy month: finish time stays, new yeses can wait.",
                ],
            ),
        ),
    ],
    "ENT-113": [
        module(
            4,
            "Change One Layer",
            "Making the smallest change the evidence supports, before calling it a pivot.",
            [
                lesson(
                    "Name the Layer That Failed",
                    "Separating a weak offer, a weak channel, and a weak customer choice.",
                    """
## A pivot is a large word

Module 1 warned against changing everything because one quarter was
hard. Before anyone says pivot, name the layer that failed:

- **The customer.** The people you are talking to do not have the
  problem, or cannot pay.
- **The offer.** The right people want the result, but not in the form
  or at the price you are selling.
- **The channel.** The offer works when people hear it, and too few
  people hear it.
- **The delivery.** People buy, and the work does not keep the promise.

Only a failure of the customer, after a fair test, is close to a change
of direction. The other layers are repairs.

## Evidence for each layer

A customer problem shows up as polite interest and no second
conversation. An offer problem shows up as "I want this, but not like
that". A channel problem shows up as good conversations with too few
people. A delivery problem shows up as refunds, silence after the sale,
or work you cannot repeat.

## Do not diagnose from one bad week

One week of poor sales is not a layer. Look at the record from Module 1:
what you believed, and what customers actually did across several
conversations and sales (ENT-105).

## Write the layer before you change anything

One sentence: "The evidence says the ___ layer failed, because ___."
If you cannot fill both blanks, you are not ready to change direction.
""",
                ),
                lesson(
                    "Repair Before You Redirect",
                    "Trying the smaller fix that keeps the current customers and the current learning.",
                    """
## The smaller fix

If the customer is right and the offer is wrong, change one part of the
offer. If the channel is wrong, try one other way to reach the same
customer. If delivery is wrong, fix the promise you already sold.
None of those is a pivot. All of them are cheaper.

## Give the repair a fair test

Module 1 warned about pivoting too soon. A repair needs a set number of
conversations or a set number of weeks, written down before you start.
Stopping after two awkward calls is not a test.

## Keep serving current customers

A repair is not permission to neglect people who already paid. Finish
open promises. The learning from current delivery is part of the
evidence, and those customers are part of the business you still have.

## When the repair is enough

If the same customer starts buying, or starts coming back, the layer is
repaired. Write that down and stay. Changing direction after a repair
worked throws away the result you just earned.
""",
                ),
                lesson(
                    "Know the Point Where a Repair Is Not Enough",
                    "Recognising when the customer layer itself has failed a fair test.",
                    """
## The fair test has ended

A customer layer has failed when you have spoken to enough of the
people you chose, made a clear offer, and the result is consistent:
they do not have the problem, or they will not pay to have it solved.
Write the number you decided in advance, and whether you reached it.

## Do not move the goalposts

If the test failed, do not decide that a slightly different slogan was
the missing piece, unless a customer actually said so. Moving the
goalposts is how a failed test becomes another month of the same work.

## A direction change still keeps the diagnosis

Even then, write what you are keeping: the skill, the relationships,
the part of the offer that people did value. Module 2 called this an
inventory. Do it before you announce anything.

## Say the decision in one line

"We are changing direction because the chosen customer did not buy
after a fair test." Or: "We are repairing the offer and not changing
direction." Either line is better than a vague sense that something
must change.
""",
                ),
            ],
            quiz(
                4,
                "One Layer",
                "Four questions on diagnosing the failed layer and repairing it before a change of direction.",
                [
                    question(
                        "Which failure is closest to a real change of direction?",
                        [
                            "A page that is hard to read",
                            "The chosen customer does not have the problem, or will not pay, after a fair test",
                            "One quiet week of sales",
                            "A competitor changing its logo",
                        ],
                        1,
                    ),
                    question(
                        "What should you do if the right customers want the result but not the current offer?",
                        [
                            "Change the whole business immediately",
                            "Repair one part of the offer and test it fairly",
                            "Stop talking to customers",
                            "Copy a competitor's full product",
                        ],
                        1,
                    ),
                    question(
                        "What must a repair have before it starts?",
                        [
                            "A new company name",
                            "A set number of conversations or weeks, written down",
                            "A public announcement",
                            "A lower price for every customer",
                        ],
                        1,
                    ),
                    question(
                        "What should you write before changing anything?",
                        [
                            "A new mission statement",
                            "The layer that failed, and the evidence for it",
                            "A list of every possible new idea",
                            "An apology to competitors",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                "Diagnose the Layer",
                [
                    "The layer you believe failed: customer, offer, channel, or delivery.",
                    "The evidence, from conversations or sales, not from one bad week.",
                    "The sentence naming the layer and the reason.",
                    "The smaller repair, if the evidence supports one.",
                    "The number of conversations or weeks that will count as a fair test.",
                    "How current customers will keep being served during the repair.",
                    "The one-line decision: repair, or change direction after a fair test.",
                ],
            ),
        ),
        module(
            5,
            "What Comes With You",
            "Carrying customers, skills and evidence into a change, instead of starting from zero.",
            [
                lesson(
                    "Inventory Before the Move",
                    "Listing what the current work has already produced.",
                    """
## More remains than it feels

Module 2 asked for an inventory before a pivot. Do it on paper, not
from memory. List customers, promises still open, suppliers, skills,
records, and anything people already pay for or rely on.

A founder in a hard week tends to see only what failed. The inventory
is how the useful remainder stays visible.

## Mark each item

Beside each item write keep, finish, or leave. Keep means it serves the
next direction. Finish means a promise must be completed even if the
direction changes. Leave means it belongs to the old direction and
should not be dragged along out of habit.

## Customers are not a single group

Some customers bought the old thing and will not want the new one.
Some bought because they trusted you, and may come. Do not assume
either. Ask the ones you can ask, after you know what the new direction
actually is.

## The inventory is not a pitch

This list is for you. It stops you throwing away a relationship or a
skill in the rush to look new. It is not a story for customers yet.
""",
                ),
                lesson(
                    "Keep the Learning, Not the Old Offer",
                    "Taking evidence forward without forcing the old product into the new direction.",
                    """
## Learning transfers

What you learned about how customers decide, what they pay, and which
promises you can keep is useful in the next direction. The old offer
itself may not be. Carrying the old offer "just in case" splits the
week and confuses the people you talk to.

## Write the lessons in plain sentences

- Who had the problem.
- Who did not.
- What they paid for, if anything.
- What you could not deliver well.

Those sentences travel. A pile of old files does not.

## Leave the sunk cost behind

Money and months already spent are not a reason to keep a feature,
a name, or a channel. ENT-103 covered this. The question is only
whether the item helps the next customer.

## One page of lessons

Put the lessons on one page and read it before the first conversation
in the new direction. Otherwise the next attempt repeats the last one
with new enthusiasm.
""",
                ),
                lesson(
                    "Do Not Promise the New Thing Too Early",
                    "Waiting until the inventory and the new offer are clear before inviting customers across.",
                    """
## Early promises create two businesses

If you tell current customers the new direction before you can deliver
it, you now owe both the old promise and a vague new one. Finish, or
properly close, what you already sold.

## A conversation is not a promise

You may ask a trusted customer what they would need. You may not tell
them the new thing is available until the offer, the price, and the
delivery date exist.

## Who hears first

Start with people who already have a reason to trust you, and who have
the problem the new direction solves. Do not announce to everyone at
once. A small first group can tell you whether the inventory actually
helps.

## Record who was told what

Write the name, the date, and the sentence you used. In a change of
direction, confusion about what was promised is expensive. The record
keeps the promise accurate.
""",
                ),
            ],
            quiz(
                5,
                "What Transfers",
                "Four questions on inventory, lessons that travel, and not promising the new offer too early.",
                [
                    question(
                        "What should you mark beside each item in the inventory?",
                        [
                            "Keep, finish, or leave",
                            "Profitable or famous",
                            "Old or exciting",
                            "Public or secret",
                        ],
                        0,
                    ),
                    question(
                        "What should travel into the next direction?",
                        [
                            "The old offer, kept just in case",
                            "The lessons about who had the problem and what they paid for",
                            "Every unfinished side project",
                            "The money already spent, as a reason to continue",
                        ],
                        1,
                    ),
                    question(
                        "When may you tell a customer the new thing is available?",
                        [
                            "As soon as you feel the direction changing",
                            "When the offer, the price and the delivery date exist",
                            "Before the inventory, to save time",
                            "Only after a public launch",
                        ],
                        1,
                    ),
                    question(
                        "Why record who was told what?",
                        [
                            "To build a mailing list",
                            "So promises stay accurate during the change",
                            "So competitors can see the announcement",
                            "So the old offer can be sold twice",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                "Inventory What Transfers",
                [
                    "The inventory: customers, open promises, suppliers, skills and records.",
                    "Each item marked keep, finish, or leave.",
                    "The one-page lessons: who had the problem, who did not, what they paid for, and what you could not deliver.",
                    "One old item you will leave behind, and why sunk cost is not a reason to keep it.",
                    "The point at which the new offer, price and delivery date will exist.",
                    "The record of anyone already told about the change, with the sentence used.",
                ],
            ),
        ),
        module(
            6,
            "The Notice You Owe",
            "Telling customers, and the people close to the work, what is changing and what will still be finished.",
            [
                lesson(
                    "Finish or Close What You Already Sold",
                    "Honouring current promises before asking anyone to follow a new direction.",
                    """
## The old promise still stands

Module 2 said existing customers have the strongest claim. They bought
the old thing. A change of direction does not cancel that purchase.

For each open promise, choose finish or close. Finish means you deliver
what was sold. Close means you agree a fair end: a refund, a handover,
or a smaller delivery they accept. Silence is not a close.

## Write the list before the announcement

If you announce first and list later, someone will be forgotten. The
list is the names, what they were promised, the date, and which of the
two choices you will offer.

## Do not trade the old promise for interest in the new one

"We will do the new thing instead" is only fair if the customer agrees.
They paid for a result, not for your next idea.

## Set the dates

Each finish or close needs a date. A change with no dates drifts, and
the drift is paid for by the customer who is waiting.
""",
                ),
                lesson(
                    "Say What Is Changing, in Plain Words",
                    "Giving people a short, accurate account they can act on.",
                    """
## Four sentences

People need:

- What is changing.
- What is not changing, especially anything they already paid for.
- What they need to do, if anything.
- The date, and how to reach you.

If the message needs more than that, you are explaining your feelings
rather than the change.

## Do not dress it as an upgrade

If the old offer is ending, say it is ending. Calling every change an
upgrade hides the part the customer must decide. ENT-202 covers honest
stories. This is the practical version.

## Tell people directly

A post is not notice to a customer who paid you. Write to them. A post
can come later, after the people owed a direct message have received
one.

## Expect questions, and answer the same way

Prepare the answer to "what happens to what I already bought?" Use the
same answer each time. Different answers to different customers become
a second problem.
""",
                ),
                lesson(
                    "Tell the People Who Carry the Work With You",
                    "Including family, helpers and anyone whose week the change will alter.",
                    """
## The change spends other people's certainty

A pivot changes hours, income timing, and the story people around you
have been told. Module 2 of ENT-112 already said those people pay part
of the cost of overwork. They are owed the same plain account.

## Say the timing

Tell them when the old work ends, when income may dip, and what you
are doing about that dip. ENT-108 and ENT-110 cover runway and cash.
You do not need a speech. You need the dates.

## Do not ask them to sell the new story

People close to you are not your sales channel. Ask for the practical
support you need, and leave them free not to explain the business to
others.

## Write what you told them

The same record as for customers: date and the substance. In a tiring
month, memory edits the conversation. The note keeps it fair.
""",
                ),
            ],
            quiz(
                6,
                "Notice",
                "Four questions on finishing old promises and telling people plainly what is changing.",
                [
                    question(
                        "What does a customer who already paid still hold?",
                        [
                            "No claim, because the business has moved on",
                            "The promise they bought, which must be finished or fairly closed",
                            "A duty to promote the new direction",
                            "The right to set the new price",
                        ],
                        1,
                    ),
                    question(
                        "Why write the list of open promises before announcing?",
                        [
                            "Announcements require a list by law in every case",
                            "Otherwise someone waiting on a promise will be forgotten",
                            "Lists make the announcement longer",
                            "Competitors need the list",
                        ],
                        1,
                    ),
                    question(
                        "How should a paying customer hear the change?",
                        [
                            "Only through a public post",
                            "Through a direct message",
                            "By noticing the website changed",
                            "Through a competitor",
                        ],
                        1,
                    ),
                    question(
                        "What should people close to the work be told?",
                        [
                            "That they must sell the new story",
                            "The dates, and what you are doing about any dip in income",
                            "Nothing, until the new direction is famous",
                            "Only the exciting part",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                "Give Proper Notice",
                [
                    "Every open customer promise, marked finish or close, with a date.",
                    "The four-sentence notice: what changes, what does not, what they must do, and how to reach you.",
                    "Evidence that paying customers were told directly, not only by a post.",
                    "The standard answer to what happens to work already bought.",
                    "The dates you gave the people close to the work, including any expected dip in income.",
                    "The record of who was told, and when.",
                ],
            ),
        ),
        module(
            7,
            "Cash While Direction Changes",
            "Keeping the business able to pay its way through the dip a change usually brings.",
            [
                lesson(
                    "Know the Date the Cash Runs Out",
                    "Counting runway before the change starts, not after the dip arrives.",
                    """
## The dip is normal

Module 2 said pivots take longer and cost more than planned, and
revenue usually falls during one. If you start the change without
knowing how many weeks the cash can carry that fall, the change is
being funded by hope.

## A simple count

Write cash you have, money you expect to collect, and the costs that
continue even if sales pause. Divide what remains by the weekly cost.
The result is a number of weeks, and a date. ENT-108 covers this
runway. Use it here.

## Do not count hoped-for sales in the new direction

Until someone has paid, the new offer is not cash. Counting it makes
the runway look longer than it is. Count only money you can reasonably
collect from work already sold, plus cash in hand.

## If the date is too close, delay the change

A fair repair, or a smaller first version of the new direction, may be
the responsible choice. Changing direction with two weeks of cash is
how a hard month becomes a closed business.
""",
                ),
                lesson(
                    "Cut Costs That Belong to the Old Direction",
                    "Stopping spend that only served the offer you are leaving.",
                    """
## Separate the costs

List costs that continue because the business exists, and costs that
exist only because of the old offer. The second list is where a change
of direction should save money: a tool nobody in the new direction
needs, a subscription, a repeated purchase.

## Cut on a date

Write the date each old cost stops. A cost you intend to cancel and
never cancel will still be there in the dip.

## Do not cut the cost of finishing promises

Delivery you still owe is not waste. Cutting it saves money by breaking
the notice you gave in the previous module. Keep that cost until the
promise is finished or fairly closed.

## Keep a small reserve

The runway count should leave a reserve for a cost you forgot. If the
count only works when nothing goes wrong, it does not work.
""",
                ),
                lesson(
                    "Sell a Small First Version",
                    "Bringing in some cash from the new direction without pretending it is finished.",
                    """
## A first sale is a test and a support

Module 3 said the new direction is unproven. A small paid version,
clearly described, can fund part of the change and show whether anyone
will buy. It must not be sold as the finished business if it is not.

## Say what the first version includes

Name what the customer gets, what they do not get, the price, and the
date. A vague "early access" that hides the limits creates the same
broken promise the old direction may already have taught you to avoid.

## Limit the number

Take only as many first customers as you can serve while finishing old
promises. Cash from the new direction is useful. A queue you cannot
deliver is not.

## Record whether they would buy again

After delivery, ask whether the result was worth the price. That answer
decides whether the change continues. Applause is not the measure
(ENT-105).
""",
                ),
            ],
            quiz(
                7,
                "Cash in the Change",
                "Four questions on runway, cutting old costs, and a small first sale in the new direction.",
                [
                    question(
                        "Which money may be counted in the runway?",
                        [
                            "Hoped-for sales in the new direction",
                            "Cash in hand, and money you can reasonably collect from work already sold",
                            "A competitor's funding announcement",
                            "The value of your time",
                        ],
                        1,
                    ),
                    question(
                        "What should you do if the cash date is too close?",
                        [
                            "Start the full change immediately",
                            "Delay the change, or start a smaller first version",
                            "Count future sales anyway",
                            "Stop finishing current promises",
                        ],
                        1,
                    ),
                    question(
                        "Which cost should not be cut during the change?",
                        [
                            "A tool used only by the old offer",
                            "The cost of finishing promises you still owe",
                            "A subscription nobody in the new direction needs",
                            "A repeated purchase for the old product",
                        ],
                        1,
                    ),
                    question(
                        "How should a first version be sold?",
                        [
                            "As the finished business, to sound confident",
                            "With what it includes, what it excludes, the price and the date",
                            "To as many people as possible before delivery is ready",
                            "Only for free, so nobody can complain",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                "Fund the Change Honestly",
                [
                    "Cash in hand, collectable money from work already sold, and continuing weekly costs.",
                    "The runway in weeks, and the date it ends, without hoped-for new sales.",
                    "Costs that belong only to the old direction, each with the date it stops.",
                    "The reserve you are keeping for a forgotten cost.",
                    "The small first version: what it includes, what it excludes, price, and date.",
                    "The limit on how many first customers you can serve.",
                    "After delivery, whether those customers said the result was worth the price.",
                ],
            ),
        ),
        module(
            8,
            "When the New Direction Holds",
            "Deciding that the change has earned the right to continue, and writing what it taught.",
            [
                lesson(
                    "Set the Test Before the Relief Arrives",
                    "Defining what success looks like so a few kind responses are not mistaken for fit.",
                    """
## Relief is not evidence

After a hard change, the first interested customer feels like proof.
Module 1 described fit as a specific group wanting the result, with
more of them a matter of effort rather than persuasion. Write that
test before the first compliment arrives.

## A small, countable test

For example: a set number of the chosen customers pay, and a set number
come back or refer someone, within a set number of weeks. The numbers
should be small enough to reach and strict enough to fail.

## Keep the old promises out of the score

Finishing old work is necessary. It is not evidence that the new
direction holds. Count only results from the new offer.

## Write the fail condition too

If the numbers are not reached, what will you do? Another repair, a
narrower customer, or a stop. A test with no fail condition cannot
fail, and a test that cannot fail teaches nothing.
""",
                ),
                lesson(
                    "Rebuild the Week Around the New Work",
                    "Giving the new direction a routine, not only a burst of effort.",
                    """
## A beginning needs a week

Module 3 said to run the new direction like a beginning. Put the
customer conversations, the delivery, and the money record into the
week the way ENT-104 described. A change that lives on leftover hours
will look like a failed direction when it was only an unscheduled one.

## Stop feeding the old direction

Once old promises are finished or closed, stop improving the old offer.
Leftover improvements are a way of avoiding the new conversations.

## One measure on the wall

Choose the measure from the test and look at it weekly. Not a dashboard
of hopes. One number that says whether the chosen customer is buying.

## Ask for the next sale plainly

The new direction grows by the same sales work as any other offer
(ENT-205). The story of the pivot does not replace asking for the
decision.
""",
                ),
                lesson(
                    "Write the Lesson While It Is Still True",
                    "Recording what you believed, when you could have known, and what you will do earlier next time.",
                    """
## The post-mortem from Module 3

Write what you believed, the first evidence it was wrong, when you
could have known, and what delayed the decision. Do this after the
immediate pressure has passed, and before the story becomes tidier
than the facts.

## Include what you would keep

A change of direction is not proof that everything before it was
foolish. Name the skills, customers and habits worth keeping. ENT-114
warns against stories that leave the hard parts out. This note is the
hard part, written down.

## Change one earlier habit

Most expensive pivots could have been smaller repairs if a fair test
had been written sooner. Choose one habit: a written test, a runway
date, or a monthly look at whether the chosen customer is buying.

## The direction holds only while the customer keeps buying

A pivot is not finished because you announced it. It holds when the new
customer pays and the delivery keeps the promise. Until then, it is
still a test.
""",
                ),
            ],
            quiz(
                8,
                "A Direction That Holds",
                "Four questions on testing the new direction, rebuilding the week, and writing the lesson.",
                [
                    question(
                        "What should not be mistaken for product-market fit?",
                        [
                            "A written test the chosen customer can fail",
                            "Relief at the first interested customer",
                            "A customer paying and coming back",
                            "A set number of sales within a set number of weeks",
                        ],
                        1,
                    ),
                    question(
                        "What should be counted as evidence for the new direction?",
                        [
                            "Finishing promises from the old offer",
                            "Results from the new offer only",
                            "Hours spent explaining the pivot",
                            "The number of people who heard the announcement",
                        ],
                        1,
                    ),
                    question(
                        "What should happen once old promises are finished?",
                        [
                            "Keep improving the old offer",
                            "Stop feeding the old direction and give the new work a weekly routine",
                            "Announce another change immediately",
                            "Wait for customers to find you",
                        ],
                        1,
                    ),
                    question(
                        "When does a pivot actually hold?",
                        [
                            "When it is announced",
                            "When the new customer pays and delivery keeps the promise",
                            "When the old logo is removed",
                            "When the founder feels certain",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                "Test the New Direction",
                [
                    "The countable test: who must pay, what else must happen, and by when.",
                    "The fail condition, and what you will do if the test fails.",
                    "The weekly routine for conversations, delivery and the money record.",
                    "The one measure you look at each week.",
                    "The post-mortem: what you believed, the first contrary evidence, and when you could have known.",
                    "One earlier habit you will keep so the next change can be smaller.",
                    "Whether the new customer has paid and the promise was kept.",
                ],
            ),
        ),
    ],
    "ENT-114": [
        module(
            4,
            "Separate the Business From the Fame",
            "Reading an athlete-founder's company as a business, not as a reward for a playing career.",
            [
                lesson(
                    "Fame Can Open a Door",
                    "Seeing attention as a starting advantage, not as the business itself.",
                    """
## A door is not a company

Module 1 warned that case studies often teach nothing because they skip
survivorship. A second mistake is treating fame as if it were the
business. Public attention can make a first meeting easier. It does not
deliver the product, collect the payment, or keep the customer.

When you read a well-known athlete's company, ask what would still have
to be true if nobody recognised the name.

## What fame can do

- Get a meeting that a stranger would not get.
- Make a first announcement travel further.
- Lend trust before the customer has evidence.

## What fame cannot do

- Make a weak offer worth buying twice.
- Replace an operator who knows the work.
- Protect cash if the costs are wrong (ENT-110).

## Write the business in ordinary words

Describe the company without the athlete's name: who pays, for what,
and how the work is delivered. If the description collapses without the
name, you have not yet found the business. You have found the audience.
""",
                ),
                lesson(
                    "Look for the Operator",
                    "Noticing who actually runs the work beside the famous name.",
                    """
## The public story centres one person

Coverage usually names the athlete. Module 2's SpringHill example
already included a co-founder, Maverick Carter. That detail is the
lesson: a company is operated by people doing the work, whether or not
the headline names them.

## Questions to ask of any case

- Who makes the operating decisions?
- Who had done this kind of work before?
- What does the famous person actually do in the business?

If the case never answers those questions, the case is incomplete. Do
not fill the gap with admiration.

## Partnership is not decoration

A partner who knows the industry can be the reason the business works.
Treating that partner as a footnote teaches the wrong lesson: that a
name is enough. Your own version of this, at student scale, is the
person who knows the customer or the craft you do not.

## Do not invent roles

If a public account does not say who operated the company, write
"not stated". Module 1 asked for honest reading. A guessed org chart
is not analysis.
""",
                ),
                lesson(
                    "Compare With a Business That Had No Fame",
                    "Using an ordinary company to see which lessons still apply.",
                    """
## The ordinary comparison

Pick a small business you can observe: a local service, a stall, a
tutor, a repair shop. Ask the same questions you asked of the famous
case. Who pays? What do they receive? Why do they come back?

## What usually remains

The ordinary business still needs a customer, an offer, delivery, and
cash. Those do not become optional because a founder is well known.
If a lesson from the famous case cannot be found in the ordinary
business, it may be a lesson about fame, not about business.

## What does not transfer

Access to capital, media, or a national audience often does not
transfer to you. Module 3 asked for the odds, stated honestly. Write
the advantages that do not transfer in a separate list, so they do not
sneak into your plan.

## The useful residue

After the comparison, keep only what an ordinary founder could still
do: know a customer closely, own part of the work, choose a market
others overlook, or refuse a deal that gives away the thing of value.
""",
                ),
            ],
            quiz(
                4,
                "Fame and the Business",
                "Four questions on separating attention from the company, finding the operator, and comparing with an ordinary business.",
                [
                    question(
                        "What can fame do for a business?",
                        [
                            "Replace delivery and cash control",
                            "Make a first meeting easier",
                            "Guarantee customers will buy twice",
                            "Remove the need for an operator",
                        ],
                        1,
                    ),
                    question(
                        "Why describe the company without the athlete's name?",
                        [
                            "Names should never appear in a case study",
                            "To see whether a business remains once the audience is removed",
                            "To hide the founder",
                            "To make the case shorter",
                        ],
                        1,
                    ),
                    question(
                        "What should you write if a public account does not say who operated the company?",
                        [
                            "A guessed organisation chart",
                            "Not stated",
                            "That the famous person did every job",
                            "That operators do not matter",
                        ],
                        1,
                    ),
                    question(
                        "What belongs on the list of advantages that do not transfer?",
                        [
                            "Knowing a customer closely",
                            "Access to a national audience or capital that you do not have",
                            "Keeping a promise",
                            "Choosing a clear offer",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                "Read Past the Fame",
                [
                    "One athlete-founder company described without the famous name: who pays, for what, and how the work is delivered.",
                    "What fame could plausibly have opened, and what it could not do.",
                    "What the public account says about who operated the business, or the words not stated.",
                    "An ordinary local business asked the same questions.",
                    "The advantages that do not transfer to you.",
                    "The residue an ordinary founder could still act on.",
                ],
            ),
        ),
        module(
            5,
            "An Overlooked Customer",
            "Taking the market lesson from overlooked customers without copying someone else's industry.",
            [
                lesson(
                    "Overlooked Means Poorly Served",
                    "Defining an overlooked customer as someone whose problem is real and badly answered.",
                    """
## Not the same as unknown

Module 1 described Magic Johnson's business work as operating in
neighbourhoods that national chains had largely left underserved. The
lesson is not "open the same kind of business". The lesson is to look
for customers whose problem is real and whose options are poor.

An overlooked customer is not merely a person you have not marketed to.
They have the problem, and the current alternatives fail them on price,
access, trust, or fit.

## How to check

- What do they do today when the problem appears?
- What is costly, slow, or embarrassing about that workaround?
- Who has tried to serve them, and why did it fall short?

If you cannot answer, you have a preference, not an overlooked market
(ENT-106).

## Do not romanticise neglect

A poorly served customer is not automatically a good business. They
still need to be able to pay, or someone else must pay for them. Write
who pays before you write the mission.

## Your scale is local

You do not need a national chain's absence. A school, a club, a
neighbourhood, or a small trade can contain customers whose options are
thin. Start where you can actually speak to them.
""",
                ),
                lesson(
                    "Access Is a Practical Problem",
                    "Seeing distance, trust, hours and respect as reasons a customer is underserved.",
                    """
## Why options stay poor

Large providers skip a customer for ordinary reasons: the sale is
small, the location is inconvenient for them, the customer needs a
different hour, or the provider does not understand the setting. Those
reasons can leave a real opening.

## Ask the customer, not the stereotype

Do not decide from the outside why a group is overlooked. Ask what
they tried and what went wrong. Their account may be about opening
hours, language, price, or not being taken seriously. Those are
different businesses.

## Serve the reason they were missed

If they were missed because nobody comes to them, the offer has to
reach them. If they were missed because the usual offer does not fit,
a cheaper copy of the usual offer will miss them again.

## Respect is part of the offer

People notice when a business treats them as an afterthought. Delivery
that is merely available, but careless, does not fill the gap. The
gap includes being dealt with properly.
""",
                ),
                lesson(
                    "Test the Opening Cheaply",
                    "Checking that an overlooked customer will buy before building a large offer.",
                    """
## A gap you have not tested is a story

Module 3 said the odds should be stated honestly. An overlooked market
still needs the same validation as any other idea (ENT-102). Speak to
the customers. Make a small offer. See whether they pay.

## Start with one setting

Choose one school, club, or neighbourhood you can reach. A first test
across many places hides whether the offer works anywhere.

## Count payment, not sympathy

People may agree that the gap is unfair and still not buy. Record who
paid, who declined, and the reason they gave. Sympathy is not demand.

## Stop if the payer is missing

If the customer has the problem and nobody will pay, the opening is
not yet a business. Write that down. Looking for a payer is the next
piece of research, not a reason to continue unpaid work indefinitely.
""",
                ),
            ],
            quiz(
                5,
                "Overlooked Customers",
                "Four questions on poorly served customers, practical access, and a cheap test of the opening.",
                [
                    question(
                        "What makes a customer overlooked, in the sense this lesson uses?",
                        [
                            "You have not posted about them yet",
                            "Their problem is real and current alternatives fail them",
                            "They are famous",
                            "They live far from a city",
                        ],
                        1,
                    ),
                    question(
                        "What must be written before the mission?",
                        [
                            "Who pays",
                            "A national expansion plan",
                            "A famous comparison",
                            "A slogan about fairness",
                        ],
                        0,
                    ),
                    question(
                        "How should you learn why a group is poorly served?",
                        [
                            "By assuming the reason from outside",
                            "By asking what they tried and what went wrong",
                            "By copying a national chain",
                            "By lowering the price before any conversation",
                        ],
                        1,
                    ),
                    question(
                        "What counts as evidence that the opening is real?",
                        [
                            "People agree the gap is unfair",
                            "Customers in one reachable setting pay for a small offer",
                            "A famous founder entered a similar market",
                            "You feel strongly about the gap",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                "Test an Overlooked Customer",
                [
                    "The customer, the problem, and what they do today when it appears.",
                    "Why current alternatives fall short, in the customer's words.",
                    "Who pays, written before any mission statement.",
                    "The one school, club, or neighbourhood used for the first test.",
                    "The small offer, and who paid, declined, or could not pay.",
                    "The decision: continue, look for a payer, or stop.",
                ],
            ),
        ),
        module(
            6,
            "Ownership Before Applause",
            "Preferring a stake in the work over a fee for appearing, at a scale a student can actually use.",
            [
                lesson(
                    "A Fee Ends When the Appearance Ends",
                    "Seeing the difference between being paid to show up and owning part of the result.",
                    """
## Two ways to be paid

Module 2 used LeBron James and SpringHill to show a shift from being
paid for appearing in someone else's work to owning part of the thing
being made. At your scale the same split appears in smaller clothes.

A fee is money for a piece of work or a appearance. Ownership is a
claim on what the work continues to earn. The fee is often the sensible
choice. It is not the same choice.

## When a fee is right

A fee is right when you need the money now, when the other party
carries the risk, or when you do not want a lasting role. There is no
shame in being paid for work. The mistake is accepting a fee while
believing you own the result.

## When to ask about ownership

Ask when your contribution will still be earning after you stop
showing up: a product, a channel, a customer relationship, a piece of
media. If the answer is yes, ask who owns that, and what you receive
if it earns later.

## Get the answer in writing

A friendly "we will look after you" is not ownership. If a share, a
royalty, or a future payment is offered, write down the percentage or
the amount, what triggers it, and who decides. If they will not write
it, you have been offered a fee, whatever the conversation felt like.
""",
                ),
                lesson(
                    "Know What You Would Be Owning",
                    "Checking that the thing on offer is real before accepting a share instead of pay.",
                    """
## A share of nothing is nothing

Ownership is valuable only if the business can earn. Module 3 stated
the odds. A percentage of a project with no customer is not a prize
for accepting less pay.

## Ask four questions

- Who is the customer?
- Has anyone paid yet?
- Who controls the money?
- What happens to your share if you leave?

If those answers are vague, take the fee or walk away.

## Do not trade all of the fee for a vague share

A partial fee plus a clear share can be reasonable. Giving up the
whole fee for an undefined future is how people fund someone else's
experiment. ENT-108 covers capital. The personal version is: do not
invest your unpaid work unless you understand the stake.

## Your name is not automatically equity

Being named on a project is not ownership. Ownership is the written
claim on money or control. Check which one you were given.
""",
                ),
                lesson(
                    "Build Something You Can Own at Your Scale",
                    "Choosing a small asset you control, instead of waiting for a famous deal.",
                    """
## Ownership can be small

A student does not need a media company to practise this. Ownership
can be a customer list you are allowed to keep, a product you made, a
simple service with repeat buyers, or a piece of work you can sell
again.

## Prefer assets you control

If a platform can remove your access tomorrow, you do not fully own
the customer relationship (ENT-203). Keep a record you control: names
you have permission to contact, files you made, a way to be paid that
does not depend on one post.

## Repeat purchase is the sign

An asset shows itself when a customer comes back or pays again without
a new performance from you. One paid favour is income. A repeat is the
beginning of ownership.

## Write what you own today

List what would still be yours if you stopped this week: skills,
permissioned contacts, a product, a small amount of cash. That list is
your current ownership. Grow that list on purpose.
""",
                ),
            ],
            quiz(
                6,
                "Ownership",
                "Four questions on fees, written ownership, and building a small asset you control.",
                [
                    question(
                        "How does a fee differ from ownership?",
                        [
                            "A fee is always larger",
                            "A fee pays for the work or appearance; ownership is a claim on what the work continues to earn",
                            "Ownership means your name is mentioned",
                            "A fee is only for famous people",
                        ],
                        1,
                    ),
                    question(
                        "What should you do if a future share is not written down?",
                        [
                            "Assume the share was agreed",
                            "Treat the offer as a fee, or walk away",
                            "Work for free to show commitment",
                            "Announce the partnership publicly",
                        ],
                        1,
                    ),
                    question(
                        "When is a share not worth giving up the whole fee?",
                        [
                            "When the customer, the payments and the control of money are vague",
                            "When the fee is paid on time",
                            "When the work is enjoyable",
                            "When a contract exists",
                        ],
                        0,
                    ),
                    question(
                        "What is an early sign of a small owned asset?",
                        [
                            "A single paid favour",
                            "A customer who comes back or pays again",
                            "A large following on a platform you do not control",
                            "Praise from friends",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                "Choose Fee or Ownership",
                [
                    "One piece of work marked as a fee or as ownership, and why.",
                    "If ownership was discussed, the written percentage or amount, the trigger, and who decides.",
                    "The four questions answered: customer, whether anyone has paid, who controls the money, and what happens if you leave.",
                    "What you own today: skills, permissioned contacts, products, and cash.",
                    "One asset you will keep under your control rather than only on a platform.",
                    "Any repeat purchase that shows the asset is real, or a note that none has happened yet.",
                ],
            ),
        ),
        module(
            7,
            "Copy the Method, Not the Career",
            "Taking a usable habit from a case without pretending to repeat a famous path.",
            [
                lesson(
                    "A Career Is Not a Method",
                    "Separating what happened to one person from a step you can take this month.",
                    """
## The path cannot be copied

A professional career, a public name, and a particular decade will not
repeat for you. Module 2 already said the surface details are not the
lesson. Copying the career means copying the part you cannot control.

## A method can be copied

A method is a step: talk to the customer others skip, keep ownership
in writing, work with someone who knows the operation, read the odds
before you spend. Those steps do not require the career.

## Rewrite the lesson as an instruction

Turn "they built a company after sport" into "this month I will ask
five customers what they cannot get today". If the lesson cannot become
an instruction, it is still a story.

## Keep the instruction small

The instruction should fit your week. "Build a national business" does
not. "Write down who pays" does. Small instructions are how a case
study becomes practice.
""",
                ),
                lesson(
                    "Borrow One Habit for Thirty Days",
                    "Trying a single method long enough to see a result.",
                    """
## One habit

Choose one method from a case and practise only that for thirty days.
Several borrowed habits at once become a costume. One habit can be
checked.

## Examples that fit a student business

- Ask every buyer who pays, and write it down.
- Keep a written note of any promise about future money.
- Spend one hour a week with customers others find inconvenient.
- Read the offer without your own name on it, and see if the business
  still makes sense.

Pick the habit that matches the gap in your own work, not the habit
that sounds most impressive.

## Write the check

Before the thirty days, write what you will count: conversations,
written agreements, repeat buyers, or offers clarified. At the end,
the count decides whether the habit stays.

## Drop it if it does not change the work

A habit that produces notes and no different decision is a performance
of seriousness. Stop it, and choose a smaller one.
""",
                ),
                lesson(
                    "Do Not Borrow Their Risk",
                    "Refusing the scale of bet that a wealthy or famous founder could survive.",
                    """
## They could afford a loss you cannot

A famous founder may have savings, partners, or a public platform that
absorbs a failed bet. Module 1 and Module 3 both warned against copying
the story without the conditions. ENT-103 called this risk you can
afford.

## Match the bet to your runway

If a method only works after a large spend, it is not your method yet.
Find the version that can be tested with conversations, a small offer,
and money you can lose without harming rent, food, or school.

## Say no to the impressive version

The impressive version is often the one the case study photographs.
The usable version is smaller and less photogenic. Choose the usable
one.

## Write the risk you refused

Name the larger bet you did not take, and why. That sentence keeps the
case study from quietly raising your risk after the lesson has ended.
""",
                ),
            ],
            quiz(
                7,
                "Method, Not Career",
                "Four questions on turning a case into a small habit and refusing a risk you cannot carry.",
                [
                    question(
                        "What can actually be copied from a famous case?",
                        [
                            "The career and the decade",
                            "A method, such as writing down who pays",
                            "The public name",
                            "The size of the first bet",
                        ],
                        1,
                    ),
                    question(
                        "When is a lesson still only a story?",
                        [
                            "When it cannot be rewritten as an instruction you can follow this month",
                            "When it names a real company",
                            "When it includes a failure",
                            "When it is short",
                        ],
                        0,
                    ),
                    question(
                        "How many borrowed habits should a thirty-day test use?",
                        [
                            "As many as the case contains",
                            "One",
                            "None, because cases cannot be practised",
                            "A new habit every day",
                        ],
                        1,
                    ),
                    question(
                        "Why refuse the impressive version of the bet?",
                        [
                            "Impressive work is always unethical",
                            "A famous founder may survive a loss you cannot afford",
                            "Small tests never teach anything",
                            "Customers dislike small offers",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                "Practise One Method",
                [
                    "One case rewritten as an instruction you can follow this month.",
                    "The single habit chosen for thirty days, and why it matches a gap in your work.",
                    "The count you will use at the end of the thirty days.",
                    "The result of the count, once the period ends, or the date it will end.",
                    "The larger bet you refused, and why your runway cannot carry it.",
                    "Whether the habit changed a decision, or should be dropped.",
                ],
            ),
        ),
        module(
            8,
            "The Case With the Odds In It",
            "Writing and using a case study that includes failure, conditions and a decision.",
            [
                lesson(
                    "Put the Missing Conditions Back",
                    "Adding the advantages, the partners and the timing the short version left out.",
                    """
## The short version flatters

Module 3 said the stories leave out failures and odds. They also leave
out conditions: savings, partners, timing, and a public audience. A
case you use for a decision has to put those conditions back.

## A condition list

For the case you are reading, write:

- What advantage they had that you do not.
- Who else operated the business.
- What had to be true in the market at that time.
- What a failure would have cost them, as far as the public record
  shows.

If you cannot answer, write unknown. Unknown is better than a
flattering guess.

## Then write your conditions

Do the same for your own attempt. The comparison is the point. A case
that only describes them, and never you, becomes entertainment.

## Decide with both lists visible

If your decision depends on an advantage that sits only on their list,
the decision is not ready. Change the plan, or change the bet.
""",
                ),
                lesson(
                    "Include a Failure on Purpose",
                    "Reading what did not work so the success is not the only teacher.",
                    """
## Success is a biased sample

Module 1 named survivorship. To correct it, place one failure beside
the success: a business that closed, a deal that did not pay, or a
public setback the short version skips. Use a documented case, and do
not invent details the record does not support.

## Ask what the failure shared with the success

Often both worked hard. Hard work then cannot be the explanation.
Look for the difference: a customer who paid, a cost that stayed
controlled, a partner, or a bet that was too large.

## Use the failure to set a stop

Write the condition that would make you stop your own attempt. A case
study that cannot change your stop point has not been used. It has
only been admired.

## Keep the tone plain

A failure is not a moral lesson about character. It is information
about conditions. Write it that way.
""",
                ),
                lesson(
                    "End the Course With a Decision",
                    "Using the cases to choose one action in your own business, not a collection of admired stories.",
                    """
## The course is not a gallery

You have read cases, separated fame from the business, looked at
overlooked customers, and weighed ownership against a fee. The end of
the course is one decision in your own work.

## The decision format

- The customer you will serve.
- The method you will practise for thirty days.
- The advantage you do not have, and will not pretend to have.
- The stop condition.
- The date you will review the result.

## Share the honest version

If you tell someone what you learned, include the odds and the
conditions. A retelling that keeps only the triumph repeats the
problem Module 1 opened with.

## Return to the customer

After the review date, the cases go back on the shelf. The work is
the customer, the offer, and the record of what they did. That was
true before the famous names, and it is still true after them.
""",
                ),
            ],
            quiz(
                8,
                "Honest Cases",
                "Four questions on conditions, failure, and ending a case study with a decision.",
                [
                    question(
                        "What should you write when a condition of a case is not in the public record?",
                        [
                            "A flattering guess",
                            "Unknown",
                            "That the condition did not matter",
                            "That fame explains it",
                        ],
                        1,
                    ),
                    question(
                        "Why place a failure beside a success?",
                        [
                            "To make the case longer",
                            "Because hard work alone cannot explain the success if the failure also worked hard",
                            "To criticise the founder",
                            "To avoid reading the success",
                        ],
                        1,
                    ),
                    question(
                        "What belongs at the end of this course?",
                        [
                            "A collection of admired stories",
                            "One decision, with a method, a stop condition and a review date",
                            "A plan that copies a famous career",
                            "A public comparison with a celebrity",
                        ],
                        1,
                    ),
                    question(
                        "What should you do after the review date?",
                        [
                            "Collect more famous cases before acting",
                            "Return to the customer, the offer, and the record of what they did",
                            "Announce a new identity",
                            "Ignore the stop condition if the story still inspires you",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                "Write the Honest Case",
                [
                    "The condition list for one famous case, with unknown written where the record is silent.",
                    "The same condition list for your own attempt.",
                    "One documented failure placed beside the success, without invented details.",
                    "The stop condition for your attempt.",
                    "The decision: customer, thirty-day method, advantage you will not pretend to have, and review date.",
                    "A short retelling that includes the odds and the conditions, not only the triumph.",
                ],
            ),
        ),
    ],
    "ENT-201": [
        module(
            4,
            "One Sentence People Can Repeat",
            "Giving the brand a sentence a customer can say to someone else.",
            [
                lesson(
                    "If They Cannot Repeat It, It Is Not Ready",
                    "Testing the brand by whether a customer can pass it on.",
                    """
## Recognition needs a sentence

Module 1 defined a brand as what people expect before they deal with
you. Most of that expectation travels when one person describes you to
another. If they cannot do it in a sentence, the brand stays inside
your own head.

Ask a customer, or someone who has heard the offer: "How would you
describe this to a friend?" Write their words. Do not correct them
while they speak.

## Your sentence and theirs

Write your own sentence too: who it is for, what it does, and what is
different. Put the two side by side. If they do not overlap, the brand
you think you have is not the one arriving.

## Short enough to say

A sentence that needs a paragraph of setup will not be repeated. Cut
the adjectives. Keep the customer and the result.

## Use their words where you can

If customers already use a clear phrase, prefer it. ENT-107 made the
same point about a value proposition. A brand sentence that ignores
the customer's language sounds like you, and travels less well.
""",
                ),
                lesson(
                    "Leave Out What Every Competitor Says",
                    "Removing claims that do not help anyone choose.",
                    """
## The empty claims

Quality, passion, innovation, and great service appear in almost every
description. Module 1 already rejected a mission statement that could
belong to any business. The same test applies to the brand sentence.

If a competitor could say it without blushing, take it out. What
remains should be specific enough that a customer can tell whether it
is true.

## Specific is not the same as clever

A clever line that nobody understands fails the repeat test. Prefer a
plain line: "after-school maths help for Grade 9 students who are
behind" beats "empowering young minds".

## One difference, not five

Module 2 of ENT-111 asked for one difference you can deliver. The brand
sentence should carry that difference, not a list. A list becomes a
brochure, and brochures are not repeated.

## Read it aloud

If you stumble, shorten it. If a customer stumbles, shorten it again.
The sentence is a tool for speech, not a line for a wall.
""",
                ),
                lesson(
                    "Use the Same Sentence Everywhere You Start",
                    "Opening with one description so the brand does not change by channel.",
                    """
## The first line does the work

Module 3 said repetition is how a small brand is recognised. Use the
sentence as the first line of the site, the first line of a message,
and the answer when someone asks what you do.

## Channels can add detail

A longer page can explain. It should not open with a different
description. If the site says one thing and your spoken answer says
another, people remember neither.

## Check once a month

Ask one person to repeat the sentence. If they cannot, the problem is
usually the sentence, not the person. Rewrite it, then use the new one
everywhere. Do not keep both.

## Do not chase a new sentence for novelty

Changing the line because you are bored resets the recognition Module 3
described. Change it when the business has changed, or when customers
keep repeating something more accurate.
""",
                ),
            ],
            quiz(
                4,
                "The Repeatable Sentence",
                "Four questions on a brand sentence customers can repeat.",
                [
                    question(
                        "How can you test whether the brand is ready?",
                        [
                            "By asking a customer how they would describe it to a friend",
                            "By counting the colours in the logo",
                            "By writing a longer mission statement",
                            "By changing the sentence every week",
                        ],
                        0,
                    ),
                    question(
                        "Which line is more likely to be repeated?",
                        [
                            "Empowering young minds",
                            "After-school maths help for Grade 9 students who are behind",
                            "Quality, passion and innovation",
                            "A paragraph of setup",
                        ],
                        1,
                    ),
                    question(
                        "What should happen if the site and your spoken answer describe the business differently?",
                        [
                            "Keep both, so each channel feels fresh",
                            "Use one sentence, because otherwise people remember neither",
                            "Stop speaking about the business",
                            "Let each customer invent a description",
                        ],
                        1,
                    ),
                    question(
                        "When should the sentence change?",
                        [
                            "Whenever you are bored of it",
                            "When the business has changed, or customers keep repeating something more accurate",
                            "Every time a competitor posts",
                            "Only when the logo changes",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                "Write the Repeatable Sentence",
                [
                    "Your brand sentence: who it is for, what it does, and what is different.",
                    "The words a customer or listener used when asked to describe it.",
                    "The two versions side by side, and where they differ.",
                    "Any empty claim you removed.",
                    "Where the sentence now appears as the first line.",
                    "The monthly check: who you will ask to repeat it, and when.",
                ],
            ),
        ),
        module(
            5,
            "Where the Brand Appears",
            "Making the same expectation visible in the places a customer actually meets you.",
            [
                lesson(
                    "List the Real Touchpoints",
                    "Finding every place a customer meets the business, including the unglamorous ones.",
                    """
## The brand is met in ordinary places

Module 2 said people meet your words more often than your design. List
the places a customer actually meets you: the first message, the price,
the handover, the invoice, the reminder, the apology when something
slips.

A logo on a site is one touchpoint. It is rarely the one that decides
whether they come back.

## Include the places you forget

- The way a message is signed.
- How long a reply takes.
- What the receipt says.
- What happens when they ask for a change.

If a touchpoint is missing from the list, it is still shaping what they
expect.

## Mark the ones that contradict each other

If the site promises care and the invoice is confusing, the invoice
wins. People believe the touchpoint that affects them. Mark every
contradiction. Those are the brand work, more than a new colour.

## Keep the list short enough to review

Eight touchpoints you will actually check beat thirty you will not.
Start with the ones every customer meets.
""",
                ),
                lesson(
                    "Make the Ordinary Touchpoints Match",
                    "Bringing messages, prices and handovers in line with the sentence.",
                    """
## Start with the contradiction

Pick the touchpoint that most clearly breaks the sentence. If the
sentence promises a clear price, the price page comes before a new
banner. Fixing the mismatch is brand work.

## Use the same words

The offer, the price, and the delivery date should use the words from
the sentence. A customer should not have to translate between the
promise and the paperwork.

## Templates are consistency

Module 3 asked for consistency in practice. A short template for the
first reply, the handover, and the reminder keeps the brand steady on
a tired day. Write them once. Use them.

## Do not decorate a broken step

A warmer tone on a late delivery does not repair the lateness. Fix the
step, then make the words match.
""",
                ),
                lesson(
                    "Check the Brand as a Customer Would",
                    "Walking through one purchase and noting where the expectation breaks.",
                    """
## Walk the path

Start as a new customer. Read the first line. Ask the price. Receive
the handover. Look at the invoice. Write where you would feel unsure,
rushed, or surprised.

## Ask one real customer

Then ask someone who has bought: where did the experience match what
you expected, and where did it not? Their answer outranks your walk-
through.

## Change one touchpoint

Choose the break that most customers meet. Change that one. A full
redesign is rarely required, and Module 3 warned that unnecessary
change resets recognition.

## Recheck after two weeks

Walk the path again. If the break is still there, the change did not
reach the customer. The brand is what they meet, not what you intended.
""",
                ),
            ],
            quiz(
                5,
                "Touchpoints",
                "Four questions on where a brand is met and how to make those places match.",
                [
                    question(
                        "Which is often a more important brand touchpoint than the logo?",
                        [
                            "The invoice, the reply, or the handover",
                            "A new colour chosen each season",
                            "A slogan nobody says",
                            "A competitor's design",
                        ],
                        0,
                    ),
                    question(
                        "If the site promises care and the invoice is confusing, which wins?",
                        [
                            "The site, because it was designed first",
                            "The invoice, because it is the touchpoint that affects the customer",
                            "Neither, because brands are only logos",
                            "The competitor's invoice",
                        ],
                        1,
                    ),
                    question(
                        "What should you fix first?",
                        [
                            "The touchpoint that most clearly breaks the brand sentence",
                            "The decoration around a late delivery",
                            "Every channel at once",
                            "The customer's wording",
                        ],
                        0,
                    ),
                    question(
                        "What decides whether a brand change worked?",
                        [
                            "Whether you intended it",
                            "Whether the customer still meets the break two weeks later",
                            "Whether the logo is new",
                            "Whether the sentence is clever",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                "Match the Touchpoints",
                [
                    "The list of places a customer meets the business, including replies, price, handover and invoice.",
                    "Any contradiction between the brand sentence and a touchpoint.",
                    "The one touchpoint you changed, and the words you made consistent.",
                    "Templates for the first reply, the handover, or the reminder.",
                    "Notes from walking the path as a new customer.",
                    "What one real customer said matched or failed their expectation.",
                    "The recheck after two weeks.",
                ],
            ),
        ),
        module(
            6,
            "When Behaviour Breaks the Brand",
            "Treating delivery, replies and repairs as the brand, especially when something goes wrong.",
            [
                lesson(
                    "The Brand Is Tested When Something Slips",
                    "Seeing a mistake as the moment the customer's expectation is confirmed or broken.",
                    """
## Easy weeks prove little

Anyone can sound careful when the work is on time. The brand becomes
believable when a delivery is late, a file is wrong, or a customer is
unhappy. What you do then is what they will repeat to someone else.

## Decide the repair before you need it

Write what you will do if a promise slips: tell the customer when,
what you will redo, and by when. A repair invented in the moment tends
to be defensive.

## Speed of the truth

Tell the customer as soon as you know, not when the excuse is ready.
A late truth does more damage than the original slip. Module 3 of
ENT-103 covered telling the truth after a setback. The brand depends
on the same habit.

## Do not hide behind the logo

A polished message that avoids the problem teaches the customer that
the brand is decoration. Name the problem in ordinary words.
""",
                ),
                lesson(
                    "Reply in the Voice You Chose",
                    "Keeping the brand's voice when the message is inconvenient.",
                    """
## Voice is tested by inconvenience

Module 2 defined voice as the words people actually meet. The hard
messages are the test: a complaint, a request for a refund, a question
you would rather not answer.

## The rules still apply

If the voice is plain and direct, the difficult reply is plain and
direct. If the voice is warm, warmth does not mean vagueness. Do not
switch to a stiff institutional voice because the news is awkward.

## A template for the hard reply

Write one: acknowledge the problem, say what you will do, give the
date. Use it. Improvising under irritation is how the voice breaks.

## Do not argue the customer's tone

They may be sharp. Answer the problem. A brand that wins the argument
and loses the customer has protected the wrong thing.
""",
                ),
                lesson(
                    "Record the Break and the Repair",
                    "Keeping a short note so the same brand failure is not repeated.",
                    """
## A small log

When behaviour breaks the promise, write the date, what the customer
met, what you did, and whether they stayed. This is not a punishment
record. It is how the brand improves.

## Look for the repeat

If the same break appears twice, the brand sentence is ahead of the
operation. Either fix the operation or narrow the sentence. Leaving
both unchanged trains customers to expect disappointment.

## Share the repair standard

If anyone else replies to customers, they need the repair rule and the
hard-reply template. A brand kept by one person and broken by another
is not yet a brand.

## Close the month

Count the breaks. If the number is falling, the brand is becoming
real. If it is not, stop adding new brand language and repair the
delivery.
""",
                ),
            ],
            quiz(
                6,
                "Behaviour and Brand",
                "Four questions on repairs, voice under pressure, and recording a broken promise.",
                [
                    question(
                        "When is a brand most clearly believed or broken?",
                        [
                            "When the logo is updated",
                            "When something slips and the customer sees the repair",
                            "When a competitor posts",
                            "When the sentence is rewritten",
                        ],
                        1,
                    ),
                    question(
                        "When should a customer be told about a slip?",
                        [
                            "When the excuse is ready",
                            "As soon as you know",
                            "Only if they complain",
                            "At the end of the month",
                        ],
                        1,
                    ),
                    question(
                        "What should a hard reply still do?",
                        [
                            "Switch to a stiff voice because the news is awkward",
                            "Keep the chosen voice, name the problem, and give the date of the repair",
                            "Argue with the customer's tone",
                            "Avoid naming the problem",
                        ],
                        1,
                    ),
                    question(
                        "What should you do if the same break happens twice?",
                        [
                            "Add more brand language",
                            "Fix the operation, or narrow the sentence",
                            "Change the logo",
                            "Stop writing repairs down",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                "Repair the Brand in Practice",
                [
                    "The repair rule: when you will tell the customer, what you will redo, and by when.",
                    "The template for a hard reply.",
                    "One slip, if it happened: when you told the customer, and what you did.",
                    "The log entry: date, what they met, the repair, and whether they stayed.",
                    "Any break that has happened twice, and whether you will fix the operation or narrow the sentence.",
                    "Who else replies to customers, and whether they have the repair rule.",
                ],
            ),
        ),
        module(
            7,
            "A Small Consistency Check",
            "Reviewing the brand once a month without redesigning it.",
            [
                lesson(
                    "Check Five Things, Not Fifty",
                    "Using a short monthly review so consistency survives a busy month.",
                    """
## The five checks

Once a month, look at:

- The sentence, still used as the first line.
- The price and the offer, still in the same words.
- Reply time, against what you promised.
- One recent handover, against the template.
- One repair, if anything slipped.

If all five hold, stop. The brand does not need a project.

## Do the check on real examples

Look at a message you actually sent, not at the template alone. The
template can be perfect while the sent message drifts.

## Write pass or fix

Each check gets one word. A long critique becomes a redesign. The
point of the month is to catch drift early, while the fix is small.

## Put the date in the calendar

A check that depends on memory happens only when something has already
gone wrong. The calendar is part of the brand system.
""",
                ),
                lesson(
                    "Fix Drift Before It Becomes a New Style",
                    "Correcting small inconsistencies before they reset recognition.",
                    """
## Drift is gradual

A slightly different sentence, a reply that skips the date, a handover
missing one line. None of these feels like a rebrand. Together they
undo the repetition Module 3 required.

## Correct back to the standard

The fix is to return to the sentence and the template, not to invent a
third version. Novelty is not the cure for drift.

## Tell anyone who helps

If a helper wrote the drifting message, send them the standard. Do not
quietly rewrite their work and leave the cause in place.

## Do not announce a correction as a new identity

Customers do not need a story about your internal check. They need the
next message to match the promise. Save announcements for a real
change in the business.
""",
                ),
                lesson(
                    "Know When Not to Rebrand",
                    "Refusing a redesign that is really boredom or imitation.",
                    """
## Module 3 named the real reasons

A pivot, a legal conflict, a real change in price level, or an identity
that now misleads the customer. Boredom, a competitor's new look, and
a slow month are not on that list.

## Ask what the customer would gain

If the customer would not notice, or would only be confused, do not
change. Recognition is an asset. Spending it needs a reason.

## A refresh is still a change

Calling it a refresh does not reduce the cost. Old files, old messages,
and the customer's memory all have to catch up. If the gain is small,
keep the current identity.

## Write the refusal

If you decide not to rebrand, write the date and the reason. The note
helps when the urge returns next month.
""",
                ),
            ],
            quiz(
                7,
                "Consistency Check",
                "Four questions on the monthly brand check, correcting drift, and refusing an unnecessary rebrand.",
                [
                    question(
                        "What should the monthly check look at?",
                        [
                            "Fifty design details",
                            "The sentence, the offer, reply time, a handover, and a repair if one happened",
                            "Only the logo file",
                            "A competitor's latest look",
                        ],
                        1,
                    ),
                    question(
                        "Why check a message you actually sent?",
                        [
                            "Templates can be perfect while the sent message drifts",
                            "Sent messages should be deleted",
                            "Customers never read messages",
                            "The template is not part of the brand",
                        ],
                        0,
                    ),
                    question(
                        "What is the fix for drift?",
                        [
                            "Invent a third version",
                            "Return to the sentence and the template",
                            "Announce a new identity",
                            "Change the colours",
                        ],
                        1,
                    ),
                    question(
                        "Which reason is not enough to rebrand?",
                        [
                            "A legal conflict",
                            "Boredom, or a competitor's new look",
                            "A pivot that the old identity no longer fits",
                            "A real change in price level",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                "Run the Consistency Check",
                [
                    "The five checks, each marked pass or fix, using real examples.",
                    "Any drift found, and the correction back to the standard.",
                    "Who was told, if someone else sent the drifting message.",
                    "The calendar date of the next check.",
                    "Any urge to rebrand, and the written decision to keep the identity or the real reason to change it.",
                ],
            ),
        ),
        module(
            8,
            "A Brand That Can Last",
            "Keeping the identity steady while the business learns, and changing it only with the business.",
            [
                lesson(
                    "Let the Offer Improve Without Renaming Everything",
                    "Separating a better delivery from a new identity.",
                    """
## Improvement is not a rebrand

You can deliver faster, explain the price more clearly, or narrow the
customer, and still keep the name, the sentence, and the look. Most
improvements should be invisible as brand changes. The customer
experiences a better result, not a new costume.

## Update the sentence only if it became untrue

If the customer or the result has really changed, update the sentence.
If only the quality of delivery improved, keep the sentence and let
the delivery prove it.

## Keep old promises readable

Customers who bought under the previous description should still
recognise you. A sudden new name makes a small business look unstable,
which is the opposite of what a brand is for.

## Write what stayed the same

After an improvement, note what you deliberately did not change. That
note protects the asset Module 3 described.
""",
                ),
                lesson(
                    "Change the Brand With the Business",
                    "Making a real identity change only when the old one would mislead.",
                    """
## The test

Change the brand when keeping it would make a reasonable customer
expect the wrong thing: the wrong customer, the wrong price level, or
the wrong kind of work.

## Change the smallest set

If the sentence is wrong and the name still fits, change the sentence.
If the name itself misleads, that is a larger change, and Module 2's
naming tests apply again. Do not change the name to solve a sentence
problem.

## Tell current customers first

They already expect something. A direct note, before a public change,
keeps the relationship ahead of the announcement.

## Give the change a month

Use the new sentence everywhere for a month before judging it. A change
reversed after a week never had the repetition it needed.
""",
                ),
                lesson(
                    "The Brand After This Course",
                    "Leaving with a practice: one sentence, matching touchpoints, and a monthly check.",
                    """
## The practice

Keep one sentence. Make the ordinary touchpoints match it. Repair
slips in plain words. Check five things once a month. Rebrand only
when the old identity would mislead.

## Behaviour remains the larger part

Module 1 said most of a brand is behaviour. That is still true at the
end. A course about identity fails if the replies, the dates, and the
repairs do not match the words.

## What to ignore

Ignore the urge to look like a larger company. A small business is
recognised by consistency and by keeping promises, not by resembling
a brand with a larger budget.

## The next customer is the test

When the next customer can repeat what you do, meets the same promise
in the handover, and gets a plain repair if something slips, the brand
is doing its job.
""",
                ),
            ],
            quiz(
                8,
                "A Lasting Brand",
                "Four questions on improving without rebranding, changing identity only when needed, and the practice that keeps a brand.",
                [
                    question(
                        "When should a better delivery leave the sentence unchanged?",
                        [
                            "Never, because every improvement needs a new name",
                            "When the customer and the result are still the same",
                            "Only if the logo is expensive",
                            "When a competitor rebrands",
                        ],
                        1,
                    ),
                    question(
                        "What is the test for a real brand change?",
                        [
                            "The founder is bored",
                            "Keeping the old identity would make a customer expect the wrong thing",
                            "A slow month",
                            "A new colour is available",
                        ],
                        1,
                    ),
                    question(
                        "Who should hear about a real identity change first?",
                        [
                            "Current customers, directly",
                            "Competitors",
                            "Nobody, until the public announcement",
                            "Only new followers",
                        ],
                        0,
                    ),
                    question(
                        "What is still the larger part of a brand at the end of the course?",
                        [
                            "The logo",
                            "Behaviour: replies, dates, and repairs",
                            "Resembling a larger company",
                            "Changing the sentence often",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                "Keep the Brand Steady",
                [
                    "One recent improvement, and what you deliberately did not change.",
                    "Whether the sentence is still true.",
                    "If a change is needed, the smallest set: sentence only, or name as well, and why.",
                    "The note sent to current customers before any public change, if a change happened.",
                    "The practice written down: sentence, touchpoints, repairs, monthly check.",
                    "Evidence from one customer who could repeat what you do.",
                ],
            ),
        ),
    ],
    "ENT-202": [
        module(
            4,
            "Thirty Seconds First",
            "Building the short version of the story before any longer telling.",
            [
                lesson(
                    "Write the Short Version Before You Speak",
                    "Preparing a thirty-second story so the long one has somewhere to stop.",
                    """
## Length is the usual failure

Module 2 said stories fail by being too long. The fix is to write the
thirty-second version first. If you cannot, you do not yet know what
the story is for.

## What thirty seconds holds

- Who the customer was.
- The problem, in their situation.
- What changed.
- The result they can recognise.

Your own history gets one sentence at most, unless the listener asked
for the origin.

## Say it aloud and time it

Reading silently hides length. Say it, and stop at thirty seconds.
Cut until it fits. The cut version is the story. The longer version is
optional, and only if they ask.

## Keep it on a card

Write the four parts where you can see them before a conversation.
A story you have to invent each time grows longer every time.
""",
                ),
                lesson(
                    "Stop When the Point Has Landed",
                    "Ending the story instead of adding background the listener did not ask for.",
                    """
## The landing is the result

Once the listener knows what changed for the customer, the story has
done its job. Extra background about how hard you worked belongs to a
different conversation, if it belongs anywhere.

## Watch for the second ending

Founders often finish, then add "and another thing". The second ending
weakens the first. Stop, and let them speak.

## If they want more, they will ask

A question is permission to continue. Silence after the result is not
a failure. It is the listener deciding what to ask.

## Practise the stop

Tell the short version to someone and stop on purpose. Notice the urge
to fill the quiet. That urge is what makes stories too long.
""",
                ),
                lesson(
                    "Use the Short Story in the Real Place",
                    "Putting the thirty-second version where a customer actually hears it.",
                    """
## Choose one place

Use the short story in the first sales conversation, or in the opening
of a message, not in every channel at once. Module 2 of ENT-203 warned
against spreading effort across every platform. The same applies here.

## Match the place

In conversation, say it. In a message, write the same four parts in
the same order. Do not write a longer version just because writing
feels safer.

## Ask what they heard

Afterward, ask the listener to say the story back in one sentence. If
they cannot, the story was still too long or still about you.

## Rewrite from their sentence

Their sentence shows what landed. Keep that, and cut what they did
not repeat.
""",
                ),
            ],
            quiz(
                4,
                "The Short Story",
                "Four questions on the thirty-second story, stopping, and checking what the listener heard.",
                [
                    question(
                        "What should you write first?",
                        [
                            "The full origin, with every difficulty",
                            "The thirty-second version",
                            "A slogan",
                            "A list of features",
                        ],
                        1,
                    ),
                    question(
                        "What does thirty seconds need to hold?",
                        [
                            "The customer's situation, the problem, the change, and the result",
                            "Your entire history",
                            "Every service you offer",
                            "A comparison with every competitor",
                        ],
                        0,
                    ),
                    question(
                        "What should you do after the result has been said?",
                        [
                            "Add another ending",
                            "Stop, and let the listener speak",
                            "Repeat the story",
                            "Apologise for being brief",
                        ],
                        1,
                    ),
                    question(
                        "How do you know the story landed?",
                        [
                            "You enjoyed telling it",
                            "The listener can say it back in one sentence",
                            "It lasted three minutes",
                            "You mentioned every difficulty",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                "Tell the Thirty-Second Story",
                [
                    "The thirty-second story: customer, problem, change, and result.",
                    "The timed reading, and what you cut to make it fit.",
                    "Where you used it: a conversation or a message.",
                    "The one sentence the listener said back.",
                    "The rewrite based on what they repeated.",
                ],
            ),
        ),
        module(
            5,
            "Proof Inside the Story",
            "Keeping the story honest by attaching a result the listener can check.",
            [
                lesson(
                    "A Story Without a Checkable Result Is a Claim",
                    "Adding the detail that lets a listener test what you said.",
                    """
## Claims travel badly

Module 1 said a story is remembered. A remembered claim is still a
claim. ENT-107 asked for proof instead of claims. Put one piece of
proof inside the story.

## What counts as proof

- A result the customer can describe.
- A before and after they agreed you may repeat.
- A number you can show, with the date.

"Customers love it" is not proof. "She finished the first draft in
four days, and she said we may quote that" is closer.

## Ask permission

A customer story needs their agreement before you tell it to someone
else. Module 2 covered customer stories. Permission is part of honesty,
not an extra.

## One proof is enough

Several proofs make the short story long again. Choose the one that
matches the result you promised.
""",
                ),
                lesson(
                    "Do Not Round the Result Upward",
                    "Keeping numbers, time and difficulty as they were.",
                    """
## Module 3 named the drift

A number rounded upward, a timeline compressed, a customer made larger.
The proof is where that drift does the most damage, because the
listener may check.

## Use the real figure

If three customers paid, say three. If the work took two weeks, say
two weeks. A smaller true result is more useful than a larger one you
would have to defend.

## Include the limit

If the result happened for one kind of customer and not another, say
so. A limit makes the story more believable, and it stops the wrong
customer buying.

## If you cannot show it, do not say it

A proof you cannot produce when asked should stay out of the story.
Confidence is not a substitute for the record.
""",
                ),
                lesson(
                    "Let the Customer Confirm It",
                    "Checking the story with the person it is about before it is reused.",
                    """
## Read it back

Show the customer the sentences you intend to use. Ask whether the
result, the time, and the difficulty are right. Change anything they
correct.

## Their correction is the story

If they say the result was smaller, the smaller result is the true
one. Thank them. A corrected story is stronger than a flattering one.

## Keep the approved version

Save the version they agreed. Do not drift back to the earlier wording
the next time you tell it.

## Retire a story that is no longer true

If the offer has changed and the old result no longer describes what
you sell, stop using it. An old proof for a new offer misleads.
""",
                ),
            ],
            quiz(
                5,
                "Proof in the Story",
                "Four questions on checkable results, honest numbers, and customer permission.",
                [
                    question(
                        "What turns a customer story from a claim into proof?",
                        [
                            "A more emotional telling",
                            "A result the listener can check, used with the customer's permission",
                            "A longer origin story",
                            "A competitor's slogan",
                        ],
                        1,
                    ),
                    question(
                        "What should you do if three customers paid?",
                        [
                            "Say many customers paid",
                            "Say three",
                            "Say the number is confidential and imply it is large",
                            "Round it to ten",
                        ],
                        1,
                    ),
                    question(
                        "Why include a limit in the story?",
                        [
                            "Limits make the story less believable",
                            "A limit stops the wrong customer buying and makes the story more believable",
                            "Listeners prefer vague results",
                            "Limits replace the need for permission",
                        ],
                        1,
                    ),
                    question(
                        "What should you do if the customer corrects the result?",
                        [
                            "Keep the more impressive version",
                            "Use the corrected version",
                            "Stop telling any customer stories",
                            "Ask a different customer to approve the old version",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                "Put Proof in the Story",
                [
                    "The story with one checkable result.",
                    "The customer's permission to repeat it, or a note that you will not use their story.",
                    "The real figure, date, or time, without rounding upward.",
                    "The limit: who the result was for, and who it was not for.",
                    "The customer's correction, if they made one.",
                    "The approved version you will keep using.",
                ],
            ),
        ),
        module(
            6,
            "The Same Facts, a Different Listener",
            "Changing which part of the story comes first without changing what happened.",
            [
                lesson(
                    "Lead With What This Listener Needs",
                    "Opening on the part that helps this person decide.",
                    """
## The facts stay still

Module 2 said one story can have several versions, and the facts stay
fixed. This module practises that. A customer hears the problem and
the result first. A partner may need the delivery and the dates first.
An investor, if you are speaking to one, needs the evidence and the
risk.

## Do not invent a new result for a new listener

Changing the opening is adaptation. Changing the result is
embellishment, which Module 3 already ruled out.

## Write three openings

For the same story, write the first sentence for a customer, for a
helper, and for someone deciding whether to refer you. The rest of the
facts stay the same.

## Use only the opening that fits

Do not tell all three. Choose the listener in front of you.
""",
                ),
                lesson(
                    "Leave Out What This Listener Cannot Use",
                    "Cutting detail that belongs to a different decision.",
                    """
## Detail can be true and still wrong here

A customer does not need the history of your tools. A helper does not
need the emotional origin. Including everything makes the story long
and hides the part they need.

## Ask what decision they are making

If they are deciding whether to buy, they need the result and the
limit. If they are deciding whether to help deliver, they need the
steps and the dates. Cut to that decision.

## Keep a private full version

You may keep a longer note for yourself. The telling stays short.
The note is not the script.

## If they ask, add one layer

Answer the question with one more fact, then stop. Do not treat a
question as a request for the whole history.
""",
                ),
                lesson(
                    "Check That the Facts Survived the Retelling",
                    "Making sure adaptation did not quietly change the story.",
                    """
## Compare the versions

Put the customer version and the helper version side by side. Underline
any fact that appears in one and not the other. A missing fact is fine.
A changed fact is not.

## Numbers are the usual leak

A date, a price, or a count is easy to soften for one listener. Check
those first.

## Ask someone who knows the case

If a customer or a helper knows what happened, ask whether your
shorter version is still true. Their yes is the check.

## Correct once, then reuse

If a fact drifted, fix every version. Do not leave the better-sounding
version in circulation.
""",
                ),
            ],
            quiz(
                6,
                "Different Listeners",
                "Four questions on adapting the opening without changing the facts.",
                [
                    question(
                        "What may change when the listener changes?",
                        [
                            "The result, if a better result would help",
                            "Which part of the story comes first",
                            "The customer's permission",
                            "The date, if the real date sounds slow",
                        ],
                        1,
                    ),
                    question(
                        "What should a customer version lead with?",
                        [
                            "The history of your tools",
                            "The problem and the result",
                            "Your full origin",
                            "Every fact you know",
                        ],
                        1,
                    ),
                    question(
                        "What is wrong with a changed fact in one version?",
                        [
                            "Nothing, if that listener prefers it",
                            "Adaptation may change the opening, not what happened",
                            "Only numbers are allowed to change",
                            "Facts should change to keep the story short",
                        ],
                        1,
                    ),
                    question(
                        "What should you do if someone asks a question?",
                        [
                            "Tell the whole history",
                            "Add one more fact, then stop",
                            "Repeat the opening",
                            "Change the result to fit the question",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                "Adapt the Story Honestly",
                [
                    "Three openings for the same story: customer, helper, and referrer.",
                    "The facts that stayed the same in every version.",
                    "What you left out for each listener, and why.",
                    "A side-by-side check that no fact changed.",
                    "Any number or date you checked first.",
                    "The correction, if a fact had drifted.",
                ],
            ),
        ),
        module(
            7,
            "A Story Someone Else Can Retell",
            "Making the story simple enough that a customer can pass it on accurately.",
            [
                lesson(
                    "Retelling Is How a Small Story Travels",
                    "Designing the story for the person who was not in the room.",
                    """
## Most listeners will retell it badly

Module 1 said a story can be repeated to someone else, and that is how
a small business grows. Repetition only helps if the second telling is
still true.

## Use words a stranger can keep

Avoid private nicknames, internal jokes, and steps only you
understand. The reteller was not there. Give them the customer, the
problem, and the result in ordinary words.

## Leave a handle

A handle is the short phrase they can remember: the kind of customer,
and the result. "The Grade 9 student who finished the draft in four
days" is a handle. A paragraph is not.

## Test with a retelling

Ask someone to tell the story to a third person while you listen. The
errors in that retelling show what was unclear.
""",
                ),
                lesson(
                    "Correct the Retelling Without Embarrassing Anyone",
                    "Fixing the story at the source so the next retelling is cleaner.",
                    """
## The error is information

If they drop the limit, or enlarge the result, the story invited that
error. Do not blame the reteller. Shorten the handle and put the limit
back in.

## Give them the corrected sentence

Send or say the clean version once. Ask them to use that if the
subject comes up again. People prefer a sentence they can remember to
a correction that feels like a scolding.

## Do not add drama to make it travel

A more dramatic version travels faster and arrives false. Module 3
covered that pressure. A story that needs drama to be repeated is the
wrong story.

## Thank the reteller

They did you a favour by trying. The relationship matters more than a
perfect second telling.
""",
                ),
                lesson(
                    "Keep a Card for the People Who Refer You",
                    "Giving referrers the short true version they can use.",
                    """
## Referrers need less, not more

Someone referring you needs the handle, who it is for, and how to
reach you. They do not need the full case.

## Write it on one card

Four lines. The handle. Who it is for. The result, with its limit.
How to make contact. Give the card to anyone who offers to mention
you.

## Update the card when the story changes

If the offer changes, replace the card. An old card keeps an old
promise alive.

## Count useful retellings

A useful retelling brings a person who understood the offer. Count
those, not the number of times your name was mentioned.
""",
                ),
            ],
            quiz(
                7,
                "Retelling",
                "Four questions on making a story easy to repeat accurately.",
                [
                    question(
                        "Why must a story be easy to retell?",
                        [
                            "Most growth from a story happens when someone else repeats it",
                            "Long stories are illegal",
                            "Customers dislike hearing the founder speak",
                            "Retelling replaces the need for proof",
                        ],
                        0,
                    ),
                    question(
                        "What is a handle?",
                        [
                            "A private joke",
                            "A short phrase with the kind of customer and the result",
                            "The founder's full history",
                            "A dramatic exaggeration",
                        ],
                        1,
                    ),
                    question(
                        "If a reteller enlarges the result, what should you do?",
                        [
                            "Blame them",
                            "Shorten the handle, restore the limit, and give them the clean sentence",
                            "Add more drama so the next telling is louder",
                            "Stop letting anyone mention the business",
                        ],
                        1,
                    ),
                    question(
                        "What does a referrer need?",
                        [
                            "The full case",
                            "The handle, who it is for, the result with its limit, and how to make contact",
                            "A new story each time",
                            "Permission to change the result",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                "Make the Story Retellable",
                [
                    "The handle: the kind of customer and the result, in ordinary words.",
                    "A retelling you listened to, and the errors in it.",
                    "The corrected sentence you gave the reteller.",
                    "The four-line card for anyone who refers you.",
                    "Whether the card matches the current offer.",
                    "Any useful retelling that brought a person who understood the offer.",
                ],
            ),
        ),
        module(
            8,
            "The Story After the Work Has Changed",
            "Updating the story as new proof arrives, without rewriting what happened.",
            [
                lesson(
                    "The Origin Stays, the Proof Moves On",
                    "Keeping the reason the work started while replacing old results.",
                    """
## Module 3 already set the rule

The origin stays fixed. New customer stories replace old ones. The
problem becomes more precise. A story unchanged for years is usually
a story nobody has checked.

## What you may update

- The customer example.
- The result, if a newer true result is clearer.
- The limit, if you now know it better.

## What you may not update

- The origin, to make it neater.
- A past result, to match the current offer.
- A difficulty, to make the path look smoother.

## Date the current story

Write the date beside the version you are using. An undated story is
how an old result stays in circulation after it has stopped being the
best proof.
""",
                ),
                lesson(
                    "Retire a Story That No Longer Fits",
                    "Stopping a true old story when it now points customers at the wrong offer.",
                    """
## True is not the same as current

An old result can be completely true and still mislead, if you no
longer sell that offer. Retire it. Honesty includes not using a true
story in a place where it implies the wrong thing.

## Tell regular listeners

If someone has been referring you with the old card, give them the
new one and say the old offer has ended. Otherwise they will keep
doing you a favour that confuses people.

## Keep the old story in the record

Retire it from use. Do not delete the fact that it happened. The
record is how you avoid rewriting history later.

## Choose the replacement before you retire

Do not leave a hole. Put the new proof in place, then stop the old
telling.
""",
                ),
                lesson(
                    "A Monthly Story Check",
                    "Reviewing the story the way the brand check reviews the sentence.",
                    """
## Four questions

Once a month:

- Is the short version still under thirty seconds?
- Is the proof still true, permitted, and current?
- Can someone retell the handle accurately?
- Does the story still describe what you sell?

## Fix one failure

If one answer is no, fix that one. Do not rewrite the whole story
because one part slipped.

## The course in one line

Tell a short, true story, with the customer as the hero, proof they
allowed, and a version someone else can repeat. Update the proof.
Leave the facts alone.

## Then go back to the work

A story describes the work. It does not replace delivery. After the
monthly check, the next task is the customer in front of you.
""",
                ),
            ],
            quiz(
                8,
                "Updating the Story",
                "Four questions on keeping the origin fixed, retiring an old story, and the monthly check.",
                [
                    question(
                        "What may be updated as the work changes?",
                        [
                            "The origin, to make it neater",
                            "The customer example and the current proof",
                            "A past result, to match the new offer",
                            "A difficulty, to smooth the path",
                        ],
                        1,
                    ),
                    question(
                        "When should a true old story be retired from use?",
                        [
                            "Whenever you are tired of telling it",
                            "When you no longer sell that offer, so the story would mislead",
                            "When a competitor tells a better story",
                            "Never, if it is true",
                        ],
                        1,
                    ),
                    question(
                        "What should you do with the old story after retiring it from use?",
                        [
                            "Delete every record that it happened",
                            "Keep it in the record, and stop telling it",
                            "Rewrite it to fit the new offer",
                            "Let referrers keep using the old card",
                        ],
                        1,
                    ),
                    question(
                        "What does the monthly check ask?",
                        [
                            "Whether the story is more dramatic than last month",
                            "Whether it is still short, true, permitted, retellable, and current",
                            "Whether a competitor has copied it",
                            "Whether the origin can be improved",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                "Update the Story Honestly",
                [
                    "The current story, with the date.",
                    "What stayed fixed, including the origin.",
                    "Any proof you replaced, and why the new proof is current.",
                    "Any old story retired from use, and the record that it happened.",
                    "The new card given to anyone who was referring you.",
                    "The monthly check: short, true, permitted, retellable, and current.",
                ],
            ),
        ),
    ],
    "ENT-203": [
        module(
            4,
            "One Platform, One Job",
            "Giving the chosen platform a single job, so posting has a purpose.",
            [
                lesson(
                    "Name the Job Before the Next Post",
                    "Deciding whether the platform is for being found, for proof, or for replies.",
                    """
## Module 1 chose the platform

You already decided whether social media is worth the time, and which
one platform fits the customer. This lesson gives that platform one
job. A platform asked to do every job does none of them well.

## Three possible jobs

- **Being found** by people who do not yet know you.
- **Showing proof** to people who already heard of you.
- **Answering** people who have a question.

Pick one as the main job for this season. The others can happen, but
the weekly work is judged by the main job.

## Write the job in one line

"This platform is where a parent who needs Grade 9 maths help can see
that we reply and explain clearly." If the line does not name the
customer, the job is still vague.

## Judge posts against the job

Before posting, ask whether this post serves the job. If it only
serves the wish to be seen, leave it in the draft folder.
""",
                ),
                lesson(
                    "Match the Post to the Job",
                    "Choosing the kind of post that does the job, instead of copying what is popular.",
                    """
## Popular is not the same as useful

A format that works for a large entertainment account may do nothing
for the job you named. Module 1 said a post should give something
back. The job decides what that something is.

## If the job is being found

Answer a question the customer already asks. Use the words they use.
A clever post in your own jargon is harder to find.

## If the job is proof

Show a result, a step of the work, or a before and after you have
permission to show. ENT-202 covers that permission. Proof without
permission is not available, however well it would perform.

## If the job is answering

The post can be short. The work is the reply. A platform used for
answering fails when posts are frequent and replies are late.
""",
                ),
                lesson(
                    "Ignore a Second Platform for Now",
                    "Keeping the season on one platform even when another looks lively.",
                    """
## The lively platform is a distraction

Another platform will always look as if everyone is there. Module 1
said one platform, done properly, for a year. A second platform splits
the hour and resets the habit.

## Write the refusal

"We are not opening a second platform this season." Put it where you
plan the week. The refusal is what protects the first platform when
someone suggests otherwise.

## Revisit only at the season review

If the first platform has done its job for the season, you may
consider a second. Not before. A quiet month is not evidence that the
platform was wrong. It may be evidence that the posts did not match
the job.

## Move the hour, do not add an hour

If you ever add a platform, take the hour from the first one or from
somewhere else in the week. Do not fund it with the finish time from
ENT-112.
""",
                ),
            ],
            quiz(
                4,
                "One Job",
                "Four questions on giving one platform a single job and refusing a second platform.",
                [
                    question(
                        "What should be decided before the next post?",
                        [
                            "The main job of the platform this season",
                            "A presence on every platform",
                            "The most popular format in general",
                            "A daily posting target with no customer named",
                        ],
                        0,
                    ),
                    question(
                        "If the job is proof, what should the post show?",
                        [
                            "A result or step you have permission to show",
                            "A competitor's work",
                            "A slogan with no example",
                            "A private customer detail without permission",
                        ],
                        0,
                    ),
                    question(
                        "When may a second platform be considered?",
                        [
                            "Whenever another platform looks lively",
                            "At the season review, if the first platform has done its job",
                            "After one quiet week",
                            "Immediately, so no audience is missed",
                        ],
                        1,
                    ),
                    question(
                        "How should a second platform be funded if it is ever added?",
                        [
                            "By working past the finish time",
                            "By taking the hour from existing work, not by adding unpaid hours",
                            "By posting the same thing everywhere without replies",
                            "By dropping customer replies",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                "Give the Platform One Job",
                [
                    "The platform, and its one job this season, naming the customer.",
                    "Three recent or planned posts, each marked as serving that job or not.",
                    "One post you left unposted because it did not serve the job.",
                    "The written refusal of a second platform for this season.",
                    "The date of the season review.",
                ],
            ),
        ),
        module(
            5,
            "A Week You Can Repeat",
            "Building a posting week that survives ordinary busyness.",
            [
                lesson(
                    "Plan Four Posts, Not Fourteen",
                    "Choosing a frequency you can keep when the week is full.",
                    """
## Frequency fails quietly

Module 2 said posting fails from lack of a system, not lack of ideas.
The common system failure is a frequency that only works in a quiet
week. Choose a number you can keep in a full week.

For most small businesses, two to four posts a week is enough. More
than that usually steals the reply time the platform needs.

## Write the four slots

Pick the days. Put them in the calendar. A post with no day is a
hope.

## Batch once

Prepare the week's posts in one sitting, as Module 2 described. A
batch made on a calm day is what lets a busy day still publish.

## If you miss a slot, do not double the next day

Catching up by posting twice as much produces a burst, then silence.
Publish the next planned post on its own day. The rhythm matters more
than the missed slot.
""",
                ),
                lesson(
                    "Keep a Small Store of Useful Posts",
                    "Saving answers you have already given, so the week does not start from nothing.",
                    """
## Start from questions

Module 1 said to post what customers ask. Keep a list of those
questions. Each question can become a post when its week comes.

## Save the answer you already wrote

If you explained something twice in messages, that explanation is a
draft. Remove anything private, and keep it. The store is made of
real answers, not of invented topics.

## Ten drafts is enough

A store of ten is a cushion. A store of a hundred becomes another
project. When the store drops below three, add more in the next batch
sitting.

## Do not post a draft you no longer believe

If the offer changed, delete the draft. An old answer can mislead as
easily as an old story (ENT-202).
""",
                ),
                lesson(
                    "Review the Week in Fifteen Minutes",
                    "Checking whether the planned posts went out and the replies happened.",
                    """
## Two questions

Did the planned posts go out? Did questions get a reply within the
time you promised? Those two answers are the week.

## Do not review likes in this sitting

Likes belong to the monthly measure, if they belong anywhere. Module 3
already said they are a poor guide. The weekly review is about the
habit.

## Write the miss

If a post or a reply was missed, write why. The reason is usually a
missing batch, or a day that had no slot. Fix that cause next week.

## Keep the review short

Fifteen minutes. A longer review becomes content about content, and
the customer work waits.
""",
                ),
            ],
            quiz(
                5,
                "A Repeatable Week",
                "Four questions on posting frequency, a small draft store, and the weekly review.",
                [
                    question(
                        "What frequency should a small business choose?",
                        [
                            "As many posts as a large account publishes",
                            "A number that can be kept in a full week, often two to four",
                            "Fourteen posts, to catch up later",
                            "None, once a calendar exists",
                        ],
                        1,
                    ),
                    question(
                        "What should you do if a slot is missed?",
                        [
                            "Post twice as much the next day",
                            "Publish the next planned post on its own day",
                            "Abandon the platform",
                            "Open a second platform",
                        ],
                        1,
                    ),
                    question(
                        "Where should draft posts come from?",
                        [
                            "Questions customers have actually asked",
                            "Whatever is popular that morning",
                            "A competitor's captions",
                            "Private details from customer messages",
                        ],
                        0,
                    ),
                    question(
                        "What does the weekly review check?",
                        [
                            "Likes and follower counts",
                            "Whether planned posts went out and questions were answered",
                            "Whether a second platform was opened",
                            "Whether the logo changed",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                "Run One Repeatable Week",
                [
                    "The number of posts you can keep in a full week, and the days.",
                    "The batch sitting, with the posts prepared.",
                    "The store of customer questions, with private details removed.",
                    "The weekly review: posts published, and replies made on time.",
                    "Any miss, its cause, and the fix for next week.",
                ],
            ),
        ),
        module(
            6,
            "Replies Are Part of the Work",
            "Treating comments and messages as customer work, not as an optional extra.",
            [
                lesson(
                    "A Post Without a Reply Path Is Incomplete",
                    "Deciding how a question will be answered before the post goes out.",
                    """
## People answer posts

If a post invites a question, someone has to answer it. Module 2 said
broadcasting does not work. The reply is where a stranger becomes a
conversation.

## Set the reply hours

Say when you answer. The hours should match the boundary from ENT-112.
A platform does not get your evening just because a comment arrived.

## Answer in public when the question is general

A general question, answered clearly, helps the next reader. A private
detail belongs in a private message. Do not discuss a customer's
personal situation in a public reply.

## If you cannot answer, say when you will

Silence looks like neglect. A short "I will answer this tomorrow
morning" keeps the promise without breaking the finish time.
""",
                ),
                lesson(
                    "Move a Real Enquiry Off the Platform",
                    "Taking a buying conversation to a channel you control.",
                    """
## The platform can disappear

Module 3 covered platform risk. A conversation that might become a
sale should not live only inside a platform message. Ask for an email
or another contact the customer agrees to.

## Do not pressure

Offer the move. If they prefer to stay on the platform for now, answer
there. Pushing too hard loses the conversation.

## Write the enquiry down

Once they share a contact, record the name, the question, and the date.
A platform inbox is a poor memory, and it is not fully yours.

## Continue the same promise

The reply hours, the price, and the offer stay the same off the
platform. The channel changes. The promise does not.
""",
                ),
                lesson(
                    "End a Conversation That Is Not Going Anywhere",
                    "Closing politely when a thread is using time and going nowhere.",
                    """
## Not every thread deserves the afternoon

Some comments are arguments, jokes, or requests you do not offer.
Answer once if a real question is in there. Then stop.

## A closing sentence

"I do not offer that, and I hope you find the right help." Then leave
the thread. Re-entering to win the point spends the hour the job
needed.

## Abuse is not engagement

If a message is abusive, do not debate it. Use the platform's tools,
and do not reward it with a long reply. Your customers learn from how
you handle that too.

## Count reply time

Once a week, note how long replies took. If replies are crowding out
delivery, the platform job is too large for the hours. Reduce posts
before you extend the day.
""",
                ),
            ],
            quiz(
                6,
                "Replies",
                "Four questions on reply hours, moving an enquiry, and closing a thread.",
                [
                    question(
                        "What should be decided before a post that invites questions?",
                        [
                            "How and when the question will be answered",
                            "How to stay online all evening",
                            "How to discuss private details in public",
                            "How to ignore every comment",
                        ],
                        0,
                    ),
                    question(
                        "Why move a buying conversation to a contact you control?",
                        [
                            "Platforms can change reach or remove access",
                            "Platform messages are always rude",
                            "Email is required before any reply",
                            "Customers dislike short answers",
                        ],
                        0,
                    ),
                    question(
                        "What should you do with a thread that is only an argument?",
                        [
                            "Keep replying until you win",
                            "Answer once if there is a real question, then stop",
                            "Post the argument publicly again",
                            "Extend your reply hours",
                        ],
                        1,
                    ),
                    question(
                        "If replies are crowding out delivery, what should you reduce first?",
                        [
                            "The finish time",
                            "The number of posts",
                            "The price",
                            "The promise to reply",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                "Handle the Replies",
                [
                    "The reply hours, written where you plan the week.",
                    "One general question answered in public, and one private matter moved to a private message.",
                    "One enquiry moved to a contact you control, with the record of name, question, and date.",
                    "One thread you closed, and the sentence you used.",
                    "The weekly note of how long replies took.",
                    "Any reduction in posts if replies crowded out delivery.",
                ],
            ),
        ),
        module(
            7,
            "The Posts You Do Not Make",
            "Leaving out posts that spend attention without serving the customer or the job.",
            [
                lesson(
                    "Attention Is Not the Job",
                    "Refusing posts whose only purpose is to be noticed.",
                    """
## Being noticed can still be empty

A post can travel and still fail the job you named in Module 4. If it
brings the wrong people, or no question you can answer, the attention
is a cost. It spends the hours and trains you to chase the next spike.

## Three posts to skip

- A reaction to a controversy that has nothing to do with the offer.
- A complaint about a customer, even a disguised one.
- A claim you cannot support with proof.

## Write why you skipped it

One line is enough. The line makes the refusal deliberate, so the next
tempting post meets a decision rather than a mood.

## Quiet is allowed

A day with no post is better than a post that breaks the brand or the
promise. Module 5's rhythm can survive a skipped day. It cannot
survive a post you have to apologise for.
""",
                ),
                lesson(
                    "Keep Customer Stories Inside Permission",
                    "Posting proof only when the customer agreed to that use.",
                    """
## Permission is specific

A customer who agreed to a private thank-you has not agreed to a
public post. Ask for the use you intend: the words, the image, and
the platform.

## Remove identifying detail if they prefer

Some customers will allow the result and not the name. Honour that.
A proof without a name is still proof.

## Do not post a complaint as content

Even if you were right, a public account of a customer's failure
teaches other customers that their difficulty may become a post.
Handle it privately.

## Keep the permission with the draft

When you save a proof post, save the permission beside it. If you
cannot find the permission, do not publish.
""",
                ),
                lesson(
                    "Do Not Let the Platform Set the Offer",
                    "Refusing to change the price or the promise because a post format demands it.",
                    """
## Formats tempt discounts

A platform may reward urgency, giveaways, or public prices that do
not match what you can deliver. The offer is decided by the business,
not by the format (ENT-207).

## If you cannot honour it, do not post it

A public promise is still a promise. If a giveaway would break the
week's capacity, skip it.

## Keep the price conversation accurate

If you mention a price, mention what it includes. A bare number that
later grows is the same broken expectation ENT-201 described.

## Review one refused post a month

Look back at a post you did not make. If the refusal still looks
right, the standard is holding. If you now think it should have gone
out, check it against the job, not against the attention it might
have earned.
""",
                ),
            ],
            quiz(
                7,
                "Posts Not Made",
                "Four questions on skipping empty posts, permission, and not letting the platform set the offer.",
                [
                    question(
                        "When should a post be skipped even if it might travel?",
                        [
                            "When it does not serve the job, or makes a claim you cannot support",
                            "When it answers a customer question",
                            "When it shows permitted proof",
                            "When it is part of the planned week",
                        ],
                        0,
                    ),
                    question(
                        "What does permission to post a customer story need to include?",
                        [
                            "Only a general feeling of goodwill",
                            "The use you intend: the words, the image, and the platform",
                            "A promise that the post will be popular",
                            "Nothing, if the result is true",
                        ],
                        1,
                    ),
                    question(
                        "What should you do if you cannot find the permission?",
                        [
                            "Publish anyway if the story is useful",
                            "Do not publish",
                            "Change the customer's name and publish",
                            "Post the complaint instead",
                        ],
                        1,
                    ),
                    question(
                        "Who decides the offer?",
                        [
                            "The platform format",
                            "The business, including what it can deliver",
                            "The loudest comment",
                            "A giveaway calendar",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                "Refuse the Wrong Posts",
                [
                    "One post you did not make, and the one-line reason.",
                    "A permission record for any customer proof you did post, or a note that you posted none.",
                    "Any identifying detail you removed at the customer's request.",
                    "One format or giveaway you refused because you could not honour it.",
                    "The monthly look back at a refused post, judged against the job.",
                ],
            ),
        ),
        module(
            8,
            "A Monthly Check of the Channel",
            "Deciding once a month whether the platform is still worth the hours.",
            [
                lesson(
                    "Count Enquiries, Not Applause",
                    "Using the numbers that connect the platform to the business.",
                    """
## Module 3 named the right numbers

Followers and likes are poor guides. Once a month, count:

- Enquiries that came from the platform.
- Enquiries that became conversations.
- Conversations that became sales.
- Hours spent, including replies.

## Read the hours beside the sales

If the platform produced no enquiry and took six hours, the channel is
not earning its place this month. That is a fact, not a mood.

## One month is not a verdict

A quiet month can happen. Write it down and look again next month.
Two or three quiet months, with the job still clearly defined, are a
reason to reduce the hours or stop.

## Keep the count on one page

The page is the monthly check. Do not replace it with a screenshot of
the platform's own dashboard.
""",
                ),
                lesson(
                    "Keep a Contact You Own",
                    "Making sure the platform is not the only way a customer can reach you.",
                    """
## Module 3's risk remains

A platform can reduce reach or remove an account. The monthly check
should ask whether any customer from this month can still be reached
if the platform disappeared tomorrow.

## The list is permissioned

Keep only contacts people agreed to give. An email taken without
agreement is not an asset. ENT-209 covers owning an audience properly.

## Offer the contact once

In a real conversation, offer the other way to reach you. Do not
demand it from every casual commenter.

## If nobody can be reached off the platform, fix that before posting more

More posts on a rented channel deepen the risk. A small permissioned
list is the repair.
""",
                ),
                lesson(
                    "Decide: Continue, Reduce, or Stop",
                    "Ending the month with a decision about the hours.",
                    """
## Three decisions

- **Continue**, if enquiries justify the hours.
- **Reduce**, if the platform helps a little and the hours are too
  high. Fewer posts, same reply standard.
- **Stop**, if months of honest counting show no business result.

Stopping is allowed. Module 1 said social media is not compulsory.

## Write the decision and the date

A decision with no date becomes a vague intention. Put the next check
on the calendar.

## Do not restart out of guilt

If you stopped, stay stopped until a customer reason appears. Restarting
because other people post is the fallacy this course opened by
rejecting.

## The customer still comes first

Whether the platform continues or not, the work remains the offer, the
reply, and the delivery. The channel is a tool. It is not the business.
""",
                ),
            ],
            quiz(
                8,
                "The Channel Check",
                "Four questions on monthly numbers, contacts you own, and deciding whether to continue.",
                [
                    question(
                        "Which count belongs in the monthly check?",
                        [
                            "Likes",
                            "Enquiries from the platform, and the hours spent",
                            "Follower milestones",
                            "The number of platforms opened",
                        ],
                        1,
                    ),
                    question(
                        "When is stopping a reasonable decision?",
                        [
                            "After one quiet day",
                            "After months of honest counting show no business result",
                            "Whenever a post gets few likes",
                            "Never, because every business must post",
                        ],
                        1,
                    ),
                    question(
                        "What should you keep so a customer can still be reached?",
                        [
                            "Only the platform inbox",
                            "A permissioned contact you control",
                            "A list of people who never agreed",
                            "A second platform opened in a hurry",
                        ],
                        1,
                    ),
                    question(
                        "What should you do after deciding to stop?",
                        [
                            "Restart because other people post",
                            "Stay stopped until a customer reason appears",
                            "Open two new platforms",
                            "Keep posting without counting",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                "Check the Channel",
                [
                    "The monthly page: enquiries, conversations, sales, and hours.",
                    "Whether any customer from the month can be reached off the platform.",
                    "The permissioned contacts added, if any.",
                    "The decision: continue, reduce, or stop.",
                    "The date of the next check.",
                    "If you stopped or reduced, the customer work that will receive the freed hours.",
                ],
            ),
        ),
    ],
    "ENT-204": [
        module(
            4,
            "One Piece, Used More Than Once",
            "Getting several uses from one substantial piece of content.",
            [
                lesson(
                    "Make the Substantial Piece First",
                    "Starting from one useful answer rather than from many thin posts.",
                    """
## The expensive part is the thinking

Module 2 said producing original material is the expensive part.
Start with one piece that answers a real customer question properly.
Thin pieces made in a hurry cost time and teach little.

## Choose a question you have answered twice

If you have explained it twice, you already know the shape of a useful
answer. Write that answer once, completely.

## Complete means usable

The piece should let a reader do the next step, or understand the
choice. A teaser that withholds the answer may attract a click and
still fail the customer.

## One format, as Module 1 required

Write the piece in the format you chose. Do not also film, record and
post it on the same day. The other uses come after the first piece
exists.
""",
                ),
                lesson(
                    "Cut the Piece Into Smaller Uses",
                    "Taking sections, answers and examples from the piece you already made.",
                    """
## Repurpose after, not instead

Once the substantial piece exists, lift smaller uses from it:

- A short answer to the same question.
- A checklist taken from the steps.
- A paragraph for an email, if you have permission to write to that
  list (ENT-209).

Each smaller use points back to the full piece for anyone who wants
the whole answer.

## Do not change the facts in the short version

A shorter cut may leave detail out. It may not change the advice.
If the short version would mislead without the missing detail, add
the missing sentence.

## Date the pieces

Write the date on the full piece and on the cuts. When the offer
changes, you can find every version that needs updating.

## Stop when the cuts are made

Repurposing is finished when the planned cuts exist. Improving the
same paragraph for a fourth channel is the tinkering ENT-104 warned
about.
""",
                ),
                lesson(
                    "Send the Cuts on a Schedule",
                    "Releasing the smaller uses over weeks, instead of all on one day.",
                    """
## One day cannot hold every use

If you publish the full piece and every cut on the same day, the
following weeks have nothing, and you start from nothing again.
Release one cut at a time.

## A simple order

Week 1, the full piece. The following weeks, one cut each. Then the
next substantial piece. The order can change. The point is a sequence,
not a pile.

## Keep a list of what has been released

Write the date each cut went out. Without the list, you will remake a
cut you already published, or forget one.

## The next substantial piece waits

Do not start the next full piece until the cuts from the current one
are scheduled. Otherwise you collect unfinished originals and never
distribute them.
""",
                ),
            ],
            quiz(
                4,
                "One Piece, Several Uses",
                "Four questions on making one substantial piece and releasing smaller uses over time.",
                [
                    question(
                        "What should you make first?",
                        [
                            "Many thin posts",
                            "One substantial answer to a question you have already explained twice",
                            "A teaser that withholds the answer",
                            "The same piece in every format on the same day",
                        ],
                        1,
                    ),
                    question(
                        "What may a shorter cut do?",
                        [
                            "Change the advice to fit the channel",
                            "Leave detail out, without changing the facts",
                            "Hide the limit of the offer",
                            "Use a customer's private details",
                        ],
                        1,
                    ),
                    question(
                        "Why release cuts over several weeks?",
                        [
                            "So the following weeks are not left empty",
                            "So the full piece stays hidden",
                            "So the facts can change each week",
                            "So you can skip the substantial piece",
                        ],
                        0,
                    ),
                    question(
                        "When should the next substantial piece start?",
                        [
                            "Before the current cuts are scheduled",
                            "After the cuts from the current piece are scheduled",
                            "Only after a year",
                            "Whenever a new tool appears",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                "Repurpose One Piece",
                [
                    "The customer question the substantial piece answers.",
                    "The full piece, in the one format you chose.",
                    "At least two cuts taken from it, with the facts unchanged.",
                    "The dates each cut will be released.",
                    "The list of what has gone out.",
                    "The date you will start the next substantial piece.",
                ],
            ),
        ),
        module(
            5,
            "The Question Already Asked",
            "Building content from questions customers have actually asked.",
            [
                lesson(
                    "Keep a Question List",
                    "Collecting the real questions from conversations, messages and support.",
                    """
## Module 1 named the sources

Sales conversations, things you have explained twice, support
questions, and common mistakes. This lesson turns that into a list
you keep.

## Write the question in their words

Do not tidy it into your jargon. Their words are what the next person
will search for or ask. "How long until I see a draft?" is better than
"delivery timeline optimisation".

## One list, not three notebooks

Put sales questions and support questions in the same list. Mark where
each came from. A scattered list does not get used on the day you sit
down to write.

## Add the date

A question from last year may no longer match the offer. The date
tells you whether to answer it or retire it.
""",
                ),
                lesson(
                    "Answer the Question They Asked",
                    "Writing the piece so the first lines answer, rather than circling.",
                    """
## Open with the answer

A reader arrived with a question. Give the answer in the first lines,
then explain. A long introduction spends the attention Module 1 said
you have to earn.

## Include the limit

If the answer is "it depends", say what it depends on. An answer that
pretends every case is the same will be wrong for someone, and they
will not trust the next piece.

## Use one example

One concrete example is enough. Several examples make the piece long
and hide the answer.

## End with the next step

Tell the reader what to do if the answer fits, and what to do if it
does not. The next step can be a conversation. It should not be a
demand.
""",
                ),
                lesson(
                    "Retire Questions the Offer No Longer Answers",
                    "Removing questions that belong to an old offer or an old customer.",
                    """
## An old question can still attract the wrong reader

If you no longer do the work, do not keep publishing the answer as if
you do. Update the piece to say you do not offer it, or retire it.

## Check the list each month

Read the open questions. Mark any that the current offer does not
answer. Those marks stop you writing a piece that creates enquiries
you must refuse.

## Refusing clearly is useful content

A short piece that says who the offer is not for saves both sides
time. ENT-205 calls this qualifying. Content can do part of that job
before the conversation.

## Keep the retired question in the record

Mark it retired. Do not delete it. The record shows what customers
used to ask, which may matter if the offer changes again.
""",
                ),
            ],
            quiz(
                5,
                "Customer Questions",
                "Four questions on collecting real questions, answering them directly, and retiring old ones.",
                [
                    question(
                        "Whose words should the question list use?",
                        [
                            "The customer's words",
                            "Internal jargon",
                            "A competitor's headings",
                            "Search phrases you have not heard from anyone",
                        ],
                        0,
                    ),
                    question(
                        "Where should the answer appear?",
                        [
                            "After a long introduction",
                            "In the first lines",
                            "Only in a private message",
                            "Only if the reader asks twice",
                        ],
                        1,
                    ),
                    question(
                        "What should an answer include when the result depends on the case?",
                        [
                            "A pretence that every case is the same",
                            "What it depends on",
                            "No limit, to avoid discouraging anyone",
                            "A different offer",
                        ],
                        1,
                    ),
                    question(
                        "What should you do with a question the current offer no longer answers?",
                        [
                            "Keep publishing it as if you still do the work",
                            "Retire it, or say clearly that you do not offer it",
                            "Delete the record that it was asked",
                            "Answer it with a vague maybe",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                "Answer a Real Question",
                [
                    "The question list, in customers' words, with dates and sources.",
                    "One piece that opens with the answer.",
                    "The limit, if the answer depends on the case.",
                    "The next step at the end of the piece.",
                    "Any question marked retired because the offer no longer answers it.",
                    "A short note on who the offer is not for, if that would save a refused enquiry.",
                ],
            ),
        ),
        module(
            6,
            "Send It Where People Already Are",
            "Distributing a piece on purpose, instead of publishing and waiting.",
            [
                lesson(
                    "Plan the Route Before You Publish",
                    "Choosing who should see the piece and how it will reach them.",
                    """
## Module 2 said publishing is not distribution

A new piece with no route reaches almost nobody. Before you publish,
write the route:

- Who should see it.
- Where those people already are.
- The day you will send it.
- The sentence you will use when you send it.

## Prefer places you can reach directly

A permissioned email list, a conversation already open, a partner who
serves the same customer. These beat waiting for a stranger to find a
new page.

## One route is enough at first

Send it through the route most likely to reach the customer. Adding
four routes on the first day scatters the hour.

## If there is no route, build the list before the next piece

A piece with no way to reach anyone is a draft. The next hour goes to
the list, not to a second piece.
""",
                ),
                lesson(
                    "Ask for a Specific Share",
                    "Inviting a reader to pass the piece to one person who has the same question.",
                    """
## A vague request is ignored

"Please share" asks for a public performance. "If someone you know is
stuck on this same question, you can send them this" asks for a
specific favour. The second is easier to do.

## Make the piece safe to forward

No private detail. No joke that only a customer of yours understands.
A forwarded piece is read by a stranger.

## Thank the person who sends it on

A short thanks keeps the route open. Do not ask them to become a
salesperson. One forward is enough.

## Record where readers came from

Ask new readers how they found the piece. Their answer tells you which
route to use next time. Guessing is slower.
""",
                ),
                lesson(
                    "Follow Up Once",
                    "Sending one reminder to people who asked for the piece, then stopping.",
                    """
## One follow-up

If someone asked to receive the piece and did not open the
conversation, one follow-up after a few days is reasonable. A third
message is pressure.

## The follow-up is short

"Here is the piece again, in case it was buried. If the question has
changed, tell me and I will not send more." That sentence respects a
no.

## Stop when they do not reply

No reply after the follow-up means stop. Content is not a reason to
chase someone who has gone quiet.

## Write the stop on the list

Mark the date of the follow-up and the stop. The mark prevents a
well-meaning second chase next week.
""",
                ),
            ],
            quiz(
                6,
                "Distribution",
                "Four questions on planning a route, asking for a specific share, and following up once.",
                [
                    question(
                        "What should be written before a piece is published?",
                        [
                            "The route: who should see it, where they are, and when you will send it",
                            "A hope that strangers will find it",
                            "Four new formats",
                            "A second piece, in case the first is ignored",
                        ],
                        0,
                    ),
                    question(
                        "Which request is easier for a reader to act on?",
                        [
                            "Please share this everywhere",
                            "If someone you know has this same question, you can send them this",
                            "You must promote us",
                            "Post this publicly today",
                        ],
                        1,
                    ),
                    question(
                        "How many follow-ups should you send to someone who asked for the piece?",
                        [
                            "As many as it takes",
                            "One, then stop if they do not reply",
                            "None, even if they asked",
                            "One every day for a month",
                        ],
                        1,
                    ),
                    question(
                        "What should you do if a piece has no route to anyone?",
                        [
                            "Publish it and wait",
                            "Treat it as a draft and spend the next hour on a way to reach people",
                            "Make a second piece immediately",
                            "Post it on every platform",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                "Distribute One Piece",
                [
                    "The route written before publishing: who, where, when, and the sending sentence.",
                    "The direct place you sent it.",
                    "The specific share request, if you used one.",
                    "How new readers said they found the piece.",
                    "Any follow-up, its date, and the stop mark if there was no reply.",
                ],
            ),
        ),
        module(
            7,
            "A Rhythm That Survives a Busy Week",
            "Keeping content going at a pace that ordinary work does not cancel.",
            [
                lesson(
                    "Choose a Monthly Minimum",
                    "Setting the smallest amount of content that still counts as keeping the habit.",
                    """
## A minimum is not a lack of ambition

Module 3 said production stops when the frequency is too ambitious.
Set a monthly minimum you can meet in a busy month: for example, one
substantial piece and its cuts.

## The minimum is public to you

Write it down. In a quiet month you may do more. In a busy month you
do the minimum and do not call the month a failure.

## Delivery comes first

If customer delivery and the minimum collide, delivery wins. Content
that causes a broken promise is too expensive. Move the piece to the
next week rather than missing the delivery.

## Count the minimum at month end

Met or not met. The count is enough. Do not turn a missed minimum into
a week of catching up that breaks the next month too.
""",
                ),
                lesson(
                    "Protect the Writing Hour",
                    "Giving the substantial piece a calendar place before the month fills.",
                    """
## Put the hour in first

Choose the writing hour at the start of the month. If it is left
until a gap appears, the gap will not appear. ENT-104's calendar
block applies here.

## The hour has a finished output

The output is a draft of the substantial piece, or a finished cut.
"Work on content" is not an output.

## If the hour is lost, move it once

Move it within the same week. Do not delete it and hope. If the week
cannot hold it, the monthly minimum may slip, and that is recorded
honestly.

## Do not steal the hour from replies

The writing hour is separate from answering customers. Mixing them
means neither is finished.
""",
                ),
                lesson(
                    "Restart Without a Punishment Week",
                    "Coming back after a missed month without doubling the load.",
                    """
## A missed month happens

Illness, exams, a rush of orders. The restart is the next minimum,
not a double batch to make up for the gap.

## Do not apologise in public for the gap

Readers do not need the internal story. Publish the next useful piece.
Consistency returns by the next piece, not by the apology.

## Look at why the month was missed

If the cause was a one-off, restart. If the cause was that the minimum
was still too high, lower it. A lower minimum that happens beats a
higher one that does not.

## Tell yourself the new minimum

Write the new number. An unspoken reduction becomes guilt, and guilt
is what makes people quit the habit entirely.
""",
                ),
            ],
            quiz(
                7,
                "A Surviving Rhythm",
                "Four questions on a monthly minimum, a protected writing hour, and restarting after a gap.",
                [
                    question(
                        "What is a monthly minimum for?",
                        [
                            "To force a quiet-week frequency into a busy month",
                            "To keep the habit at a pace a busy month can still meet",
                            "To replace customer delivery",
                            "To measure likes",
                        ],
                        1,
                    ),
                    question(
                        "If delivery and the minimum collide, which wins?",
                        [
                            "The minimum",
                            "Delivery",
                            "A new platform",
                            "Catching up the same night",
                        ],
                        1,
                    ),
                    question(
                        "What should the writing hour produce?",
                        [
                            "A vague session of content work",
                            "A draft of the substantial piece, or a finished cut",
                            "A reply to every message",
                            "A new format",
                        ],
                        1,
                    ),
                    question(
                        "How should you restart after a missed month?",
                        [
                            "With a double batch to catch up",
                            "With the next minimum, lowered if the old one was too high",
                            "With a public apology instead of a piece",
                            "By quitting the habit",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                "Keep the Content Rhythm",
                [
                    "The monthly minimum, written down.",
                    "The writing hour placed at the start of the month.",
                    "The output of that hour.",
                    "Whether delivery was protected when the two collided.",
                    "The month-end count: minimum met or not met.",
                    "If a month was missed, the restart plan and any lowered minimum.",
                ],
            ),
        ),
        module(
            8,
            "Stop Making What Nobody Uses",
            "Dropping content that does not help a customer or a sale, and keeping what does.",
            [
                lesson(
                    "Ask What the Piece Was For",
                    "Judging a piece by the job it was meant to do.",
                    """
## Every piece had a job

Module 1 said content is for being found, trusted, or able to answer
a question. After a piece has been out for a month, ask whether it
did that job.

## Signs it was used

- Someone asked a question that the piece answered.
- Someone arrived from it and started a conversation.
- You reused it in a sales reply instead of explaining from scratch.

## Signs it was not

- No one mentioned it.
- You cannot say which question it answered.
- It took hours and changed no conversation.

## One month is a first look

Some pieces work slowly, especially search. Module 1 said content is
slow. A first look can still retire a piece that answered no real
question at all.
""",
                ),
                lesson(
                    "Retire or Repair",
                    "Choosing whether to fix a weak piece or stop spending time on that topic.",
                    """
## Repair if the question is real

If customers still ask the question and the piece did not help, the
piece is unclear. Repair the opening so the answer comes first.

## Retire if the question is gone

If nobody asks, and the offer no longer depends on that topic, stop
updating it. Leave it up only if it still tells the truth. Otherwise
remove it or mark it outdated.

## Do not repair out of attachment

Hours already spent are not a reason to keep improving a piece nobody
uses. ENT-103's sunk cost applies to content too.

## Write the decision

Repair, retire, or leave for another month. The decision stops the
piece from lingering as unfinished guilt.
""",
                ),
                lesson(
                    "Keep the Few Pieces That Work",
                    "Building the next month from the questions and pieces that earned their place.",
                    """
## A small library beats a large archive

The pieces that answer real questions are the library. Send those.
Update those. The rest can sit, or go.

## The next piece comes from the list

Choose the next question from the customer list, preferring a question
that a working piece does not yet answer. Do not choose a topic only
because it is new.

## Review once a month

The content check sits beside the distribution list and the monthly
minimum. Three short pages. Then the month's writing hour.

## The course ends in a habit

One question, one substantial piece, cuts released over weeks, a route
to people who already have the question, a minimum you can keep, and
the courage to stop what nobody uses. That is the system.
""",
                ),
            ],
            quiz(
                8,
                "What to Stop",
                "Four questions on judging whether a piece was used, repairing or retiring it, and keeping a small library.",
                [
                    question(
                        "Which sign shows a piece was used?",
                        [
                            "It took many hours to make",
                            "Someone arrived from it and started a conversation",
                            "It covered a fashionable topic",
                            "It was published on several channels",
                        ],
                        1,
                    ),
                    question(
                        "When should a weak piece be repaired?",
                        [
                            "When customers still ask the question and the piece did not help",
                            "Whenever you feel attached to it",
                            "When nobody asks the question",
                            "When the offer no longer includes that topic",
                        ],
                        0,
                    ),
                    question(
                        "Why are hours already spent not a reason to keep improving a piece?",
                        [
                            "Sunk cost is not evidence that the piece is useful",
                            "Old pieces are always wrong",
                            "Content should never be edited",
                            "Customers dislike updated pieces",
                        ],
                        0,
                    ),
                    question(
                        "Where should the next piece come from?",
                        [
                            "A topic chosen only because it is new",
                            "A real customer question that working pieces do not yet answer",
                            "A competitor's archive",
                            "A format you have not tried",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                "Keep Only Useful Content",
                [
                    "One piece judged after a month: the job it was for, and whether it was used.",
                    "The decision: repair, retire, or leave for another month.",
                    "If repaired, the new opening that gives the answer first.",
                    "The small library of pieces you will keep sending.",
                    "The next question chosen from the customer list.",
                    "The monthly content check date.",
                ],
            ),
        ),
    ],
    "ENT-205": [
        module(
            4,
            "Diagnose Before You Offer",
            "Understanding the buyer's situation before describing what you sell.",
            [
                lesson(
                    "The First Minutes Belong to Their Problem",
                    "Opening a sales conversation by learning, not by presenting.",
                    """
## Module 1 called this diagnosis

Consultative selling means you examine before you prescribe. In the
first minutes, your job is to understand the situation, not to
describe the offer.

## Three questions

- What is happening now?
- What have you already tried?
- What would a good result look like, and by when?

Write the answers in their words. Do not translate them into your
product language yet.

## Do not present into a silence you caused

If you have not asked, you do not yet know which part of the offer
matters. A full presentation at the start answers questions they have
not asked, and misses the one they have.

## Stop talking when they are answering

The diagnosis fails when you interrupt to sell. Let the answer finish.
The next question should come from what they just said.
""",
                ),
                lesson(
                    "Qualify Before You Invest the Hour",
                    "Finding out early whether this person can buy, and whether you can help.",
                    """
## Module 1 named the scarce resource

Your time. Qualifying is how you avoid spending weeks on someone who
was never going to buy.

## Four checks

- Do they have the problem you solve?
- Can they decide, or must someone else?
- Can they pay the price?
- Can you deliver what they need, in the time they need it?

A no on any of these is useful. It is not a failed conversation.

## Ask plainly

"Who else needs to agree?" and "Is this price workable?" are fair
questions. Soft hints waste both people's time.

## End cleanly when it is not a fit

Say so, and if you can, point them elsewhere. A clean end protects
the week and leaves the door open for a later, real fit.
""",
                ),
                lesson(
                    "Offer Only the Part That Matches",
                    "Describing the piece of your offer that fits the problem they described.",
                    """
## Match, do not dump

After the diagnosis, describe the part of the offer that answers what
they said. Leave the rest until they ask. A full catalogue sounds
like you were not listening.

## Use their words

If they said "I need the draft before Friday", answer in those terms.
Do not replace their words with a feature name they have never used.

## Say the price with the match

The price belongs beside the part you are offering, not as a surprise
at the end. ENT-207 covers price. Here, the point is that the offer
and the price arrive together, after the diagnosis.

## Invite the next step

"Does that match what you need?" is a fair close to the diagnosis.
Their answer tells you whether to continue, adjust, or stop.
""",
                ),
            ],
            quiz(
                4,
                "Diagnosis First",
                "Four questions on opening with the buyer's problem, qualifying, and matching the offer.",
                [
                    question(
                        "What belongs in the first minutes of a sales conversation?",
                        [
                            "A full presentation of everything you sell",
                            "Questions about what is happening, what they tried, and what a good result looks like",
                            "The price, before any question",
                            "A comparison with every competitor",
                        ],
                        1,
                    ),
                    question(
                        "Which is a qualifying check?",
                        [
                            "Whether they have the problem, can decide, can pay, and you can deliver",
                            "Whether they liked your logo",
                            "Whether they follow you",
                            "Whether they agreed with every sentence",
                        ],
                        0,
                    ),
                    question(
                        "What should you describe after the diagnosis?",
                        [
                            "The whole catalogue",
                            "The part of the offer that matches what they said",
                            "A lower price, before they ask",
                            "Your origin story in full",
                        ],
                        1,
                    ),
                    question(
                        "What should you do when the conversation is not a fit?",
                        [
                            "Keep presenting until they tire",
                            "End cleanly, and point them elsewhere if you can",
                            "Hide the price",
                            "Promise a delivery you cannot make",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                "Diagnose One Buyer",
                [
                    "The three opening questions, and the buyer's answers in their words.",
                    "The four qualifying checks, each marked yes or no.",
                    "The part of the offer you matched to their problem.",
                    "The price, stated beside that offer.",
                    "Their answer to whether it matched.",
                    "If it was not a fit, how you ended the conversation.",
                ],
            ),
        ),
        module(
            5,
            "Say the Price and Stop",
            "Stating the price clearly, then allowing the buyer to respond.",
            [
                lesson(
                    "The Price Is Part of the Offer",
                    "Saying the number without apology, discount, or a long justification.",
                    """
## Hiding the price wastes the conversation

A buyer who does not know the price cannot decide. Module 2 covered
pricing conversations. This lesson practises the moment itself.

## Say it in one sentence

"The price is ___, and that includes ___." Then stop. The silence
belongs to the buyer. Filling it with a discount teaches them that
the first number was not real.

## Do not apologise for the number

An apology invites a negotiation you did not intend. The price is the
result of the offer. If the price is wrong, change the offer or the
price later, in writing, not by sounding unsure in the moment.

## Know the number before the conversation

Look up the price before you speak. Searching for it while they wait
makes the number feel invented.
""",
                ),
                lesson(
                    "Let Them Answer the Price",
                    "Hearing the response instead of negotiating against yourself.",
                    """
## Their first response is information

They may accept, ask what is included, name a constraint, or say no.
Each response tells you something. Talking over it loses that.

## Answer the question they asked

If they ask what is included, answer that. Do not answer a question
about inclusion with a discount. A discount answers a question they
did not ask.

## A constraint is not automatically a no

"I need to check with my partner" is a next step, not a rejection.
Ask when they will know, and write the date.

## Do not bid against yourself

If they have not objected, do not offer a lower number to fill the
quiet. Wait.
""",
                ),
                lesson(
                    "Write the Price That Was Agreed",
                    "Confirming the number, what it includes, and the date, after the conversation.",
                    """
## Memory changes the number

After a conversation, write the price, what it includes, and the date
you both understood. Send that note to the buyer. A shared note
prevents a later argument.

## If nothing was agreed, write that too

"Price stated, decision not yet made, they will reply by ___." An
unclear ending becomes an awkward chase.

## A change needs a new note

If the scope changes, the price may change. Send a new note. Do not
rely on "we mentioned it".

## Keep the note with the conversation record

The next module builds that record. The price note is part of it.
""",
                ),
            ],
            quiz(
                5,
                "Stating the Price",
                "Four questions on saying the price, hearing the response, and writing what was agreed.",
                [
                    question(
                        "What should you do after stating the price?",
                        [
                            "Immediately offer a discount",
                            "Stop, and let the buyer respond",
                            "Apologise for the number",
                            "Change the subject",
                        ],
                        1,
                    ),
                    question(
                        "If the buyer asks what the price includes, what should you do?",
                        [
                            "Lower the price",
                            "Answer what is included",
                            "Repeat the price louder",
                            "End the conversation",
                        ],
                        1,
                    ),
                    question(
                        "What should you do if they have not objected?",
                        [
                            "Offer a lower number to fill the silence",
                            "Wait",
                            "Add extra work for free",
                            "Withdraw the offer",
                        ],
                        1,
                    ),
                    question(
                        "What should the written note contain?",
                        [
                            "Only a friendly thank-you",
                            "The price, what it includes, and the date or the pending decision",
                            "A new lower price",
                            "A promise that the price will never be discussed again",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                "State and Record the Price",
                [
                    "The one-sentence price, including what it covers.",
                    "The buyer's response, written without your interruption.",
                    "Whether you waited instead of discounting into silence.",
                    "The note sent afterward: price, inclusions, and date, or the pending decision date.",
                    "Any later change, and the new note that recorded it.",
                ],
            ),
        ),
        module(
            6,
            "A Follow-Up That Accepts No",
            "Following up once or twice, and stopping when the buyer declines or goes quiet.",
            [
                lesson(
                    "Agree the Follow-Up Before You Leave",
                    "Setting the next date during the conversation, not inventing a chase afterward.",
                    """
## An open ending creates chasing

Module 2 said closing is asking for a decision. If they cannot decide
today, agree when you will speak again. "I will follow up sometime"
is not a date.

## Write the date in front of them

"I will message you on Thursday, unless you tell me sooner." They can
correct the day. A date they heard is easier to accept than a surprise
message.

## If they say they will contact you, believe them once

Give them the date they named. Do not message the next morning to
check. If their date passes, one message is enough to ask whether the
decision is still open.

## No date means no chase

If they will not agree a next step, the conversation is over for now.
Record that. Do not convert it into a sequence of reminders.
""",
                ),
                lesson(
                    "The Follow-Up Adds Something or Asks One Question",
                    "Making the next message useful, short, and easy to decline.",
                    """
## Do not send "just checking in" alone

A useful follow-up either answers something they asked, or asks one
clear question: "Do you want to go ahead, or should I close this?"

## Make no easy

The message should allow a no without embarrassment. "If the timing
is wrong, tell me and I will stop" is part of a fair follow-up.

## Keep it short

A long follow-up repeats the whole pitch. They already heard it.
One question, or one promised detail, is enough.

## Send it on the agreed day

Early follow-up feels like pressure. Late follow-up looks careless.
The agreed day is the professional choice.
""",
                ),
                lesson(
                    "Stop After a No or a Silence",
                    "Closing the record so the week is free for buyers who are still deciding.",
                    """
## A no is a complete answer

Thank them. Do not ask them to reconsider in the same message. A no
that is punished with another pitch teaches people to avoid you.

## Silence after the agreed follow-up is also a stop

If the date passed, you sent the one follow-up, and nothing came
back, close the record. You may say you are closing it. You may not
start a new sequence.

## Leave the door unmarked by pressure

"If this becomes useful later, you know where I am." Then stop.
Future interest has to come from them.

## Free the hour

A closed record returns the hour to diagnosis with someone who is
qualified. That is the point of stopping.
""",
                ),
            ],
            quiz(
                6,
                "Follow-Up",
                "Four questions on agreeing a date, sending a useful follow-up, and stopping after no or silence.",
                [
                    question(
                        "When should the follow-up date be set?",
                        [
                            "During the conversation",
                            "The next morning, as a surprise",
                            "Only after a week of silence",
                            "Never, because follow-up is always pressure",
                        ],
                        0,
                    ),
                    question(
                        "What should a follow-up contain?",
                        [
                            "The whole pitch again",
                            "One promised detail, or one clear question, and an easy way to say no",
                            "A lower price, automatically",
                            "A complaint that they have not replied",
                        ],
                        1,
                    ),
                    question(
                        "What should you do after a clear no?",
                        [
                            "Ask them to reconsider in the same message",
                            "Thank them and stop",
                            "Send a new offer the same day",
                            "Contact someone else in their family",
                        ],
                        1,
                    ),
                    question(
                        "What does silence after the agreed follow-up mean?",
                        [
                            "Send a new sequence",
                            "Close the record",
                            "Call every day",
                            "Lower the price without being asked",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                "Follow Up and Stop",
                [
                    "The follow-up date agreed during the conversation.",
                    "The follow-up message: the one question or promised detail, and the easy no.",
                    "Whether it was sent on the agreed day.",
                    "The outcome: yes, no, or silence.",
                    "The closed record, if the answer was no or silence.",
                    "The hour returned to a qualified conversation.",
                ],
            ),
        ),
        module(
            7,
            "A Record of Every Conversation",
            "Keeping a simple sales record so follow-up, price and promises stay accurate.",
            [
                lesson(
                    "Write the Record the Same Day",
                    "Capturing the conversation before memory edits it.",
                    """
## Same day, not someday

After each sales conversation, write the name, the date, the problem
in their words, the price stated, and the next step. Do it the same
day. By the weekend, the details have moved.

## Their words, not your hope

If they said "maybe after exams", write that. Do not write "ready to
buy". The record is for the next conversation, and a hopeful record
makes the next conversation clumsy.

## One line for the promise

If you promised a sample, a date, or a revised price, write the
promise. An unwritten promise is the one you miss.

## Keep one record

A notebook, a sheet, or a simple list. Several half-records are how
follow-ups get lost. Choose one place.
""",
                ),
                lesson(
                    "Start the Week From the Record",
                    "Using the record to decide who to contact, instead of whoever comes to mind.",
                    """
## The week's list comes from dates

On the first working day, read the record. Contact only the people
whose next step is due. Do not reopen closed records because the week
feels quiet.

## Prepare from the last line

Before you write to someone, read the last line of their record. The
message should continue that line, not restart the relationship as if
you had forgotten.

## Update after the contact

The record is unfinished until the new outcome is written. A sent
message with no update creates a second chase by mistake.

## Count open conversations

If more conversations are open than the week can follow up properly,
stop opening new ones. ENT-206 and ENT-109 both care about capacity.
A sales record makes the overload visible.
""",
                ),
                lesson(
                    "Close Records That Are Finished",
                    "Marking won, lost, and not now, so the open list stays true.",
                    """
## Three endings

- **Won.** They bought. Write the price and the delivery date.
- **Lost.** They said no. Write the reason if they gave one.
- **Not now.** They asked to be left until a date. Write the date,
  and do not contact them before it.

## A lost reason is research

"Too expensive" and "not the right time" are different. The reason
tells you whether the offer, the timing, or the fit was the issue.
Do not invent a reason they did not give.

## Do not delete lost records

A deleted record gets chased again by mistake. Mark it closed and
keep it.

## Review losses once a month

Read the lost reasons. If the same reason repeats, that is a message
about the offer or the qualifying, not a reason to chase harder.
""",
                ),
            ],
            quiz(
                7,
                "The Sales Record",
                "Four questions on writing the record, working from it, and closing finished conversations.",
                [
                    question(
                        "When should the conversation record be written?",
                        [
                            "The same day",
                            "At the end of the month",
                            "Only if they buy",
                            "Only if they complain",
                        ],
                        0,
                    ),
                    question(
                        "What should the record contain if they said maybe after exams?",
                        [
                            "Ready to buy",
                            "Maybe after exams",
                            "Lost, because they did not buy today",
                            "Nothing, because it was not a yes",
                        ],
                        1,
                    ),
                    question(
                        "Who should you contact at the start of the week?",
                        [
                            "Everyone you have ever spoken to",
                            "Only the people whose next step is due",
                            "Only closed records",
                            "Nobody, until they chase you",
                        ],
                        1,
                    ),
                    question(
                        "Why keep a lost record?",
                        [
                            "So it can be chased again by mistake",
                            "So the reason can be reviewed, and the person is not contacted again by accident",
                            "So the price can be lowered in secret",
                            "So the conversation looks unfinished",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                "Keep the Sales Record",
                [
                    "The single place the record lives.",
                    "Same-day notes for each conversation: name, date, problem in their words, price, and next step.",
                    "Any promise you made, written on the record.",
                    "The week's contact list, taken only from due next steps.",
                    "Each finished record marked won, lost, or not now.",
                    "The lost reasons from the month, and any reason that repeated.",
                ],
            ),
        ),
        module(
            8,
            "The Same Sales Week",
            "Repeating a simple weekly sales rhythm instead of selling only when money is tight.",
            [
                lesson(
                    "Put the Sales Block in the Week",
                    "Giving diagnosis and follow-up a fixed place, as Module 3 required.",
                    """
## Module 3 asked for a weekly block

Selling by inspiration produces panic in a quiet month. Choose the
block: the day, the hour, and the output. The output is conversations
held and records updated, not hours sat near the phone.

## The block survives a busy week

If delivery fills the week, the block may shrink. It should not
disappear. A short block keeps the record alive. A missing block is
how next month becomes empty.

## Prepare the block from the record

The conversations due, and the new people you will contact. Walk in
with the list. A block spent deciding who to contact is half gone.

## End by updating the record

The block is not finished when the conversations end. It is finished
when the record matches what happened.
""",
                ),
                lesson(
                    "Separate Selling From Hoping",
                    "Judging the week by conversations and decisions, not by mood.",
                    """
## Hope is not a sales activity

Waiting for someone to reply is not the block. The block is the
diagnosis, the price stated, the follow-up sent, and the record
closed or dated.

## Count four things

- Conversations held.
- Prices stated.
- Decisions received, including no.
- Records updated.

A week with several honest noes is a working week. A week with no
conversations is not, however optimistic it felt.

## Do not hide a quiet week

Write the low count. The low count is what tells you to protect next
week's block. A hidden quiet week repeats.

## Celebrate a clear no

A clear no saved future hours. The record should treat it as a
finished piece of work.
""",
                ),
                lesson(
                    "Keep the Ethics When the Month Is Tight",
                    "Holding the line from Module 3 even when revenue is short.",
                    """
## Pressure is when the line moves

Module 3 set the test: would this person, fully informed and a month
later, be glad they bought? A tight month tempts you to skip the
diagnosis, hide a limit, or chase after a no.

## The test still applies

If the sale only works because the buyer did not understand the
limit, it fails the test. Do not take it.

## Scarcity must be true

If you say only two places remain, that must be the capacity. A false
deadline is the costume this course opened by rejecting.

## The rhythm is the protection

A weekly block means a tight month is met with conversations, not
with a sudden drop in standards. Keep the block, keep the record, and
keep the test.
""",
                ),
            ],
            quiz(
                8,
                "The Sales Week",
                "Four questions on the weekly block, counting real sales work, and keeping the ethical test.",
                [
                    question(
                        "What is the output of the sales block?",
                        [
                            "Hours sat near the phone",
                            "Conversations held and records updated",
                            "A new logo",
                            "A lower price announced publicly",
                        ],
                        1,
                    ),
                    question(
                        "Which week counts as a working sales week?",
                        [
                            "A week with no conversations and a hopeful mood",
                            "A week with diagnoses, prices stated, and decisions received, including no",
                            "A week spent only waiting for replies",
                            "A week of chasing people who said no",
                        ],
                        1,
                    ),
                    question(
                        "What is the ethical test from this course?",
                        [
                            "Would this person, fully informed and a month later, be glad they bought?",
                            "Did the month's revenue recover?",
                            "Did the buyer fail to notice the limit?",
                            "Was the follow-up frequent enough to wear them down?",
                        ],
                        0,
                    ),
                    question(
                        "When may you say only two places remain?",
                        [
                            "Whenever the month is tight",
                            "Only when that is the true capacity",
                            "Whenever a buyer hesitates",
                            "Whenever a competitor uses urgency",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                "Run the Sales Week",
                [
                    "The weekly sales block: day, hour, and output.",
                    "The list prepared from the record before the block.",
                    "The four counts: conversations, prices stated, decisions including no, and records updated.",
                    "The quiet week written honestly, if the count was low.",
                    "One sale or conversation checked against the ethical test.",
                    "Any scarcity claim, and the true capacity behind it.",
                ],
            ),
        ),
    ],
    "ENT-206": [
        module(
            4,
            "More Than One Person Decides",
            "Selling to an organisation when the user, the decider and the payer are not the same person.",
            [
                lesson(
                    "Name the People in the Decision",
                    "Listing who uses, who approves, who pays, and who can block.",
                    """
## Module 1 named the buying unit

In an organisation, the user, the decider, the payer, the influencer
and the blocker may be different people. A conversation with only the
user can feel successful and still go nowhere.

## Write the names or the roles

For one real opportunity, list each role. If you do not know who
pays, write unknown. Unknown is a task, not a detail to skip.

## Ask the user

"Who else needs to agree before this can go ahead?" The user usually
knows, and asking early prevents a late surprise.

## Do not go around the user without saying so

If you need to speak to the payer, tell the user. A hidden approach
damages the relationship that opened the door.
""",
                ),
                lesson(
                    "Give Each Person What They Need",
                    "Preparing a different short account for the user, the decider and the payer.",
                    """
## They are deciding different things

The user needs to know the work gets easier. The decider needs to
know the risk is acceptable. The payer needs to know the price, the
timing, and what is included. One speech rarely serves all three.

## Keep the facts the same

ENT-202 covered changing the opening without changing the facts. The
price, the delivery date, and the limit stay identical in every
version.

## One page for the decider

A decider who was not in the first meeting needs a short page: the
problem, the offer, the price, the date, and who has already agreed.
Do not send a long deck in place of that page.

## Ask what the payer requires

Some payers need an invoice, a supplier form, or a purchase order.
Module 2 covered procurement. Ask early, so the requirement does not
appear after you thought the sale was done.
""",
                ),
                lesson(
                    "Do Not Treat a Friendly User as a Finished Sale",
                    "Waiting for the decider and the payer before you count the work as sold.",
                    """
## Enthusiasm is not approval

A user who likes the offer cannot always buy it. Count the sale when
the person who can commit has committed, in writing.

## Keep delivering nothing you have not been authorised to start

Starting work because the user is keen can leave you unpaid if the
payer refuses. Wait for the written go-ahead, or for a deposit if
that is your term (ENT-110).

## Tell the user the real status

"We can start when the purchase is approved." That sentence protects
you and tells the user what they need to chase internally.

## Record who has agreed

On the sales record from ENT-205, note user, decider, and payer, and
whether each has agreed. The record stops a hopeful memory from
becoming a false sale.
""",
                ),
            ],
            quiz(
                4,
                "Several Deciders",
                "Four questions on the buying unit, matching information to each role, and not counting a sale too early.",
                [
                    question(
                        "Why is a happy user not enough in an organisation?",
                        [
                            "Users never understand the offer",
                            "The decider and the payer may be different people",
                            "Organisations never buy from small businesses",
                            "The user is never allowed to speak",
                        ],
                        1,
                    ),
                    question(
                        "What should stay the same in every version of the account?",
                        [
                            "The price, the delivery date, and the limit",
                            "The opening sentence",
                            "The length of the meeting",
                            "The user's personal opinion",
                        ],
                        0,
                    ),
                    question(
                        "When should you count an organisational sale as done?",
                        [
                            "When the user is enthusiastic",
                            "When the person who can commit has committed, in writing",
                            "When you have sent a long deck",
                            "When you have started the work unpaid",
                        ],
                        1,
                    ),
                    question(
                        "What should you do before starting work?",
                        [
                            "Start as soon as the user is keen",
                            "Wait for written approval, or for the deposit your terms require",
                            "Invoice after the payer has already refused",
                            "Skip the payer if the user is friendly",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                "Map the Buying Unit",
                [
                    "One opportunity, with user, decider, payer, influencer and blocker named or marked unknown.",
                    "The question you asked the user about who else must agree.",
                    "The short page for the decider: problem, offer, price, date, and who has agreed.",
                    "What the payer requires before they can buy.",
                    "The written commitment, or the note that it has not yet arrived.",
                    "The sales record showing whether user, decider and payer have each agreed.",
                ],
            ),
        ),
        module(
            5,
            "The Moment a Consumer Pays",
            "Making the consumer purchase clear, short, and honest at the point of payment.",
            [
                lesson(
                    "The Consumer Decides Alone and Quickly",
                    "Seeing why a consumer offer must be understandable without a meeting.",
                    """
## Module 1 described the consumer sale

A consumer decides quickly, often alone, and you need many of them.
There may be no meeting in which you can explain. The page, the
message, or the counter has to do the work.

## Say the offer in the first lines

What it is, who it is for, the price, and what happens after they
pay. If those four are missing, the buyer has to guess, and many will
leave.

## Remove a step that does not help

Every extra field, extra click, or unclear instruction loses people.
Module 3 said conversion improves when friction is removed. Remove
one unnecessary step and watch whether more people finish.

## Do not hide the price until the end

A consumer who discovers the price late feels misled, even if the
number is fair. Show it before they invest effort.
""",
                ),
                lesson(
                    "Say What Happens After Payment",
                    "Telling the buyer when they receive the result and how to get help.",
                    """
## The purchase is not the end

After paying, the buyer wants to know: when do I get it, where does
it arrive, and who do I contact if it does not? Answer those before
they pay, and again in the receipt.

## A date or a clear rule

"Within three working days" is a rule. "Soon" is not. If the date
depends on something they must send, say that too.

## Help has hours

Give the way to reach you, and the hours you reply. ENT-112's
boundary applies to consumer buyers as well. A promise of instant
help that you cannot keep becomes the complaint.

## Test it yourself

Buy, or walk through, your own purchase path. Write every moment of
confusion. Fix those before you send more people down the path.
""",
                ),
                lesson(
                    "Make Refunds and Limits Visible",
                    "Stating the limit of the offer and the refund rule before the payment.",
                    """
## Module 3's test applies here

Would this person, fully informed and a month later, be glad they
bought? They cannot be fully informed if the limit and the refund
rule are hidden.

## Write both in plain words

What the offer does not include. When a refund is available, and how
to ask. Put this where the buyer sees it before paying, not only in
a long policy nobody opens.

## A clear no is better than a surprise

If you do not refund after the work has started, say so before
payment. A buyer who knew the rule can still be disappointed. A buyer
who was surprised will not trust the next offer.

## Keep the rule the same for everyone

Do not invent a private exception under pressure and a strict rule
for everyone else, unless the written rule itself allows the
exception. Consistency is part of fairness.
""",
                ),
            ],
            quiz(
                5,
                "Consumer Payment",
                "Four questions on a clear consumer offer, what happens after payment, and visible limits.",
                [
                    question(
                        "What must a consumer see without a meeting?",
                        [
                            "What it is, who it is for, the price, and what happens after payment",
                            "The founder's full history",
                            "A hidden price, revealed at the end",
                            "A requirement to book a long call",
                        ],
                        0,
                    ),
                    question(
                        "Why show the price before the buyer invests effort?",
                        [
                            "A late price feels misleading, even if the number is fair",
                            "Prices should only be discussed in person",
                            "Consumers never compare prices",
                            "Hiding the price increases trust",
                        ],
                        0,
                    ),
                    question(
                        "What should the buyer know after paying?",
                        [
                            "Nothing, until they complain",
                            "When they receive the result, where it arrives, and how to get help",
                            "Only a thank-you",
                            "A new higher price",
                        ],
                        1,
                    ),
                    question(
                        "Where should the refund rule appear?",
                        [
                            "Only in a long policy nobody opens",
                            "Where the buyer sees it before paying",
                            "After a complaint, for the first time",
                            "Nowhere, if the offer is good",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                "Clear the Consumer Purchase",
                [
                    "The first lines of the offer: what it is, who it is for, the price, and what happens after payment.",
                    "One unnecessary step you removed from the purchase path.",
                    "The delivery rule, the contact method, and the reply hours.",
                    "Notes from walking through your own purchase path.",
                    "The limit and the refund rule, visible before payment.",
                    "Any confusion a real buyer reported, and the fix.",
                ],
            ),
        ),
        module(
            6,
            "Do Not Run Both Markets the Same Way",
            "Keeping the organisational sale and the consumer sale from blurring into one muddled process.",
            [
                lesson(
                    "The Two Sales Need Different Weeks",
                    "Seeing why one process cannot serve a committee and a lone buyer equally.",
                    """
## Module 1 said the difference is structural

An organisation needs roles, approval, and often an invoice. A
consumer needs a clear offer and a short path to payment. If you run
both, the processes will fight unless you separate them.

## Write the two paths

Path A: how an organisation buys from you, step by step. Path B: how
a consumer buys. If the two paths are the same document, one of them
is wrong.

## Do not make a consumer sit through procurement

A lone buyer should not be asked for a purchase order they do not
have. That friction loses the sale.

## Do not make an organisation pay like a consumer if their rules forbid it

If they must be invoiced, a card-only checkout will stop the sale.
Ask, then use the path their rules allow.
""",
                ),
                lesson(
                    "Price and Promise Differ by Path",
                    "Keeping the offer honest when the two markets need different terms.",
                    """
## Different terms are allowed

A consumer price and an organisational price may differ because the
delivery, the volume, or the payment timing differs. ENT-207 covers
price. Here, the duty is to keep each path's terms clear.

## Do not quote the other path's price by accident

If a consumer hears the organisational price, or an organisation
hears a consumer promise you cannot keep for them, the sale starts
with a mismatch. Write which price belongs to which path.

## The promise must match the path

A consumer promise of instant delivery may be impossible for an
organisation that pays in 60 days and needs approval. Say the date
that path can actually keep.

## Review mixed enquiries

When someone arrives, decide which path they are on before you quote.
The decision takes a minute and prevents a week of confusion.
""",
                ),
                lesson(
                    "Choose Which Path Gets the Next Month",
                    "If both paths are open, deciding which one receives the scarce hours.",
                    """
## Two paths can starve both

A small business may be able to serve both markets eventually. This
month, the hours are limited. Module 3 of ENT-104 and ENT-112 both
warn against splitting attention until nothing is done well.

## Pick the path with evidence

Choose the path where buyers have paid, or where conversations are
turning into payment. Do not choose the path that merely sounds
larger.

## Keep the other path honest, not active

You may answer an enquiry on the quieter path. You do not spend the
month building its materials. Say when you can help, if the date is
later.

## Review after the month

If the chosen path produced sales, continue. If it did not, the
record tells you, and you can switch with evidence rather than with
boredom.
""",
                ),
            ],
            quiz(
                6,
                "Two Paths",
                "Four questions on separating organisational and consumer sales, keeping terms clear, and choosing one path for the month.",
                [
                    question(
                        "Why write two buying paths?",
                        [
                            "An organisation and a consumer buy differently, and one process will fail one of them",
                            "Every buyer must follow procurement",
                            "Consumers prefer purchase orders",
                            "Paths should always be identical",
                        ],
                        0,
                    ),
                    question(
                        "What should you do before quoting a price?",
                        [
                            "Decide whether the buyer is on the organisational path or the consumer path",
                            "Quote both prices and let them choose the lower one",
                            "Hide the terms until payment",
                            "Use whichever price is easier to say",
                        ],
                        0,
                    ),
                    question(
                        "If both paths are open and hours are limited, what should you do?",
                        [
                            "Split the month equally, even if neither path gets enough attention",
                            "Give the next month to the path with evidence of payment",
                            "Stop selling entirely",
                            "Build materials for both at full effort",
                        ],
                        1,
                    ),
                    question(
                        "What should a consumer not be asked for?",
                        [
                            "The price",
                            "A purchase order they do not have",
                            "Confirmation of what they are buying",
                            "A way to contact you",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                "Separate the Two Paths",
                [
                    "Path A, the organisational buying steps.",
                    "Path B, the consumer buying steps.",
                    "The price and the promise for each path.",
                    "One enquiry, and how you decided which path it belonged to.",
                    "The path that receives the next month, and the evidence for that choice.",
                    "How you will handle an enquiry on the quieter path without spending the month on it.",
                ],
            ),
        ),
        module(
            7,
            "When Each Market Pays You",
            "Planning cash around consumer payment at purchase and organisational payment after invoice.",
            [
                lesson(
                    "Consumer Cash Arrives Near the Sale",
                    "Using payment at purchase as the normal consumer pattern, and saying so.",
                    """
## Payment and purchase sit close together

In many consumer sales, the buyer pays before or as they receive the
offer. That helps cash, which ENT-110 already treated as part of the
model. Say the timing clearly: payment is due before the work starts,
or on the day of purchase.

## Do not start unpaid consumer work by habit

If your rule is payment first, keep it. An exception for one buyer
becomes the story other buyers hear. If you make an exception, write
why, and do not let it become the new rule in silence.

## A failed payment is not a sale

If the payment does not complete, the sale has not happened. Do not
deliver on a promise that the payment will follow, unless you have
deliberately offered credit and can carry it.

## Record the day the money arrived

The sale date and the cash date may be the same. Write both anyway.
The habit matters when the other path pays later.
""",
                ),
                lesson(
                    "Organisational Cash Often Arrives Later",
                    "Planning for invoice delays before you accept the work.",
                    """
## Module 2 named the wait

Organisations often pay 30, 60 or 90 days after invoice. You may have
paid for delivery long before the cash arrives. Accepting the work
without checking that wait is how a profitable sale causes a cash
shortage.

## Ask the payment terms before you agree

"When is the invoice paid after delivery?" Write the answer. If they
cannot say, the terms are not ready.

## Count the gap

Write the delivery cost and the date cash is due. If you cannot carry
the gap, ask for a deposit, a shorter term, or decline. A deposit is
a normal request, not an insult.

## Do not spend the invoice before it is paid

An invoice is not cash. ENT-110 made that distinction. The monthly
plan uses money received, not money hoped for.
""",
                ),
                lesson(
                    "Keep a Cash Calendar for Both Paths",
                    "Seeing the next month's money by date, not by sales optimism.",
                    """
## One calendar

List expected cash by date: consumer payments you have already
received or that are due on purchase, and organisational invoices
with their due dates. Mark anything late.

## Chase a late organisational payment once, on the due date

A polite note on the due date is part of the path. Record the reply.
If they need a form you missed, send it. Do not wait another month
in silence.

## Do not use consumer cash to hide a late invoice without noticing

If consumer payments are covering a late organisational invoice, the
calendar should show that. Otherwise you will think the slower path
is healthier than it is.

## Review the calendar weekly

Ten minutes. Late items, and cash due in the next two weeks. The
review is what makes the two payment patterns manageable together.
""",
                ),
            ],
            quiz(
                7,
                "Payment Timing",
                "Four questions on consumer payment, organisational invoice delays, and a cash calendar.",
                [
                    question(
                        "What should you do if a consumer payment does not complete?",
                        [
                            "Deliver anyway and hope",
                            "Treat the sale as not yet happened, unless you deliberately offered credit",
                            "Start the work and invoice later by habit",
                            "Ignore the failed payment",
                        ],
                        1,
                    ),
                    question(
                        "When should you ask an organisation when the invoice is paid?",
                        [
                            "After you have delivered and waited a month",
                            "Before you agree to the work",
                            "Only if they complain",
                            "Never, because asking is rude",
                        ],
                        1,
                    ),
                    question(
                        "What is an invoice, in cash terms?",
                        [
                            "The same as money received",
                            "Not cash until it is paid",
                            "A reason to spend immediately",
                            "A consumer payment",
                        ],
                        1,
                    ),
                    question(
                        "What should the weekly cash review look at?",
                        [
                            "Only total sales optimism",
                            "Late items, and cash due in the next two weeks",
                            "Competitor prices",
                            "Follower counts",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                "Calendar the Two Payment Patterns",
                [
                    "Your consumer payment rule, and any exception with the reason.",
                    "One organisational opportunity, with the payment terms asked before agreement.",
                    "The delivery cost and the date cash is due, for that organisational work.",
                    "Any deposit or shorter term you requested because you could not carry the gap.",
                    "The cash calendar: expected money by date, with late items marked.",
                    "The weekly review note for the next two weeks.",
                ],
            ),
        ),
        module(
            8,
            "The Market This Season Serves",
            "Choosing which market the business will serve well this season, and writing the rules that follow.",
            [
                lesson(
                    "Write the Choice in One Sentence",
                    "Naming the market, the path, and the payment rule for the season.",
                    """
## A season needs a choice

After mapping deciders, consumer payment, two paths, and cash timing,
write one sentence: "This season we sell to ___, through ___, and we
are paid ___."

## The sentence decides the work

Marketing, the sales conversation, the purchase path, and the cash
calendar all follow that sentence. Work that does not follow it waits.

## Tell anyone who helps

If someone else answers enquiries, they need the sentence. Otherwise
they will quote the wrong path.

## Put the sentence where the week is planned

A choice that lives only in a notebook will be forgotten in a busy
week. The planning page is where it belongs.
""",
                ),
                lesson(
                    "Check the Choice Against Real Sales",
                    "Reviewing whether the chosen market actually paid, and on the expected timing.",
                    """
## The review uses records

Look at the sales record and the cash calendar. Did buyers on the
chosen path pay? Did the cash arrive when the path said it would?

## A wrong choice shows up as exceptions

If every sale needed a special term, the path is not yet real. Either
change the path to match what buyers can do, or change the market.

## Do not switch after one slow week

Give the season a fair length, written in advance. A slow week is not
a new strategy. ENT-113's warning about changing too soon applies
here.

## Write the result

The chosen market paid, paid late, or did not pay. Those three
results lead to different next steps. Name which one happened.
""",
                ),
                lesson(
                    "Keep the Rules After the Course",
                    "Leaving with the market choice, the path, and the payment rule as a standing practice.",
                    """
## The practice

Know which market you are serving. Use the path that market can
actually buy through. Say the price and the payment timing. Record
the sale and the cash date. Review once a month.

## Do not add the other market quietly

If the other market returns, it returns as a decision, with its own
path and payment rule. A quiet exception is how the two markets get
muddled again.

## The customer still has to be served

B2B or B2C is a structure. The work is still a promise kept: the
result delivered, the date met, and a plain answer when something
slips.

## End with the sentence

Read the season sentence once a month. If it is still true, continue.
If it is not, change it on purpose, and write the new one.
""",
                ),
            ],
            quiz(
                8,
                "The Season's Market",
                "Four questions on choosing one market for the season, checking it against sales, and keeping the rules.",
                [
                    question(
                        "What should the season sentence name?",
                        [
                            "Every possible market",
                            "Who you sell to, the path, and when you are paid",
                            "Only the logo",
                            "A competitor's market",
                        ],
                        1,
                    ),
                    question(
                        "What shows that the chosen path is not yet real?",
                        [
                            "Every sale needed a special term",
                            "One buyer asked a question",
                            "The price was stated clearly",
                            "The cash calendar was reviewed",
                        ],
                        0,
                    ),
                    question(
                        "When should you switch the season's market?",
                        [
                            "After one slow week",
                            "After the fair length you wrote in advance, using the sales and cash records",
                            "Whenever the other market sounds larger",
                            "Every Monday",
                        ],
                        1,
                    ),
                    question(
                        "How should the other market return?",
                        [
                            "As a quiet exception",
                            "As a decision, with its own path and payment rule",
                            "By quoting both prices to every buyer",
                            "By dropping the cash calendar",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                "Choose the Season's Market",
                [
                    "The season sentence: who you sell to, the path, and when you are paid.",
                    "Where the sentence sits on the weekly planning page.",
                    "The sales and cash result for the chosen path.",
                    "Any exception that suggests the path is not yet real.",
                    "The fair length of the season, written in advance.",
                    "The monthly review date, and the rule that the other market returns only by a written decision.",
                ],
            ),
        ),
    ],
    "ENT-207": [
        module(
            4,
            "A Price the Customer Can Read",
            "Showing the price, what it includes, and what happens next, before anyone pays.",
            [
                lesson(
                    "Say the Number and What It Buys",
                    "Putting the price beside the offer so the customer does not have to guess.",
                    """
## A hidden price is not a strategy

Module 3 set the test: did the customer know what they were paying, what
for, and what happens next? This lesson applies that test to the page,
the message, and the conversation.

Write one sentence: the price, what it includes, and the date or
delivery rule. If that sentence cannot be written, the price is not
ready to show.

## Put it where the decision happens

The number belongs next to the offer, not after a long form and not
only when someone asks. A customer who has to hunt for the price often
leaves, and the ones who stay feel the hunt was a trick.

## Include the limit

Say what the price does not cover. A limit stated early is part of an
honest price. A limit discovered after payment is the hidden cost
Module 3 rejected.

## Check it with one person

Ask someone who has not seen the offer to read the sentence and say
what they would pay and what they would get. If they cannot, rewrite
the sentence.
""",
                ),
                lesson(
                    "One Price for the Same Offer",
                    "Keeping the same number for the same work, unless a written rule says otherwise.",
                    """
## Different numbers for the same thing

If two customers buy the same offer and pay different prices with no
written reason, both have been treated casually. The one who paid more
will eventually find out. Module 2 said a loose discount teaches people
to negotiate every time.

## Write the rule for any difference

A different price is fair when the offer is different: more sessions,
a longer term, a group rather than one person. Write that rule before
you quote. "I felt like it" is not a rule.

## Do not invent a private price in the conversation

ENT-205 said to state the price and stop. If you change it because the
silence felt awkward, the published price was never the price.

## Record the price that was agreed

After the conversation, write the number and what it included. The
record is how the same offer stays the same offer next week.
""",
                ),
                lesson(
                    "Show the Price Before the Effort",
                    "Letting the customer see the cost before they fill forms or sit through a long pitch.",
                    """
## Effort makes a late price feel worse

A customer who has already spent twenty minutes is more annoyed to
discover a price they would have declined at the start. Show the price
before that effort.

## A range is only honest if it is real

"From" is fair when the lowest price is actually available for the
offer described. If almost nobody can buy at the "from" price, the
word is decoration.

## Answer the price question directly

If someone asks what it costs, give the number. "It depends" without
saying what it depends on is a delay. If it depends on scope, say the
starting price and the thing that changes it.

## Recheck after a change

When the offer changes, change the sentence the same day. An old price
left on a page is a promise you may no longer intend to keep.
""",
                ),
            ],
            quiz(
                4,
                "A Readable Price",
                "Four questions on showing the price, keeping it consistent, and saying what it includes.",
                [
                    question(
                        "What should sit beside the price?",
                        [
                            "Only the logo",
                            "What the price includes, what it excludes, and what happens next",
                            "A hidden fee revealed after payment",
                            "A promise that the price can always be negotiated",
                        ],
                        1,
                    ),
                    question(
                        "When is a different price for two customers fair?",
                        [
                            "When the seller felt awkward in one conversation",
                            "When the offer is different and a written rule says so",
                            "When one customer argued longer",
                            "When the price was never published",
                        ],
                        1,
                    ),
                    question(
                        "When should the customer see the price?",
                        [
                            "After a long form and a long pitch",
                            "Before they spend that effort",
                            "Only after they have paid a deposit by accident",
                            "Only if they ask twice",
                        ],
                        1,
                    ),
                    question(
                        "What should you do when the offer changes?",
                        [
                            "Leave the old price on the page",
                            "Change the price sentence the same day",
                            "Hide the price until someone complains",
                            "Raise it only for customers who do not ask",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                "Publish a Readable Price",
                [
                    "The price sentence: the number, what it includes, what it excludes, and what happens next.",
                    "Where that sentence appears at the point of decision.",
                    "The written rule for any case where the price differs.",
                    "What one reader said the sentence meant, and any rewrite you made.",
                    "The record of one agreed price and what it included.",
                ],
            ),
        ),
        module(
            5,
            "A Discount Needs a Reason",
            "Using a lower price only when a written reason serves the business, not to escape a silence.",
            [
                lesson(
                    "Name Why the Price Is Lower",
                    "Separating a real reason to reduce a price from discomfort in the conversation.",
                    """
## Module 2 listed what a casual discount says

It says the first price was invented, and that every future price can
be argued down. This lesson asks for the reason before the number
moves.

## Reasons that can be written down

- The offer is smaller.
- The customer is buying a larger quantity, under a published rule.
- A launch price with a public end date, as Module 2 allowed.

## Reasons that are not reasons

- The customer went quiet.
- You want the sale more than they appear to.
- A competitor was mentioned and you did not check whether the offers
  match (ENT-111).

## If there is no written reason, the price stays

Say the original price again, and what it includes. Then stop.
""",
                ),
                lesson(
                    "Give the Smaller Offer, Not a Quiet Cut",
                    "Reducing the price by reducing what is included, in the open.",
                    """
## A lower price should buy less

If someone cannot pay the full price, offer a smaller scope at a lower
price. Both sides can see the trade. A full scope at a quiet lower
price teaches that the scope was never tied to the number.

## Write both versions

Full offer, full price. Smaller offer, smaller price. Do not leave the
smaller version undefined, or the customer will expect the full work.

## Do not punish the customer who paid the published price

If you later publish a smaller offer, earlier customers keep what they
bought. You do not quietly upgrade them, and you do not make them feel
foolish for paying the stated price.

## End the launch price on the date

A launch price that never ends is just the real price, announced
dishonestly. Put the end date next to it.
""",
                ),
                lesson(
                    "Count What the Discount Costs",
                    "Checking the lower price against delivery cost before agreeing it.",
                    """
## A discount spends margin

Module 1 asked for the full cost, including your time. Before a lower
price, subtract the delivery cost from that price. If little remains,
the discount is a gift of your week.

## Write the number

Original price, discounted price, delivery cost, and what remains.
If what remains cannot cover the hours, decline the discount or reduce
the scope.

## One discount is a precedent

The next customer in the same situation should get the same written
rule. If you would not want that, do not give the first discount.

## Tell the truth if you refuse

"That price is for a smaller scope" is a complete answer. You do not
need a long defence of the original number.
""",
                ),
            ],
            quiz(
                5,
                "Discounts",
                "Four questions on when a lower price is justified and how to keep it honest.",
                [
                    question(
                        "Which is a reason to lower a price?",
                        [
                            "The customer went quiet",
                            "The offer is smaller, under a written rule",
                            "You want the sale more than they do",
                            "The silence felt awkward",
                        ],
                        1,
                    ),
                    question(
                        "What should a lower price usually buy?",
                        [
                            "The same full scope, quietly",
                            "A smaller scope, written down",
                            "A promise to do extra work for free",
                            "A price that changes again tomorrow",
                        ],
                        1,
                    ),
                    question(
                        "What should you check before agreeing a discount?",
                        [
                            "Whether the lower price still covers delivery cost",
                            "Whether the customer seemed disappointed",
                            "Whether a competitor posted today",
                            "Whether you can avoid writing the reason down",
                        ],
                        0,
                    ),
                    question(
                        "What should you do if there is no written reason to discount?",
                        [
                            "Lower the price anyway",
                            "Restate the original price and what it includes",
                            "Hide the original price",
                            "Offer the full scope for free",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                "Write the Discount Rule",
                [
                    "The written reasons that may lower a price, and the reasons that may not.",
                    "The full offer and the smaller offer, each with its price.",
                    "One discount request, and the calculation of price minus delivery cost.",
                    "The answer you gave, and whether it followed the written rule.",
                    "The end date of any launch price.",
                ],
            ),
        ),
        module(
            6,
            "Raising the Price for Current Customers",
            "Changing a price without surprising the people who already buy.",
            [
                lesson(
                    "Tell Them Before the New Price Starts",
                    "Giving current customers notice, a date, and the reason.",
                    """
## A surprise increase feels like a broken promise

Module 2 said prices must rise over time. The rise is fair. The
surprise is not. Current customers should hear the new price, the date
it starts, and what they will still receive.

## Give enough notice to decide

A customer mid-delivery finishes at the price they agreed. The new
price applies to the next purchase, after a date you have stated.
Write that date in the notice.

## Say what is not changing

If the offer stays the same, say so. If the offer is improving, say
what is new. Do not dress a pure price rise as an upgrade.

## Keep the notice short

The new price, the date, what they receive, and how to ask a question.
A long apology invites a negotiation you already decided.
""",
                ),
                lesson(
                    "Honour Work Already Agreed",
                    "Finishing current orders at the old price.",
                    """
## The agreed price stands

A quote they accepted, or a package they already paid for, stays at
that price until the agreed work is done. Raising it mid-delivery is
the hidden change Module 3 rejected.

## List open agreements

Before the new price starts, list anyone with an open order or a
quoted price that has not expired. Mark the price that still applies.

## New work takes the new price

Once the notice date has passed, new work uses the new price. Do not
keep quoting the old number out of habit.

## If someone asks for the old price

Point to the notice and the date. A private exception without a
written rule recreates the discount problem from the previous module.
""",
                ),
                lesson(
                    "Watch What Happens After the Rise",
                    "Checking whether customers stayed, and whether the new price covers the work.",
                    """
## Expect some customers to leave

A price rise is a test. Some people will decline. That is information,
not automatically a reason to reverse the rise the same week.

## Count three things

- How many current customers continued.
- How many new customers accepted the new price.
- Whether delivery cost is covered with a margin you can live on.

## Do not reverse it because one person complained

One complaint is a conversation. A pattern of the right customers
leaving is a reason to review the offer, not only the number.

## Write the result

After a month, write the three counts and the decision: keep the
price, adjust the offer, or review again on a set date.
""",
                ),
            ],
            quiz(
                6,
                "Raising Prices",
                "Four questions on notice, honouring agreed work, and reviewing a price rise.",
                [
                    question(
                        "What should current customers receive before a price rise?",
                        [
                            "A surprise invoice at the new price",
                            "The new price, the start date, and what they will receive",
                            "Only an apology",
                            "A lower price for complaining",
                        ],
                        1,
                    ),
                    question(
                        "What price applies to work already agreed?",
                        [
                            "The new price, immediately",
                            "The price they already agreed, until that work is finished",
                            "Whatever the seller prefers that day",
                            "No price, until the work is done",
                        ],
                        1,
                    ),
                    question(
                        "What should you count after a price rise?",
                        [
                            "Only how many people complained",
                            "Customers who continued, new customers who accepted, and whether margin remains",
                            "Only follower counts",
                            "Only the competitor's reaction",
                        ],
                        1,
                    ),
                    question(
                        "What should you do if one customer complains?",
                        [
                            "Reverse the price the same day for everyone",
                            "Treat it as one conversation, and review only if the right customers leave as a pattern",
                            "Hide the new price",
                            "Offer a secret discount",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                "Raise the Price with Notice",
                [
                    "The notice: new price, start date, and what the customer receives.",
                    "The list of open agreements that stay at the old price.",
                    "Evidence that current customers were told before the new price started.",
                    "After the review period: customers who continued, new customers who accepted, and the margin.",
                    "The decision: keep the price, adjust the offer, or review again on a set date.",
                ],
            ),
        ),
        module(
            7,
            "One Offer, One Price",
            "Reducing a confusing set of prices to a small set a customer can choose from.",
            [
                lesson(
                    "Too Many Prices Hide the Offer",
                    "Seeing how a long price list makes the decision harder.",
                    """
## Choice can stall a purchase

Module 2 covered packaging. A small number of clear options helps.
A long list of near-identical prices makes the customer compare lines
instead of deciding whether the offer solves the problem.

## Count your current prices

Write every price you currently quote. If you cannot explain the
difference between two of them in one sentence, they should probably
be one offer.

## Keep at most three

For most small businesses, one main offer and at most two variations
is enough: a smaller scope, the main scope, and perhaps a larger one.
More than that is usually unfinished thinking.

## Remove a price that nobody buys

A price that has not been chosen in months is clutter. Retire it, and
tell anyone who was quoted it.
""",
                ),
                lesson(
                    "Make the Difference Between Options Obvious",
                    "Showing what changes when the price changes.",
                    """
## The customer should see the trade

If the higher price includes more sessions, a faster date, or a
larger group, say that beside the price. A higher number with no
visible difference looks arbitrary.

## Do not hide the main offer

Some price lists push a cheap option that is hard to buy, or a dear
option that is the only complete one. Module 3's test still applies:
the customer should know what they are paying and what they get.

## Use the same names everywhere

The option name on the page, in the message, and on the invoice
should match. Different names for the same option create doubt.

## Ask a customer to choose

Show the options to one person. If they cannot say what differs,
rewrite the options before you add another one.
""",
                ),
                lesson(
                    "Quote Only from the List",
                    "Stopping one-off prices that never make it onto the list.",
                    """
## A one-off quote becomes the real list

If you invent a price in conversation, the published list is no longer
what you charge. Quote from the list. If the list cannot cover the
request, say the request is outside the offer.

## Write a refusal for custom work

Custom work can exist, but it needs its own written scope and price
before it starts (ENT-205). It should not be a vague discount on the
main offer.

## Update the list in one place

When a price changes, change the page, the message template, and the
invoice line together. A list that disagrees with itself is worse
than a long list.

## Review the list once a quarter

Retire unused options. Confirm each remaining price still covers
delivery cost. Then stop. A quarterly review is enough.
""",
                ),
            ],
            quiz(
                7,
                "A Short Price List",
                "Four questions on limiting options, showing the difference, and quoting only from the list.",
                [
                    question(
                        "How many prices are usually enough for a small business?",
                        [
                            "As many as can fit on a page",
                            "One main offer and at most two variations",
                            "A new price for every conversation",
                            "None, until the customer names a number",
                        ],
                        1,
                    ),
                    question(
                        "What should a higher price show?",
                        [
                            "No difference, so the customer cannot compare",
                            "The visible difference in what the customer receives",
                            "A hidden fee",
                            "A different name for the same offer",
                        ],
                        1,
                    ),
                    question(
                        "What should you do if a request is outside the offer?",
                        [
                            "Invent a quiet discount",
                            "Say it is outside the offer, or write a separate scope and price",
                            "Do the extra work for free",
                            "Hide the published list",
                        ],
                        1,
                    ),
                    question(
                        "When a price changes, what should be updated together?",
                        [
                            "Only the invoice, later",
                            "The page, the message template, and the invoice line",
                            "Only the conversation",
                            "Nothing, until a customer notices",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                "Shorten the Price List",
                [
                    "Every price you currently quote, and the one-sentence difference between them.",
                    "The short list you will keep, with at most three options.",
                    "The visible difference beside each higher price.",
                    "Any price retired, and who was told.",
                    "One customer choosing from the list, and whether they could see the difference.",
                    "The quarterly review date.",
                ],
            ),
        ),
        module(
            8,
            "The Yearly Price Review",
            "Reviewing cost, margin, alternatives and acceptance once a year, then deciding.",
            [
                lesson(
                    "Gather the Five Facts",
                    "Collecting the inputs Module 3 named before changing anything.",
                    """
## The annual review

Module 3 listed the questions: delivery cost, margin, competitor
prices, whether the value you deliver has increased, and how many
prospects accepted. This lesson turns that into a page.

## Write the facts before the opinion

- Full delivery cost now, including your time.
- Current price and what remains after that cost.
- Two alternative prices your customer could actually choose.
- Any increase in the result you deliver.
- How many recent prospects accepted, and how many declined on price.

## Do not start from a feeling

"The price feels low" is not a fact. The page is. If a fact is
missing, the review waits until you have it.

## Date the page

A review without a date cannot be compared with next year's.
""",
                ),
                lesson(
                    "Decide: Hold, Raise, or Change the Offer",
                    "Choosing one action from the facts.",
                    """
## Three decisions

- **Hold**, if the margin is sound and the right customers are buying.
- **Raise**, if cost or value has moved and the notice rules from
  Module 6 will be followed.
- **Change the offer**, if customers decline because the scope does
  not match what they need, not only because of the number.

## One decision

Do not raise the price and rebuild the offer in the same week unless
the facts require both. A single change is easier to explain and to
review.

## Write the reason

One sentence from the page. If the sentence cannot be written, hold
the price and collect the missing fact.

## Set the next review date

Even a hold gets a date. Prices drift when nobody looks.
""",
                ),
                lesson(
                    "Keep the Price Practice After This Course",
                    "Leaving with a short set of rules that still apply next year.",
                    """
## The rules

Show the price and what it includes. Keep one price for the same
offer. Discount only for a written reason. Give notice before a rise.
Keep the list short. Review once a year.

## The customer test remains

Module 3's line still decides presentation: the customer knew what
they were paying, what for, and what happens next.

## Do not chase a clever price

A clear price that covers the work beats a psychological trick the
customer later resents. Test any presentation idea against real
acceptance, and drop it if people feel misled.

## The next sale is the check

When the next customer can read the price, accept or decline it
without confusion, and receive what the sentence promised, the
pricing work is doing its job.
""",
                ),
            ],
            quiz(
                8,
                "The Price Review",
                "Four questions on the yearly facts, the decision, and the pricing rules that remain.",
                [
                    question(
                        "What should the yearly review start from?",
                        [
                            "A feeling that the price is low",
                            "Delivery cost, margin, alternatives, value delivered, and recent acceptance",
                            "A competitor's logo",
                            "The highest price you can imagine",
                        ],
                        1,
                    ),
                    question(
                        "Which decisions can the review produce?",
                        [
                            "Hold, raise, or change the offer",
                            "Always raise, regardless of the facts",
                            "Hide the price for a year",
                            "Add as many new prices as possible",
                        ],
                        0,
                    ),
                    question(
                        "What should happen even if the price is held?",
                        [
                            "The next review date is set",
                            "The price is hidden",
                            "Every customer is offered a discount",
                            "The review page is deleted",
                        ],
                        0,
                    ),
                    question(
                        "What still decides whether a price presentation is acceptable?",
                        [
                            "Whether the customer knew what they were paying, what for, and what happens next",
                            "Whether the price ends in a 9",
                            "Whether a competitor uses the same trick",
                            "Whether the page looks expensive",
                        ],
                        0,
                    ),
                ],
            ),
            assignment(
                8,
                "Run the Yearly Price Review",
                [
                    "The dated review page: delivery cost, price, remainder, two alternatives, value change, and recent acceptance.",
                    "The decision: hold, raise, or change the offer.",
                    "The one-sentence reason taken from the page.",
                    "If the price rose, the notice sent to current customers.",
                    "The next review date.",
                    "One recent sale checked against the test: the customer knew the price, what it covered, and what happened next.",
                ],
            ),
        ),
    ],
    "ENT-208": [
        module(
            4,
            "Count Every Acquisition Cost",
            "Including the costs founders usually leave out when they calculate what a customer costs.",
            [
                lesson(
                    "List What Was Spent to Get Customers",
                    "Adding ads, tools, time and discounts into one period's acquisition cost.",
                    """
## Module 1 said the number is usually too low

Founders count the ad spend and forget the rest. This lesson builds
the fuller list for one period, such as a month.

## What belongs in the list

- Money paid for ads or promotion.
- Tools used only to find or win customers.
- Discounts given only to win the first sale.
- Your hours spent on outreach, priced at what that time is worth
  to the business.
- Partner commissions for customers acquired in the period (ENT-211).

## What does not belong

Delivery cost after the customer has bought belongs in lifetime
value, not in acquisition cost. Mixing them hides both numbers.

## Divide by customers actually acquired

Use customers who bought, not people who merely enquired. An enquiry
is not yet a customer.
""",
                ),
                lesson(
                    "Separate Paid Cost from Your Own Hours",
                    "Keeping cash spend and time spend visible, even when both count.",
                    """
## Two piles

Cash spent can empty the account. Hours spent can empty the week.
Both belong in the total, and both should also be visible separately.
A channel that looks cheap in cash can be expensive in hours.

## Write both numbers

Paid acquisition cost per customer. Hours acquisition cost per
customer. Then the combined number. Module 1's definition uses the
combined spend. The split tells you what to change.

## Do not price your hours at zero

If your time is entered as zero, outreach will always look free, and
you will choose it even when it crowds out delivery (ENT-112).

## Use the same period for both

Count spend and customers from the same month. Mixing a quiet month
of spend with a busy month of sales produces a flattering lie.
""",
                ),
                lesson(
                    "Recalculate When the Channel Changes",
                    "Updating the number instead of keeping last season's figure.",
                    """
## A channel's cost moves

Ad prices change. A partner stops sending referrals. Your hours per
conversation rise. Last quarter's acquisition cost is not this
quarter's.

## Recalculate monthly while a channel is new

For the first three months of a paid channel, recalculate each month.
After that, the monthly page in the last module is enough.

## Write the date beside the number

An undated acquisition cost gets reused long after it stopped being
true.

## Use the new number before spending more

Do not increase spend on a channel until the latest cost is written.
Module 2 said paid acquisition waits until you know what a customer
is worth. It also waits until you know what the latest customer cost.
""",
                ),
            ],
            quiz(
                4,
                "Full Acquisition Cost",
                "Four questions on what to include, how to separate cash and hours, and when to recalculate.",
                [
                    question(
                        "Which cost belongs in acquisition cost?",
                        [
                            "The cost of delivering work after the customer has bought",
                            "Your hours spent winning the customer, priced honestly",
                            "Rent that continues whether or not you win customers",
                            "The customer's lifetime spend",
                        ],
                        1,
                    ),
                    question(
                        "Why keep cash spend and hour spend visible separately?",
                        [
                            "A channel can look cheap in cash and still consume the week",
                            "Hours never count",
                            "Cash spend should be ignored",
                            "The two numbers must always be equal",
                        ],
                        0,
                    ),
                    question(
                        "What should you divide the spend by?",
                        [
                            "Everyone who enquired",
                            "Customers who actually bought",
                            "Followers gained",
                            "Messages sent",
                        ],
                        1,
                    ),
                    question(
                        "When should a new paid channel's cost be recalculated?",
                        [
                            "Never, once the first estimate exists",
                            "Each month for the first three months",
                            "Only after a year",
                            "Only if sales are good",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                "Calculate the Full Acquisition Cost",
                [
                    "One month's acquisition costs: ads, tools, discounts, commissions, and outreach hours.",
                    "The number of customers who bought in that month.",
                    "Paid cost per customer, hour cost per customer, and the combined cost.",
                    "The date of the calculation.",
                    "Any cost you had previously left out.",
                ],
            ),
        ),
        module(
            5,
            "Payback, Not Only the Ratio",
            "Checking how long it takes for a customer's margin to repay what they cost to win.",
            [
                lesson(
                    "Lifetime Value Is Margin Over Time",
                    "Using gross margin, and not treating a hoped-for lifetime as already earned.",
                    """
## Module 1 defined lifetime value as margin

Revenue is not the value. Delivery cost comes out first. This lesson
keeps that rule and adds time.

## A lifetime is not known on day one

If customers usually stay four months, do not calculate as if they
stay four years. Use the stay you have actually seen. If you have
not seen it yet, say the figure is an estimate and keep it modest.

## Write the monthly margin

Price minus delivery cost, for one month or one repeat purchase.
Then multiply by the months or purchases you can support with
records.

## Mark estimates as estimates

A new business may have only two months of history. Write "estimate"
beside the number so you do not spend as if it were proven.
""",
                ),
                lesson(
                    "Count the Months to Pay Back",
                    "Seeing how long acquisition cost takes to earn back from margin.",
                    """
## The payback period

Divide acquisition cost by the monthly margin. The result is the
number of months before that customer has repaid what they cost to
win.

## Why the wait matters

If payback takes longer than your cash can wait, a growing number of
customers can still empty the account. ENT-110 made the same point
about cash arriving late.

## Compare with how long customers stay

If customers usually leave before payback, the channel loses money
even if the eventual lifetime value looks large on paper.

## Write both numbers

Payback months, and typical stay. If payback is longer than the stay,
stop increasing spend on that channel.
""",
                ),
                lesson(
                    "Do Not Spend Ahead of Payback",
                    "Keeping acquisition spend inside what cash and evidence can carry.",
                    """
## Growth can be a cash problem

Winning customers faster than they repay acquisition cost feels like
success and behaves like a leak. Module 1 said lifetime value must
comfortably exceed acquisition cost. Payback says when that comfort
arrives.

## Set a spend limit

For a paid channel, set the most you will spend this month. The limit
comes from cash you can wait to recover, not from the hope of a long
lifetime.

## Recheck after the first repayments

When the first customers have stayed long enough to repay, compare
the real payback with the estimate. If real payback is longer, lower
the spend.

## Keep delivery quality while you acquire

Spending on acquisition while delivery slips creates customers who
leave before payback. Retention is part of the payback, which Module 3
already argued.
""",
                ),
            ],
            quiz(
                5,
                "Payback",
                "Four questions on margin, payback months, and not spending ahead of repayment.",
                [
                    question(
                        "What should lifetime value use?",
                        [
                            "Revenue, ignoring delivery cost",
                            "Gross margin, over a stay supported by records or a modest estimate",
                            "The longest stay you can imagine",
                            "Acquisition cost alone",
                        ],
                        1,
                    ),
                    question(
                        "How is payback calculated?",
                        [
                            "Acquisition cost divided by monthly margin",
                            "Revenue divided by followers",
                            "Lifetime value plus acquisition cost",
                            "Ad spend divided by messages sent",
                        ],
                        0,
                    ),
                    question(
                        "What should you do if payback takes longer than customers usually stay?",
                        [
                            "Increase spend on that channel",
                            "Stop increasing spend on that channel",
                            "Ignore the stay and use a longer lifetime",
                            "Count revenue instead of margin",
                        ],
                        1,
                    ),
                    question(
                        "What should an invoice or a hoped-for lifetime not be treated as?",
                        [
                            "A reason to mark an estimate as proven",
                            "A number that can be reviewed later",
                            "Something to write down",
                            "A figure to compare with acquisition cost",
                        ],
                        0,
                    ),
                ],
            ),
            assignment(
                5,
                "Calculate Payback",
                [
                    "Monthly margin: price minus delivery cost.",
                    "The stay used, and whether it comes from records or is marked as an estimate.",
                    "Lifetime value from that margin and stay.",
                    "Acquisition cost, and the payback in months.",
                    "The typical stay beside the payback.",
                    "The spend limit for the month, based on cash you can wait to recover.",
                ],
            ),
        ),
        module(
            6,
            "A Channel That Has Earned Its Spend",
            "Increasing spend only on a channel whose customers repay what they cost.",
            [
                lesson(
                    "Judge a Channel by Customers Who Paid",
                    "Measuring a channel by buyers and margin, not by attention.",
                    """
## Attention is not acquisition

Module 2 listed channels. A channel earns its place when it produces
customers who pay, and when those customers' margin covers the cost
of winning them.

## Count for one channel

- Customers acquired from that channel this month.
- Acquisition cost for that channel.
- How many of those customers paid again, if enough time has passed.

## Do not blend a good channel with a bad one

A blended acquisition cost can hide a paid channel that loses money.
Keep the paid channel's number separate, as the monthly dashboard in
Module 3 asked.

## Stop a channel that cannot show buyers

If a channel has run for the test period you set and produced
attention but no buyers, stop spending on it. Write the decision.
""",
                ),
                lesson(
                    "Increase Spend in Small Steps",
                    "Raising a paid budget only after the current spend is paying back.",
                    """
## Module 2 said paid spend amplifies what already works

Do not double a budget because one week looked good. Increase by a
small step, then recalculate acquisition cost and payback.

## Write the step before you take it

"If payback stays under ___ months, increase the monthly spend from
___ to ___." The rule stops a hopeful afternoon from becoming the
budget.

## Watch whether cost rises with spend

Sometimes the next customers cost more than the first ones. If the
new acquisition cost breaks payback, return to the previous spend.

## Keep organic work while paid spend runs

Paid spend does not replace referrals or conversations. If the
organic channel was the proof, keep doing it.
""",
                ),
                lesson(
                    "Prefer the Channel Customers Already Trust",
                    "Putting referral and word of mouth ahead of a larger paid bet.",
                    """
## Module 2 called referrals the best channel

They cost little, convert well, and those customers often stay.
Before increasing paid spend, ask whether you have asked current
customers for a referral.

## Make the ask specific

"If you know one person with this same problem, you can introduce
us." A vague "tell your friends" is easy to ignore.

## Record referred customers separately

Their acquisition cost and their stay are the comparison for every
paid channel. If referrals are working, protect the time they need.

## Paid spend is a tool, not a status

A business that grows by referral is not behind a business that buys
ads. The numbers decide, not the appearance of growth.
""",
                ),
            ],
            quiz(
                6,
                "Earned Spend",
                "Four questions on judging a channel, increasing spend slowly, and preferring trusted referrals.",
                [
                    question(
                        "What shows that a channel has earned its spend?",
                        [
                            "It produced attention",
                            "It produced paying customers whose margin covers the cost of winning them",
                            "It used a large budget",
                            "It increased follower counts",
                        ],
                        1,
                    ),
                    question(
                        "How should a paid budget be increased?",
                        [
                            "Doubled after one good week",
                            "In a small written step, then recalculated",
                            "To the maximum the platform allows",
                            "Before payback is known",
                        ],
                        1,
                    ),
                    question(
                        "What should you do if the next customers cost more and payback breaks?",
                        [
                            "Increase spend again",
                            "Return to the previous spend",
                            "Stop counting acquisition cost",
                            "Blend the channel with a cheaper one so the number looks better",
                        ],
                        1,
                    ),
                    question(
                        "What should you try before increasing paid spend?",
                        [
                            "A specific referral ask to current customers",
                            "A second paid channel at the same time",
                            "A larger untested budget",
                            "Hiding the acquisition cost",
                        ],
                        0,
                    ),
                ],
            ),
            assignment(
                6,
                "Test One Channel",
                [
                    "One channel's customers, acquisition cost, and repeat payment if enough time has passed.",
                    "The paid channel's cost kept separate from the blended cost.",
                    "The written rule for any spend increase.",
                    "The result after a small increase, or the decision not to increase.",
                    "The referral ask you made, and any referred customer recorded separately.",
                ],
            ),
        ),
        module(
            7,
            "Keep the Customers You Paid For",
            "Protecting lifetime value by helping customers reach the result they bought.",
            [
                lesson(
                    "The First Week Decides the Stay",
                    "Getting a new customer to the first useful result quickly.",
                    """
## Module 3 put onboarding first

A customer who does not reach a useful result soon has little reason
to stay, however much they cost to win. Acquisition spend is wasted
if the first week is confusing.

## Define the first result

Write the result a new customer should reach in the first week. Not
"they received a welcome". A result they can recognise.

## Remove one unnecessary step

Walk through the first week as the customer. Remove one step that
does not help them reach that result.

## Check in once

A personal check-in in the first week is enough to learn whether they
are stuck. Do not turn it into a daily chase.
""",
                ),
                lesson(
                    "Notice a Customer Who Has Gone Quiet",
                    "Seeing silence early, while there is still time to help.",
                    """
## Silence is a signal

A customer who stops using the work, stops replying, or misses a
session may be about to leave. Module 3 said retention beats
acquisition. This is the practical moment.

## Write the quiet rule

For example: no use or no reply for fourteen days. The rule depends
on the offer. Write the one that fits yours.

## Ask one useful question

"Did you get stuck on the first step?" is better than "just checking
in". Offer the next useful action.

## Do not discount as the first response

A quiet customer may need help, not a lower price. Ask first. A
discount given before the problem is known spends margin and may
miss the reason.
""",
                ),
                lesson(
                    "Count Who Stayed",
                    "Measuring retention so lifetime value is based on customers, not hope.",
                    """
## A simple monthly count

- Customers at the start of the month.
- New customers.
- Customers who left.
- Customers at the end.

## Leaving needs a definition

Write what counts as leaving: a cancelled repeat, no purchase for a
set period, or an explicit goodbye. Use the same definition each
month.

## Ask one leaver why

If someone leaves, ask once. Record their reason in their words. Do
not argue them into staying in that message.

## Feed the reason back

If the same reason repeats, the fix is in delivery or onboarding,
not in more acquisition spend.
""",
                ),
            ],
            quiz(
                7,
                "Keeping Customers",
                "Four questions on the first week, quiet customers, and counting who stayed.",
                [
                    question(
                        "What should a new customer reach in the first week?",
                        [
                            "Only a welcome message",
                            "A useful result they can recognise",
                            "A request for a referral before any result",
                            "A discount offer",
                        ],
                        1,
                    ),
                    question(
                        "What should you do first when a customer goes quiet?",
                        [
                            "Offer a discount immediately",
                            "Ask one useful question about whether they got stuck",
                            "Stop delivery without asking",
                            "Count them as a new acquisition",
                        ],
                        1,
                    ),
                    question(
                        "What does a monthly retention count need?",
                        [
                            "A written definition of leaving, used the same way each month",
                            "Only the number of new customers",
                            "A hoped-for lifetime",
                            "The ad spend alone",
                        ],
                        0,
                    ),
                    question(
                        "If the same leaving reason repeats, where is the fix?",
                        [
                            "In more acquisition spend",
                            "In delivery or onboarding",
                            "In a louder advertisement",
                            "In deleting the retention count",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                "Improve the First Month",
                [
                    "The first useful result a new customer should reach, and by when.",
                    "One unnecessary step removed from the first week.",
                    "The quiet rule, and one check-in question.",
                    "The monthly count: start, new, left, and end.",
                    "The definition of leaving.",
                    "One leaver's reason, in their words, and the fix if the reason is repeating.",
                ],
            ),
        ),
        module(
            8,
            "The Monthly Numbers Page",
            "Reviewing acquisition, lifetime value, payback and retention on one page.",
            [
                lesson(
                    "Six Numbers, Once a Month",
                    "Using the dashboard Module 3 named, with the fuller costs from this course.",
                    """
## The page

Module 3 listed six numbers: new customers, customers who left,
acquisition cost, lifetime value, payback, and revenue from existing
customers. Put them on one page, dated.

## Use the fuller acquisition cost

Include hours and commissions, as Module 4 required. A page built
from ad spend alone will flatter the month.

## Mark estimates

If lifetime value still rests on a short history, write "estimate".
Do not spend as if the estimate were a record.

## The page is allowed to be quiet

If the numbers are sound, the review ends. A monthly page that always
creates a new campaign is not a review.
""",
                ),
                lesson(
                    "Change One Thing",
                    "Acting on the weakest number without rebuilding every channel.",
                    """
## Find the weak number

If acquisition cost rose, look at the channel. If customers left,
look at onboarding. If payback lengthened, look at margin or stay.
Change the cause, not every number at once.

## One action for next month

Write it: a smaller paid step, a first-week fix, a referral ask, or
a stop on a channel. One action can be checked next month.

## Do not increase spend to hide a retention problem

More new customers do not repair customers who leave before payback.
Fix the stay first.

## Put the action on the same page

Next month, the first question is whether that action happened.
""",
                ),
                lesson(
                    "Keep the Two Numbers in View",
                    "Ending the course with the comparison that decides acquisition spend.",
                    """
## The comparison

Lifetime value must comfortably exceed acquisition cost, and payback
must fit inside the time customers actually stay. Both checks stay.

## Do not acquire what you cannot keep

A month of new customers who leave immediately makes both numbers
worse. Retention work is acquisition work, delayed.

## Review on a set day

Put the monthly page on the calendar. A number nobody looks at does
not protect the business.

## Then return to the customer

The numbers describe customers. They do not replace the first-week
result, the useful reply, or the delivery. After the page is updated,
that work is still the job.
""",
                ),
            ],
            quiz(
                8,
                "The Numbers Page",
                "Four questions on the monthly page, changing one cause, and keeping acquisition tied to retention.",
                [
                    question(
                        "Which set belongs on the monthly page?",
                        [
                            "Followers, likes and impressions",
                            "New customers, customers who left, acquisition cost, lifetime value, payback, and revenue from existing customers",
                            "Only ad spend",
                            "Only hoped-for lifetime value",
                        ],
                        1,
                    ),
                    question(
                        "What should you change when customers leave before payback?",
                        [
                            "Increase acquisition spend to hide the leaving",
                            "The onboarding or delivery cause",
                            "The definition of a customer, so leaving disappears",
                            "Nothing, if new customers are arriving",
                        ],
                        1,
                    ),
                    question(
                        "How many actions should next month carry?",
                        [
                            "As many as the page has numbers",
                            "One, written on the same page",
                            "None, even if payback is broken",
                            "A new channel every week",
                        ],
                        1,
                    ),
                    question(
                        "What must stay true before acquisition spend grows?",
                        [
                            "Lifetime value comfortably exceeds acquisition cost, and payback fits the real stay",
                            "The advertisement looks professional",
                            "A competitor is also advertising",
                            "The estimate has not been checked",
                        ],
                        0,
                    ),
                ],
            ),
            assignment(
                8,
                "Review the Monthly Numbers",
                [
                    "The dated page with the six numbers, using the fuller acquisition cost.",
                    "Any lifetime value marked as an estimate.",
                    "The weakest number, and the cause.",
                    "The one action for next month, written on the page.",
                    "Whether payback fits inside the typical stay.",
                    "The calendar date of the next review.",
                ],
            ),
        ),
    ],
    "ENT-209": [
        module(
            4,
            "Permission Before the First Send",
            "Collecting an address only with a clear agreement, and keeping a record of that agreement.",
            [
                lesson(
                    "Say What They Are Agreeing To",
                    "Telling people what you will send, how often, and how to stop, before you take the address.",
                    """
## Module 1 said the rules differ by country

Email and personal data are regulated. The rules that apply depend on
where you are and where the recipient is. This lesson does not replace
those rules. It sets the habit of asking clearly. Check the official
rules that apply to you before you collect addresses.

## The form should say three things

- What you will send.
- How often, roughly.
- How they can stop.

If the form hides those three things, the address was not given
freely.

## Do not add a bought list

A list of people who never agreed to hear from you is not your list.
Module 1 already separated marketing email from cold outreach. Do not
blur them.

## Keep the record

Store the date, the source, and the words they agreed to. If someone
asks later why you wrote, the record is the answer.
""",
                ),
                lesson(
                    "Make Leaving as Easy as Joining",
                    "Giving every marketing email a clear way to unsubscribe.",
                    """
## Leaving is part of consent

A person who cannot find how to stop has not been given a real
choice. Put the unsubscribe line in every marketing email, in words
a reader can see.

## Honour it promptly

When someone unsubscribes, stop the marketing messages. Do not send
"one last" promotion after they have left. Check the timing the
applicable rules require, and do not delay beyond it.

## A reply asking to stop counts

If someone writes "please stop", treat that as an unsubscribe even
if they did not use the link. Record the date.

## Do not make them explain

They do not owe a reason. Asking why is optional. Blocking the exit
until they answer is not.
""",
                ),
                lesson(
                    "Separate Customers from the Marketing List",
                    "Knowing which messages are about an order and which are promotion.",
                    """
## An order message is not a newsletter

A receipt, a delivery date, or a reply about work they bought is
about that order. Do not slip a promotion into it and call the whole
message necessary.

## Marketing needs the marketing permission

If they bought from you but did not agree to marketing, send only
what the order requires. The purchase is not automatically a
subscription. Confirm what the rules that apply to you allow, and
when in doubt, ask.

## Keep two lists if you need both

One list of people you may market to. One record of customers you
may contact about their order. Mixing them is how an unsubscribe
gets ignored by mistake.

## Write which list a new address joins

At the moment you collect it, mark the purpose. A later guess is
not a record.
""",
                ),
            ],
            quiz(
                4,
                "Permission",
                "Four questions on clear consent, easy unsubscribing, and separating order messages from marketing.",
                [
                    question(
                        "What should a signup form say before taking an address?",
                        [
                            "Only the business name",
                            "What you will send, roughly how often, and how to stop",
                            "That unsubscribing is not possible",
                            "That buying once means marketing forever",
                        ],
                        1,
                    ),
                    question(
                        "What should you do if someone writes asking you to stop?",
                        [
                            "Send one last promotion",
                            "Treat it as an unsubscribe and record the date",
                            "Ask them to explain before you stop",
                            "Move them to a bought list",
                        ],
                        1,
                    ),
                    question(
                        "Is a purchase automatically permission to send marketing?",
                        [
                            "Yes, in every case",
                            "No. An order message is not a newsletter, and marketing needs its own permission",
                            "Yes, if the receipt is short",
                            "Only if they did not reply",
                        ],
                        1,
                    ),
                    question(
                        "What should you check before collecting addresses?",
                        [
                            "Only what a competitor's form says",
                            "The official email and data rules that apply to you and the recipient",
                            "Nothing, if the list is small",
                            "Whether the addresses were cheap to buy",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                "Collect Addresses with Permission",
                [
                    "The signup wording: what you send, how often, and how to stop.",
                    "Where you checked the rules that apply to you.",
                    "The consent record: date, source, and the words agreed.",
                    "The unsubscribe line used in a marketing email.",
                    "How an order message stays separate from marketing.",
                    "What you did, or would do, when someone asks to stop.",
                ],
            ),
        ),
        module(
            5,
            "One Useful Email",
            "Writing a message that is worth reading even if the reader buys nothing.",
            [
                lesson(
                    "Open with the Useful Point",
                    "Giving the reader the answer before asking for anything.",
                    """
## Module 2 set the standard

Every message should be worth the reader's time on its own. This
lesson practises one such message.

## The first lines

Say the useful point immediately: a step, a checklist, or an answer
to a question customers ask. Do not open with a long greeting and a
sale.

## One point

A single email that tries to teach five things teaches none of them.
Choose the one question this message answers.

## The sale can wait until the end

If there is an offer, put it after the useful point, in one or two
sentences. The reader who wants only the help can stop there.
""",
                ),
                lesson(
                    "Write a Subject Line That Matches the Email",
                    "Using a plain subject so the message is not a trick.",
                    """
## The subject is a promise

If the subject says "the checklist" and the email is only a discount,
the reader learns not to open the next one. Match the subject to the
useful point.

## Keep it short and specific

"Three questions to ask before you raise a price" is a subject.
"You will not believe this" is a trick. Module 3 of ENT-207 rejected
presentation that hides what the customer is getting. The same
honesty applies here.

## Do not fake a reply

A subject that looks like a personal reply, when it is a bulk
promotion, spends trust. Write a subject that is true.

## Test it on yourself

Read only the subject, then the first lines. If they do not match,
rewrite one of them.
""",
                ),
                lesson(
                    "Send It to the People It Is For",
                    "Using the list's purpose so the email is relevant.",
                    """
## Module 2 covered segmentation

Not every subscriber needs every message. If the email is for people
who asked about one problem, send it to them.

## Do not send to people who left

Before sending, exclude unsubscribed addresses. A send that ignores
the leave record breaks the previous module.

## Write the send date and the audience

Record who received it and when. The record is how you avoid sending
the same useful email twice by accident, and how you answer "why did
I get this?"

## Read the replies

A reply is the most useful measure Module 3 named. Answer it. A list
that never receives a human reply is a broadcast, not a relationship.
""",
                ),
            ],
            quiz(
                5,
                "A Useful Email",
                "Four questions on opening with help, matching the subject, and sending to the right people.",
                [
                    question(
                        "What should the first lines of the email do?",
                        [
                            "Hide the point until the sale",
                            "Give the useful answer",
                            "Ask for a purchase immediately",
                            "Apologise for writing",
                        ],
                        1,
                    ),
                    question(
                        "What should the subject line do?",
                        [
                            "Promise something the email does not contain",
                            "Match the useful point of the email",
                            "Look like a personal reply when it is a bulk promotion",
                            "Hide the topic",
                        ],
                        1,
                    ),
                    question(
                        "Who should receive the email?",
                        [
                            "Everyone, including people who unsubscribed",
                            "The people it is for, excluding anyone who left",
                            "A bought list",
                            "Only people who already complained",
                        ],
                        1,
                    ),
                    question(
                        "What is the most useful response to watch?",
                        [
                            "A reply, which you then answer",
                            "Only the open count",
                            "The number of images in the email",
                            "How quickly you sent it",
                        ],
                        0,
                    ),
                ],
            ),
            assignment(
                5,
                "Send One Useful Email",
                [
                    "The one question the email answers.",
                    "The subject line, and the first lines that match it.",
                    "Where any offer appears, after the useful point.",
                    "Who received it, and confirmation that unsubscribed addresses were excluded.",
                    "The send date.",
                    "Any reply, and the answer you sent.",
                ],
            ),
        ),
        module(
            6,
            "A Short Welcome Sequence",
            "Sending a few planned emails after someone joins, then returning to the normal rhythm.",
            [
                lesson(
                    "Three Emails Are Enough to Start",
                    "Welcoming a new subscriber without flooding them.",
                    """
## Module 2 described sequences

A sequence is written once and sent after someone joins. Start with
three emails, not twelve.

## What the three can do

1. Deliver what you promised when they signed up.
2. Answer the question new people most often ask.
3. Say how to get help, and how to stop.

## Space them

A day or a few days apart is enough. Three emails in one hour is a
flood, and floods produce unsubscribes.

## Write the promise into the first email

If the signup offered a checklist, the first email contains the
checklist. Do not make them hunt for it.
""",
                ),
                lesson(
                    "Stop the Sequence When They Buy or Leave",
                    "Preventing a welcome email from arriving after the reason for it has passed.",
                    """
## A buyer does not need the same welcome

If someone buys during the sequence, stop the remaining promotional
welcome emails. They may still need order messages. Those are
separate, as Module 4 said.

## A leaver gets nothing further

If they unsubscribe, the sequence stops. Check that your sending
tool actually does this. A sequence that continues after an
unsubscribe is a failure of the setup, not a small mistake.

## Do not restart the sequence because they went quiet

Quiet is not a new signup. The normal rhythm from Module 2 resumes
after the three emails.

## Write the stop rules beside the sequence

Buy, leave, or finish the three. Those are the stops.
""",
                ),
                lesson(
                    "Review the Sequence After Twenty Signups",
                    "Changing one email if new subscribers are not reaching the promised result.",
                    """
## Look at replies and unsubscribes

After about twenty people have entered the sequence, read the
replies and count unsubscribes after each email.

## Fix the email that causes the problem

If the second email produces the unsubscribes, rewrite that one.
Do not add a fourth email to compensate.

## Check that the promise arrived

Ask one new subscriber whether they received what the form offered.
If they did not, the first email is broken, whatever the open rate
says.

## Then leave it

A welcome sequence that works should be left alone. Rewriting it
every week resets the test.
""",
                ),
            ],
            quiz(
                6,
                "Welcome Sequence",
                "Four questions on a short welcome sequence, stopping it, and reviewing it.",
                [
                    question(
                        "How many welcome emails are enough to start?",
                        [
                            "Twelve",
                            "Three",
                            "One every hour",
                            "None, if the form collected the address",
                        ],
                        1,
                    ),
                    question(
                        "What should the first email contain?",
                        [
                            "A longer sales pitch",
                            "What the signup promised",
                            "A request to buy before any help",
                            "Nothing, until they ask again",
                        ],
                        1,
                    ),
                    question(
                        "When should the welcome sequence stop?",
                        [
                            "Never",
                            "When they buy, leave, or the three emails are finished",
                            "Only after a year",
                            "When they reply with a question",
                        ],
                        1,
                    ),
                    question(
                        "What should you do if one email causes unsubscribes?",
                        [
                            "Add more emails",
                            "Rewrite that email",
                            "Hide the unsubscribe link",
                            "Send the sequence twice",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                "Write the Welcome Sequence",
                [
                    "The three emails, and the gap between them.",
                    "The promised item, delivered in the first email.",
                    "The stop rules: bought, left, or finished.",
                    "Evidence that an unsubscribe stops the sequence.",
                    "After signups, replies and unsubscribes per email, or the date you will check.",
                    "Any rewrite of the email that caused a problem.",
                ],
            ),
        ),
        module(
            7,
            "Keep the List Clean",
            "Removing people who left, and not mailing addresses that no longer want the messages.",
            [
                lesson(
                    "Honour Every Leave Before the Next Send",
                    "Checking the unsubscribe record before each marketing email.",
                    """
## The check is part of sending

Before a marketing send, confirm that unsubscribed addresses are
excluded. Do this every time, not only when you remember.

## Include manual requests

The person who replied "stop" belongs on the same exclude list as
the person who clicked the link.

## Do not re-add them quietly

Someone who left is not added back because a new form was imported.
If they later sign up again themselves, that new consent is a new
record, with a new date.

## Keep the leave record

Store the address and the date they left. The record protects them
and protects you if the send is questioned.
""",
                ),
                lesson(
                    "Stop Mailing Addresses That Never Engage",
                    "Reducing sends to people who have ignored the list for a long time.",
                    """
## A silent address is not proof of interest

Module 3 said open rates are imperfect. Still, an address that has
not opened or clicked for many months is unlikely to want more of
the same. Continuing to mail it can harm delivery for everyone else.

## Write a quiet rule

For example: no open, click or reply for six months. The period
should fit how often you send. Then send one plain note asking
whether they still want the emails.

## If they do not answer, stop

Do not keep them on the marketing list out of hope. Record the date
you stopped.

## Do not use this rule to skip consent

Cleaning a list does not allow you to add new people who never
agreed. It only removes people who are no longer engaging.
""",
                ),
                lesson(
                    "Protect the List as Personal Data",
                    "Limiting who can see the addresses and where the list is stored.",
                    """
## Addresses are personal data

Module 1 said personal data is regulated. Treat the list as
something you hold for a stated purpose, not as a file to pass
around.

## Limit access

Only people who need the list to send or to honour unsubscribes
should have it. Do not paste it into a public document or a shared
chat.

## Do not sell or swap the list

Addresses given to you were not given to a stranger. Sharing them
needs a lawful basis and, where required, the person's agreement.
If you are unsure, do not share, and ask a qualified adviser.

## Say where the list lives

Write the place the list is stored and who can open it. A list
nobody can account for is a list you cannot protect.
""",
                ),
            ],
            quiz(
                7,
                "A Clean List",
                "Four questions on honouring unsubscribes, stopping silent addresses, and protecting the list.",
                [
                    question(
                        "When should unsubscribed addresses be excluded?",
                        [
                            "Before every marketing send",
                            "Only once a year",
                            "Only if the person complains twice",
                            "Never, if the email is useful",
                        ],
                        0,
                    ),
                    question(
                        "What should you do if a long-silent subscriber does not answer a note asking if they still want the emails?",
                        [
                            "Keep mailing them",
                            "Stop the marketing sends and record the date",
                            "Sell the address",
                            "Send more often",
                        ],
                        1,
                    ),
                    question(
                        "Who should be able to open the list?",
                        [
                            "Anyone who asks",
                            "Only people who need it to send or to honour unsubscribes",
                            "A public chat group",
                            "A partner, without checking the rules",
                        ],
                        1,
                    ),
                    question(
                        "What does cleaning a list not allow?",
                        [
                            "Removing people who left",
                            "Adding people who never agreed to hear from you",
                            "Recording the date someone left",
                            "Excluding a manual stop request",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                "Clean the List",
                [
                    "The exclude check done before a marketing send.",
                    "The leave record, including manual stop requests.",
                    "The quiet rule, and any address stopped after no reply.",
                    "Where the list is stored, and who can open it.",
                    "A note that the list is not sold or swapped without a lawful basis.",
                ],
            ),
        ),
        module(
            8,
            "The Monthly List Check",
            "Reviewing consent, usefulness, replies and list health once a month.",
            [
                lesson(
                    "Five Checks on One Page",
                    "Reviewing the list without turning email into a daily project.",
                    """
## The monthly page

- New subscribers, with consent recorded.
- Unsubscribes honoured.
- Emails sent, and whether each had a useful point.
- Replies received and answered.
- Any delivery problem noticed.

## Module 3 named the measures

List growth, clicks, replies and unsubscribes matter more than a
flattering open rate. Put those on the page.

## A high unsubscribe after one email is a signal

It may mean the subject promised the wrong thing, or the email was
only a sale. Write the signal. Do not ignore it because the list
still grew.

## Date the page

Next month's check starts from this page.
""",
                ),
                lesson(
                    "Change One Habit",
                    "Fixing the single email problem the month revealed.",
                    """
## Choose the weakest check

If consent records are missing, fix the form. If replies went
unanswered, answer them before sending more. If every email was a
promotion, the next one is useful and has no sale.

## One change

Write the change. Do not redesign the whole list in the same week.
A single change can be checked next month.

## Do not buy a list to repair a weak month

A bought list fails the permission rule. Growth comes from a clear
offer on the form, not from addresses that never agreed.

## Tell no one a vanity number

If someone asks how email is going, answer with replies, useful
sends, and unsubscribes honoured. Those are the business facts.
""",
                ),
                lesson(
                    "Keep Email as a Channel You Own",
                    "Ending the course with the habits that keep the list lawful and useful.",
                    """
## The habits

Ask clearly. Honour every stop. Send useful emails. Keep the welcome
short. Clean the list. Review once a month.

## Ownership is not permission to ignore the rules

Module 1 said you own the list in a way you do not own a social
platform. Ownership increases the duty, because the addresses sit
with you.

## Cold outreach stays separate

Module 3 said cold outreach is a different activity with different
rules. Do not move people from a cold message onto the marketing
list unless they agree.

## The reader is the test

When a subscriber can tell what they agreed to, receives something
useful, and can leave without a fight, the list is being run
properly.
""",
                ),
            ],
            quiz(
                8,
                "The List Check",
                "Four questions on the monthly email review and the habits that keep a list lawful.",
                [
                    question(
                        "What belongs on the monthly list page?",
                        [
                            "Only the open rate",
                            "Consent recorded, unsubscribes honoured, useful sends, replies, and delivery problems",
                            "A bought list added that month",
                            "Follower counts",
                        ],
                        1,
                    ),
                    question(
                        "What should you not do to repair a weak month?",
                        [
                            "Fix the signup form",
                            "Buy a list of people who never agreed",
                            "Answer unanswered replies",
                            "Send a useful email",
                        ],
                        1,
                    ),
                    question(
                        "What does owning the list increase?",
                        [
                            "The duty to follow the rules and protect the addresses",
                            "The right to ignore unsubscribes",
                            "The right to sell the list",
                            "The need to email every day",
                        ],
                        0,
                    ),
                    question(
                        "When may a cold contact join the marketing list?",
                        [
                            "As soon as you have their address",
                            "Only if they agree",
                            "If they did not reply to the cold message",
                            "If the list is small",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                "Review the List",
                [
                    "The monthly page: new subscribers with consent, unsubscribes honoured, useful sends, replies, and any delivery problem.",
                    "The weakest check, and the one change for next month.",
                    "Confirmation that no bought or swapped addresses were added.",
                    "How cold outreach stayed separate from the marketing list.",
                    "The date of the next monthly check.",
                ],
            ),
        ),
    ],
    "ENT-210": [
        module(
            4,
            "Start with Ten People",
            "Opening a community small enough that the first members find a conversation.",
            [
                lesson(
                    "Invite People Who Already Share the Purpose",
                    "Choosing the first members from people who have the problem the community is for.",
                    """
## Module 1 described the empty room

A community with no activity gives a newcomer nothing. Start with
people who already have the purpose, not with a public launch.

## Ten to twenty is a start

Module 1 said to start much smaller than you think. Invite people
who have asked you the same question, or who already help each other.

## Tell them the purpose in one sentence

Use the kind of sentence Module 2 required. If the sentence is vague,
the first conversation will be vague.

## Do not invite an audience just to fill the room

People who only want broadcasts will not talk to each other. The
first members should be willing to answer one another.
""",
                ),
                lesson(
                    "Ask the First Question Yourself",
                    "Opening a conversation the members can actually answer.",
                    """
## The host starts the first thread

Do not wait for members to invent the culture. Ask one specific
question that fits the purpose: what they tried, what worked, what
is still stuck.

## Reply to every early answer

In the first weeks, a reply from the host tells members that answers
are seen. Module 3 said the early months need presence. This is that
presence, kept to a fixed time so it does not consume the day
(ENT-112).

## Do not answer everything forever

As members start answering each other, step back from being the only
voice. The community exists when members talk to members (Module 1).

## Write what you asked

Keep the opening questions. They show what the room is for when a
later member arrives.
""",
                ),
                lesson(
                    "Wait Before You Open the Door Wider",
                    "Adding members only after the first group is talking.",
                    """
## A quiet room should not be advertised

If the first ten are not yet talking, more members will arrive to
silence. Wait until several members have answered each other without
you starting every thread.

## Add a few, not a crowd

When you widen, add a small number who fit the purpose. A sudden
crowd changes the room before the culture is stable.

## Greet newcomers with the purpose and the rules

Module 3 said rules come before launch. A newcomer should see the
purpose, the rules, and one current conversation.

## Record who was invited

The list of early members is how you notice if the room has drifted
away from the people it was for.
""",
                ),
            ],
            quiz(
                4,
                "A Small Start",
                "Four questions on inviting the first members, opening the first conversation, and waiting before growing.",
                [
                    question(
                        "Who should the first members be?",
                        [
                            "Anyone, so the room looks full",
                            "People who already share the purpose and will talk to each other",
                            "Only people who want broadcasts",
                            "A bought audience",
                        ],
                        1,
                    ),
                    question(
                        "What should the host do in the first weeks?",
                        [
                            "Wait in silence for members to invent the culture",
                            "Ask one specific question and reply to early answers",
                            "Answer every message forever",
                            "Sell in every thread",
                        ],
                        1,
                    ),
                    question(
                        "When should the door open wider?",
                        [
                            "Before anyone has spoken",
                            "After members have started answering each other",
                            "As soon as a public post is ready",
                            "Only after a thousand members",
                        ],
                        1,
                    ),
                    question(
                        "What should a newcomer see on arrival?",
                        [
                            "Only a sales page",
                            "The purpose, the rules, and one current conversation",
                            "An empty room and no explanation",
                            "A private argument",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                "Open a Small Community",
                [
                    "The purpose sentence.",
                    "The first ten to twenty invitees, and why they fit.",
                    "The first question you asked.",
                    "Evidence that members answered each other, or the date you will check.",
                    "The rules shown to a newcomer.",
                    "The decision to wait, or to add a small number of further members.",
                ],
            ),
        ),
        module(
            5,
            "The Host's Weekly Job",
            "Giving the community a fixed weekly rhythm that does not take over the business.",
            [
                lesson(
                    "A Fixed Slot, Not Constant Presence",
                    "Choosing the hours you will host, and leaving the rest of the week alone.",
                    """
## Module 3 named the time commitment

An established community needs a fixed slot, plus moderation. This
lesson sets that slot.

## Write the hours

For example, twenty minutes on three days. Put them in the calendar.
Outside those hours, the community waits, unless a safety issue
requires attention.

## The slot has a job

Read new posts, answer what members have not answered, and remove
anything that breaks the rules. The slot is not for selling.

## Tell members the hours

If they know when you read, they do not expect an instant reply at
midnight. The boundary is part of running the room (ENT-112).
""",
                ),
                lesson(
                    "Help Members Answer Each Other",
                    "Pointing a question to someone who has already solved it.",
                    """
## The host is not the only expert

If a member has described the same problem before, invite them to
answer. That is how a community becomes more than an audience.

## Do not fake a member's voice

Never post as if you were a member. If you answer, answer as the
host.

## Thank the member who helped

A short public thanks encourages the next answer. Do not turn the
thanks into a sales message.

## Notice the quiet expert

Some members know a great deal and rarely post. A direct, private
invitation to answer one question can help, if they are willing.
Do not pressure them.
""",
                ),
                lesson(
                    "Close the Week with a Short Note",
                    "Summarising what the room figured out, so newcomers can find it.",
                    """
## Conversations disappear

Module 1 said chat rooms lose the thread. Once a week, write a short
note: the question that mattered, and the answer members gave.

## Keep it factual

The note is not a newsletter about your business. It is a record of
the community's own answers.

## Pin it where newcomers look

A newcomer who can read last week's note does not have to ask the
same question again.

## Skip the note if nothing happened

A forced summary of an empty week helps no one. Write "quiet week"
and leave it.
""",
                ),
            ],
            quiz(
                5,
                "Hosting",
                "Four questions on fixed hosting hours, helping members answer, and the weekly note.",
                [
                    question(
                        "How should hosting time be set?",
                        [
                            "As constant presence, including midnight",
                            "As fixed hours in the calendar",
                            "Only when a sale is possible",
                            "Never, once the room exists",
                        ],
                        1,
                    ),
                    question(
                        "What should the host do when a member has already solved a problem?",
                        [
                            "Ignore the new question",
                            "Invite that member to answer",
                            "Post as if you were that member",
                            "Turn the answer into a sales pitch",
                        ],
                        1,
                    ),
                    question(
                        "What belongs in the weekly note?",
                        [
                            "The question that mattered and the answer members gave",
                            "A sales message",
                            "Private details from members",
                            "A complaint about quiet members",
                        ],
                        0,
                    ),
                    question(
                        "Why tell members the hosting hours?",
                        [
                            "So they do not expect an instant reply outside those hours",
                            "So they stop talking to each other",
                            "So selling can happen at midnight",
                            "So rules do not apply outside the hours",
                        ],
                        0,
                    ),
                ],
            ),
            assignment(
                5,
                "Host for One Week",
                [
                    "The hosting hours in the calendar.",
                    "What you told members about those hours.",
                    "One question you pointed to a member who could answer.",
                    "The weekly note, or the words quiet week.",
                    "Any rule break you handled during the slot.",
                    "Whether hosting stayed inside the fixed hours.",
                ],
            ),
        ),
        module(
            6,
            "Use the Rules When Something Happens",
            "Applying the written rules calmly when a member breaks them.",
            [
                lesson(
                    "Match the Response to the Rule",
                    "Using the rules written before launch, instead of inventing a punishment in the moment.",
                    """
## Module 3 said write the rules first

When something happens, read the rule before you act. A response
invented in anger is often harsher or weaker than the rule, and
members notice the difference.

## A first small break

If the rules say a first off-topic post gets a private reminder,
send that reminder. Do not remove the member for a first small
break unless the rules say so.

## Say which rule applied

"This breaks the rule about personal attacks." Name the rule. Do
not write a vague complaint about tone.

## Record the action

Date, what happened, which rule, and what you did. The record keeps
the next response consistent.
""",
                ),
                lesson(
                    "Separate Disagreement from Harm",
                    "Allowing members to disagree, and stopping abuse.",
                    """
## Disagreement is allowed

A community that cannot disagree becomes a quiet audience. Members
may challenge an idea. They may not attack the person.

## Harm is different

Threats, harassment, sharing someone's private information, or
sexual content involving a minor are not debates. Module 3 covered
safety duties. Stop the harm, preserve what you need to preserve,
and get qualified help where the situation requires it. Do not try
to investigate a serious safety issue alone.

## Do not host a pile-on

If several members attack one person, close the thread and apply
the rules. Silence from the host is a decision, and members read it.

## Tell the room only what it needs

You may say a thread was closed because it broke a rule. Do not
publish private details of the people involved.
""",
                ),
                lesson(
                    "Remove a Member Only by the Written Path",
                    "Ending membership when the rules say the line has been crossed.",
                    """
## Removal is not the first tool

Use the steps the rules describe: reminder, temporary pause, then
removal, unless the harm is serious enough that the rules allow
immediate removal.

## Say what happens next

Tell the member which rule was broken and whether they may return.
A removal with no explanation becomes a rumour.

## Keep the business relationship separate if you can

If the member is also a customer, the community decision and the
customer promise may still need separate handling. Do not cancel
paid work silently as a substitute for moderation, unless the
agreement allows it.

## Review the rule if it was unclear

If you could not tell which rule applied, rewrite the rule after
the incident. Do not leave the next host to guess.
""",
                ),
            ],
            quiz(
                6,
                "Applying Rules",
                "Four questions on using written rules, separating disagreement from harm, and removing a member.",
                [
                    question(
                        "What should you read before responding to a break?",
                        [
                            "The written rules",
                            "Only the angriest comment",
                            "A competitor's community",
                            "Nothing, so the response can be spontaneous",
                        ],
                        0,
                    ),
                    question(
                        "What is allowed in a community?",
                        [
                            "Personal attacks",
                            "Disagreement with an idea, without attacking the person",
                            "Sharing someone's private information",
                            "Threats",
                        ],
                        1,
                    ),
                    question(
                        "What should you do about a serious safety issue?",
                        [
                            "Treat it as a normal debate",
                            "Stop the harm and get qualified help where the situation requires it",
                            "Ignore it until the weekly note",
                            "Publish the private details so members can vote",
                        ],
                        1,
                    ),
                    question(
                        "When should a member be removed?",
                        [
                            "Whenever the host is annoyed",
                            "By the written path, unless the rules allow immediate removal for serious harm",
                            "Without naming the rule",
                            "Only if they are not a customer",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                "Apply the Community Rules",
                [
                    "The written rules, and where members can read them.",
                    "One incident, or a practice case: the rule, the response, and the record.",
                    "How disagreement was kept separate from harm.",
                    "The path for removal, including when immediate removal is allowed.",
                    "Any rule you rewrote because it was unclear.",
                    "Where you would get qualified help for a serious safety issue.",
                ],
            ),
        ),
        module(
            7,
            "Sell Without Taking Over the Room",
            "Keeping commercial offers from becoming the reason the community exists.",
            [
                lesson(
                    "The Community Exists for the Members",
                    "Repeating the rule from Module 2 before any offer is mentioned.",
                    """
## Module 2 stated the rule

The community exists for the members. Commercial benefit is a
consequence of trust, not the purpose of every thread.

## Most threads should contain no offer

If a reader cannot tell the community from a sales channel, the
purpose has been lost. Help first. Offer rarely.

## A member's question is not a lead to seize

When someone describes a problem, answer it or help another member
answer it. Do not turn the first reply into a pitch.

## Write the selling limit

For example: one clearly marked offer a month, outside the help
threads. The limit keeps the room usable.
""",
                ),
                lesson(
                    "Mark an Offer as an Offer",
                    "Making any commercial message obvious, separate, and easy to ignore.",
                    """
## No disguised selling

Do not hide an offer inside a helpful answer. If you are selling,
say so in the first line.

## Put it in its own place

A pinned note or a separate thread is better than a reply under
someone's problem. Members who want the offer can open it. Members
who came for help can ignore it.

## Keep the price and the promise clear

If you mention an offer, use the same price and scope you use
elsewhere (ENT-207). The community is not a place for a vague deal.

## Allow members to say no by ignoring it

Do not message every member privately after they ignore a public
offer. The community is not a chase list.
""",
                ),
                lesson(
                    "Let Members Criticise the Offer",
                    "Allowing honest comments about your product without punishing the member.",
                    """
## Trust includes criticism

If members cannot say the offer did not help them, the room is not
a community. Answer the criticism with facts. Do not remove the
member for a fair complaint.

## Do not recruit members to attack the critic

A host who invites a pile-on has broken the safety of the room to
protect a sale.

## Fix what is true

If the criticism is right, say what you will change. The community
will trust the next offer more than a defence.

## Record the criticism

It is customer evidence (ENT-106). Treat it as information, not as
disloyalty.
""",
                ),
            ],
            quiz(
                7,
                "Selling in a Community",
                "Four questions on keeping offers rare, marked, and open to criticism.",
                [
                    question(
                        "What is the purpose of the community?",
                        [
                            "To turn every question into a sale",
                            "The members, with commercial benefit as a consequence of trust",
                            "To replace customer support entirely",
                            "To chase every member privately",
                        ],
                        1,
                    ),
                    question(
                        "How should an offer appear?",
                        [
                            "Hidden inside a helpful answer",
                            "Clearly marked, in its own place",
                            "As a private message to everyone who asked a question",
                            "Without a price",
                        ],
                        1,
                    ),
                    question(
                        "What should you do if a member fairly criticises the offer?",
                        [
                            "Remove the member",
                            "Answer with facts, and fix what is true",
                            "Ask other members to attack them",
                            "Delete the rules",
                        ],
                        1,
                    ),
                    question(
                        "What should the first reply to a member's problem do?",
                        [
                            "Pitch the paid offer",
                            "Help answer the problem",
                            "Ask them to leave the community",
                            "Hide the price",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                "Keep Selling in Its Place",
                [
                    "The written selling limit.",
                    "One help thread answered with no offer.",
                    "Any offer you made, showing that it was clearly marked and separate.",
                    "The price and scope used, matching the offer elsewhere.",
                    "One criticism, and the factual reply.",
                    "Confirmation that members were not chased privately after ignoring an offer.",
                ],
            ),
        ),
        module(
            8,
            "A Community You Can Sustain",
            "Reviewing whether the room still helps members, and whether you can keep hosting it.",
            [
                lesson(
                    "Ask Whether Members Still Talk",
                    "Checking participation, not just the number of members.",
                    """
## Size is not health

Module 2 said most members read, and a few post. Health means
questions get answers, including from members. Count:

- Questions asked this month.
- Questions answered by someone other than the host.
- Members who posted at least once.

## A growing room with no answers is failing

More members do not repair silence. If questions sit unanswered,
return to a smaller active group and the host's weekly slot.

## Ask two members

Ask whether the room helped them this month. Their answer outranks
the member count.

## Write the counts

The monthly note holds the three counts and the two answers.
""",
                ),
                lesson(
                    "Check the Hosting Load",
                    "Seeing whether the community still fits inside the hours you set.",
                    """
## Module 3 said plan for permanence

If hosting has spilled past the fixed hours for several weeks, the
room is costing the business more than you planned. Either reduce
the scope, add a co-host under the same rules, or close the room
honestly.

## A co-host needs the rules

Anyone who moderates must use the same rules and the same record.
A second host who invents punishments splits the culture.

## Closing is allowed

If the room no longer helps members, or you cannot host it safely,
say so and close it. Leaving a neglected room open is worse than a
clear ending. Tell members where they can still reach you for paid
work, if that remains true.

## Write the decision

Continue, narrow, add a co-host, or close. Date it.
""",
                ),
                lesson(
                    "Keep the Purpose Visible",
                    "Ending the course with the habits that keep a community a community.",
                    """
## The habits

A clear purpose. A small start. Fixed hosting hours. Rules used
when something happens. Offers kept rare and marked. A monthly
check of answers, not just size.

## Safety stays first

Module 3 said hosting creates duties. Those duties do not fade
because the room is busy. If you cannot meet them, do not grow
the room.

## The business may benefit

Members who trust the room may later buy. That is allowed. It is
not the measure of the month. The measure is whether members got
help from each other.

## Read the purpose again

Once a month, read the purpose sentence. If the recent threads no
longer match it, steer back or rewrite the purpose openly. Do not
let the room drift in silence.
""",
                ),
            ],
            quiz(
                8,
                "Sustaining It",
                "Four questions on measuring a community, checking the hosting load, and keeping the purpose visible.",
                [
                    question(
                        "What shows that a community is healthy?",
                        [
                            "A large member count alone",
                            "Questions getting answers, including from members",
                            "Frequent sales posts",
                            "The host answering everything",
                        ],
                        1,
                    ),
                    question(
                        "What should you do if hosting keeps spilling past the fixed hours?",
                        [
                            "Ignore the hours",
                            "Narrow the room, add a co-host under the same rules, or close it honestly",
                            "Stop moderating",
                            "Sell more often to pay for the hours",
                        ],
                        1,
                    ),
                    question(
                        "What is the monthly measure of the community?",
                        [
                            "Whether members got help from each other",
                            "Whether every member bought",
                            "Whether the member count doubled",
                            "Whether criticism was deleted",
                        ],
                        0,
                    ),
                    question(
                        "What should you do if recent threads no longer match the purpose?",
                        [
                            "Let the room drift in silence",
                            "Steer back, or rewrite the purpose openly",
                            "Delete the purpose",
                            "Sell to the new threads without saying so",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                "Review the Community",
                [
                    "The monthly counts: questions, answers from members, and members who posted.",
                    "What two members said about whether the room helped.",
                    "Whether hosting stayed inside the fixed hours.",
                    "The decision: continue, narrow, add a co-host, or close.",
                    "The purpose sentence, read again, and whether recent threads matched it.",
                    "The date of the next monthly check.",
                ],
            ),
        ),
    ],
    "ENT-211": [
        module(
            4,
            "A Partner Who Shares the Customer",
            "Choosing a partner because their customers already have the problem you solve.",
            [
                lesson(
                    "Start from What Your Customer Already Buys",
                    "Finding partners in the path the customer already walks.",
                    """
## Module 1 said start from the customer

Ask what else they buy, who advises them, and where they go for
information. A partner is someone already trusted in that path.

## Write three names

For each name, write why their customer is also yours, and what the
customer gains if the introduction happens. If the customer gains
nothing, the partnership is only a favour between businesses.

## Do not start with the largest audience

A smaller partner whose customers match yours is worth more than a
large audience that does not have the problem (ENT-208).

## Check alignment before contact

Module 1's test: both sides gain, and the customer is better off.
If you cannot say how the customer is better off, do not approach.
""",
                ),
                lesson(
                    "Approach with a Specific Offer",
                    "Asking for a small first step, not a vague partnership.",
                    """
## A vague ask is easy to ignore

"Let's partner" does not say what either side will do. Ask for one
small step: a single introduction, a mention to a defined group, or
a shared checklist.

## Say what they and their customer get

One sentence for their gain. One sentence for the customer's gain.
Then the small step.

## Do not ask them to risk their reputation blindly

Offer a clear description of what you deliver, the price, and the
limit. A partner is lending trust. Give them enough to decide.

## Record the approach

Name, date, what you asked, and the reply. A partnership channel
needs the same record as a sales conversation (ENT-205).
""",
                ),
                lesson(
                    "Decline a Partner Who Does Not Fit",
                    "Saying no when the audiences do not match or the customer would be worse off.",
                    """
## A willing partner can still be wrong

If their customers do not have your problem, the introduction wastes
their trust and your time. Decline politely.

## Decline if the customer would be misled

If the partner wants to promise a result you do not deliver, do not
accept the introduction. Alignment includes honesty.

## Decline if only you gain

A partner who receives nothing, and whose customer receives nothing,
will stop. Do not build the channel on their unpaid goodwill alone
unless that is genuinely what they want, in writing.

## Keep the door accurate

"Our customers are not the same people" is a clear no. It leaves
the relationship intact.
""",
                ),
            ],
            quiz(
                4,
                "Choosing a Partner",
                "Four questions on finding an aligned partner, making a specific approach, and declining a poor fit.",
                [
                    question(
                        "Where should the search for a partner start?",
                        [
                            "With the largest audience available",
                            "With what your customer already buys and who they trust",
                            "With anyone willing to mention you",
                            "With a bought list",
                        ],
                        1,
                    ),
                    question(
                        "What should the first approach ask for?",
                        [
                            "A vague partnership",
                            "One small, specific step",
                            "An exclusive national contract",
                            "Their full customer list",
                        ],
                        1,
                    ),
                    question(
                        "When should you decline a partner?",
                        [
                            "When their customers do not have your problem, or the customer would be misled",
                            "When they ask what you deliver",
                            "When they want the terms in writing",
                            "When the customer would benefit",
                        ],
                        0,
                    ),
                    question(
                        "What must be true before you approach?",
                        [
                            "Both sides gain, and the customer is better off",
                            "Only you gain",
                            "The partner has the largest audience",
                            "No terms need to be discussed",
                        ],
                        0,
                    ),
                ],
            ),
            assignment(
                4,
                "Choose and Approach a Partner",
                [
                    "Three possible partners, each with why their customer is also yours.",
                    "What the customer gains from the introduction.",
                    "The specific small step you asked for.",
                    "The approach record: name, date, ask, and reply.",
                    "Any partner you declined, and the reason.",
                ],
            ),
        ),
        module(
            5,
            "Terms Before the First Referral",
            "Writing commission, payment timing and responsibilities before anyone is introduced.",
            [
                lesson(
                    "Work the Commission Back from Your Numbers",
                    "Setting a payment the customer economics can carry.",
                    """
## Module 2 said start from your economics

Know what a customer is worth, what you can afford to pay to acquire
one, and what remains after delivery (ENT-208). The commission comes
from that remainder, not from a number a partner heard elsewhere.

## Write the amount or the percentage

Say what triggers payment: a paid customer, not a click or a
conversation. Say when you will pay.

## Do not promise a commission you have not calculated

A generous number that breaks payback will make you late or resentful.
Calculate first.

## Put the terms in writing before the first referral

A verbal "we'll sort it out" is how partnerships sour. Both sides
should have the same note.
""",
                ),
                lesson(
                    "Say Who Does What",
                    "Dividing the introduction, the sale and the delivery.",
                    """
## The partner introduces

Usually the partner introduces. You answer, sell and deliver. Write
that split. If the partner will also sell, write what they may
promise, and what they may not.

## The partner may not invent a promise

Give them the offer sentence and the price. If they promise a result
outside that sentence, the customer has been misled, and the
partnership has created the problem.

## Say how a lead is handed over

Email introduction, a named contact, or a tracked link. Write the
method so a lead is not lost between the two businesses.

## Say how long the terms last

A start date and a review date. Terms with no review become a
forgotten obligation.
""",
                ),
                lesson(
                    "Agree What Happens If It Stops",
                    "Writing how payment and customer care continue if the partnership ends.",
                    """
## Endings should be planned

Either side may stop. Write the notice, and whether commission is
paid on customers already introduced.

## The customer is still yours to serve

If the partnership ends, customers already sold still receive what
they bought. The ending is not their problem.

## Unpaid commission is settled

Pay what is owed under the written terms. A partnership that ends
with an unpaid balance will be described accurately to others.

## Keep the note

The ending note sits with the original terms. The record is the
channel's memory.
""",
                ),
            ],
            quiz(
                5,
                "Partnership Terms",
                "Four questions on calculating commission, dividing responsibilities, and ending a partnership.",
                [
                    question(
                        "Where should the commission come from?",
                        [
                            "A number the partner heard elsewhere",
                            "What a customer is worth and what remains after delivery",
                            "The largest percentage you can say aloud",
                            "A guess made after the first referral",
                        ],
                        1,
                    ),
                    question(
                        "When should the terms be written?",
                        [
                            "After several referrals",
                            "Before the first referral",
                            "Only if a dispute starts",
                            "Never, if the partner is a friend",
                        ],
                        1,
                    ),
                    question(
                        "What may a partner promise?",
                        [
                            "Any result that helps the introduction",
                            "Only what the written offer and price allow",
                            "A discount you have not agreed",
                            "A delivery date you cannot keep",
                        ],
                        1,
                    ),
                    question(
                        "What happens to existing customers if the partnership ends?",
                        [
                            "They lose what they bought",
                            "They still receive what they bought",
                            "They are passed to the partner without notice",
                            "Their commission is ignored",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                "Write the Partnership Terms",
                [
                    "The customer value, acquisition allowance, and the commission that fits.",
                    "What triggers payment, and when you will pay.",
                    "Who introduces, who sells, and who delivers.",
                    "The offer sentence the partner may use.",
                    "The start date and the review date.",
                    "What happens to payment and customers if the partnership ends.",
                ],
            ),
        ),
        module(
            6,
            "Say the Paid Relationship Out Loud",
            "Making sure the customer can see that a recommendation is paid or otherwise rewarded.",
            [
                lesson(
                    "Disclosure Is Part of the Introduction",
                    "Telling the customer about the commission in plain words, where they will see it.",
                    """
## Module 2 said this is regulated

Paid endorsements and affiliate recommendations are regulated in
most countries. The rules differ. Check the rules that apply to you
and to the partner before any paid introduction. This lesson is the
habit, not the legal advice.

## Plain words

"I pay [partner] a commission if you buy" is clearer than a vague
"partner link". The customer should see it before they buy, not in
a footnote after payment.

## The partner says it too

If the partner makes the recommendation, they disclose it. Give them
the sentence. Do not ask them to hide the payment.

## If they will not disclose, do not proceed

A partnership that depends on a hidden payment fails Module 1's test.
The customer is not better off if they cannot see the incentive.
""",
                ),
                lesson(
                    "Do Not Script a False Personal Opinion",
                    "Keeping a paid recommendation from pretending to be an unpaid one.",
                    """
## A paid mention is not an independent review

The partner may genuinely like the work. They should still disclose
the payment. Liking it does not remove the incentive.

## Do not write a fake customer story for them

If you supply words, they must be true, and the partner must be
willing to say them. A script that invents their experience is a
false recommendation.

## Results need permission and truth

If a customer result is mentioned, the same rules as ENT-202 apply:
permission, and no rounding upward.

## Keep a copy of what was published

Save the recommendation and the disclosure. If a customer asks what
was claimed, you can show it.
""",
                ),
                lesson(
                    "Correct a Disclosure That Was Missed",
                    "Fixing a recommendation that went out without the payment being clear.",
                    """
## Fix it quickly

If a recommendation went out without disclosure, ask for a clear
correction where the original appeared. Do not hope nobody noticed.

## Tell the customer if a sale already happened

If someone bought from an undisclosed paid recommendation, tell them
the payment existed. Then follow the refund or complaint path your
terms describe, and the rules that apply.

## Pause further paid mentions

Do not continue the partnership's promotion until disclosure is in
place.

## Record the correction

Date, what was missing, and what was corrected. The record shows
the partnership can be repaired, or that it should end.
""",
                ),
            ],
            quiz(
                6,
                "Disclosure",
                "Four questions on telling customers about a paid recommendation and correcting a missed disclosure.",
                [
                    question(
                        "When should the customer see that a recommendation is paid?",
                        [
                            "After they have paid",
                            "Before they buy, in plain words",
                            "Only if they ask",
                            "Never, if the partner likes the product",
                        ],
                        1,
                    ),
                    question(
                        "What should you do if a partner will not disclose the payment?",
                        [
                            "Proceed quietly",
                            "Do not proceed with the paid introduction",
                            "Hide the payment in a footnote after purchase",
                            "Ask them to pretend it is unpaid",
                        ],
                        1,
                    ),
                    question(
                        "What should you do if a paid recommendation went out without disclosure?",
                        [
                            "Hope nobody noticed",
                            "Correct it where it appeared, and pause further paid mentions until disclosure is in place",
                            "Delete the partnership record",
                            "Increase the commission",
                        ],
                        1,
                    ),
                    question(
                        "What should you check before any paid introduction?",
                        [
                            "Only the partner's follower count",
                            "The disclosure rules that apply to you and the partner",
                            "Nothing, if the commission is small",
                            "Whether the customer dislikes footnotes",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                "Disclose the Paid Relationship",
                [
                    "Where you checked the disclosure rules that apply.",
                    "The plain disclosure sentence.",
                    "Where the customer sees it before buying.",
                    "A copy of one recommendation and its disclosure, if one was published.",
                    "Any correction, or a note that none was needed.",
                    "The decision to pause if a partner refuses to disclose.",
                ],
            ),
        ),
        module(
            7,
            "Pay on Time and Show the Count",
            "Keeping partner trust by tracking referrals accurately and paying when you said you would.",
            [
                lesson(
                    "Track the Referral from the First Introduction",
                    "Recording which customer came from which partner.",
                    """
## Module 2 said partners stop when they distrust the tracking

Write the customer, the partner, the date of introduction, and
whether the customer paid.

## Use one tracking method

The method named in the terms. Do not switch methods mid-month
without telling the partner.

## Let the partner see their count

Once a month, send the partner the referrals recorded and the
commission due. A count they cannot see becomes a suspicion.

## Correct a missed referral quickly

If a customer was missed, add them and say so. Hiding the miss
costs more trust than the commission.
""",
                ),
                lesson(
                    "Pay on the Date in the Terms",
                    "Treating commission as a bill, not as a leftover.",
                    """
## The date is part of the deal

If the terms say payment within fourteen days of the customer's
payment, keep that date. A late commission teaches the partner that
the written terms were decorative.

## Pay what the terms say

Do not reduce a commission after the sale because the month was
tight. If the terms need to change, change them at the review date,
with notice.

## Say if a payment will be late, before the date

If you cannot pay on time, tell the partner before the due date and
give the new date. Silence is worse than a revised date.

## Record the payment

Date, amount, and the customers it covers. The partner's statement
and your record should match.
""",
                ),
                lesson(
                    "Review Whether the Channel Is Worth the Administration",
                    "Keeping only partnerships that produce customers and can be run properly.",
                    """
## Module 3 said three to five active partnerships can be a channel

Twenty names that send nothing are administration. Once a month,
mark each partner: active, quiet, or ended.

## An active partner sends customers and discloses

If they send customers but will not disclose, they are not active
in the sense this course uses. Pause them.

## A quiet partner gets one check-in

Ask once whether they still want to continue. If not, close the
terms cleanly.

## Do not add a new partner while payments are late

Administration comes before expansion. A late payment to a current
partner is the first repair.
""",
                ),
            ],
            quiz(
                7,
                "Tracking and Payment",
                "Four questions on recording referrals, paying on time, and reviewing active partners.",
                [
                    question(
                        "What should be recorded for each referral?",
                        [
                            "Only the partner's name",
                            "The customer, the partner, the introduction date, and whether the customer paid",
                            "Only the commission, after a dispute",
                            "Nothing, if you trust the partner",
                        ],
                        1,
                    ),
                    question(
                        "What should you do if you cannot pay commission on time?",
                        [
                            "Stay silent until the partner complains",
                            "Tell the partner before the due date and give the new date",
                            "Reduce the commission after the sale",
                            "Delete the referral record",
                        ],
                        1,
                    ),
                    question(
                        "When should commission terms change?",
                        [
                            "Quietly, after a sale, because the month was tight",
                            "At the review date, with notice",
                            "Whenever a partner asks for more, without writing it",
                            "Never, even at review",
                        ],
                        1,
                    ),
                    question(
                        "What should you do before adding a new partner?",
                        [
                            "Make sure current partners are being paid on time",
                            "Sign as many names as possible",
                            "Skip tracking for the first month",
                            "Hide the count from current partners",
                        ],
                        0,
                    ),
                ],
            ),
            assignment(
                7,
                "Track and Pay Partners",
                [
                    "The referral record: customer, partner, date, and whether they paid.",
                    "The monthly count sent to the partner.",
                    "The payment date in the terms, and the date you paid.",
                    "Any late payment notice, sent before the due date.",
                    "Each partner marked active, quiet, or ended.",
                    "Confirmation that current partners were paid before any new partner was added.",
                ],
            ),
        ),
        module(
            8,
            "Three Partnerships, Reviewed",
            "Keeping a small partner channel and reviewing it once a month.",
            [
                lesson(
                    "Prefer Three Working Partnerships",
                    "Limiting the channel to partners who actually introduce customers.",
                    """
## Module 3 set the scale

Three to five active partnerships can be a real channel. This module
asks you to review the ones you have, not to collect more.

## List them

Name, customers sent this month, commission paid, and whether
disclosure is in place.

## End or pause the ones that fail the basics

No disclosure, unpaid commission, or no customer fit. A long list
of broken partnerships is not a channel.

## Do not replace a ended partner in the same week

Repair the administration first. Then approach one new partner if
the customer still needs that introduction.
""",
                ),
                lesson(
                    "Compare Partner Customers with Other Customers",
                    "Checking whether partner customers stay and pay back.",
                    """
## ENT-208's numbers apply here

Partner customers have an acquisition cost: the commission, plus
your time. Compare their stay and margin with customers from other
channels.

## A cheap commission can still be a poor channel

If partner customers leave immediately, the commission was not
cheap. Write that down.

## A good partner channel is allowed to stay small

If three partners send customers who stay, keep the channel small
and well run. Growth in partner count is not the goal.

## Share only the facts the partner needs

They need their own count and payment. They do not need your full
customer list.
""",
                ),
                lesson(
                    "Keep the Partnership Rules",
                    "Ending the course with the habits that make a partner channel last.",
                    """
## The habits

Choose for customer fit. Write the terms first. Disclose the
payment. Track every referral. Pay on time. Review monthly.

## The customer's trust is borrowed

Module 1 said the partner lends trust. Every hidden term, late
payment, or exaggerated promise spends that trust, including the
partner's.

## Stop if the administration cannot be done properly

If you cannot track and pay, do not run the channel. A smaller
business that keeps its partner promises is in a better position
than a larger list of unpaid partners.

## The next introduction is the test

When the customer can see the disclosure, receive the promised
offer, and the partner is paid on the written date, the channel
is working.
""",
                ),
            ],
            quiz(
                8,
                "Reviewing Partners",
                "Four questions on keeping a small partner channel and reviewing it monthly.",
                [
                    question(
                        "How many active partnerships can be enough for a small business?",
                        [
                            "As many names as possible",
                            "About three to five that actually introduce customers",
                            "None, if tracking is inconvenient",
                            "Twenty that send nothing",
                        ],
                        1,
                    ),
                    question(
                        "What should you compare?",
                        [
                            "Partner customers' stay and margin with other customers",
                            "Only the number of partners signed",
                            "Only follower counts",
                            "Only the partner's audience size",
                        ],
                        0,
                    ),
                    question(
                        "What should you share with a partner?",
                        [
                            "Your full customer list",
                            "Their own count and payment",
                            "Other partners' commissions",
                            "Private customer complaints unrelated to them",
                        ],
                        1,
                    ),
                    question(
                        "When is the partner channel working?",
                        [
                            "When many partners are signed, even if unpaid",
                            "When the customer sees the disclosure, receives the promised offer, and the partner is paid on time",
                            "When disclosure is hidden",
                            "When terms stay verbal",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                "Review the Partner Channel",
                [
                    "The monthly list: partner, customers sent, commission paid, and disclosure in place.",
                    "Any partner paused or ended, and the reason.",
                    "Partner customers' stay and margin, compared with other customers.",
                    "The acquisition cost of a partner customer, including commission and time.",
                    "Confirmation that partners received their own count, not the full customer list.",
                    "The date of the next monthly review.",
                ],
            ),
        ),
    ],
    "ENT-212": [
        module(
            4,
            "A Story That Is Actually News",
            "Finding a fact a journalist's readers can use, instead of announcing that the business exists.",
            [
                lesson(
                    "Your Launch Is Not the Story",
                    "Separating news from an announcement that only matters to you.",
                    """
## Module 1 said a business existing is not news

A new website, a new logo, or "we are pleased to announce" is not a
story for a journalist's readers. This lesson looks for a fact those
readers can use.

## What can be news

- A result that changes something for a group of people.
- A finding from work you have actually done.
- A local change that affects readers now.

## What is not news

Your pride in launching. A feature only your current customers care
about. A claim with no evidence.

## Write the reader's reason

One sentence: why a reader who does not know you would care. If that
sentence is only "because we exist", do not pitch.
""",
                ),
                lesson(
                    "Use a Fact You Can Show",
                    "Building the story on a number, a document, or a result you can produce.",
                    """
## A journalist may ask for the proof

If the story rests on a number, know where the number came from and
what period it covers. Do not round it upward (ENT-202).

## Do not invent a trend

One customer is not a trend. Say "one customer" if that is the fact.
A larger claim needs a larger record.

## Local and specific beats grand

A small true fact about a place or a group is more usable than a
vague claim about an industry.

## If you cannot show it, leave it out

A story that collapses when asked for evidence should not be sent.
""",
                ),
                lesson(
                    "Wait Until the Fact Is Ready",
                    "Pitching after the result exists, not while it is still a hope.",
                    """
## A planned result is not a result

If the event has not happened, the story is a plan. Journalists
receive plans constantly. Wait until the fact is true.

## Check that customers are not harmed by the timing

If publishing the fact would expose a customer's private details,
do not pitch it. Permission and privacy come before coverage
(ENT-202, ENT-303).

## One fact is enough

Do not bolt three weak announcements together to look bigger. One
true fact is a pitch. Three weak ones are a brochure.

## Write the fact in one line

Date, what happened, and who it affects. That line is the start of
the pitch in the next module.
""",
                ),
            ],
            quiz(
                4,
                "What Is News",
                "Four questions on finding a usable fact and waiting until it is true.",
                [
                    question(
                        "Why is a launch usually not news?",
                        [
                            "Journalists never cover businesses",
                            "A business existing is not a fact their readers can use",
                            "Launches are illegal to announce",
                            "Only large companies may launch",
                        ],
                        1,
                    ),
                    question(
                        "What should a story rest on?",
                        [
                            "A fact you can show",
                            "A hope about next year",
                            "A rounded-up number",
                            "A claim that one customer is a trend",
                        ],
                        0,
                    ),
                    question(
                        "When should you pitch?",
                        [
                            "While the result is still a plan",
                            "After the fact is true",
                            "Before checking customer privacy",
                            "Whenever the website changes",
                        ],
                        1,
                    ),
                    question(
                        "What should you do if publishing would expose a customer's private details?",
                        [
                            "Pitch anyway for the coverage",
                            "Do not pitch it",
                            "Change the customer's name slightly and pitch",
                            "Ask the journalist to hide the details later",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                "Find the News Fact",
                [
                    "One fact a reader who does not know you would care about.",
                    "The evidence you can show, and the period it covers.",
                    "A weak announcement you decided not to pitch.",
                    "Confirmation that the fact is already true.",
                    "Confirmation that no customer's private details are exposed.",
                    "The one-line version: date, what happened, and who it affects.",
                ],
            ),
        ),
        module(
            5,
            "A Short Pitch to One Journalist",
            "Sending a brief, specific email to a named person who covers the subject.",
            [
                lesson(
                    "Choose One Journalist Who Covers This",
                    "Reading their recent work before you write.",
                    """
## Module 1 said pitch a named person

A general inbox deletes most pitches. Find someone who has recently
written about the subject of your fact.

## Read two of their pieces

Note what they cover and what they do not. If your fact does not
fit, do not send. A mismatched pitch wastes their time and yours.

## Do not pitch the same fact to twenty people at once

A journalist who discovers they were one of a blind crowd is less
likely to trust the next note. If you contact more than one, do it
thoughtfully, and do not pretend each is exclusive unless that is
true.

## Record the name and the date

The pitch log starts here.
""",
                ),
                lesson(
                    "Write the Pitch in a Few Lines",
                    "Putting the story, the evidence and your contact in a short email.",
                    """
## Module 2 gave the shape

Subject line: the story in a few words. Then the fact, why it
matters to their readers, the evidence available, and who you are.
No attachment unless they ask.

## Keep it short

If the email needs scrolling, cut it. The journalist decides
quickly.

## Do not flatter or plead

"I love your work and this would mean everything" does not make the
fact stronger. The fact is the pitch.

## Include a way to check

A phone number or email, and an offer to send the evidence. Then
stop.
""",
                ),
                lesson(
                    "Follow Up Once",
                    "Sending one short reminder, then leaving the decision alone.",
                    """
## One follow-up

If a week passes with no reply, one short note is enough. Repeat
the fact in one line. Do not resend the whole pitch as a complaint.

## Do not chase by phone unless they asked

An unexpected call is rarely welcome. The email is the channel
unless they invite another.

## A no, or silence after the follow-up, ends it

Record the outcome. Do not send the same pitch again next month
unless the fact has changed.

## Keep the business running

A pitch is not the week's work. After the follow-up, return to
customers. Module 1 said coverage is not the business.
""",
                ),
            ],
            quiz(
                5,
                "The Pitch",
                "Four questions on choosing a journalist, writing a short pitch, and following up once.",
                [
                    question(
                        "Who should receive the pitch?",
                        [
                            "A general news inbox",
                            "A named journalist who covers the subject",
                            "Every journalist at once, each told they are exclusive",
                            "Anyone with a large audience",
                        ],
                        1,
                    ),
                    question(
                        "What should the pitch contain?",
                        [
                            "A long attachment and a plea",
                            "The fact, why readers care, the evidence available, and how to reach you",
                            "Only flattery",
                            "A request to publish without checking",
                        ],
                        1,
                    ),
                    question(
                        "How many follow-ups should you send?",
                        [
                            "One",
                            "One every day",
                            "None, even after a week",
                            "A phone call every morning",
                        ],
                        0,
                    ),
                    question(
                        "What should you do after silence following the follow-up?",
                        [
                            "Resend the same pitch every month",
                            "Record the outcome and return to customers",
                            "Complain publicly",
                            "Send the pitch to a general inbox",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                "Send One Pitch",
                [
                    "The journalist's name, and two pieces you read.",
                    "The short pitch: subject, fact, reader reason, evidence, and contact.",
                    "The date sent.",
                    "The one follow-up, if there was no reply.",
                    "The outcome recorded.",
                    "Confirmation that the pitch had no attachment unless one was requested.",
                ],
            ),
        ),
        module(
            6,
            "Three Points Before the Interview",
            "Preparing what you want to say, and what you will not guess.",
            [
                lesson(
                    "Ask What the Interview Is For",
                    "Learning the subject, format, length and deadline before you agree.",
                    """
## Module 2 said ask first

Before accepting, ask what the piece is about, whether it is live
or recorded, how long it will take, and when it will appear.

## Decline if you cannot speak accurately

If the subject is outside what you know, say so. An interview is
not a place to improvise expertise.

## Know who else is included

If customers or partners will be named, check what you are allowed
to say. Do not reveal a customer's details to make a better story.

## Write the answers down

The format and the deadline belong in the pitch log.
""",
                ),
                lesson(
                    "Choose Three Points",
                    "Deciding the facts you want the piece to be able to carry.",
                    """
## Three, not ten

Write three points. Each is a fact, not a slogan. If the interview
is short, these are the points you return to.

## Practise saying each in one sentence

A point you cannot say briefly will be lost. Say them aloud.

## Prepare the evidence

If a point uses a number, have the source ready. If you do not
know, say you do not know. A guess becomes a published error.

## Do not memorise a speech

Module 3 of the pitch course treats a meeting as a conversation.
An interview is similar. Answer the question, then add the point
if it fits.
""",
                ),
                lesson(
                    "Correct an Error Quickly",
                    "Asking for a fix when a published fact is wrong.",
                    """
## Read the piece

When it appears, check names, numbers and quotes. A small error
left alone becomes the record.

## Ask for a correction politely

Point to the specific error and the correct fact. Do not demand a
rewrite of an opinion you merely dislike.

## Separate error from criticism

A critical piece can be accurate. Module 3 covered negative
coverage. This lesson is about a wrong fact.

## Record the correction

If it is corrected, save the corrected version. If it is not,
record that you asked. Do not harass the journalist.
""",
                ),
            ],
            quiz(
                6,
                "The Interview",
                "Four questions on preparing an interview, sticking to facts, and correcting an error.",
                [
                    question(
                        "What should you ask before agreeing to an interview?",
                        [
                            "Nothing, so you seem eager",
                            "The subject, format, length and deadline",
                            "Only whether it will be flattering",
                            "Whether you can avoid all questions",
                        ],
                        1,
                    ),
                    question(
                        "How many points should you prepare?",
                        [
                            "Ten slogans",
                            "Three facts you can say briefly",
                            "None, so the interview stays natural",
                            "A memorised speech",
                        ],
                        1,
                    ),
                    question(
                        "What should you say if you do not know a number?",
                        [
                            "A confident guess",
                            "That you do not know",
                            "A rounded-up figure",
                            "That the question is unfair",
                        ],
                        1,
                    ),
                    question(
                        "What should you do if a published fact is wrong?",
                        [
                            "Ignore it",
                            "Ask politely for a correction of that fact",
                            "Demand a rewrite of every opinion",
                            "Harass the journalist",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                "Prepare the Interview",
                [
                    "The subject, format, length and deadline, asked before agreeing.",
                    "The three points, each in one sentence.",
                    "The evidence for any number you may use.",
                    "Anything you must not reveal about a customer or partner.",
                    "If a piece appeared, the fact check and any correction requested.",
                ],
            ),
        ),
        module(
            7,
            "When the Coverage Is Uncomfortable",
            "Responding to criticism or a crisis without making the harm worse.",
            [
                lesson(
                    "Decide Whether the Criticism Is True",
                    "Reading an uncomfortable piece for facts before answering it.",
                    """
## Module 3 said this happens

A piece may be unfair, or it may be accurate and uncomfortable.
Read it twice. Mark what is factually wrong and what is true but
unflattering.

## Do not answer while angry

Wait until you can write a calm sentence. A furious reply becomes
part of the story.

## If it is true, say what you will change

A short factual response is enough. Do not attack the customer or
the journalist for reporting a real failure.

## If it is wrong, correct the fact

Use the correction habit from the previous module. Do not invent a
counter-attack.
""",
                ),
                lesson(
                    "A Crisis Starts with the People Harmed",
                    "Putting customer safety and truth before reputation.",
                    """
## Module 3 defined a crisis

Harm to customers or others, or a serious risk of it: safety, a
data breach, a major service failure. Reputation comes after the
harm is stopped.

## Stop the harm first

Tell affected people what happened, what you are doing, and how
to reach you. Do this before any public statement designed to
protect the brand.

## Do not speculate

Say what you know. Say what you do not yet know. A guess that
later proves false doubles the damage.

## Get qualified help

Depending on the harm, you may need legal, technical or emergency
help. Do not handle a serious safety or data incident from a
marketing script alone. Follow the duties that apply where you
operate.
""",
                ),
                lesson(
                    "Say Less, and Say It Once",
                    "Keeping a public response short, factual and consistent.",
                    """
## One statement

Write what happened, what you have done, and where questions go.
Publish that. Do not add a new version every hour unless the facts
have changed.

## Do not argue in comments

A long public argument rarely helps the people harmed. Point to
the statement and the contact path.

## Keep staff and partners on the same facts

If someone else may be asked, give them the same statement. Mixed
accounts look like concealment.

## After the immediate harm

Then review what failed and what will change. That review is
internal first. A public promise to change should be one you can
keep.
""",
                ),
            ],
            quiz(
                7,
                "Uncomfortable Coverage",
                "Four questions on answering criticism, handling a crisis, and keeping a public response factual.",
                [
                    question(
                        "What should you do first with an uncomfortable piece?",
                        [
                            "Reply while angry",
                            "Separate what is factually wrong from what is true but unflattering",
                            "Attack the journalist",
                            "Ignore a true failure",
                        ],
                        1,
                    ),
                    question(
                        "In a crisis, what comes before protecting reputation?",
                        [
                            "A brand campaign",
                            "Stopping the harm and telling affected people what you know",
                            "A speculative explanation",
                            "Deleting customer messages",
                        ],
                        1,
                    ),
                    question(
                        "What should a public crisis statement avoid?",
                        [
                            "Saying what you know",
                            "Speculation about what you do not yet know",
                            "A contact path for questions",
                            "What you have already done",
                        ],
                        1,
                    ),
                    question(
                        "What should you do if the criticism is true?",
                        [
                            "Say what you will change",
                            "Deny it",
                            "Attack the customer",
                            "Publish a new version every hour",
                        ],
                        0,
                    ),
                ],
            ),
            assignment(
                7,
                "Prepare the Uncomfortable Response",
                [
                    "A practice piece, or a real one: facts that are wrong, and facts that are true.",
                    "The calm response you would send.",
                    "The crisis order: stop the harm, tell affected people, then speak publicly.",
                    "The one short statement: what happened, what you have done, and where questions go.",
                    "Who would receive the same statement.",
                    "Where you would get qualified help for a serious incident.",
                ],
            ),
        ),
        module(
            8,
            "Reputation After the Article",
            "Treating coverage as a moment, and behaviour as the thing that lasts.",
            [
                lesson(
                    "Save the Coverage, Then Return to Work",
                    "Keeping a record of what was published without letting it run the week.",
                    """
## Coverage is a moment

Module 3 said reputation is built from behaviour over years. Save
the link, the date, and any correction. Then return to delivery.

## Do not rebuild the business around one article

A spike of attention fades. Customers who arrive still need the
promise kept. If delivery slips during the spike, the coverage
has cost you.

## Answer the enquiries

If people write because of the piece, answer them as customers,
not as an audience for more publicity.

## Do not demand more coverage immediately

One piece is not a campaign. Pitch again only when there is a new
fact.
""",
                ),
                lesson(
                    "Check Whether Behaviour Matches the Story",
                    "Comparing what was published with what customers actually receive.",
                    """
## The article is a claim about you

If the piece said you reply quickly, check the reply times. If it
said customers get a result, check a recent delivery. A story the
work does not support becomes the next uncomfortable piece.

## Ask one new customer

Ask what they expected after reading or hearing about you, and
whether the work matched. Their answer is the reputation check.

## Fix the gap

If behaviour falls short, fix the behaviour. Do not pitch a new
story to cover the gap.

## Write the gap if there is one

The note is private and practical: what the coverage implied, what
the customer met, and the fix.
""",
                ),
                lesson(
                    "Keep Press in Proportion",
                    "Ending the course with a small, honest place for media work.",
                    """
## The habits

Pitch only a real fact. Write to one suitable journalist. Follow
up once. Prepare three points. Correct errors. In a crisis, help
the people harmed first.

## Most weeks need no pitch

A month with no news is a normal month. Use it for customers.

## Coverage cannot repair poor work

Module 3 said a business with excellent coverage and poor behaviour
has a problem, not a reputation. The reverse can survive a quiet
press year.

## The customer's experience is the lasting record

After this course, the question is not whether you were mentioned.
It is whether the next customer received what you promised.
""",
                ),
            ],
            quiz(
                8,
                "After the Coverage",
                "Four questions on keeping coverage in proportion and matching behaviour to the story.",
                [
                    question(
                        "What should you do after saving a piece of coverage?",
                        [
                            "Rebuild the week around it",
                            "Return to delivery and answer enquiries as customers",
                            "Demand another article immediately",
                            "Stop serving current customers",
                        ],
                        1,
                    ),
                    question(
                        "What should you check after coverage?",
                        [
                            "Whether behaviour matches what the story implied",
                            "Only how many times the article was shared",
                            "Whether a new pitch can hide a service gap",
                            "Whether customers noticed nothing",
                        ],
                        0,
                    ),
                    question(
                        "When should you pitch again?",
                        [
                            "Every week, regardless of facts",
                            "When there is a new true fact",
                            "Whenever attention fades",
                            "To cover a delivery failure",
                        ],
                        1,
                    ),
                    question(
                        "What is the lasting record?",
                        [
                            "The mention itself",
                            "Whether the next customer received what was promised",
                            "The number of journalists contacted",
                            "A spike of traffic",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                "Check Reputation Against the Work",
                [
                    "The saved coverage: link, date, and any correction.",
                    "Any enquiries that arrived, and how they were answered.",
                    "One check that behaviour matched what the coverage implied.",
                    "What one customer expected, and whether the work matched.",
                    "Any gap, and the fix.",
                    "The decision that most weeks need no pitch.",
                ],
            ),
        ),
    ],
    "ENT-213": [
        module(
            4,
            "Decide Whether You Need a Deck",
            "Checking that a pitch deck is the right tool before you build one.",
            [
                lesson(
                    "Most First Businesses Need Customers First",
                    "Repeating the warning from the start of the course before any slides.",
                    """
## Module 1 said read this first

ENT-108 argued that for most first businesses the right amount to
raise is zero. A deck does not create customers. If you do not yet
have a customer who pays, the next work is the offer, not the
slides.

## Write why a deck is needed

Name the person who asked for it, and the decision they will make.
If nobody has asked, and you are not in a real funding conversation,
do not spend the week on a deck.

## A deck is not a business plan

It is a short aid to a conversation. If you need it to understand
your own business, write the one-page model first (ENT-110).

## Say no to a deck that hides a missing customer

Slides cannot replace evidence of demand. If the evidence is
missing, the honest next step is to get it.
""",
                ),
                lesson(
                    "Know Who Will Read It",
                    "Building only for a real reader and a real decision.",
                    """
## Different readers need different emphasis

Module 3 said the facts stay the same and the emphasis changes.
Before building, write who the reader is: an investor, a lender,
a partner, or a grant panel. If you do not know, you cannot choose
what to lead with.

## Ask what they decide

A lender looks at repayment. An investor looks at the chance of a
large outcome and the risk. A partner looks at delivery. Write the
decision in one line.

## Do not send a deck instead of answering a question

If they asked for last year's accounts, send the accounts. A deck
is not a substitute for the document they requested (Module 2).

## Keep the reader named on the draft

The first page of your working notes says who it is for. A deck
for everyone is a deck for no one.
""",
                ),
                lesson(
                    "Set a Time Limit",
                    "Giving the deck a fixed number of hours so it does not replace selling.",
                    """
## A deck can absorb a month

Choose the hours before you start. For a first version, a few
focused sessions are enough to find out whether the facts exist.

## If the facts are missing, stop

If you cannot fill the numbers from records, stop designing and
go get the records (ENT-304). A beautiful empty slide is not
progress.

## Selling hours stay in the week

Do not cancel customer conversations to finish a slide. The deck
is supposed to describe a business that is operating.

## Write the deadline

The date the first version will be shown to one honest reader.
Then stop polishing.
""",
                ),
            ],
            quiz(
                4,
                "Whether to Build a Deck",
                "Four questions on deciding if a deck is needed, who it is for, and limiting the time spent.",
                [
                    question(
                        "What should most first businesses seek before a deck?",
                        [
                            "A longer slide design",
                            "Customers who pay",
                            "A larger funding target",
                            "A new logo",
                        ],
                        1,
                    ),
                    question(
                        "What should you write before building?",
                        [
                            "Who the reader is and what they will decide",
                            "Only the colour scheme",
                            "A deck for everyone",
                            "A promise that slides will create demand",
                        ],
                        0,
                    ),
                    question(
                        "What should you do if a reader asked for accounts?",
                        [
                            "Send a deck instead",
                            "Send the accounts",
                            "Send a slogan",
                            "Wait until the deck is redesigned",
                        ],
                        1,
                    ),
                    question(
                        "What should you do if the numbers are not in the records?",
                        [
                            "Invent them for the slide",
                            "Stop designing and get the records",
                            "Hide the numbers",
                            "Cancel customer conversations until the deck is polished",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                "Decide on the Deck",
                [
                    "Whether a paying customer exists, and the evidence.",
                    "Who asked for a deck, or the decision that none is needed yet.",
                    "The reader and the decision they will make.",
                    "The hours and the deadline for a first version, if a deck is needed.",
                    "Any document a reader asked for that a deck must not replace.",
                ],
            ),
        ),
        module(
            5,
            "Ten Slides, One Point Each",
            "Keeping the deck short enough that each slide carries a single fact.",
            [
                lesson(
                    "Use the Short Structure",
                    "Following the order Module 1 described, and cutting anything that does not fit.",
                    """
## Ten to twelve slides

Module 1 said fewer is better. Give each slide one job: the
problem, the customer, the offer, the evidence, the model, the
numbers, the ask, and what happens next.

## One point per slide

If a slide needs two headlines, it is two slides or it is not
ready. A crowded slide hides the point.

## Cut the company history

A reader does not need the founding story unless it explains why
this team can deliver. ENT-202 already said the customer is the
hero. The deck is not an autobiography.

## Put detail in an appendix

Supporting tables go after the main slides, for questions. They
do not belong in the spoken path.
""",
                ),
                lesson(
                    "Write the Slide as a Sentence",
                    "Making the headline state the point, not a vague label.",
                    """
## A label is not a point

"Market" is a label. "Independent sports clubs still keep
membership on paper" is a point. Write headlines as sentences.

## The body supports the sentence

Three short lines, or one number with its source. If the body
argues with the headline, rewrite one of them.

## Read only the headlines

A reader who skims should still understand the case. If the
headlines alone do not make sense, the deck is not ready.

## Remove adjectives that carry no fact

"Revolutionary" and "unique" are not evidence. Replace them with
the customer, the result, or the number.
""",
                ),
                lesson(
                    "Make It Readable",
                    "Using plain design so the facts can be seen.",
                    """
## Module 1 said readable beats beautiful

Large type, few colours, and enough space. A slide that cannot be
read from the back of a small room has failed, however polished
it looks.

## One chart, if a chart helps

A chart needs a title that states the point, and a source. A
decorative chart wastes the slide.

## Check it on a phone

If the headline disappears on a small screen, enlarge it. Many
first reads happen on a laptop or a phone, not in a theatre.

## Ask one person to skim it

Give them two minutes. Ask what the business does and what you
want. If they cannot say, the slides are not yet clear.
""",
                ),
            ],
            quiz(
                5,
                "A Short Deck",
                "Four questions on slide count, one point per slide, sentence headlines, and readability.",
                [
                    question(
                        "How long should the main deck be?",
                        [
                            "As long as the history of the company",
                            "About ten to twelve slides, with detail in an appendix",
                            "Thirty slides, so nothing is left out",
                            "One slide with every fact",
                        ],
                        1,
                    ),
                    question(
                        "What should a slide headline be?",
                        [
                            "A vague label such as Market",
                            "A sentence that states the point",
                            "An adjective such as revolutionary",
                            "The founder's biography",
                        ],
                        1,
                    ),
                    question(
                        "What should a skimming reader understand?",
                        [
                            "Nothing, until you present",
                            "The case, from the headlines alone",
                            "Only the colour scheme",
                            "The appendix first",
                        ],
                        1,
                    ),
                    question(
                        "What matters more than decoration?",
                        [
                            "That the facts can be read",
                            "That the slides look expensive",
                            "That every slide has a chart",
                            "That the type is small and dense",
                        ],
                        0,
                    ),
                ],
            ),
            assignment(
                5,
                "Build the Short Deck",
                [
                    "The slide list, with one point each, and no more than twelve main slides.",
                    "Headlines written as sentences.",
                    "The skim test: what one reader understood from the headlines.",
                    "Any adjective removed and replaced with a fact.",
                    "The appendix list, kept out of the main path.",
                    "A readability check on a small screen.",
                ],
            ),
        ),
        module(
            6,
            "Numbers That Match the Records",
            "Putting only figures you can trace to accounts, customers or a stated assumption.",
            [
                lesson(
                    "Every Number Needs a Source",
                    "Marking whether a figure comes from records or from an assumption.",
                    """
## Module 2 said readers assess whether you understand the business

A number with no source fails that test. Beside each figure, write
record or assumption.

## Records come first

Customers who paid, revenue received, costs paid. Use the same
definitions as your accounts (ENT-304). Do not mix a hoped-for
month into a past month.

## Assumptions must be visible

If a future figure depends on a conversion rate, state the rate
and where it came from. A hidden assumption looks like a fact.

## If you cannot source it, remove it

An unsourced market size is worse than no market size. Say what
you know.
""",
                ),
                lesson(
                    "Make the Ask Specific",
                    "Stating the amount, the use, the milestone and the timing.",
                    """
## Module 2 listed the ask

How much. What it will be spent on. What that achieves. How long
it lasts. A vague request to "raise some funding" is not an ask.

## The spend must add up

The parts of the spend should equal the amount asked. If they do
not, the reader will notice.

## The milestone must be checkable

"Grow" is not a milestone. "Reach a set number of paying customers
by a date" can be checked. Use a milestone the records can later
prove.

## Do not ask for money the plan does not need

If customers can fund the next step, say that. An ask inflated
beyond the milestone looks careless.
""",
                ),
                lesson(
                    "Prepare the Documents Behind the Slides",
                    "Having the records ready before anyone asks to see them.",
                    """
## Module 2 said everything is checked

If someone is serious, they will ask for accounts, contracts,
and evidence of revenue. Prepare those before the meeting.

## The slide and the record must match

If the slide says twelve customers, the record should show twelve
customers, with the same definition. A mismatch ends trust.

## Do not share documents casually

Customer contracts and bank details are sensitive. Share them
through a proper process, and only with a party who has a real
reason. If you are unsure what to share, ask a qualified adviser.

## Write the list of documents

The list is part of the deck preparation, not an afterthought.
""",
                ),
            ],
            quiz(
                6,
                "Deck Numbers",
                "Four questions on sourcing figures, making a specific ask, and matching slides to records.",
                [
                    question(
                        "What should sit beside every number?",
                        [
                            "A decorative icon",
                            "Whether it comes from a record or an assumption",
                            "A larger unofficial figure",
                            "Nothing, if the slide looks confident",
                        ],
                        1,
                    ),
                    question(
                        "What should the ask state?",
                        [
                            "That you want to raise some funding",
                            "The amount, the use, the milestone and the timing",
                            "Only the valuation",
                            "A promise with no spend breakdown",
                        ],
                        1,
                    ),
                    question(
                        "What should you do if a slide figure does not match the record?",
                        [
                            "Leave it, if the slide looks better",
                            "Change the slide to match the record",
                            "Change the record to match the slide",
                            "Remove the record from the document list",
                        ],
                        1,
                    ),
                    question(
                        "What should you do with an unsourced market size?",
                        [
                            "Keep it because readers expect one",
                            "Remove it, or replace it with what you can support",
                            "Round it upward",
                            "Hide the lack of a source",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                "Source the Deck Numbers",
                [
                    "Each number marked as record or assumption, with the source.",
                    "The ask: amount, use of funds, milestone, and timing.",
                    "The spend breakdown adding up to the amount.",
                    "The document list a serious reader may request.",
                    "One slide figure checked against the record.",
                    "Any unsourced figure you removed.",
                ],
            ),
        ),
        module(
            7,
            "The Meeting Is a Conversation",
            "Using the deck to support questions, not to deliver a speech.",
            [
                lesson(
                    "Leave Time for Questions",
                    "Keeping the spoken part short enough that the reader can ask.",
                    """
## Module 3 said the common error is a long presentation

Plan to speak for a short part of the meeting. The rest is for
their questions. If you talk until the time ends, you have not
learned what they need to decide.

## Start with the point

Say what the business does and what you are asking, in the first
minute. Then use slides only where they help.

## Stop when a question comes

Answer the question. Do not say you will get to it at the end if
the answer is short. A deferred question feels like avoidance.

## Watch the time they have

If they have thirty minutes, do not prepare a thirty-minute
speech. Prepare ten minutes and twenty minutes of conversation.
""",
                ),
                lesson(
                    "Answer with the Record",
                    "Using the prepared documents when a question needs evidence.",
                    """
## A confident tone is not an answer

If they ask how many customers paid, give the number and the
definition. If the document is ready, show it.

## Say when you do not know

"I do not know, and I will send the figure by Friday" is a
complete answer. A guess in the room becomes a due-diligence
problem later.

## Do not argue with a fair doubt

If they doubt an assumption, explain the assumption. Do not treat
the doubt as an insult. Their job is to test the case.

## Write the questions afterward

The questions you could not answer are the preparation for the
next meeting. Record them the same day.
""",
                ),
                lesson(
                    "Do Not Change the Facts for the Room",
                    "Keeping the numbers stable even when a different emphasis would please the listener.",
                    """
## Module 3 allowed a change of emphasis

You may lead with the slides that matter to this reader. You may
not change a revenue figure because the room feels sceptical.

## If a fact is weak, say it is weak

A short history can be stated as a short history. Inflating it
in the meeting is the same error as inflating it on the slide.

## Keep the ask stable

Do not raise or lower the amount because of the mood in the room.
A changed ask needs a changed plan, written afterward.

## Send the same deck you presented

If you follow up, the slides should match what you said. A
different number in the follow-up destroys the meeting.
""",
                ),
            ],
            quiz(
                7,
                "The Pitch Meeting",
                "Four questions on leaving time for questions, answering from records, and keeping facts stable.",
                [
                    question(
                        "What should most of the meeting be for?",
                        [
                            "An uninterrupted speech",
                            "Questions and answers",
                            "Reading every appendix slide",
                            "Changing the numbers to fit the mood",
                        ],
                        1,
                    ),
                    question(
                        "What should you do if you do not know a figure?",
                        [
                            "Guess confidently",
                            "Say you do not know, and send the figure by a stated date",
                            "Change the subject",
                            "Inflate a nearby number",
                        ],
                        1,
                    ),
                    question(
                        "What may change for a different reader?",
                        [
                            "The revenue figure",
                            "Which slides lead",
                            "The definition of a customer",
                            "The ask, according to the mood",
                        ],
                        1,
                    ),
                    question(
                        "What should the follow-up deck match?",
                        [
                            "A more impressive version of the numbers",
                            "The facts you presented in the meeting",
                            "Whatever the reader seemed to want",
                            "A new ask chosen after the meeting without a new plan",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                "Run the Meeting as a Conversation",
                [
                    "The planned split: short presentation, and time left for questions.",
                    "The opening minute: what the business does and what you are asking.",
                    "One question answered from a record.",
                    "Any figure you did not know, and the date you will send it.",
                    "The questions recorded the same day.",
                    "Confirmation that the follow-up numbers matched the meeting.",
                ],
            ),
        ),
        module(
            8,
            "After the Meeting, Keep the Business",
            "Tracking the funding conversation without letting it replace customers and delivery.",
            [
                lesson(
                    "Log the Meeting the Same Day",
                    "Recording who you met, what they asked, and the next step.",
                    """
## Module 3 said run it as a process

Write the name, the date, the stage, the questions, the next step
and the date of that step. A funding conversation that lives only
in memory gets lost.

## Record a no, and the reason

If they decline, write the reason they gave. Do not invent a
kinder reason. The reason tells you whether the deck, the
evidence, or the fit was the issue.

## Do not chase without a next step

If they did not agree a next step, one follow-up is enough
(ENT-205). Then return to the business.

## Keep the log private

The log contains other people's decisions. Do not share it
casually.
""",
                ),
                lesson(
                    "Send What You Promised",
                    "Following up with the documents and figures you said you would send.",
                    """
## A promise in the meeting is a promise

If you said a figure would arrive by Friday, send it by Friday.
The follow-up is part of due diligence, not a courtesy.

## Send only what was asked

Do not bury the requested figure in a new deck. Send the figure,
with its source.

## If the figure is worse than you implied, say so

Correct the implication. A follow-up that quietly changes the
story is worse than a weak number.

## Record that it was sent

Date and what was sent. The log is incomplete without it.
""",
                ),
                lesson(
                    "Do Not Pause the Business for the Raise",
                    "Keeping customers, delivery and cash moving while conversations continue.",
                    """
## Module 3 said keep the business alive

Raising takes months. Customers and delivery cannot wait for a
decision that may be no.

## Set the weekly limit

The funding log gets a fixed hour. The rest of the week stays
with the work that pays. ENT-112's finish time still applies.

## Cash decisions stay conservative

Do not spend as if the raise has arrived. Until money is received,
it is not cash (ENT-110).

## The course ends with the business

A deck is a tool for a specific conversation. The business is the
customer, the record, and the promise kept. If the conversation
ends, that work is still there.
""",
                ),
            ],
            quiz(
                8,
                "After the Pitch",
                "Four questions on logging the meeting, sending promised figures, and keeping the business running.",
                [
                    question(
                        "What should be written the same day?",
                        [
                            "Only a hopeful summary",
                            "Who you met, the questions, the next step and its date",
                            "A new set of numbers",
                            "Nothing, if the meeting felt positive",
                        ],
                        1,
                    ),
                    question(
                        "What should a follow-up contain?",
                        [
                            "A new deck that changes the figures",
                            "What you promised to send, with its source",
                            "A complaint that they have not decided",
                            "A larger ask",
                        ],
                        1,
                    ),
                    question(
                        "What should you not do while waiting for a funding decision?",
                        [
                            "Keep serving customers",
                            "Spend as if the money has already arrived",
                            "Keep the weekly funding hour limited",
                            "Record a decline and its reason",
                        ],
                        1,
                    ),
                    question(
                        "What remains if the funding conversation ends?",
                        [
                            "Nothing",
                            "The customer, the record, and the promise kept",
                            "Only the deck",
                            "A duty to stop delivering",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                "Follow Up and Keep Operating",
                [
                    "The same-day log: name, date, questions, next step, and date.",
                    "Any decline, with the reason given.",
                    "What you promised to send, and the date it was sent.",
                    "Any correction if a figure was weaker than implied.",
                    "The weekly hour limit for funding work.",
                    "Confirmation that customer delivery continued during the conversation.",
                ],
            ),
        ),
    ],
    "ENT-214": [
        module(
            4,
            "A Narrow Offer",
            "Describing expertise as a specific result for a specific client, not as general consulting.",
            [
                lesson(
                    "Name the Client and the Result",
                    "Turning a broad skill into an offer someone can recognise.",
                    """
## Module 1 said narrow wins

"Business consultant" gives a buyer no reason to choose you and no
basis for a price. Write one sentence: who the client is, and what
result they have after the work.

## The result must be observable

"Better operations" is vague. "A weekly cash sheet the club
treasurer can update" can be seen. Choose a result the client can
recognise.

## Leave out skills the offer does not use

A long list of abilities sounds flexible and sells poorly. The
offer is the result, not the inventory of what you know.

## Test the sentence on one person

Ask someone in that client group whether they recognise the
problem. If they do not, narrow again.
""",
                ),
                lesson(
                    "Say Who It Is Not For",
                    "Refusing clients whose problem the offer does not solve.",
                    """
## A narrow offer includes a refusal

If the client wants a different result, the offer is not for them.
Say so early. ENT-205 called this qualifying.

## Write the refusal

"This offer is not for organisations that need daily on-site
management." The refusal protects the scope.

## Do not widen in the first conversation

A prospect may ask for extra work. Note it. Do not silently expand
the offer to win the first yes.

## Keep the sentence stable for a month

Changing the offer every week prevents anyone from referring you
accurately. Hold it long enough to test.
""",
                ),
                lesson(
                    "Show One Piece of Evidence",
                    "Attaching a real example of the result, with permission.",
                    """
## Expertise is easier to believe with an example

A short before-and-after, a sample checklist, or a result a client
allowed you to describe. ENT-202's permission rule applies.

## Do not invent a client

If you have no client yet, show a sample of the work product and
say it is a sample. A fictional case study is a false claim.

## Keep the example inside the offer

The example should show the same result the sentence promises. An
unrelated success story confuses the buyer.

## Update the example when the offer changes

An old example for a retired offer should be retired with it.
""",
                ),
            ],
            quiz(
                4,
                "A Narrow Consulting Offer",
                "Four questions on naming the client and result, refusing a poor fit, and showing evidence.",
                [
                    question(
                        "What should the offer sentence name?",
                        [
                            "Every skill you have",
                            "The client and the observable result",
                            "A general title such as business consultant",
                            "A price with no result",
                        ],
                        1,
                    ),
                    question(
                        "What should you do if a prospect wants a different result?",
                        [
                            "Silently widen the offer",
                            "Say the offer is not for that need",
                            "Agree and decide the scope later",
                            "Lower the price and hope",
                        ],
                        1,
                    ),
                    question(
                        "What should you do if you have no client example yet?",
                        [
                            "Invent a case study",
                            "Show a sample and say it is a sample",
                            "Claim several clients",
                            "Avoid showing any work",
                        ],
                        1,
                    ),
                    question(
                        "How long should the offer sentence stay stable?",
                        [
                            "It should change every week",
                            "Long enough to test, such as a month",
                            "Only for one conversation",
                            "Forever, even if it fails",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                "Write the Narrow Offer",
                [
                    "The offer sentence: client and observable result.",
                    "Who the offer is not for.",
                    "What one person in the client group said when they heard it.",
                    "The evidence or sample, and whether it is a real permitted example or a labelled sample.",
                    "Any request you refused because it was outside the offer.",
                ],
            ),
        ),
        module(
            5,
            "Scope Before the Work",
            "Writing what is included, what is not, and when the work ends, before starting.",
            [
                lesson(
                    "Write the Outcome and the Boundary",
                    "Agreeing the result, the inputs the client must provide, and the end date.",
                    """
## Module 3 said agree the outcome in writing

Before work starts, write the result, the start date, the end
date, and what the client must provide. A verbal scope becomes a
dispute.

## List what is not included

The exclusions protect both sides. If extra meetings are not
included, say so.

## The client inputs are part of the scope

If you need their records by a date, write that. A delay caused
by missing inputs should move the end date, and the note should
say so.

## Both sides keep the same note

Send the scope and ask the client to confirm. Starting before
confirmation is how scope drifts on day one.
""",
                ),
                lesson(
                    "Price the Scope You Wrote",
                    "Attaching one price to the written scope, not to an open-ended hope.",
                    """
## The price belongs to this scope

ENT-207 applies. The price covers the written result. It does not
cover whatever the client later assumes.

## Do not start at a vague hourly promise

Module 2 said hourly pricing penalises expertise. If you use hours
at all, cap them and say what happens at the cap.

## A change needs a new note

If the client asks for more, write the new scope and the new
price before doing the extra work. A favour becomes the new
expectation.

## Record the agreed price

The confirmation includes the price, the payment timing, and the
scope. ENT-214's earlier modules and ENT-110 both care about when
money arrives. Say whether payment is before, during, or after.
""",
                ),
                lesson(
                    "Stop When the Scope Is Done",
                    "Ending the engagement when the written result has been delivered.",
                    """
## Delivery is the finish

Module 3 said the client should be better off, not merely
informed. When the written result exists and has been handed
over, the engagement ends.

## A closing note

What was delivered, what the client should do next, and what was
out of scope. The note prevents a quiet extension.

## Do not linger unpaid

Further help is a new scope. Staying available without a new
agreement spends the hours the price did not cover.

## Ask whether the result was usable

One question: could they use what was delivered? The answer is
the quality check, not the length of the document.
""",
                ),
            ],
            quiz(
                5,
                "Written Scope",
                "Four questions on agreeing scope, pricing that scope, and stopping when it is delivered.",
                [
                    question(
                        "What should be written before the work starts?",
                        [
                            "Only a friendly intention",
                            "The result, dates, client inputs, exclusions, and price",
                            "An open hourly promise",
                            "A scope that can change without a note",
                        ],
                        1,
                    ),
                    question(
                        "What should happen if the client asks for extra work?",
                        [
                            "Do it unpaid to be helpful",
                            "Write a new scope and price before doing it",
                            "Add it silently to the old price",
                            "Refuse to discuss it",
                        ],
                        1,
                    ),
                    question(
                        "When does the engagement end?",
                        [
                            "When the client keeps asking",
                            "When the written result has been delivered",
                            "Never, if the relationship is friendly",
                            "Only when a long document exists",
                        ],
                        1,
                    ),
                    question(
                        "What is the quality check?",
                        [
                            "The length of the document",
                            "Whether the client could use the result",
                            "How many extra hours were given",
                            "Whether the scope stayed vague",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                "Agree the Scope",
                [
                    "The written scope: result, dates, client inputs, and exclusions.",
                    "The client's confirmation.",
                    "The price, and when payment is due.",
                    "Any change request, and the new note written before extra work.",
                    "The closing note after delivery.",
                    "The client's answer on whether the result was usable.",
                ],
            ),
        ),
        module(
            6,
            "Price the Outcome",
            "Charging for the result and the responsibility, not for the speed of the hour.",
            [
                lesson(
                    "Do Not Punish Yourself for Being Fast",
                    "Seeing why an hourly rate makes expertise cheaper as skill grows.",
                    """
## Module 2 already priced the result

If you charge by the hour, becoming faster lowers your fee. The
client is buying the result, not the clock.

## Write the outcome price

The price is for the scoped result. Show what is included. Do not
apologise for a price that reflects the result.

## Use hours only as an internal check

Estimate the hours so you know the work fits your week (ENT-109).
Do not make that estimate the client's price unless the scope is
genuinely time-based and capped.

## If the work overruns, look at the scope

An overrun often means the scope was vague or the client inputs
were late. Fix the next scope. Do not quietly absorb every overrun.
""",
                ),
                lesson(
                    "Include the Responsibility in the Price",
                    "Recognising that advice carries a duty, not only a task.",
                    """
## Module 3 said advising carries obligations

The price is not only for the hours of production. It also covers
the care required: checking the work, staying inside what you are
competent to do, and not pretending to a qualification you lack.

## Do not take work outside your competence

If the client needs a regulated professional, say so. Taking the
work anyway is not entrepreneurship. It is a risk to the client.

## Say what you are not

If you are not a lawyer, accountant or other regulated adviser,
say that plainly. The client can then get the right help.

## Price the work you can stand behind

If you cannot stand behind the result, do not sell it. A lower
price does not repair a competence gap.
""",
                ),
                lesson(
                    "Ask for Payment on a Written Schedule",
                    "Setting when money arrives, including a deposit where the work requires it.",
                    """
## Say the schedule in the scope

Deposit before start, payment at a midpoint, or payment on
delivery. Choose one and write it. ENT-110 said timing is part of
the model.

## Do not start unpaid work that you cannot carry

If the engagement needs preparation before any client payment,
decide whether you can carry that cost. If you cannot, the deposit
is the start condition.

## A late payment pauses new work

If an agreed payment is late, say so and pause the next stage.
Continuing without comment teaches that the schedule was optional.

## Record what was paid

Date and amount. The engagement record is incomplete without it.
""",
                ),
            ],
            quiz(
                6,
                "Outcome Pricing",
                "Four questions on pricing the result, staying inside competence, and writing the payment schedule.",
                [
                    question(
                        "Why is an hourly rate a poor fit for expertise?",
                        [
                            "Clients never understand hours",
                            "Becoming faster lowers the fee, even though the client is buying the result",
                            "Hours cannot be estimated",
                            "Outcomes cannot be written down",
                        ],
                        1,
                    ),
                    question(
                        "What should you do if the client needs a regulated professional?",
                        [
                            "Take the work anyway",
                            "Say so, and do not pretend to that qualification",
                            "Charge less and do it",
                            "Hide the gap",
                        ],
                        1,
                    ),
                    question(
                        "What should the payment schedule be?",
                        [
                            "Unwritten, to stay flexible",
                            "Written in the scope, with a deposit if the work requires it",
                            "Whenever the client feels ready",
                            "Only after unlimited extra work",
                        ],
                        1,
                    ),
                    question(
                        "What should you do if an agreed payment is late?",
                        [
                            "Continue without comment",
                            "Say so and pause the next stage",
                            "Lower the price immediately",
                            "Delete the scope",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                "Price the Scoped Outcome",
                [
                    "The outcome price, and what it includes.",
                    "The internal hour estimate, kept separate from the client price.",
                    "A statement of what you are not qualified to do.",
                    "The written payment schedule.",
                    "Whether a deposit is required before work starts.",
                    "The payment record: date and amount.",
                ],
            ),
        ),
        module(
            7,
            "Deliver a Result They Can Use",
            "Handing over work the client can act on, and checking that they could.",
            [
                lesson(
                    "Start from the Client's Current Practice",
                    "Learning how the work is done now before recommending a change.",
                    """
## Advice that ignores the current practice is unused

Ask how the task is done today, who does it, and what has already
been tried. Write the answers before recommending anything.

## Recommend the smallest useful change

A complete redesign the client cannot run is not a delivery. The
smallest change that produces the scoped result is more likely to
be used.

## Use their words

If they call it the membership book, do not rename it in the
handover unless the new name helps them. ENT-205's diagnosis
habit applies inside delivery too.

## Confirm the result still matches the scope

If the diagnosis shows the scoped result is wrong, stop and agree
a new scope. Do not quietly deliver a different project.
""",
                ),
                lesson(
                    "Hand Over Something They Can Operate",
                    "Leaving a checklist, a sheet, or a routine, not only a report.",
                    """
## Module 3 said a document nobody acts on has failed

The handover should include the thing they will use on Monday: a
sheet, a checklist, a calendar, or a decision written down.

## Walk through it once

Do the first use with them, or show the steps in a short call.
A file sent without a walkthrough often sits unopened.

## Name who owns it after you leave

Write the person's role. If nobody owns it, the result will fade.

## Keep a copy of what you handed over

The copy is the record of what the scope produced.
""",
                ),
                lesson(
                    "Check After Two Weeks",
                    "Asking whether the result is still in use.",
                    """
## Use is the test

Two weeks after handover, ask whether they used it and what got
in the way. A polite thank-you is not evidence of use.

## Fix a handover problem if it was yours

If the sheet was unclear, clarify it. That is part of delivering
the scoped result, within reason. A new project is a new scope.

## Do not chase forever

One check is enough. If they chose not to use a usable result,
record that. The engagement is still complete.

## Write the answer

Used, partly used, or not used, and why. The next offer can learn
from that line.
""",
                ),
            ],
            quiz(
                7,
                "Usable Delivery",
                "Four questions on starting from current practice, handing over an operable result, and checking use.",
                [
                    question(
                        "What should you learn before recommending a change?",
                        [
                            "Only what you already planned to sell",
                            "How the task is done now, who does it, and what has been tried",
                            "The client's logo rules",
                            "Nothing, so the advice stays independent",
                        ],
                        1,
                    ),
                    question(
                        "What should the handover include?",
                        [
                            "Only a long report",
                            "Something the client can use, such as a sheet or checklist",
                            "A new project that was not scoped",
                            "A promise to stay available forever",
                        ],
                        1,
                    ),
                    question(
                        "What should you ask two weeks later?",
                        [
                            "Whether they used the result, and what got in the way",
                            "Whether they will write a public review",
                            "Whether they want unlimited further help",
                            "Nothing, because the file was sent",
                        ],
                        0,
                    ),
                    question(
                        "What should you do if the diagnosis shows the scoped result is wrong?",
                        [
                            "Quietly deliver a different project",
                            "Stop and agree a new scope",
                            "Ignore the diagnosis",
                            "Deliver the old result anyway",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                "Hand Over a Usable Result",
                [
                    "Notes on how the client does the task now.",
                    "The smallest change that produces the scoped result.",
                    "The handover item they can operate, and who owns it.",
                    "The walkthrough you did.",
                    "The two-week check: used, partly used, or not used, and why.",
                    "Any clarification that was part of the original scope.",
                ],
            ),
        ),
        module(
            8,
            "The Hours Ceiling",
            "Seeing the limit of selling expertise by the hour of your life, and choosing what to do about it.",
            [
                lesson(
                    "Count the Hours the Offer Actually Takes",
                    "Including preparation, delivery, handover and follow-up in the real load.",
                    """
## Module 3 named the ceiling

A consulting business is bounded by your hours. Count the hours
one engagement actually takes, including the unpaid edges:
scoping, handover, and the two-week check.

## Multiply by the engagements in a month

If one engagement takes twelve hours and the month has forty
hours you can sell, the ceiling is visible. Write it.

## Leave hours for selling and admin

The ceiling is not the whole week. ENT-109 said a solo week must
also hold admin. Keep those hours out of the delivery count.

## If the month is already at the ceiling, stop selling

A new yes past the ceiling breaks delivery or the finish time
(ENT-112). The later date is the honest answer.
""",
                ),
                lesson(
                    "Raise the Price Before You Add Hours",
                    "Using price, not longer days, when demand exceeds the ceiling.",
                    """
## More demand is not a reason to work nights

If good clients are waiting, the first response is the price and
the scope, not a longer day. ENT-207's yearly review applies.

## A higher price can reduce the load

Fewer engagements at a price that matches the result can earn the
same and leave room to deliver well.

## Do not raise the price and also expand the scope

If the price rises, the scope stays the written scope. Otherwise
the ceiling does not move.

## Tell waiting clients the date

A queue with dates is workable. A queue of vague yeses is how the
ceiling breaks.
""",
                ),
                lesson(
                    "Decide Whether Hours Are Enough",
                    "Choosing to stay within the ceiling, or to build something that does not depend only on your hours.",
                    """
## Staying within the ceiling is legitimate

Module 3 said a consulting practice can be a good living. You do
not have to productise it. You do have to see the ceiling.

## A product is a separate decision

A checklist, a course, or a template can earn without a new hour
of delivery. Building one is a different project, with its own
customer test (ENT-102). Do not start it in the same week you are
already at the ceiling.

## Write the choice

Stay within the hours. Or, later, test one product. Date the
choice.

## The client result remains the standard

Whether you stay hourly-bounded or later build a product, the
work is still a result the client can use. Hours, price and
scope are how you keep being able to deliver it.
""",
                ),
            ],
            quiz(
                8,
                "The Ceiling",
                "Four questions on counting real engagement hours, raising price before adding hours, and choosing whether to stay within the ceiling.",
                [
                    question(
                        "What should the hour count include?",
                        [
                            "Only the visible delivery meeting",
                            "Preparation, delivery, handover and follow-up",
                            "Only selling time",
                            "Every hour of the week, including rest",
                        ],
                        1,
                    ),
                    question(
                        "What is the first response when demand exceeds the ceiling?",
                        [
                            "Work nights",
                            "Review the price and the scope",
                            "Say yes without dates",
                            "Drop the handover",
                        ],
                        1,
                    ),
                    question(
                        "What should you do if the month is already at the ceiling?",
                        [
                            "Accept the new work anyway",
                            "Offer a later date",
                            "Skip the two-week check",
                            "Widen the scope for free",
                        ],
                        1,
                    ),
                    question(
                        "What remains the standard, whatever you decide about hours?",
                        [
                            "A result the client can use",
                            "The longest possible day",
                            "The vaguest possible scope",
                            "An hourly rate with no cap",
                        ],
                        0,
                    ),
                ],
            ),
            assignment(
                8,
                "Set the Hours Ceiling",
                [
                    "The hours one engagement actually takes, including scoping, handover and follow-up.",
                    "The monthly delivery hours available after admin and selling.",
                    "The ceiling: how many engagements the month can hold.",
                    "Any later date offered because the ceiling was reached.",
                    "The price decision if demand exceeded the ceiling.",
                    "The written choice: stay within the hours, or later test one product.",
                ],
            ),
        ),
    ],
    "ENT-301": [
        module(
            4,
            "Questions Before You Choose a Form",
            "Preparing the facts a professional needs, without treating this course as legal or tax advice.",
            [
                lesson(
                    "This Remains Education, Not Advice",
                    "Repeating the warning from the start of the course before any structure decision.",
                    """
## Module 1 said read this first

No entity type is named here as the one that applies to you.
Names differ by country. Two forms with similar names can work
differently. This lesson prepares questions. It does not choose
your structure.

## Do not copy a friend's form

A structure that suited another business, in another place or at
another size, may be wrong for you. The professional advice has
to be about your facts.

## Write your country and your activity

The first lines of the question sheet are where you operate and
what the business actually does. Without those, no one can advise
you properly.

## Stop if you are about to sign

If a form, a guarantee, or a registration is in front of you,
pause and take the sheet to a qualified adviser. Signing first
is how Module 3's expensive mistakes begin.
""",
                ),
                lesson(
                    "List the Facts, Not the Preference",
                    "Writing what is true about the business before deciding what you hope the structure will be.",
                    """
## Module 2 listed what an adviser needs

What the business does. Where it operates. Who owns it. Whether
anyone else will invest. What you own personally that you want
kept separate. Whether you will hire.

## Add the money facts

Expected revenue, whether customers are individuals or
organisations, and whether you will take on debt. These change
the questions, even though they do not decide the answer here.

## Mark what you do not know

Unknown is a useful line. Guessing on the sheet wastes the
adviser's time.

## Keep the sheet to two pages

A long essay hides the facts. Two pages of facts and questions
is enough for a first meeting.
""",
                ),
                lesson(
                    "Write the Questions You Will Ask",
                    "Preparing specific questions about liability, tax, cost and ongoing duties.",
                    """
## Questions, not a requested outcome

Ask what forms are available where you operate, what each means
for liability, how each is taxed, what it costs to set up and to
maintain, and what happens if you stop.

## Ask what you would personally still owe

Module 1 explained unlimited and limited liability. Ask, for your
facts, what you could still owe personally, including under any
guarantee.

## Ask what you must do every year

Module 3 said forming an entity creates continuing duties. Ask
which filings, accounts and notices apply.

## Do not leave with only a name

Leave with the duties, the costs, and the risks written down. A
structure name without those is not a decision.
""",
                ),
            ],
            quiz(
                4,
                "Questions Before a Structure",
                "Four questions on treating the course as education, preparing facts, and asking a professional.",
                [
                    question(
                        "What does this course not do?",
                        [
                            "Help you prepare questions",
                            "Name the entity type that applies to you",
                            "Explain that rules differ by country",
                            "Warn you before signing",
                        ],
                        1,
                    ),
                    question(
                        "What belongs on the question sheet?",
                        [
                            "Only the structure you hope to have",
                            "What the business does, where it operates, who owns it, and what you do not know",
                            "A friend's structure, copied",
                            "A signature, before advice",
                        ],
                        1,
                    ),
                    question(
                        "What should you ask about liability?",
                        [
                            "Nothing, if the name sounds limited",
                            "What you could still owe personally, including under a guarantee",
                            "Only the registration fee",
                            "Whether a friend was sued",
                        ],
                        1,
                    ),
                    question(
                        "What should you leave a professional meeting with?",
                        [
                            "Only the name of a structure",
                            "The duties, costs and risks, written down",
                            "A signed guarantee you have not read",
                            "A promise that no filings will be needed",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                "Prepare the Structure Questions",
                [
                    "The country or countries where you operate, and what the business does.",
                    "The fact sheet: owners, money, customers, hiring, and anything marked unknown.",
                    "The questions on available forms, liability, tax, setup cost, yearly duties, and what happens if you stop.",
                    "The question about what you could still owe personally.",
                    "A note that you will not sign a form or guarantee before advice.",
                    "The name of the qualified adviser you will ask, or how you will find one.",
                ],
            ),
        ),
        module(
            5,
            "What Limited Liability Does Not Cover",
            "Seeing the limits of a structure name, including guarantees and personal promises.",
            [
                lesson(
                    "A Structure Name Is Not a Shield by Itself",
                    "Checking what the form actually does, and what it does not do.",
                    """
## Module 1 separated unlimited and limited liability

Limited liability, where it exists, can separate some business
debts from personal assets. It does not erase every personal
obligation. The exact effect depends on the form and the country.
Ask the adviser, do not assume.

## Ask what pierces or ignores the separation

Rules differ. Ask what behaviour could make you personally
responsible even after a limited form is registered: unpaid
duties, personal guarantees, or mixing money. Write the answers.

## Registration is not the end of care

Module 3 said running it properly continues after setup. A
registered name does not file the accounts for you.

## Do not tell customers you have protection you have not confirmed

Say only what the adviser confirmed for your form.
""",
                ),
                lesson(
                    "Read a Personal Guarantee Before You Sign",
                    "Treating a guarantee as a personal promise, whatever the business form is called.",
                    """
## Module 3 named this mistake

A personal guarantee can make you pay even if the business form
limits other debts. Read it. If you do not understand it, do not
sign it. Take it to the adviser.

## Ask what triggers payment

When would the guarantee be called? What amount? Can it be
limited? Write the answers.

## A guarantee for a lease, a loan or a supplier is still personal

The business purpose does not make the signature less personal.
Pause before signing.

## Keep a copy

If you sign after advice, keep the signed copy and the note of
what the adviser said.
""",
                ),
                lesson(
                    "Keep Business Money Separate",
                    "Using separate records and accounts so the business can be told apart from personal spending.",
                    """
## Mixing money hides the business

ENT-304 covers records. Here the point is structural: if personal
and business money are mixed, you cannot show what the business
owes, and you may weaken the separation you thought you had.
Ask the adviser what separation your form requires.

## Pay business costs from the business record

Where you have a business account, use it for business income
and costs. Do not treat it as a personal wallet.

## Write down any money you put in or take out

A note of money introduced or withdrawn keeps the record honest.

## Ask before you withdraw

Some forms restrict how money can be taken out. Ask before you
treat business cash as personal spending.
""",
                ),
            ],
            quiz(
                5,
                "Limits of Liability",
                "Four questions on the limits of a structure name, personal guarantees, and keeping money separate.",
                [
                    question(
                        "What should you do before assuming a structure protects you?",
                        [
                            "Rely on the name alone",
                            "Ask a qualified adviser what the form actually does in your country",
                            "Copy a friend's description",
                            "Tell customers you are fully protected",
                        ],
                        1,
                    ),
                    question(
                        "What is a personal guarantee?",
                        [
                            "A business promise that never reaches you",
                            "A personal promise that can make you pay even if the business form limits other debts",
                            "A marketing slogan",
                            "A filing you can ignore",
                        ],
                        1,
                    ),
                    question(
                        "What should you do if you do not understand a guarantee?",
                        [
                            "Sign it to keep the deal moving",
                            "Do not sign it, and take it to an adviser",
                            "Sign it and read it later",
                            "Ask the other party to explain it only verbally",
                        ],
                        1,
                    ),
                    question(
                        "Why keep business money separate?",
                        [
                            "So the business can be told apart from personal spending, as your form may require",
                            "So records are unnecessary",
                            "So guarantees become irrelevant",
                            "So you can skip asking an adviser",
                        ],
                        0,
                    ),
                ],
            ),
            assignment(
                5,
                "Check the Limits of Protection",
                [
                    "The adviser's answer on what your form does and does not protect, or the questions you will ask.",
                    "Any guarantee you have been asked to sign, marked read or not yet signed.",
                    "What triggers a guarantee, if one is proposed.",
                    "How business money is kept separate from personal spending.",
                    "A note of money you put into or took out of the business.",
                    "Confirmation that you will not claim protection the adviser has not confirmed.",
                ],
            ),
        ),
        module(
            6,
            "Write the Partner Terms",
            "Putting ownership, decisions and exits in writing before a disagreement.",
            [
                lesson(
                    "Module 3 Called This the Common Failure",
                    "Seeing why an unwritten partnership becomes expensive.",
                    """
## The awkward conversation is cheaper

Co-founder disputes often come from things never written down.
This lesson lists the terms to discuss. A qualified lawyer should
draft or review the agreement for your country. Do not treat this
lesson as that agreement.

## Write who owns what

Percentages, what each person put in, and whether ownership can
change. Verbal shares are not a record.

## Write who decides

Day-to-day decisions, and the decisions that need both people.
Without that line, every disagreement becomes a fight about
authority.

## Write what happens if someone leaves

Leaving, illness, or a wish to sell. The exit is easier to agree
before anyone wants to leave.
""",
                ),
                lesson(
                    "Agree How Money Is Taken Out",
                    "Deciding pay, drawings and reinvestment before the first profit.",
                    """
## Profit is not automatically personal pay

Ask the adviser how owners may take money out of the form you
use. Then agree, in writing, what each person may take and when.

## Unequal work needs a written answer

If one person works more hours, decide whether pay, ownership or
both reflect that. Silence becomes resentment.

## Reinvestment is a decision

Agree what stays in the business. A partner who assumes all
profit will be withdrawn, and a partner who assumes none will,
are already in conflict.

## Review once a year

The money terms can be reviewed on a date. They should not be
changed by whoever shouts louder in a hard month.
""",
                ),
                lesson(
                    "Do Not Start the Partnership on Trust Alone",
                    "Waiting for the written terms before ownership or authority is treated as settled.",
                    """
## Trust is not a substitute for the note

You can trust someone and still write the terms. The writing
protects the trust when memory differs.

## Do not give access before the terms

Bank access, signing authority, and public ownership claims
should follow the written agreement, not precede it.

## If you already started, write them now

An existing partnership without terms is a reason to write them
this month, with advice. Delay does not improve the position.

## Keep the signed copy

Each partner keeps a copy. A note only one person holds is not
an agreement.
""",
                ),
            ],
            quiz(
                6,
                "Partner Terms",
                "Four questions on writing ownership, decisions, money and exits before a dispute.",
                [
                    question(
                        "What should be written before a partnership is treated as settled?",
                        [
                            "Only a verbal share",
                            "Ownership, decision rights, money terms and what happens if someone leaves",
                            "A promise to discuss it later",
                            "Nothing, if you trust each other",
                        ],
                        1,
                    ),
                    question(
                        "Who should draft or review the agreement?",
                        [
                            "Whoever has the strongest opinion",
                            "A qualified lawyer for your country",
                            "A social media template, unsigned",
                            "No one, if the course listed the topics",
                        ],
                        1,
                    ),
                    question(
                        "What should happen before bank access is given?",
                        [
                            "The written agreement",
                            "A verbal assurance",
                            "A public announcement",
                            "Nothing",
                        ],
                        0,
                    ),
                    question(
                        "What should you do if the partnership already started without terms?",
                        [
                            "Wait for a dispute",
                            "Write the terms now, with advice",
                            "Assume memory will match",
                            "Give one partner sole access without a note",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                "Prepare the Partner Terms",
                [
                    "The ownership split, and what each person put in.",
                    "Who decides day-to-day matters, and which decisions need both people.",
                    "How money may be taken out, and what stays in the business.",
                    "What happens if someone leaves.",
                    "The date you will have a qualified lawyer draft or review the agreement.",
                    "Confirmation that access and public ownership claims wait for the written terms.",
                ],
            ),
        ),
        module(
            7,
            "The Yearly Duties",
            "Listing the filings, accounts and notices that continue after the business is set up.",
            [
                lesson(
                    "Setup Is Not the Last Task",
                    "Asking which duties repeat every year for your form.",
                    """
## Module 3 listed the recurring work

Annual accounts, filings, notices, and tax returns may apply.
Which ones apply depends on the form and the country. Ask the
adviser for the list that applies to you. Do not copy a list
from another country.

## Put each duty on a calendar

A duty with no date is a duty that will be missed. Write the
deadline and who prepares it.

## Ask what happens if a filing is late

The consequence differs. Knowing it is part of taking the duty
seriously. The course does not state the penalty for your
country.

## Keep proof of filing

Save the confirmation. A filing you cannot prove is a filing
you may have to explain.
""",
                ),
                lesson(
                    "Keep the Records the Filings Need",
                    "Collecting the books during the year, not in the week the filing is due.",
                    """
## ENT-304 is the record-keeping course

Filings depend on records. If the books are incomplete, the
yearly duty becomes a scramble. Keep the records monthly.

## Separate money makes the filing possible

Module 5 asked you to keep business money separate. The yearly
accounts need that separation to be real.

## Ask who prepares the accounts

You, or an accountant. Write the name. A duty with no owner
is missed.

## Do not invent figures to meet a deadline

A late true filing is a problem to fix with advice. A false
filing is worse. If the records are incomplete, tell the
adviser before the deadline.
""",
                ),
                lesson(
                    "Tell the Adviser When the Facts Change",
                    "Updating advice when owners, activity, or place of business changes.",
                    """
## A structure decision was based on facts

If you take a partner, move country, start hiring, or change
what the business does, the earlier advice may no longer fit.
Ask again.

## Do not wait for the yearly filing to mention a change

Some changes must be notified sooner. Ask which changes require
a notice, and by when.

## Update the calendar

A new duty gets a date. An old duty that no longer applies
should be confirmed as ended, not merely forgotten.

## Write the change

Date, what changed, and what the adviser said. The note is the
bridge between last year's decision and this year's facts.
""",
                ),
            ],
            quiz(
                7,
                "Yearly Duties",
                "Four questions on listing recurring duties, keeping records, and updating advice when facts change.",
                [
                    question(
                        "Where should the list of yearly duties come from?",
                        [
                            "A list copied from another country",
                            "A qualified adviser, for your form and country",
                            "A guess based on the structure name",
                            "Whatever a friend filed",
                        ],
                        1,
                    ),
                    question(
                        "What should each duty have?",
                        [
                            "A deadline and an owner",
                            "No date, so it stays flexible",
                            "A false figure if records are late",
                            "No proof of filing",
                        ],
                        0,
                    ),
                    question(
                        "What should you do if records are incomplete near a deadline?",
                        [
                            "Invent figures",
                            "Tell the adviser before the deadline",
                            "Skip the filing silently",
                            "Mix personal and business money to fill the gap",
                        ],
                        1,
                    ),
                    question(
                        "When should you ask the adviser again?",
                        [
                            "Never, after the first meeting",
                            "When owners, activity, or place of business changes",
                            "Only after a penalty arrives",
                            "Only if you change the logo",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                "Calendar the Yearly Duties",
                [
                    "The duty list from a qualified adviser, for your form and country.",
                    "Each duty's deadline and owner.",
                    "Where proof of filing will be kept.",
                    "Who prepares the accounts.",
                    "Any change in facts, and the advice you sought after it.",
                    "The calendar date of the next filing.",
                ],
            ),
        ),
        module(
            8,
            "Take the Sheet to a Professional",
            "Using the prepared questions in a real meeting, and recording the answers.",
            [
                lesson(
                    "Book the Meeting with the Sheet Ready",
                    "Arriving with facts and questions so the hour can produce a decision path.",
                    """
## Module 2 said preparation makes the hour worth more

Take the fact sheet, the liability questions, the partner notes
if you have a partner, and the list of anything you have been
asked to sign.

## Ask who you are meeting

An accountant and a lawyer do different work. Ask which one
fits the question. You may need both. Do not assume one meeting
covers every duty.

## Write the answers during the meeting

Memory edits advice. Write the form discussed, the duties, the
costs, and the risks.

## Do not leave with an unsigned action you do not understand

If the next step is a filing or a signature, ask what it does
before you leave.
""",
                ),
                lesson(
                    "Record the Decision and the Reasons",
                    "Writing what was chosen, why, and what you must do next.",
                    """
## The decision note

Date, adviser, the form discussed, why it fits the facts, and
what was rejected. If no form was chosen yet, write that too.

## List the next actions

Registrations, accounts, agreements, and dates. Each action has
an owner.

## Keep the note with the business records

The note is how a later change of facts can be compared with
the original advice.

## Do not treat the note as permanent law

It records advice for the facts you gave. If the facts change,
Module 7 said to ask again.
""",
                ),
                lesson(
                    "Do Not Outsource the Duty to Understand",
                    "Ending the course able to ask better questions, not able to skip them.",
                    """
## Advice does not remove your responsibility

You still need to understand what you signed, what you must
file, and what you could owe. Ask until the answer is plain.

## This course still is not advice

Nothing in these modules chooses a structure, a tax treatment,
or a legal form for you. The professional meeting does that,
for your country and your facts.

## The practice

Prepare the facts. Ask the questions. Write the answers. Keep
the yearly calendar. Ask again when the facts change.

## The business still has to operate

Structure is the container. The customer, the price, and the
records remain the work inside it.
""",
                ),
            ],
            quiz(
                8,
                "The Professional Meeting",
                "Four questions on preparing for advice, recording the decision, and not treating the course as advice.",
                [
                    question(
                        "What should you take to the meeting?",
                        [
                            "Only a hope about the structure name",
                            "The fact sheet, the questions, and anything you have been asked to sign",
                            "A signed guarantee you have not read",
                            "Nothing, so the adviser can guess",
                        ],
                        1,
                    ),
                    question(
                        "What should the decision note contain?",
                        [
                            "Only the structure name",
                            "The date, the adviser, the form discussed, the reasons, and the next actions",
                            "A claim that the advice lasts forever",
                            "Nothing written, so memory can adjust it",
                        ],
                        1,
                    ),
                    question(
                        "What does professional advice not remove?",
                        [
                            "Your responsibility to understand what you signed and what you must file",
                            "The need for records",
                            "The need to ask again when facts change",
                            "The need to read a guarantee",
                        ],
                        0,
                    ),
                    question(
                        "What does this course still not do?",
                        [
                            "Help you prepare questions",
                            "Choose a structure, tax treatment, or legal form for you",
                            "Warn you that rules differ by country",
                            "Ask you to write the facts down",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                "Hold the Advice Meeting",
                [
                    "The meeting date, and whether it is with an accountant, a lawyer, or both.",
                    "The sheet you took: facts, questions, and any document you were asked to sign.",
                    "The answers written during the meeting.",
                    "The decision note: form discussed, reasons, and next actions with owners and dates.",
                    "Any point you asked to have explained again until it was plain.",
                    "The date you will ask again if the facts change.",
                ],
            ),
        ),
    ],
    "ENT-302": [
        module(
            4,
            "List What You Have",
            "Making a plain inventory of names, works, secrets and agreements before trying to protect anything.",
            [
                lesson(
                    "This Remains Education, Not Advice",
                    "Repeating that intellectual property rules differ by country and that rights are territorial.",
                    """
## Module 1 said read this first

Intellectual property law differs by country. A right in one
country generally does not protect you in another. This lesson
helps you list what you have. It does not tell you what right
you hold, or what to file.

## Do not assume a right because a name feels yours

Use, registration and ownership are different questions. Write
what you use. Ask a qualified adviser what rights, if any,
attach.

## Write the countries that matter

Where you sell, and where you might sell soon. Protection
questions follow those places.

## Stop before you publish a possible invention

Module 2 said public disclosure can destroy a patent option.
If something might be an invention, ask before you post it,
show it, or sell it.
""",
                ),
                lesson(
                    "Make the Inventory",
                    "Listing names, content, software, designs, customer materials and secrets.",
                    """
## Module 1 described the audit

List business names, product names, logos, slogans, written
content, images, videos, software, designs, and confidential
information. Add anything a contractor made for you.

## Mark who made each item

You, an employee, a contractor, or someone else. Ownership of
contractor work is a common gap. Write the name. Do not assume
payment alone transferred the right. Ask.

## Mark where each item is used

A name used only in one country is a different question from a
name used everywhere you sell.

## Date the inventory

An undated list cannot show what existed before a dispute.
""",
                ),
                lesson(
                    "Mark the Gaps",
                    "Noting missing agreements, unclear ownership and unpublished risks.",
                    """
## A gap is a finding

No written agreement with a designer. A logo taken from a
template with unclear terms. A password shared in a chat.
Write the gap. Do not fill it with a hopeful assumption.

## Ask about the gaps

Take the inventory and the gaps to a qualified adviser. The
meeting is shorter because the list exists.

## Do not register anything from this lesson alone

Registration choices depend on the right, the country and the
cost. The inventory comes first.

## Keep the inventory private

It may include secrets. Store it where only the people who
need it can open it.
""",
                ),
            ],
            quiz(
                4,
                "The IP Inventory",
                "Four questions on treating the course as education, listing assets, and marking ownership gaps.",
                [
                    question(
                        "What does this course not do?",
                        [
                            "Help you list what you use",
                            "Tell you which right you hold or what to file",
                            "Warn that rights are territorial",
                            "Warn you before publishing a possible invention",
                        ],
                        1,
                    ),
                    question(
                        "What should the inventory include?",
                        [
                            "Only the logo",
                            "Names, content, software, designs, secrets, and who made each item",
                            "Only items you have already registered",
                            "A guess that payment always transferred ownership",
                        ],
                        1,
                    ),
                    question(
                        "What should you do before publishing something that might be an invention?",
                        [
                            "Post it to prove it is yours",
                            "Ask a qualified adviser first",
                            "Assume copyright registration is automatic everywhere",
                            "Wait until a competitor copies it",
                        ],
                        1,
                    ),
                    question(
                        "What should you do with a gap, such as a missing contractor agreement?",
                        [
                            "Assume payment transferred the right",
                            "Write the gap and ask a qualified adviser",
                            "Ignore it if the work looks fine",
                            "Publish the secret list",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                "Build the IP Inventory",
                [
                    "The countries where you sell or plan to sell.",
                    "The inventory: names, content, software, designs, secrets, and who made each item.",
                    "The date of the inventory.",
                    "The gaps: missing agreements, unclear ownership, or shared secrets.",
                    "Any possible invention you have not published, marked for advice before disclosure.",
                    "Where the inventory is stored.",
                ],
            ),
        ),
        module(
            5,
            "Check a Name Before You Commit",
            "Searching for conflicts before printing, registering a domain, or building a brand around a name.",
            [
                lesson(
                    "A Name You Like May Already Be Someone Else's",
                    "Checking use and registration before the name is expensive to change.",
                    """
## Module 2 covered trademarks in principle

A trademark can protect a sign used for certain goods or
services in certain countries. Whether a name is available is
a search question, then an adviser question. This lesson is
the habit of checking before you commit.

## Search before you spend

Before printing, packaging, a domain you care about, or a
public launch, search the name in the countries that matter.
Write what you found.

## Similar is the problem, not only identical

A confusingly similar name in the same line of work can be a
conflict even if the spelling differs. If anything looks close,
stop and ask.

## Do not rely on a domain alone

Owning a domain does not mean you may use the name as a
trademark. They are different questions.
""",
                ),
                lesson(
                    "Check More Than the Business Name",
                    "Searching product names, logos and slogans that customers will see.",
                    """
## Customers see more than the company name

A product name or a slogan can also conflict. Add them to the
search list.

## Check the logo too

A logo that resembles another mark in your field is a reason
to ask, even if the words differ.

## Keep screenshots and dates

Save what the search showed, and the date. A later dispute
may turn on what was known when.

## If the search is unclear, do not launch

Uncertainty is a reason to wait for advice, not a reason to
hope. Changing a name after launch costs more than waiting.
""",
                ),
                lesson(
                    "Ask Before You File",
                    "Taking a clean search to a professional instead of filing from a tutorial.",
                    """
## Filing is a legal act

What to file, where, and in which classes, depends on the
country and the goods or services. A qualified adviser should
decide that with you. This course does not file for you.

## Ask what a registration would and would not do

Module 2 said a trademark gives a basis to stop confusingly
similar use within its scope. Ask what scope you would
actually get.

## Ask the cost of maintaining it

Registration can have renewal duties. Ask before you start.

## Record the advice

Date, countries, and what the adviser recommended. Then act
on that advice, not on a general article.
""",
                ),
            ],
            quiz(
                5,
                "Checking a Name",
                "Four questions on searching before commitment, checking similar marks, and asking before filing.",
                [
                    question(
                        "When should you search a name?",
                        [
                            "After printing and launch",
                            "Before printing, packaging, or a public launch",
                            "Only if someone complains",
                            "Only after buying every domain",
                        ],
                        1,
                    ),
                    question(
                        "What should make you stop and ask?",
                        [
                            "Only an identical spelling",
                            "A confusingly similar name in the same line of work",
                            "A name you personally like",
                            "A domain you do not own yet",
                        ],
                        1,
                    ),
                    question(
                        "Does owning a domain mean you may use the name as a trademark?",
                        [
                            "Yes, always",
                            "No. They are different questions",
                            "Yes, in every country",
                            "Yes, if the domain was cheap",
                        ],
                        1,
                    ),
                    question(
                        "Who should decide what to file and where?",
                        [
                            "A tutorial alone",
                            "A qualified adviser, with you",
                            "Whoever designed the logo",
                            "A competitor's filing",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                "Search Before You Commit",
                [
                    "The names, product names, slogans and logos you plan to use.",
                    "The countries searched, and the date.",
                    "What the search found, including anything similar.",
                    "Screenshots or notes kept from the search.",
                    "The decision: proceed, change the name, or wait for advice.",
                    "The adviser question about what a filing would and would not do, if you plan to file.",
                ],
            ),
        ),
        module(
            6,
            "Do Not Use Other People's Work",
            "Checking images, text, music, software and templates before you publish or sell them.",
            [
                lesson(
                    "Found Is Not the Same as Free to Use",
                    "Treating online material as someone else's until you know the terms.",
                    """
## Module 3 said a small business is more likely to receive a claim

The practical habit is to check before use. An image found in
a search, a paragraph copied from a site, or a font downloaded
without reading the terms can create a problem.

## Ask three questions

Who made it? What licence or permission do I have? Does that
permission cover this use, including selling?

## If you cannot answer, do not use it

Make your own, buy a licence that covers the use, or leave it
out. Hope is not a licence.

## Keep the licence with the file

Save the permission beside the asset. A licence you cannot
find is hard to rely on later.
""",
                ),
                lesson(
                    "Read the Template and Font Terms",
                    "Checking whether a purchased template or font allows the way you will use it.",
                    """
## Purchase is not unlimited use

A template, theme or font may allow personal use and forbid
resale, or allow one brand and not several. Read the terms
before you build the business on it.

## Write what the terms allow

One line: allowed uses, and forbidden uses. If the line cannot
be written, ask the seller or do not use the asset.

## A logo from a template may not be exclusive

If others can buy the same mark, ask whether it can serve as
your brand. ENT-201's naming caution applies here too.

## Replace an asset if the terms do not fit

Replacing it now is cheaper than replacing it after a claim.
""",
                ),
                lesson(
                    "Get Contractor Work in Writing",
                    "Agreeing who owns commissioned work before it is delivered.",
                    """
## Payment does not automatically answer ownership

Module 1 said copyright often arises when a work is created.
Who owns commissioned work depends on the law and the
contract. Do not assume. Ask, and use a written agreement
reviewed for your country.

## The agreement should say what you may do

Use, change, and sell. If those rights are missing, you may
not be able to use the work as you planned.

## Do not publish contractor work before the agreement

Waiting is cheaper than discovering you cannot use the logo
you already printed.

## Keep the signed copy with the inventory

The inventory from Module 4 should point to the agreement.
""",
                ),
            ],
            quiz(
                6,
                "Using Other People's Work",
                "Four questions on licences, template terms, and written ownership of commissioned work.",
                [
                    question(
                        "What should you do if you cannot say who made an image and what use is allowed?",
                        [
                            "Use it anyway if it was easy to find",
                            "Do not use it",
                            "Crop it and treat it as yours",
                            "Use it only on social media",
                        ],
                        1,
                    ),
                    question(
                        "What should you keep beside a licensed file?",
                        [
                            "Nothing",
                            "The licence or permission",
                            "A screenshot of a search result",
                            "A note that it looked free",
                        ],
                        1,
                    ),
                    question(
                        "What should you do before building a brand on a template?",
                        [
                            "Assume purchase allows every use",
                            "Read the terms and write what they allow",
                            "Resell the template",
                            "Ignore exclusivity",
                        ],
                        1,
                    ),
                    question(
                        "What should you not assume about contractor work?",
                        [
                            "That a written agreement may be needed",
                            "That payment alone always transferred ownership",
                            "That you should ask before publishing",
                            "That the inventory should point to the agreement",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                "Check What You Publish",
                [
                    "A list of images, fonts, text, music, software or templates you use.",
                    "For each, who made it and what use is allowed.",
                    "Any asset you stopped using because the permission was unclear.",
                    "Where the licences are stored.",
                    "Any contractor work, and the written agreement or the plan to get one before publishing.",
                ],
            ),
        ),
        module(
            7,
            "Keep Secrets Secret",
            "Protecting confidential information by limiting who can see it, not by assuming a filing will save it.",
            [
                lesson(
                    "A Secret Stops Being a Secret When It Is Shared Carelessly",
                    "Listing the information that has value only while it stays confidential.",
                    """
## Module 3 said secrecy is the protection

Customer lists, prices not yet published, a recipe, a process,
or login details. Once public, a secret is generally gone.
There is no registration that restores it.

## List the secrets

Write what must stay confidential, and why it matters.

## Mark who already knows

Each person who knows a secret is a place it can leak. The
list should be no longer than the work requires.

## Do not put secrets in a public community or a pitch without advice

ENT-210 and ENT-213 both involve sharing. Share the public
facts. Keep the secret facts back unless an adviser says a
disclosure is safe and necessary.
""",
                ),
                lesson(
                    "Limit Access and Write the Expectation",
                    "Giving access only to people who need it, and saying that the information is confidential.",
                    """
## Need, not curiosity

A contractor who needs one file does not need the whole
folder. Share the minimum.

## Say that it is confidential

A short written note, or a confidentiality agreement reviewed
for your country, is clearer than an assumption. Ask an
adviser what form to use.

## Use separate logins

Shared passwords make it impossible to know who saw what.
Give each person their own access, and remove it when the
work ends.

## Do not discuss secrets in open channels

A public chat, a comment thread, or an unencrypted message
to the wrong person can end the secrecy.
""",
                ),
                lesson(
                    "Act Quickly If a Secret Leaks",
                    "Containing a leak and getting advice, instead of hoping it stays small.",
                    """
## Change access first

If a password or file has leaked, change the password and
remove access. Then find out what was exposed.

## Tell the people who need to know

If customer data may be involved, other duties may apply
(ENT-303). Get qualified advice promptly. Do not wait to see
if anyone notices.

## Do not threaten first and investigate later

A furious public accusation can make the harm worse. Contain,
record, and take advice.

## Write what happened

Date, what leaked, what you did, and what advice you received.
The note is part of the response.
""",
                ),
            ],
            quiz(
                7,
                "Confidentiality",
                "Four questions on listing secrets, limiting access, and responding to a leak.",
                [
                    question(
                        "What generally happens once a secret is made public?",
                        [
                            "A registration restores it",
                            "It is gone as a secret",
                            "It becomes a trademark automatically",
                            "It remains confidential if you regret sharing it",
                        ],
                        1,
                    ),
                    question(
                        "Who should have access to a secret?",
                        [
                            "Anyone curious",
                            "Only people who need it for the work",
                            "A public community",
                            "Every contractor, including those who do not need it",
                        ],
                        1,
                    ),
                    question(
                        "What should you do first if a password has leaked?",
                        [
                            "Wait to see if anyone notices",
                            "Change the password and remove access",
                            "Post a public accusation",
                            "Share the password more widely",
                        ],
                        1,
                    ),
                    question(
                        "What should you do if customer data may be involved?",
                        [
                            "Handle it only with a marketing message",
                            "Get qualified advice promptly, because other duties may apply",
                            "Ignore it if the list was small",
                            "Publish the customer list to be transparent",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                "Protect the Secrets",
                [
                    "The list of confidential information, and who already knows each item.",
                    "The access limit: who may see what.",
                    "The confidentiality note or agreement you will use, after advice if needed.",
                    "Confirmation that logins are not shared.",
                    "The leak response: change access, record what happened, and get advice.",
                    "Where the confidential list is stored.",
                ],
            ),
        ),
        module(
            8,
            "When to Take the Question to a Professional",
            "Knowing which intellectual property questions need advice, and arriving with the inventory.",
            [
                lesson(
                    "Some Moments Should Not Wait",
                    "Recognising the points where a delay can cost a right or create a claim.",
                    """
## Module 2 listed when to involve a professional

Before committing to a name if a search shows anything similar.
Before publishing a possible invention. When a contractor will
create a core asset. When you receive a claim. When you plan
to sell or license a right.

## Add a dispute or a letter

If someone writes alleging infringement, do not ignore it and
do not fire off an angry reply. Save the letter and take it
to a qualified adviser.

## Do not wait for certainty that you are safe

Uncertainty is the reason to ask. A professional can tell you
what the question actually is.

## Write the deadline if the letter has one

A response date matters. Put it on the calendar the day the
letter arrives.
""",
                ),
                lesson(
                    "Take the Inventory and the Facts",
                    "Making the advice meeting short enough to be useful.",
                    """
## Bring the papers

The inventory, the name search, the contractor agreements,
the licences, and any letter. Facts first.

## Ask what rights you actually have

Do not ask only "how do I protect everything?" Ask what rights
may exist in the countries that matter, what they would cost
to register or maintain, and what they would not cover.

## Ask what you must stop doing

If you are using someone else's work without a clear licence,
ask what to stop. Stopping can be the urgent advice.

## Write the answers

Date, adviser, and the actions. Memory is not a file.
""",
                ),
                lesson(
                    "Keep the Practical Habits",
                    "Ending the course with the habits that do not depend on a filing.",
                    """
## The habits

List what you have. Search a name before you commit. Do not
use work you cannot licence. Keep secrets secret. Ask early.

## Enforcement is a separate, expensive question

Module 3 said having a right and enforcing it are different.
Do not start a dispute from a course. Take a real conflict to
an adviser.

## This course still is not legal advice

Nothing here decides that you own a right, that a name is
available, or that a use is lawful. Those answers depend on
the country, the facts, and qualified advice.

## The business still has to create carefully

The practical protection is the habit: check, record, limit
access, and ask before the irreversible step.
""",
                ),
            ],
            quiz(
                8,
                "When to Ask",
                "Four questions on when to seek advice, what to take to the meeting, and the habits that remain.",
                [
                    question(
                        "Which moment should not wait?",
                        [
                            "A letter alleging infringement",
                            "A wish to redesign a colour that nobody has questioned",
                            "A plan to keep using a clearly licensed font",
                            "A decision to keep a secret private",
                        ],
                        0,
                    ),
                    question(
                        "What should you take to the advice meeting?",
                        [
                            "Only a general request to protect everything",
                            "The inventory, searches, agreements, licences, and any letter",
                            "Nothing written",
                            "A public accusation",
                        ],
                        1,
                    ),
                    question(
                        "What should you do if you receive an infringement letter?",
                        [
                            "Ignore it",
                            "Save it, note any deadline, and take it to a qualified adviser",
                            "Reply angrily the same day",
                            "Publish the letter in a community",
                        ],
                        1,
                    ),
                    question(
                        "What does this course still not decide?",
                        [
                            "That you should keep an inventory",
                            "That you own a right, that a name is available, or that a use is lawful",
                            "That secrets should stay secret",
                            "That a name should be searched before launch",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                "Take the IP Questions to an Adviser",
                [
                    "Any moment from the course that requires advice now, or a note that none does yet.",
                    "The papers you will take: inventory, searches, agreements, licences, and any letter.",
                    "The questions: what rights may exist, what they cost, what they do not cover, and what you must stop doing.",
                    "Any deadline on a letter, written on the calendar.",
                    "The answers recorded after advice, if the meeting has happened.",
                    "The practical habits you will keep: check, record, limit access, and ask before an irreversible step.",
                ],
            ),
        ),
    ],
}


class Command(BaseCommand):
    help = (
        "Adds modules 4-8 to ENT-101 through ENT-114, ENT-201 through ENT-214, and ENT-301 through ENT-302. "
        "Leaves the existing first three modules untouched. Safe to re-run."
    )

    def handle(self, *args, **options):
        self._validate()
        created_modules = 0
        updated_modules = 0

        with transaction.atomic():
            for code, modules in COURSE_MODULES.items():
                course = Course.objects.filter(code=code).first()
                if course is None:
                    raise CommandError(
                        f"{code} is not in the catalog. Seed the course before running this command."
                    )
                teacher = self._lead_teacher(course)
                for module_def in modules:
                    module, created = Module.objects.update_or_create(
                        course=course,
                        title=module_def["title"],
                        defaults={
                            "description": module_def["description"],
                            "order": module_def["order"],
                        },
                    )
                    if created:
                        created_modules += 1
                    else:
                        updated_modules += 1
                    for lesson_order, lesson_def in enumerate(module_def["lessons"], start=1):
                        Lesson.objects.update_or_create(
                            module=module,
                            title=lesson_def["title"],
                            defaults={
                                "description": lesson_def["description"],
                                "content_type": Lesson.ContentType.TEXT,
                                "content_data": lesson_def["body"],
                                "content_format": Lesson.ContentFormat.MARKDOWN,
                                "video_url": None,
                                "duration_minutes": lesson_def["minutes"],
                                "order": lesson_order,
                            },
                        )
                    self._save_assignment(module, course, module_def["assignment"], teacher)
                    self._save_quiz(module, course, module_def["quiz"])

                total = Module.objects.filter(course=course).count()
                self.stdout.write(f"{code}: {total} module(s) after seed")

        self.stdout.write(
            self.style.SUCCESS(
                f"Entrepreneur modules ready. Created {created_modules}, updated {updated_modules}."
            )
        )

    def _lead_teacher(self, course):
        link = (
            CourseInstructor.objects.filter(course=course, is_lead=True)
            .select_related("instructor")
            .first()
        )
        if link:
            return link.instructor
        link = CourseInstructor.objects.filter(course=course).select_related("instructor").first()
        return link.instructor if link else None

    def _save_assignment(self, module, course, assignment_def, teacher):
        shared = {
            "course": course,
            "description": assignment_def["description"],
            "total_marks": assignment_def["total_marks"],
            "status": Status.PUBLISHED,
            "grading_mode": Assignment.GradingMode.MANUAL,
            "allow_resubmission": True,
        }
        Assignment.objects.update_or_create(
            module=module,
            title=assignment_def["title"],
            defaults=shared,
            create_defaults={
                **shared,
                "due_date": timezone.now() + timedelta(days=assignment_def["due_in_days"]),
                "order": get_next_order(Assignment.objects.filter(module=module)),
                "created_by": teacher,
            },
        )

    def _save_quiz(self, module, course, quiz_def):
        questions_def = quiz_def["questions"]
        shared = {
            "course": course,
            "description": quiz_def["description"],
            "passing_score": quiz_def["passing_score"],
            "time_limit_minutes": quiz_def["minutes"],
            "number_of_questions": len(questions_def),
            "status": Status.PUBLISHED,
        }
        quiz, _ = Quiz.objects.update_or_create(
            module=module,
            title=quiz_def["title"],
            defaults=shared,
            create_defaults={
                **shared,
                "order": get_next_order(Quiz.objects.filter(module=module)),
            },
        )
        for order, question_def in enumerate(questions_def, start=1):
            question, _ = QuizQuestion.objects.update_or_create(
                quiz=quiz,
                attempt=None,
                order=order,
                defaults={
                    "text": question_def["text"],
                    "question_type": QuizQuestion.QuestionType.MCQ,
                    "marks": 1,
                },
            )
            choices = question_def["choices"]
            answer = question_def["answer"]
            for index, text in enumerate(choices):
                Choice.objects.update_or_create(
                    question=question,
                    text=text,
                    defaults={"is_correct": index == answer},
                )
            question.choices.exclude(text__in=choices).delete()
        quiz.questions.filter(attempt__isnull=True, order__gt=len(questions_def)).delete()

    def _validate(self):
        expected = (
            [f"ENT-{n}" for n in range(101, 115)]
            + [f"ENT-{n}" for n in range(201, 215)]
            + ["ENT-301", "ENT-302"]
        )
        if sorted(COURSE_MODULES) != sorted(expected):
            raise CommandError(
                "COURSE_MODULES must cover ENT-101 through ENT-114, ENT-201 through ENT-214, and ENT-301 through ENT-302."
            )
        for code, modules in COURSE_MODULES.items():
            orders = [module_def["order"] for module_def in modules]
            if orders != [4, 5, 6, 7, 8]:
                raise CommandError(f"{code} must define modules 4 through 8 in order.")
            titles = [module_def["title"] for module_def in modules]
            if len(set(titles)) != len(titles):
                raise CommandError(f"{code} repeats a module title.")
            for module_def in modules:
                where = f"{code} / {module_def['title']}"
                if len(module_def["lessons"]) != 3:
                    raise CommandError(f"{where} must have 3 lessons.")
                lesson_titles = [lesson_def["title"] for lesson_def in module_def["lessons"]]
                if len(set(lesson_titles)) != 3:
                    raise CommandError(f"{where} repeats a lesson title.")
                for lesson_def in module_def["lessons"]:
                    if not lesson_def["body"].strip():
                        raise CommandError(f"{where} / {lesson_def['title']} has no content.")
                questions = module_def["quiz"]["questions"]
                if len(questions) != 4:
                    raise CommandError(f"{where} quiz must have 4 questions.")
                for index, question_def in enumerate(questions, start=1):
                    choices = question_def["choices"]
                    if len(choices) != 4 or len(set(choices)) != 4:
                        raise CommandError(f"{where} question {index} needs 4 distinct choices.")
                    if question_def["answer"] not in range(4):
                        raise CommandError(f"{where} question {index} has a bad answer index.")
                if not module_def["assignment"]["description"].startswith("Submit:"):
                    raise CommandError(f"{where} assignment must start with Submit:.")
