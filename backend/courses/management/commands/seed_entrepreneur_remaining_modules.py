"""Add modules 4–8 to the remaining Entrepreneur Pathway courses.

The first three modules of ENT-303 through ENT-315 and ENT-401 through
ENT-412 are already in the catalog. This command leaves those rows alone
and writes the five modules that bring each of those courses to eight.
Every new module carries three lessons, one quiz and one assignment, in
the same shape as the modules already on the course.

ENT-101 through ENT-302 already carry their modules 4-8 in the database;
the command that wrote them has since been retired. This command touches
only the twenty-five courses listed in COURSE_MODULES below and no other
course, pathway or catalog detail.

Safe to re-run: modules, lessons, quizzes and assignments are matched by
title, so a second run updates the copy and does not create duplicates.

    python manage.py seed_entrepreneur_remaining_modules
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
    "ENT-303": [
        module(
            4,
            'A Contract You Can Explain',
            'Turning an agreement into plain sentences before anyone is asked to sign it.',
            [
                lesson(
                    'This Remains Education, Not Advice',
                    'Repeating that contract rules differ by place and that this course does not decide a legal question.',
                    """
## Module 1 said read this first

Contract rules differ by country and sometimes by state or province. This lesson helps you explain an agreement. It does not tell you whether a document is valid, fair, or safe to sign.

## A plain explanation is not a legal opinion

You can write what the document appears to promise, what it leaves out, and what you do not understand. A qualified adviser decides what the words mean in law.

## Write the questions before the meeting

If a sentence is unclear, write the question. Do not guess, and do not sign because the other person says the sentence is standard.

## Stop if the document asks you to give up a right you do not understand

Ask before you sign. Speed is not a reason to accept a term you cannot explain.
""",
                ),
                lesson(
                    'Say What Each Side Must Do',
                    'Writing the work, the payment, and the date in sentences a customer could repeat.',
                    """
## Module 1 named the parts of an agreement

The useful test is practical. Can you say who does what, by when, and what happens if they do not?

## One duty, one sentence

Write the customer's duty and your duty separately. A mixed sentence hides who is late.

## Name the thing that starts the work

Work may start on a signature, a deposit, or a date. Say which one. An unstated start date becomes an argument.

## Read the sentences to someone who was not in the room

If they cannot repeat the deal, the document is not ready.
""",
                ),
                lesson(
                    'Mark What the Draft Leaves Out',
                    'Finding the missing limit, the missing date, and the missing owner before the draft is treated as finished.',
                    """
## A short draft can still be incomplete

Missing is not the same as simple. A missing revision limit, delivery date, or payment date is a gap.

## List the gaps

Write each gap as a question. Who pays if the customer is late? Who owns the work before payment? What happens if the scope changes?

## Do not fill a gap with a hope

If the other side says they will be reasonable, write the rule you both accept. Reasonable is not a term until it is written.

## Keep the marked draft

The marked copy shows what you asked. The signed copy should answer those marks or record why a mark was dropped.
""",
                ),
            ],
            quiz(
                4,
                'An Explainable Contract',
                'Four questions on explaining an agreement, naming duties, and marking what a draft leaves out.',
                [
                    question(
                        'What can this course decide for you?',
                        [
                            'Whether a contract is legally valid',
                            'How to explain what a draft appears to promise and what it leaves out',
                            "Which country's law applies to your deal",
                            'That a standard form is always safe to sign',
                        ],
                        1,
                    ),
                    question(
                        'What should a plain explanation of a deal include?',
                        [
                            'Only the price',
                            'Who does what, by when, and what happens if they do not',
                            'A promise that nothing will go wrong',
                            "The other side's private reasons",
                        ],
                        1,
                    ),
                    question(
                        'What should you do with a gap in a draft?',
                        [
                            'Treat the gap as agreed',
                            'Write the gap as a question and settle it in writing',
                            'Sign first and discuss later',
                            'Delete the page that raised the question',
                        ],
                        1,
                    ),
                    question(
                        'When should you stop before signing?',
                        [
                            'When the document is longer than one page',
                            'When you cannot explain a term, including a term that gives up a right',
                            'When the other side used a template',
                            'When the meeting is on a weekday',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                'Explain One Draft',
                [
                    'One draft you actually use, with the duties, dates, and payment written in plain sentences.',
                    'The gaps you marked, each written as a question.',
                    'What a reader who was not in the room said the draft meant.',
                    'Any sentence you could not explain, and the question you will ask before signing.',
                    'A note that this review is not legal advice, and the adviser you will ask if a term remains unclear.',
                ],
            ),
        ),
        module(
            5,
            'The Promise and the Limit',
            'Writing what is included, what is not included, and what happens when the work changes.',
            [
                lesson(
                    'Write the Edge of the Work',
                    'Saying where the promised work stops, so extra requests are visible.',
                    """
## Module 2 covered customer agreements

A promise without an edge grows. The customer remembers the helpful extra. You remember the unpaid hour.

## List what is included

Deliverables, number of rounds, and the date. If a number is missing, write the number.

## List what is not included

The exclusions are part of the promise. A customer who sees them early can choose a larger offer.

## Use the same edge in the conversation and the document

If you say yes in chat and no in the contract, the chat will be treated as the real deal.
""",
                ),
                lesson(
                    'A Change Needs a New Sentence',
                    'Handling a request that sits outside the written work.',
                    """
## A change is not automatically a refusal

You can accept a change. The change needs a new price, a new date, or both, written before the extra work starts.

## Do not start the extra work on a verbal maybe

If the customer has not agreed the new sentence, the extra work is a gift. Gifts should be chosen, not assumed.

## Small changes still get a note

A one-line note is enough for a small change. Silence is what makes a small change become the new scope.

## Keep the original promise visible

The change note sits beside the original agreement. Do not rewrite history so the extra work looks as if it was always included.
""",
                ),
                lesson(
                    'Say What Happens If Someone Is Late',
                    'Writing the practical result of a missed date or a missed payment.',
                    """
## Module 2 said things go wrong

The useful clause is the one you can actually follow. A punishment you will never apply is decoration.

## Late payment

Say when payment is due, and what you will pause if it is late. Pausing new work is clearer than a threat.

## Late inputs from the customer

If your date depends on their files or decisions, say that the date moves when those inputs are late.

## Do not invent a penalty the law may not allow

If you are unsure whether a fee or a hold is allowed where you trade, ask before you put it in the draft.
""",
                ),
            ],
            quiz(
                5,
                'Promise and Limit',
                'Four questions on scope, changes, and late performance.',
                [
                    question(
                        'Why write what is not included?',
                        [
                            'To make the document longer',
                            'So the edge of the promise is visible before extra work starts',
                            'To refuse every future request',
                            'To hide the price',
                        ],
                        1,
                    ),
                    question(
                        'What should happen before extra work starts?',
                        [
                            'The extra work should begin immediately',
                            'A written change with the new price, the new date, or both',
                            'A verbal maybe',
                            'A discount with no note',
                        ],
                        1,
                    ),
                    question(
                        'What should a late-payment sentence say?',
                        [
                            'A punishment you will never apply',
                            'When payment is due, and what work you will pause if it is late',
                            'That dates never matter',
                            'That the customer may ignore the invoice',
                        ],
                        1,
                    ),
                    question(
                        'What should you do if you are unsure a penalty is allowed?',
                        [
                            'Put the harshest fee in the draft',
                            'Ask a qualified adviser before you rely on that fee',
                            'Copy a penalty from another country',
                            'Leave the date out instead',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                'Write the Promise and the Limit',
                [
                    'The included work, the exclusions, and the number of rounds or revisions.',
                    'One real extra request, and the change note you would send before doing it.',
                    'The late-payment sentence and the late-input sentence.',
                    'Any penalty you removed because you were not sure it was allowed.',
                    'The draft after those sentences were added.',
                ],
            ),
        ),
        module(
            6,
            'When the Other Side Changes the Deal',
            'Responding when a customer, contractor, or partner asks to rewrite what was agreed.',
            [
                lesson(
                    'Compare the New Request With the Signed Words',
                    'Checking the request against the document instead of against memory.',
                    """
## Memory favours the last conversation

Open the signed agreement. Write the request beside the sentence it would change.

## Some requests are already covered

If the agreement already answers the request, point to that sentence. Do not renegotiate a settled point by accident.

## Some requests are new

A new request can be accepted, refused, or priced. The first step is to name which kind it is.

## Do not agree in the same message that you are still reading

Thank them, say you will reply after you check the agreement, and then reply.
""",
                ),
                lesson(
                    'Reply With the Choice You Can Keep',
                    'Answering a change request with a yes, a no, or a priced alternative.',
                    """
## A slow no is kinder than a vague yes

If you cannot do the new thing, say so and restate the original promise.

## A yes needs the new terms

If you can do it, write the new date, the new price, and what stays the same.

## Do not trade away a limit because the relationship feels friendly

Friendliness is not a reason to drop a payment date or a revision limit.

## Keep the reply

The reply is part of the record. A later dispute starts from what was written.
""",
                ),
                lesson(
                    'Know When to Stop and Ask',
                    'Recognising a rewritten deal that needs advice before you accept it.',
                    """
## A new draft can replace the old one

If they send a whole new document, read it as a new agreement. Do not assume it matches the old one.

## Watch for a personal promise

A guarantee, an indemnity, or a promise to pay their losses can be larger than the fee. Ask before you accept it.

## Watch for a one-sided ending

If only they can leave, or only you carry the cost of leaving, write that down and ask.

## This course still does not decide the legal effect

You can spot the change. A qualified adviser tells you what accepting it would mean.
""",
                ),
            ],
            quiz(
                6,
                'A Changed Deal',
                'Four questions on comparing a request with the signed agreement and knowing when to ask.',
                [
                    question(
                        'What should you open before answering a change request?',
                        [
                            'Only the latest chat',
                            'The signed agreement, with the request written beside the sentence it would change',
                            'A blank page',
                            'The invoice alone',
                        ],
                        1,
                    ),
                    question(
                        'What does a yes to a change need?',
                        [
                            'A friendly tone only',
                            'The new date, the new price, and what stays the same',
                            'Silence until the work is done',
                            'A deleted original agreement',
                        ],
                        1,
                    ),
                    question(
                        'Why read a replacement draft as a new agreement?',
                        [
                            'Because long documents are always safer',
                            'Because it may not match the deal you already signed',
                            'Because the old draft no longer exists',
                            'Because advice is never needed',
                        ],
                        1,
                    ),
                    question(
                        'What can this course not decide?',
                        [
                            'Whether you compared the request with the signed words',
                            'The legal effect of accepting a guarantee, indemnity, or one-sided ending',
                            'Whether you kept the reply',
                            'Whether you named the request as covered or new',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                'Answer One Change Request',
                [
                    'The signed sentence the request would change, or a note that the agreement already covers it.',
                    'Your reply: yes with new terms, no with the original promise restated, or a priced alternative.',
                    'Any replacement draft, and the differences you marked.',
                    'Any guarantee, indemnity, or one-sided ending you will not accept without advice.',
                    'The question you will take to a qualified adviser, if one remains.',
                ],
            ),
        ),
        module(
            7,
            'Records of What Was Agreed',
            'Keeping the signed copy, the changes, and the messages that alter the deal.',
            [
                lesson(
                    'Keep One Signed Copy',
                    'Storing the agreement that both sides accepted, not only the last draft.',
                    """
## A draft is not the record

Save the version that was signed or otherwise accepted, with the date and the names.

## Name the file so you can find it

Customer, document type, and date. A folder called final-final is not a system.

## Store it where the business can reach it

If only one person's laptop holds the contract, the business does not have the record.

## Do not edit the signed copy

A later change is a new note or a new signed document. Editing the signed file destroys the evidence of what was agreed.
""",
                ),
                lesson(
                    'File the Changes Beside the Agreement',
                    'Keeping change notes, renewed dates, and accepted extras with the original.',
                    """
## A change that lives only in chat will be missed

Copy the accepted change into the contract folder the same day.

## Record the new date or the new price

The note should say what changed and what did not.

## If they did not accept, record that too

A refused change explains why the original promise still stands.

## Review the folder before a renewal

The current deal is the signed copy plus the accepted changes.
""",
                ),
                lesson(
                    'Keep Messages That Change the Deal',
                    'Saving the messages that alter price, scope, date, or ownership.',
                    """
## Not every message is a contract record

Keep the messages that change the deal. Routine scheduling can stay in the inbox.

## Export or save the message

A chat that can be deleted is a weak record. Save the relevant exchange with the agreement.

## Write a one-line index

Date, what changed, and where the message is stored.

## Use the record when memory disagrees

If someone remembers a different deal, open the file before you argue.
""",
                ),
            ],
            quiz(
                7,
                'The Agreement Record',
                'Four questions on keeping the signed copy, the changes, and the messages that alter a deal.',
                [
                    question(
                        'Which copy is the record?',
                        [
                            'The first draft',
                            'The version that was signed or accepted, with the date and the names',
                            'The unsigned latest edit',
                            'A summary from memory',
                        ],
                        1,
                    ),
                    question(
                        'What should you do with the signed file later?',
                        [
                            'Edit it so it matches the latest chat',
                            'Leave it unchanged and file later changes beside it',
                            'Delete it after payment',
                            'Rename it final-final',
                        ],
                        1,
                    ),
                    question(
                        'Where should an accepted change be kept?',
                        [
                            'Only in the chat',
                            'In the contract folder, with what changed and what did not',
                            'In a private notebook with no date',
                            'Nowhere, if the relationship is friendly',
                        ],
                        1,
                    ),
                    question(
                        'What should you do when memory disagrees with the file?',
                        [
                            'Argue from memory',
                            'Open the record before you argue',
                            'Delete the file',
                            'Accept the louder memory',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                'Build One Contract Record',
                [
                    'The signed or accepted copy, named with the customer, the document type, and the date.',
                    'Where that copy is stored, and who else in the business can open it.',
                    'Accepted changes filed beside it, or a note that none were accepted.',
                    'Messages that changed price, scope, date, or ownership, saved with the agreement.',
                    'The one-line index: date, what changed, and where it is stored.',
                ],
            ),
        ),
        module(
            8,
            'The Contract Review',
            'Reviewing the agreements you use, and taking the unclear ones to a professional.',
            [
                lesson(
                    'List the Agreements You Actually Use',
                    'Making an inventory of customer, contractor, and public documents.',
                    """
## Module 3 covered the documents the public sees

The review starts with a list: customer agreement, contractor agreement, confidentiality agreement, terms, and privacy notice, if you use them.

## Mark missing documents

If you take payment with no customer terms, write missing. Missing is a task.

## Mark documents you cannot explain

If you cannot say what a document promises, it is not finished.

## Do not add a document you do not need

A template collected for comfort is not a system. Keep the documents the work actually uses.
""",
                ),
                lesson(
                    'Review One Agreement Against the Work',
                    'Checking that the written deal still matches how the work is delivered.',
                    """
## The work may have drifted

Compare the current offer with the agreement. If you now include something the agreement excludes, update the document or stop including it.

## Check the dates and the payment rule

An old deposit rule or an old delivery time confuses the next customer.

## Check the public documents too

Terms and privacy wording should match what the store or the site actually does.

## Write the mismatch

One page: what the document says, what you now do, and the change you will make.
""",
                ),
                lesson(
                    'Take the Unclear Agreement to a Professional',
                    'Preparing the papers and the questions for advice, without treating this course as that advice.',
                    """
## Some moments should not wait

A dispute, a personal guarantee, a request to sign today, or a document you cannot explain is a reason to ask now.

## Take the record

The signed copy, the changes, the messages, and your list of questions.

## Ask what the term means and what it would cost to accept

Write the answer after the meeting. An answer you do not record will be retold inaccurately.

## Keep the practical habits

Explain the deal, write the limit, file the signed copy, and ask before an irreversible signature.
""",
                ),
            ],
            quiz(
                8,
                'The Contract Review',
                'Four questions on listing agreements, checking them against the work, and taking unclear terms to a professional.',
                [
                    question(
                        'What should the review list first?',
                        [
                            'Every template you have ever downloaded',
                            'The agreements and public documents the work actually uses',
                            'Only the longest contract',
                            'Only documents from last year',
                        ],
                        1,
                    ),
                    question(
                        'What should you do if the work now includes something the agreement excludes?',
                        [
                            'Ignore the mismatch',
                            'Update the document or stop including that work',
                            'Hide the agreement',
                            'Add more exclusions without reading them',
                        ],
                        1,
                    ),
                    question(
                        'When should you ask a professional now?',
                        [
                            'Only after a court date',
                            'When there is a dispute, a personal guarantee, a demand to sign today, or a term you cannot explain',
                            'Only if the other side asks you to',
                            'Never, if the draft is short',
                        ],
                        1,
                    ),
                    question(
                        'What does this course still not do?',
                        [
                            'Help you list the documents you use',
                            'Decide that a contract is valid or that a term is safe to sign',
                            'Help you keep the signed copy',
                            'Help you write the questions you will ask',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                'Review the Agreements You Use',
                [
                    'The list of agreements and public documents you use, with any missing document marked.',
                    'One agreement compared with the current offer, and the mismatch you found.',
                    'The change you will make: update the document, or stop the extra work.',
                    'The papers and questions you will take to a qualified adviser, or a note that none are urgent yet.',
                    'The habits you will keep: explain, limit, file, and ask before an irreversible signature.',
                ],
            ),
        ),
    ],
    "ENT-304": [
        module(
            4,
            'A Week of Clean Records',
            'Recording money as it moves, so the later statements can be trusted.',
            [
                lesson(
                    'Record the Movement the Day It Happens',
                    'Writing income and spending while the receipt still exists.',
                    """
## Module 1 said records are the foundation

A statement built from memory is a guess. Write the date, the amount, who paid or was paid, and what it was for.

## Same day beats a perfect system next month

A short entry today is more useful than a reconstruction later.

## Keep the evidence with the entry

The receipt, invoice, or bank line belongs with the record.

## Separate personal spending the same day

Module 1 asked you to separate money. A mixed account makes every later number doubtful.
""",
                ),
                lesson(
                    'Match the Record to the Bank',
                    'Checking that the book and the bank tell the same story.',
                    """
## The bank is not the books

The bank shows cash moving. The books show what the movement was for.

## Match once a week

Tick each bank line against an entry. An unmatched line is a task, not a rounding error.

## Write the difference

If the totals differ, find the missing entry before you change a number to force a match.

## Do not invent a transaction to tidy the page

A false entry hides the gap. Leave the gap visible until it is explained.
""",
                ),
                lesson(
                    'Close the Week With a Short Note',
                    'Finishing the week with cash in, cash out, and anything unexplained.',
                    """
## Three lines are enough

Money in, money out, and anything still unmatched.

## Name the unexplained item

Write who, how much, and what you will check.

## Do not start the next week on an open gap

An open gap grows. Close it or carry it forward with a date.

## Keep the note

The weekly note is the start of the monthly review in Module 3.
""",
                ),
            ],
            quiz(
                4,
                'Clean Records',
                'Four questions on recording money, matching the bank, and closing the week.',
                [
                    question(
                        'What should a basic record include?',
                        [
                            'Only the amount',
                            'The date, the amount, who paid or was paid, and what it was for',
                            'A guess at month end',
                            "The owner's mood",
                        ],
                        1,
                    ),
                    question(
                        'What should you do with an unmatched bank line?',
                        [
                            'Ignore it',
                            'Treat it as a task and find the missing entry',
                            'Change the total to force a match',
                            'Delete the bank statement',
                        ],
                        1,
                    ),
                    question(
                        'Why separate personal spending the same day?',
                        [
                            'Because mixed money makes later numbers doubtful',
                            'Because banks forbid business accounts',
                            'Because receipts are optional',
                            'Because profit and cash are the same',
                        ],
                        0,
                    ),
                    question(
                        'What should the weekly note keep visible?',
                        [
                            'Only good news',
                            'Money in, money out, and anything still unexplained',
                            'A forecast with no records',
                            'The tax rate',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                'Keep One Week of Records',
                [
                    'Seven days of income and spending, each with date, amount, party, and purpose.',
                    'The bank match for that week, with any unmatched line named.',
                    'Personal spending kept out of the business record.',
                    'The weekly note: money in, money out, and anything unexplained.',
                    'Where the receipts are stored.',
                ],
            ),
        ),
        module(
            5,
            'Read the Three Statements Together',
            'Using profit, cash, and the balance sheet as one picture rather than three separate reports.',
            [
                lesson(
                    'Profit Is Not the Same as Cash',
                    'Seeing why a profitable month can still leave the account short.',
                    """
## Module 2 separated profit and cash

A sale can be recorded before the customer pays. A cost can be owed before it leaves the bank.

## Write both numbers

For one month, write profit and the change in cash. If they differ, write why.

## Do not spend profit that has not arrived

An unpaid invoice is not cash.

## Do not call a cash surplus profit

A loan or a customer deposit can raise cash without being profit.
""",
                ),
                lesson(
                    'What the Balance Sheet Is Asking',
                    'Reading what the business owns and what it owes on one date.',
                    """
## A date, not a period

Profit covers a period. The balance sheet is a position on one day.

## Owned and owed

List the main things owned and the main amounts owed. The difference is the owner's stake, in plain terms.

## A growing debt can hide behind a busy month

If what you owe is rising faster than what you own, the busy month is not the whole story.

## Use round figures if the books are young

An honest rough position is better than a precise figure you cannot support.
""",
                ),
                lesson(
                    'Read the Three Pages in One Sitting',
                    'Checking that profit, cash, and the balance sheet do not contradict each other.',
                    """
## Start with cash

If cash fell, find whether profit, unpaid invoices, stock, or debt explains the fall.

## Then read profit

A profit with falling cash needs an explanation before you celebrate.

## Then read what is owed

New borrowing can make cash look healthy. Write the borrowing beside the cash figure.

## One sentence for the month

Write one sentence that uses all three. If you cannot, the records are not ready for a decision.
""",
                ),
            ],
            quiz(
                5,
                'Three Statements',
                'Four questions on profit, cash, and what the business owns and owes.',
                [
                    question(
                        'Why can a profitable month still leave cash short?',
                        [
                            'Because profit and cash are the same number',
                            'Because a sale can be recorded before the customer pays',
                            'Because banks hide profit',
                            'Because receipts are optional',
                        ],
                        1,
                    ),
                    question(
                        'What does the balance sheet describe?',
                        [
                            'A whole year of sales',
                            'What the business owns and owes on one date',
                            'Only the tax bill',
                            "The owner's personal spending",
                        ],
                        1,
                    ),
                    question(
                        'What can make cash look healthy without being profit?',
                        [
                            'An unpaid invoice',
                            'A loan or a customer deposit',
                            'A recorded sale that was collected',
                            'A matched receipt',
                        ],
                        1,
                    ),
                    question(
                        'What should you write after reading all three?',
                        [
                            'A slogan',
                            'One sentence that uses profit, cash, and what is owed',
                            'Only the largest number',
                            'A new price with no figures',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                'Read One Month in Three Pages',
                [
                    "The month's profit and the change in cash, with the reason they differ.",
                    'The main amounts owned and owed on the closing date.',
                    'Any loan or deposit that raised cash without being profit.',
                    'One sentence that uses all three statements.',
                    'One decision you will not make until those figures are clear.',
                ],
            ),
        ),
        module(
            6,
            'Cash Before the Invoice Feels Safe',
            'Watching unpaid invoices, bills, and the weeks when cash will actually arrive.',
            [
                lesson(
                    'List What Is Owed to You',
                    'Seeing which invoices are unpaid, and for how long.',
                    """
## An invoice is not cash

List each unpaid invoice, the customer, the amount, and the due date.

## Age the list

Mark what is not yet due, what is late, and what is very late.

## Chase from the list, not from memory

A late invoice that nobody owns will stay late.

## Do not count a doubtful invoice as cash for next week

If payment is uncertain, keep it off the cash plan.
""",
                ),
                lesson(
                    'List What You Owe',
                    'Seeing the bills that will leave the account, and when.',
                    """
## Write the due dates

Rent, suppliers, contractors, tax set-asides, and loan payments.

## Put them on the same page as expected receipts

Cash trouble is often a timing problem. The page shows the week it appears.

## A bill you forgot is still a bill

Search the inbox and the bank for regular payments before you call the list complete.

## Mark anything you can move, and anything you cannot

Some dates are fixed. Knowing which is which is the start of a plan.
""",
                ),
                lesson(
                    'Look Two Weeks Ahead',
                    'Checking whether expected cash covers the bills that are coming.',
                    """
## Use cash you can reasonably expect

Include invoices you have a real reason to expect. Do not include hope.

## If the page goes negative, act before that week

Delay a cost, chase a payment, or pause a purchase. Waiting until the day is how a shortfall becomes a crisis.

## Tell the truth to yourself

A page that only works if every customer pays on time is not a plan.

## Keep the page

Next week's check starts from this page.
""",
                ),
            ],
            quiz(
                6,
                'Cash Timing',
                'Four questions on unpaid invoices, upcoming bills, and looking two weeks ahead.',
                [
                    question(
                        'What is an unpaid invoice?',
                        [
                            'Cash already in the bank',
                            'An amount owed to you, which is not cash until it arrives',
                            'Profit you can spend',
                            'A bill you must pay',
                        ],
                        1,
                    ),
                    question(
                        'Why put bills and expected receipts on one page?',
                        [
                            'To make the page longer',
                            'Because a shortfall is often a timing problem',
                            'To hide late invoices',
                            'To avoid chasing payment',
                        ],
                        1,
                    ),
                    question(
                        "Which invoices belong in next week's cash plan?",
                        [
                            'Every invoice ever sent',
                            'Only amounts you have a real reason to expect',
                            'Doubtful invoices, counted in full',
                            'Personal gifts',
                        ],
                        1,
                    ),
                    question(
                        'What should you do if the two-week page goes negative?',
                        [
                            'Wait until the day it happens',
                            'Act before that week by chasing, delaying, or pausing a cost',
                            'Delete the page',
                            'Count hope as cash',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                'Write the Two-Week Cash Page',
                [
                    'Unpaid invoices, with customer, amount, due date, and age.',
                    'Bills due in the next two weeks, with dates.',
                    'Expected receipts you have a real reason to count.',
                    'Any week the page goes negative, and the action you will take before then.',
                    'Invoices you left out because payment is doubtful.',
                ],
            ),
        ),
        module(
            7,
            'A Budget You Can Check',
            'Setting a simple budget and comparing it with what actually happened.',
            [
                lesson(
                    'Budget From the Records, Not From Hope',
                    "Building next month's figures from recent months.",
                    """
## Module 3 introduced budgeting

Start with what the last months actually did. A budget that ignores the records is a wish.

## Separate fixed costs and costs that move with sales

Rent and software often stay. Materials and payment fees often move.

## Write the sales figure you can support

Use recent sales, not the best week you ever had.

## Leave a small line for the unexpected

A budget with no room for a surprise will be broken by the first surprise.
""",
                ),
                lesson(
                    'Compare the Budget With the Month',
                    'Checking each main line after the month ends.',
                    """
## Difference is information

Write budget, actual, and the difference for each main line.

## Ask why, not only how much

A higher cost can be a price rise, a mistake, or growth. The cause decides the response.

## Do not rewrite the budget to hide the miss

Keep the original figure. The miss is the lesson.

## Change one line for next month

A review that changes everything teaches nothing.
""",
                ),
                lesson(
                    'Use the Budget for One Decision',
                    'Letting the comparison change a purchase, a price, or a cost.',
                    """
## A budget that changes nothing is a report

Choose one decision the comparison supports.

## If sales missed, do not automatically cut the work that brings sales

Look at the cause first.

## If a cost grew, decide whether it earned its place

Keep it, reduce it, or stop it, and write why.

## Date the next check

The budget is useful only if someone compares it again.
""",
                ),
            ],
            quiz(
                7,
                'A Checkable Budget',
                'Four questions on building a budget from records and comparing it with the month.',
                [
                    question(
                        'Where should a budget start?',
                        [
                            'The best week you ever had',
                            'What recent months actually did',
                            "A competitor's figures",
                            'A round number with no records',
                        ],
                        1,
                    ),
                    question(
                        'What should you keep after a missed budget line?',
                        [
                            'Only the new figure',
                            'The original budget, the actual, and the difference',
                            'A rewritten history',
                            'No record of the miss',
                        ],
                        1,
                    ),
                    question(
                        'What should a review change?',
                        [
                            'Every line at once',
                            'One line, with the reason',
                            'Nothing, ever',
                            "The past month's records",
                        ],
                        1,
                    ),
                    question(
                        'When is a budget useful?',
                        [
                            'When it is compared with what happened',
                            'When it is filed and forgotten',
                            'When it ignores the records',
                            'When it hides a miss',
                        ],
                        0,
                    ),
                ],
            ),
            assignment(
                7,
                'Budget One Month and Compare It',
                [
                    "Next month's budget, built from recent records, with fixed and moving costs separated.",
                    'The sales figure and why you can support it.',
                    'After the month, budget, actual, and difference for the main lines.',
                    'The cause of the largest difference.',
                    'The one decision the comparison supports, and the date of the next check.',
                ],
            ),
        ),
        module(
            8,
            'The Monthly Close',
            'Closing the month, and knowing when the books need a professional.',
            [
                lesson(
                    'Close the Month in Order',
                    'Matching, listing unpaid items, and writing the three statements.',
                    """
## Finish the matches first

A month with unmatched bank lines is not closed.

## Then list unpaid invoices and unpaid bills

The statements need those lists.

## Then write profit, cash, and the balance position

Use the records, not a fresh guess.

## Date the close

A close with no date cannot be compared with the next one.
""",
                ),
                lesson(
                    'Write the Decisions the Month Supports',
                    'Turning the close into a short set of actions.',
                    """
## Module 3 asked for a monthly review

Three actions are enough: one about cash, one about a cost, and one about a customer or a price.

## Each action needs an owner and a date

A review with no owner is a note.

## Do not decide from a month you have not closed

An open month produces confident mistakes.

## Keep the close with the actions

Next month starts by reading both.
""",
                ),
                lesson(
                    'Know When to Take the Books to a Professional',
                    'Recognising records, tax, or financing questions that need advice.',
                    """
## This course is not accounting or tax advice

It teaches a habit of records. A qualified accountant or adviser handles the filing, the structure, and the questions the records raise.

## Ask when the figures affect a filing, a loan, or a dispute

Do not guess a treatment because a video said so.

## Take the close, the bank statements, and the questions

An adviser can work faster from a closed month than from a shoebox.

## Keep the habits either way

Record, match, separate, close, and ask before a figure is used for a filing.
""",
                ),
            ],
            quiz(
                8,
                'The Monthly Close',
                'Four questions on closing the month, choosing actions, and knowing when to ask for advice.',
                [
                    question(
                        'When is a month closed?',
                        [
                            'When the bank lines are matched and the statements are written from the records',
                            'When the owner feels finished',
                            'When unmatched lines are deleted',
                            'When a budget is hoped for',
                        ],
                        0,
                    ),
                    question(
                        'What should each action from the review have?',
                        [
                            'A slogan',
                            'An owner and a date',
                            'A new logo',
                            'No link to the figures',
                        ],
                        1,
                    ),
                    question(
                        'What does this course not replace?',
                        [
                            'A weekly bank match',
                            'Qualified accounting or tax advice',
                            'A list of unpaid invoices',
                            'A dated close',
                        ],
                        1,
                    ),
                    question(
                        'What should you take to an adviser?',
                        [
                            'A verbal summary only',
                            'The close, the bank statements, and the questions',
                            'Only the best month',
                            'Nothing, if the books are young',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                'Close One Month',
                [
                    'The dated close: matches finished, unpaid invoices, unpaid bills, profit, cash, and the balance position.',
                    'Three actions, each with an owner and a date.',
                    'Any figure you will not use for a filing until an adviser has seen it.',
                    'The papers you will take if you need advice.',
                    'The habits you will keep: record, match, separate, close, and ask.',
                ],
            ),
        ),
    ],
    "ENT-305": [
        module(
            4,
            'Questions Before You File',
            'Preparing the facts and the questions before a tax filing, without treating this course as tax advice.',
            [
                lesson(
                    'This Remains Education, Not Tax Advice',
                    'Repeating that tax rules differ by place and that this course does not decide what you owe.',
                    """
## Module 1 said read this first

Tax rules differ by country and often by region. This lesson helps you prepare questions. It does not tell you what you owe or what you may deduct.

## A general rule is not your filing

Your structure, your customers, and your place of trade can change the answer. Ask a qualified tax adviser before you file or rely on a figure.

## Write what you do not know

Unknown is a question for the adviser. A guessed rate is not a plan.

## Do not copy a filing from another country

A practice that is ordinary somewhere else can be wrong where you trade.
""",
                ),
                lesson(
                    "Gather the Year's Facts",
                    'Collecting income, costs, and records before anyone calculates a figure.',
                    """
## Start from the books

ENT-304's close is the starting pack: income, costs, and what is still unpaid.

## List the accounts and the platforms

Bank, payment processor, marketplace, and cash. A missing account makes the pack incomplete.

## List people you paid

Contractors and staff can create filing duties. Write the names and the amounts. Do not decide the duty yourself if you are unsure.

## Mark gaps

A missing receipt is a gap. Write it down rather than inventing the cost.
""",
                ),
                lesson(
                    'Write the Questions for the Adviser',
                    'Turning uncertainty into a short list a professional can answer.',
                    """
## One question per line

What must be filed, by when, on what figures, and what records must be kept.

## Ask what you must not do

A useful adviser visit includes the mistakes to avoid, not only the form to send.

## Take the papers

The close, the account list, and the questions.

## Record the answers

After the meeting, write what you were told, the date, and the next deadline.
""",
                ),
            ],
            quiz(
                4,
                'Questions Before Filing',
                'Four questions on preparing facts and taking tax questions to a professional.',
                [
                    question(
                        'What does this course decide?',
                        [
                            'What you owe',
                            'How to prepare facts and questions before a filing',
                            'Which deduction is always allowed',
                            "That another country's filing can be copied",
                        ],
                        1,
                    ),
                    question(
                        'What should the starting pack come from?',
                        [
                            'Memory',
                            'The closed books: income, costs, and unpaid items',
                            'A social media tip',
                            "Last year's hope",
                        ],
                        1,
                    ),
                    question(
                        'What should you do with a missing receipt?',
                        [
                            'Invent the cost',
                            'Mark the gap',
                            'Ignore the cost and the gap',
                            'Use a round number',
                        ],
                        1,
                    ),
                    question(
                        'What should you write after the adviser meeting?',
                        [
                            'Nothing, if you remember the tone',
                            'What you were told, the date, and the next deadline',
                            'Only the fee you paid',
                            'A new rate you guessed',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                'Prepare the Tax Questions',
                [
                    'The note that this course is not tax advice.',
                    "The year's facts: income, costs, accounts, platforms, and people you paid.",
                    'The gaps, including missing receipts.',
                    'The questions you will ask a qualified tax adviser.',
                    'The answers recorded after advice, if the meeting has happened, with the next deadline.',
                ],
            ),
        ),
        module(
            5,
            'Set Aside Before You Spend',
            'Keeping tax money apart from money the business can use.',
            [
                lesson(
                    'Tax Money Is Not Spare Cash',
                    'Treating money that may be owed as unavailable for ordinary spending.',
                    """
## Module 2 said set money aside

If a sale may create a tax amount, that amount is not profit you can spend.

## Move it when the money arrives

Waiting until the deadline mixes tax money with operating cash.

## Use a separate place

A separate account or a clearly marked reserve. A mental note is not a reserve.

## The exact amount is an adviser question

Until you have advice, set aside a cautious amount and ask. Do not invent a rate.
""",
                ),
                lesson(
                    'Do Not Spend the Reserve to Cover a Short Week',
                    'Protecting the set-aside when cash is tight.',
                    """
## A short week is not a reason to borrow from the tax reserve

If you use it, write that you did, and the date you will replace it. Better, do not use it.

## Cut or delay a cost first

ENT-304's cash page shows what can move.

## Tell yourself the reserve balance separately

Operating cash and tax reserve are two numbers.

## If the reserve was used, say so before filing

The adviser needs the truth, not the intended balance.
""",
                ),
                lesson(
                    'Review the Reserve Each Month',
                    'Checking that the set-aside still matches the sales that arrived.',
                    """
## Compare sales and the reserve

If sales arrived and the reserve did not grow, find out why.

## Adjust after advice, not after a rumour

Change the set-aside when a qualified adviser gives you a better figure.

## Write the monthly check

Sales collected, amount moved, reserve balance.

## Keep the check with the monthly close

The habit belongs with ENT-304's close.
""",
                ),
            ],
            quiz(
                5,
                'The Tax Reserve',
                'Four questions on setting tax money aside and keeping it separate from spending.',
                [
                    question(
                        'When should tax money be treated as unavailable?',
                        [
                            'After the deadline has passed',
                            'When the related money arrives, if it may be owed',
                            'Only if cash is already high',
                            'Never, if sales are small',
                        ],
                        1,
                    ),
                    question(
                        'Where should the reserve sit?',
                        [
                            'In a mental note',
                            'In a separate account or a clearly marked reserve',
                            'In personal spending',
                            'In unpaid invoices',
                        ],
                        1,
                    ),
                    question(
                        'What should you do in a short week?',
                        [
                            'Spend the tax reserve first',
                            'Cut or delay a cost before touching the reserve',
                            'Guess a lower tax figure',
                            'Hide the shortfall',
                        ],
                        1,
                    ),
                    question(
                        'When should the set-aside amount change?',
                        [
                            'After a rumour',
                            'After a qualified adviser gives a better figure',
                            'Whenever cash is tight',
                            'Never write the balance',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                'Set Aside and Review the Reserve',
                [
                    'Where the reserve is kept, separate from operating cash.',
                    'The rule for moving money when a sale arrives.',
                    "One month's check: sales collected, amount moved, and reserve balance.",
                    'Any time the reserve was used, and the date it will be replaced.',
                    'The adviser question about the amount you should be setting aside.',
                ],
            ),
        ),
        module(
            6,
            'A Record Behind Every Cost',
            'Keeping the evidence for costs before anyone treats them as deductible.',
            [
                lesson(
                    'A Cost Without a Record Is a Weak Cost',
                    'Keeping the receipt, the business purpose, and the date.',
                    """
## Module 2 covered deductions

Whether a cost is deductible is a tax question. Your job first is the record.

## Keep the receipt and the purpose

What was bought, why the business needed it, the date, and the amount.

## A personal cost stays personal

Do not move a personal cost into the business records to improve a figure.

## Ask before you rely on a deduction

A record supports a question. It does not decide the tax result.
""",
                ),
                lesson(
                    'Separate Mixed Costs',
                    'Handling a cost that is partly personal and partly business.',
                    """
## Write the split and the reason

If a cost is mixed, record the business share and how you judged it.

## Do not invent a precise split you cannot explain

A rough split you can explain is better than a precise split you made up.

## Ask if the split affects the filing

Mixed costs are a common place to need advice.

## Keep the note with the receipt

The adviser should see both.
""",
                ),
                lesson(
                    'File Costs So They Can Be Found',
                    'Storing receipts by month so a question can be answered.',
                    """
## One place per month

A folder or a bookkeeping entry for each month.

## Name the file

Date, supplier, and amount.

## A photo is useful only if it is readable

Check the photo the day you take it.

## Do the filing weekly

A year of loose receipts is how records fail.
""",
                ),
            ],
            quiz(
                6,
                'Cost Records',
                'Four questions on keeping evidence for costs and separating personal spending.',
                [
                    question(
                        'What should a cost record include?',
                        [
                            'Only the amount',
                            'What was bought, the business purpose, the date, and the amount',
                            'A guessed purpose',
                            'The tax result',
                        ],
                        1,
                    ),
                    question(
                        'What should you do with a personal cost?',
                        [
                            'Move it into the business records',
                            'Keep it personal',
                            'Split it without a reason',
                            'Delete the receipt',
                        ],
                        1,
                    ),
                    question(
                        'What does a receipt decide?',
                        [
                            'The tax result by itself',
                            'It supports a question; it does not decide the tax result',
                            'That every cost is deductible',
                            'That advice is unnecessary',
                        ],
                        1,
                    ),
                    question(
                        'How often should receipts be filed?',
                        [
                            'Once a year',
                            'Weekly, into a monthly place',
                            'Only after a penalty',
                            'Never, if you remember them',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                'File One Month of Cost Records',
                [
                    'One month of costs, each with receipt, purpose, date, and amount.',
                    'Personal costs kept out of the business record.',
                    'Any mixed cost, with the split and the reason.',
                    "Where the month's records are stored.",
                    'The deduction questions you will ask before relying on those costs.',
                ],
            ),
        ),
        module(
            7,
            'Deadlines on the Calendar',
            'Putting filing and payment dates where they will be seen before they arrive.',
            [
                lesson(
                    'List the Dates You Have Been Given',
                    'Writing each filing or payment date from an official source or an adviser.',
                    """
## Module 2 covered filing and deadlines

Do not take a deadline from memory or from a forum.

## Write the source and the date

Who told you, and when the filing or payment is due.

## If you do not know the date, that is the first question

An unknown deadline is not a distant deadline.

## Include payment dates, not only filing dates

A filed form with an unpaid amount can still be late.
""",
                ),
                lesson(
                    'Put the Dates Where Work Happens',
                    'Placing reminders before the deadline, not on the day.',
                    """
## A reminder on the day is late

Set a preparation date before the deadline.

## Name who prepares the pack

If that is you, write your name.

## Include the reserve check

The payment date needs the money to be there.

## Update the calendar when advice changes a date

An old date is a missed date.
""",
                ),
                lesson(
                    'Prepare the Pack Before the Reminder',
                    'Having the records ready before the preparation date.',
                    """
## The pack is the close, the reserve, and the questions

Do not start gathering records on the deadline.

## Mark anything missing

A missing record goes to the adviser with the pack.

## Do not file a figure you do not understand

Ask first.

## After filing, save the confirmation

The confirmation is part of the record.
""",
                ),
            ],
            quiz(
                7,
                'Tax Deadlines',
                'Four questions on recording deadlines, preparing early, and keeping the confirmation.',
                [
                    question(
                        'Where should a deadline come from?',
                        [
                            'Memory',
                            'An official source or a qualified adviser',
                            'A forum post',
                            'A guess based on last year in another country',
                        ],
                        1,
                    ),
                    question(
                        'When should the reminder sit?',
                        [
                            'On the deadline day',
                            'On a preparation date before the deadline',
                            'After a penalty arrives',
                            'Nowhere, if the reserve exists',
                        ],
                        1,
                    ),
                    question(
                        'What should you do with a figure you do not understand?',
                        [
                            'File it anyway',
                            'Ask before you file it',
                            'Round it',
                            'Leave the whole filing undone without asking',
                        ],
                        1,
                    ),
                    question(
                        'What should you save after filing?',
                        [
                            'Nothing',
                            'The confirmation',
                            'Only the fee receipt',
                            'A new guessed deadline',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                'Put the Tax Dates on the Calendar',
                [
                    'Each filing or payment date, with the source.',
                    'The preparation reminder before each date.',
                    'Who prepares the pack.',
                    'The pack list: close, reserve, records, and questions.',
                    'The confirmation saved after the last filing, or a note that the next filing is still ahead.',
                ],
            ),
        ),
        module(
            8,
            'Take the Tax Questions to a Professional',
            'Using the records, the reserve, and the calendar in a meeting with a qualified adviser.',
            [
                lesson(
                    'Book the Meeting With the Pack Ready',
                    'Arriving with facts, not with a hope that the adviser can reconstruct the year.',
                    """
## Module 3 said build the habit

The habit is records, reserve, calendar, and advice.

## Take the pack

Closes, reserve checks, cost records, deadlines, and questions.

## Say what you have already filed

An incomplete history wastes the hour.

## Ask for the answer in plain words

If you cannot repeat it, ask again.
""",
                ),
                lesson(
                    'Record the Advice and the Next Date',
                    'Writing what was decided and what you must do next.',
                    """
## Write it the same day

What you were told, what you will file or pay, and the date.

## Write what you must stop doing

Advice often includes a habit to end.

## If the answer depends on a missing record, get the record

Do not treat a conditional answer as final.

## Keep the note with the tax pack

Next year's meeting starts from this note.
""",
                ),
                lesson(
                    'Keep the Line Module 3 Named',
                    'Staying on the side of records and advice, and away from hiding income or inventing costs.',
                    """
## Module 3 named the line

Hiding income, inventing costs, or filing a figure you know is false is not planning.

## If you are unsure whether something crosses the line, ask

Uncertainty is a reason to ask, not a reason to try it.

## Keep personal and business money separate

The separation supports both the books and the filing.

## This course still does not decide your tax

It helps you prepare. The professional advice decides the filing.
""",
                ),
            ],
            quiz(
                8,
                'The Tax Meeting',
                'Four questions on taking the pack to an adviser, recording the advice, and staying on the right side of the line.',
                [
                    question(
                        'What should you take to the meeting?',
                        [
                            'A verbal guess',
                            'Closes, reserve checks, cost records, deadlines, and questions',
                            'Only the best month',
                            'Nothing, if sales are small',
                        ],
                        1,
                    ),
                    question(
                        'When should you record the advice?',
                        [
                            'The same day',
                            'Next year',
                            'Only if the news is good',
                            'Never, if you remember the fee',
                        ],
                        0,
                    ),
                    question(
                        'What is not legitimate planning?',
                        [
                            'Keeping records',
                            'Hiding income or inventing costs',
                            'Asking an adviser',
                            'Setting money aside',
                        ],
                        1,
                    ),
                    question(
                        'What does this course still not decide?',
                        [
                            'Which records to keep',
                            'What you owe or what you may deduct',
                            'That a deadline needs a source',
                            'That tax money should be set aside',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                'Hold the Tax Advice Meeting',
                [
                    'The pack you took, or will take: closes, reserve, records, deadlines, and questions.',
                    'What you have already filed.',
                    'The advice recorded the same day, with the next date.',
                    'Any habit you were told to stop.',
                    'The line you will keep: no hidden income, no invented costs, and no filing of a figure you know is false.',
                ],
            ),
        ),
    ],
    "ENT-306": [
        module(
            4,
            'One Supplier, Checked',
            'Assessing one supplier before the business depends on them.',
            [
                lesson(
                    'Write What You Need Before You Search',
                    'Naming the product, the quantity, the quality, and the date before looking at suppliers.',
                    """
## Module 1 said assess a supplier

Start with the need. A supplier who is cheap for the wrong product is not a saving.

## Write quantity, quality, and date

If any of those is vague, the quote will be vague.

## Write the compliance question

Module 1 covered product safety. Ask what proof the product meets the rules where you sell.

## Do not choose from a photograph alone

A sample, a specification, and a reference beat a polished page.
""",
                ),
                lesson(
                    'Ask the Same Questions of Each Supplier',
                    'Comparing suppliers on the same facts.',
                    """
## Price, lead time, minimum order, and payment terms

Write all four. A low price with a large minimum can be the more expensive choice.

## Ask who carries the risk if goods arrive late or damaged

If the answer is unclear, write unclear.

## Ask for a reference or a sample

A refusal is information.

## Keep the answers in one table

Memory will favour the friendliest reply.
""",
                ),
                lesson(
                    'Do Not Depend on One Unchecked Source',
                    'Seeing the risk of a single supplier before the first large order.',
                    """
## A first order can be a test

Order a quantity you can afford to have go wrong.

## Write what you will do if they fail

A second source, a pause, or a smaller promise to customers.

## Do not promise customers a date the supplier has not confirmed

Your promise cannot be firmer than the supply.

## Review after the first delivery

Quality, time, and communication. Then decide whether to continue.
""",
                ),
            ],
            quiz(
                4,
                'Checking a Supplier',
                'Four questions on defining the need, comparing suppliers, and avoiding unchecked dependence.',
                [
                    question(
                        'What should you write before searching for a supplier?',
                        [
                            'Only a target price',
                            'The product, quantity, quality, and date',
                            "The supplier's logo",
                            'A customer promise with no supply date',
                        ],
                        1,
                    ),
                    question(
                        'Which facts belong in the comparison?',
                        [
                            'Only the friendliest reply',
                            'Price, lead time, minimum order, and payment terms',
                            'Only the photograph',
                            'Only the first quote',
                        ],
                        1,
                    ),
                    question(
                        'Why start with a quantity you can afford to have go wrong?',
                        [
                            'Because samples are illegal',
                            'Because a first order can be a test',
                            'Because lead time never matters',
                            'Because references are unnecessary',
                        ],
                        1,
                    ),
                    question(
                        'When may you promise a customer a date?',
                        [
                            'Before the supplier confirms',
                            'After the supply date is confirmed',
                            'As soon as you send an enquiry',
                            'Whenever the photograph looks right',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                'Check One Supplier',
                [
                    'The need: product, quantity, quality, and date.',
                    'The comparison table for the suppliers you asked.',
                    'The sample, specification, or reference you requested.',
                    'The first-order quantity you can afford to have go wrong.',
                    'What you will do if that supplier fails, and the review after the first delivery.',
                ],
            ),
        ),
        module(
            5,
            'Know What You Promised to Deliver',
            'Matching customer promises to stock, lead time, and shipping.',
            [
                lesson(
                    'Write the Delivery Promise',
                    'Saying when the customer will receive the goods, and what happens if that date moves.',
                    """
## Module 2 covered fulfilment and shipping

The promise is a date or a range, the shipping method, and who pays for delivery.

## Base the promise on the slower real time

Use the time the supplier and the carrier actually take, not the best day.

## Say what happens if the date moves

A customer who is told early can choose. A customer who discovers the delay feels misled.

## Keep the promise the same on the page and in the message

Two different dates are two different offers.
""",
                ),
                lesson(
                    'Do Not Sell What You Cannot Fulfil',
                    'Stopping a sale when stock or supply cannot support it.',
                    """
## Check before you take payment

If the item is not available, say so. Do not take payment for a hope.

## If you sell before stock arrives, say that

A pre-order needs a clear date and a clear refund rule.

## A sold-out item should look sold out

Leaving it buyable creates a promise you cannot keep.

## Review promises after a late delivery

If the real time is longer, change the promise.
""",
                ),
                lesson(
                    'Hand the Parcel Over Cleanly',
                    'Recording what left, when, and how the customer can see it.',
                    """
## Record the dispatch

Order, date, carrier, and tracking if there is tracking.

## Tell the customer it has left

The message should match the promise.

## If it is late, say so before they ask

Silence makes a late parcel into a complaint.

## Keep the record with the order

A dispute starts from that record.
""",
                ),
            ],
            quiz(
                5,
                'The Delivery Promise',
                'Four questions on delivery promises, not selling what you cannot fulfil, and recording dispatch.',
                [
                    question(
                        'What should a delivery promise use?',
                        [
                            'The best day you once achieved',
                            'The slower real time of supplier and carrier',
                            'A date with no shipping method',
                            'A different date in each message',
                        ],
                        1,
                    ),
                    question(
                        'What should you do if the item is not available?',
                        [
                            'Take payment and hope',
                            'Say so before payment',
                            'Hide the stock level',
                            'Promise the usual date anyway',
                        ],
                        1,
                    ),
                    question(
                        'What does a pre-order need?',
                        [
                            'A vague arrival',
                            'A clear date and a clear refund rule',
                            'No mention that stock has not arrived',
                            'A sold-out label only',
                        ],
                        1,
                    ),
                    question(
                        'When should you tell the customer a parcel is late?',
                        [
                            'After they complain twice',
                            'Before they have to ask',
                            'Never, if tracking exists',
                            'Only if they paid extra',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                'Match One Promise to Fulfilment',
                [
                    'The delivery promise: date or range, method, and who pays for delivery.',
                    'The real times that promise is based on.',
                    'One product checked before payment, and what you do if it is unavailable.',
                    'The dispatch record for one order.',
                    'Any promise you changed after a late delivery.',
                ],
            ),
        ),
        module(
            6,
            'A Delay Plan Before the Delay',
            'Deciding in advance what happens when supply, customs, or shipping slips.',
            [
                lesson(
                    'Name the Delays That Can Actually Happen',
                    'Listing the few delays that would stop or slow delivery.',
                    """
## Module 3 covered supply chain risk

Write the delays that fit your chain: supplier late, goods held, carrier late, or stock wrong.

## For each delay, write the customer effect

Which orders slip, and by how long.

## Do not list dramatic risks you cannot act on

A short list you can use beats a long list you will ignore.

## Review the list when the chain changes

A new supplier or a new country changes the delays.
""",
                ),
                lesson(
                    'Decide the Response Before You Need It',
                    'Writing who tells the customer, and what alternative you can offer.',
                    """
## Name the person who tells the customer

If that is you, write it.

## Write the message in advance

What happened, the new date, and the choice: wait, substitute, or refund if your terms allow.

## Do not invent a refund rule in the moment

Use the rule you already published.

## Tell suppliers and carriers the same facts

A delayed chain gets worse when each party hears a different story.
""",
                ),
                lesson(
                    'Keep a Small Buffer Where It Earns Its Cost',
                    'Holding a little time or stock only where a delay would break a promise.',
                    """
## A buffer is not always stock

It can be extra days in the delivery promise.

## Put the buffer where the delay is common

Do not add days to every promise if only one route is slow.

## Count the cost

Extra stock is cash. ENT-310 covers that cost. Here, decide only whether the buffer protects a promise.

## Remove a buffer that no longer matches the real time

An old buffer makes the promise slower than it needs to be.
""",
                ),
            ],
            quiz(
                6,
                'Delay Plan',
                'Four questions on naming delays, deciding the response, and using a buffer.',
                [
                    question(
                        'What belongs on the delay list?',
                        [
                            'Every dramatic risk you cannot act on',
                            'The few delays that would stop or slow your delivery',
                            'Only supplier problems',
                            'Only customer complaints',
                        ],
                        1,
                    ),
                    question(
                        'What should the customer message include?',
                        [
                            'Only an apology',
                            'What happened, the new date, and the choice your terms allow',
                            'A new refund rule invented that day',
                            'No date',
                        ],
                        1,
                    ),
                    question(
                        'What can a buffer be?',
                        [
                            'Only extra stock',
                            'Extra stock or extra days in the promise',
                            'A hidden delay',
                            'A promise of the best day',
                        ],
                        1,
                    ),
                    question(
                        'When should a buffer be removed?',
                        [
                            'Never',
                            'When it no longer matches the real time',
                            'When a customer complains',
                            'When stock is high',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                'Write the Delay Plan',
                [
                    'The delays that can actually happen in your chain, and the customer effect of each.',
                    'Who tells the customer, and the message you will send.',
                    'The choice your published terms allow: wait, substitute, or refund.',
                    'Any buffer you keep, where it sits, and what it costs.',
                    'The date you will review the plan.',
                ],
            ),
        ),
        module(
            7,
            'The Cost of the Whole Chain',
            'Counting product, freight, duty, fees, and failures before calling a supplier cheap.',
            [
                lesson(
                    'Add the Costs After the Unit Price',
                    'Including freight, duty, fees, and damage in the landed cost.',
                    """
## Module 3 covered importing

The unit price is the start. Freight, duty, fees, and expected damage belong in the cost.

## Write the landed cost per unit

Total cost divided by units you can actually sell.

## If duty or fees are unknown, mark them unknown

Do not price the product on a blank.

## Ask before you rely on a duty figure

Import rules differ. A qualified adviser or the official source decides the figure.
""",
                ),
                lesson(
                    'Count the Cost of a Failure',
                    'Including late delivery, replacement, and refunds in the comparison.',
                    """
## A cheap supplier who fails often is not cheap

Write replacements, refunds, and lost time from the last orders.

## Compare landed cost plus failure cost

The comparison is the number that matters.

## Do not hide failure cost in a general overhead

If one supplier causes the failures, that supplier should carry them in the comparison.

## Use the comparison before the next order

A habit of reordering from habit ignores the cost.
""",
                ),
                lesson(
                    'Price From the Whole Cost',
                    'Checking that the selling price covers the chain, not only the unit price.',
                    """
## ENT-207 covered price

Here the point is narrower: the cost under the price must include the chain.

## If the price cannot cover the landed cost, change the offer or the chain

Do not hope volume will repair a unit that loses money.

## Recalculate when freight or duty changes

An old landed cost makes an old price.

## Keep the calculation with the supplier table

The next order starts from both.
""",
                ),
            ],
            quiz(
                7,
                'Whole-Chain Cost',
                'Four questions on landed cost, failure cost, and pricing from the whole chain.',
                [
                    question(
                        'What belongs in landed cost?',
                        [
                            'Only the unit price',
                            'Unit price, freight, duty, fees, and expected damage',
                            'Only advertising',
                            'Only the selling price',
                        ],
                        1,
                    ),
                    question(
                        'What should you do if duty is unknown?',
                        [
                            'Guess a low figure',
                            'Mark it unknown and do not price on a blank',
                            'Ignore duty',
                            "Copy another country's rate",
                        ],
                        1,
                    ),
                    question(
                        'Why include failure cost?',
                        [
                            'To make the supplier look expensive',
                            'Because a cheap supplier who fails often is not cheap',
                            'Because freight never changes',
                            'Because price is unrelated to cost',
                        ],
                        1,
                    ),
                    question(
                        'When should landed cost be recalculated?',
                        [
                            'Never',
                            'When freight or duty changes',
                            'Only after a loss',
                            'Only at the end of the year',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                'Calculate One Landed Cost',
                [
                    'Unit price, freight, duty, fees, and expected damage for one product.',
                    'The landed cost per sellable unit.',
                    'Any duty or fee marked unknown, and where you will confirm it.',
                    'Failure cost from recent orders.',
                    'Whether the selling price covers the whole cost, and the change you will make if it does not.',
                ],
            ),
        ),
        module(
            8,
            'The Monthly Supply Review',
            'Reviewing suppliers, promises, delays, and costs once a month.',
            [
                lesson(
                    'Review Each Active Supplier',
                    'Checking time, quality, communication, and cost for the suppliers you used.',
                    """
## Module 3 said improve the operation

Once a month, score each active supplier on time, quality, communication, and landed cost.

## Use the delivery records

Do not score from the last friendly email.

## Mark a supplier who failed a promise

One failure can be a conversation. Repeated failure is a reason to change.

## Write the decision

Continue, reduce, or replace.
""",
                ),
                lesson(
                    'Review the Promises You Made',
                    'Checking whether delivery promises still match real times.',
                    """
## Compare promised dates with actual dates

If actual is slower, change the promise.

## Count late orders

A rising count is a chain problem, not a messaging problem.

## Check sold-out and pre-order wording

The page should still tell the truth.

## Write one change

A promise, a buffer, or a supplier.
""",
                ),
                lesson(
                    'Keep the Chain Review on One Page',
                    'Leaving a short record for the next month.',
                    """
## One page is enough

Suppliers, late orders, landed cost changes, and the one decision.

## Date the page

Next month starts from it.

## Take a compliance or import question to a professional when it is unclear

This course does not decide product rules or duty.

## Keep the habits

Check the supplier, promise only what you can fulfil, plan the delay, and count the whole cost.
""",
                ),
            ],
            quiz(
                8,
                'The Supply Review',
                'Four questions on reviewing suppliers, promises, and the monthly page.',
                [
                    question(
                        'What should a supplier score use?',
                        [
                            'The last friendly email',
                            'Delivery records: time, quality, communication, and landed cost',
                            'Only the unit price',
                            'Only the photograph',
                        ],
                        1,
                    ),
                    question(
                        'What should you do if actual delivery is slower than the promise?',
                        [
                            'Keep the old promise',
                            'Change the promise',
                            'Hide the late orders',
                            'Blame the customer',
                        ],
                        1,
                    ),
                    question(
                        'What belongs on the monthly page?',
                        [
                            'Only good news',
                            'Suppliers, late orders, landed cost changes, and one decision',
                            'A new logo',
                            'Unrelated sales slogans',
                        ],
                        1,
                    ),
                    question(
                        'What does this course not decide?',
                        [
                            'Whether a supplier was late',
                            'Product rules or duty figures that need an official source or an adviser',
                            'Whether a promise matched the real time',
                            'Whether a buffer still fits',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                'Run the Monthly Supply Review',
                [
                    'Each active supplier scored on time, quality, communication, and landed cost.',
                    'Promised dates compared with actual dates, and the late-order count.',
                    'The one change: a promise, a buffer, or a supplier.',
                    'Any compliance or import question you will take to a professional.',
                    'The dated page for next month.',
                ],
            ),
        ),
    ],
    "ENT-307": [
        module(
            4,
            'Automate One Repeated Task',
            'Choosing one repeated task and automating only that task.',
            [
                lesson(
                    'Pick a Task That Repeats',
                    'Choosing work that happens the same way often enough to be worth automating.',
                    """
## Module 1 said automate the right things

A rare task is usually cheaper to do by hand. A weekly identical task is the candidate.

## Write the task in steps

If you cannot write the steps, you cannot automate them.

## Count the time it takes now

The saving is real only if the current time is known.

## Leave judgement tasks alone for now

A task that needs a human decision each time is a poor first automation.
""",
                ),
                lesson(
                    'Map the Steps Before You Connect Tools',
                    'Drawing the current process, including the exceptions.',
                    """
## Module 1 said map the process first

Write the trigger, the steps, and the result.

## Write the exceptions

What happens when a field is missing, a payment fails, or a customer replies.

## An automation that ignores exceptions creates hidden work

The exception path is part of the process.

## Keep the map

The tool comes after the map.
""",
                ),
                lesson(
                    'Automate the Smallest Useful Slice',
                    'Building one step, checking it, and only then adding the next.',
                    """
## One trigger and one result

A first automation should do one clear thing.

## Run it beside the manual way

Compare the result before you stop doing the task by hand.

## If the result is wrong, stop

A wrong automation at speed is worse than a slow manual task.

## Write what the automation does

Someone else should be able to see the trigger and the result.
""",
                ),
            ],
            quiz(
                4,
                'One Repeated Task',
                'Four questions on choosing, mapping, and automating one repeated task.',
                [
                    question(
                        'Which task is the better first automation?',
                        [
                            'A rare task that needs judgement each time',
                            'A weekly task that happens the same way',
                            'A task you cannot describe',
                            'A task you do once a year',
                        ],
                        1,
                    ),
                    question(
                        'What should be written before tools are connected?',
                        [
                            'Only the tool name',
                            'The trigger, the steps, the result, and the exceptions',
                            'A list of every tool available',
                            'The hoped-for time saving only',
                        ],
                        1,
                    ),
                    question(
                        'What should you do before you stop the manual way?',
                        [
                            'Trust the first run',
                            'Compare the automation with the manual result',
                            'Delete the map',
                            'Add five more steps',
                        ],
                        1,
                    ),
                    question(
                        'What should you do if the result is wrong?',
                        [
                            'Let it run faster',
                            'Stop the automation',
                            'Hide the errors',
                            'Automate the next task immediately',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                'Automate One Task',
                [
                    'The repeated task, its steps, and the time it takes now.',
                    'The map: trigger, steps, result, and exceptions.',
                    'The smallest slice you automated.',
                    'The comparison with the manual result.',
                    'What you will do if the result is wrong.',
                ],
            ),
        ),
        module(
            5,
            'A Workflow Someone Else Can Read',
            'Writing the automation so another person can see what it does and when it fails.',
            [
                lesson(
                    'Name the Trigger and the Owner',
                    'Saying what starts the workflow and who is responsible when it fails.',
                    """
## Module 2 covered triggers and chains

Write the trigger in one sentence.

## Name the owner

An automation with no owner fails silently.

## Say where the result appears

A record, an email, or a task. If the result has no home, nobody checks it.

## Keep the name plain

A workflow named final-v3 tells the next person nothing.
""",
                ),
                lesson(
                    'Write the Steps in Order',
                    'Listing each step, including the checks.',
                    """
## One step, one line

What happens, and what the next step needs.

## Mark the check

Where a person or a rule confirms the result.

## Mark the stop

The condition that should halt the workflow.

## Store the note beside the tool

A note in a private chat will be lost.
""",
                ),
                lesson(
                    'Test the Failure Path',
                    'Running the workflow with a missing field or a failed step.',
                    """
## A happy path is not a test

Remove a required field and see what happens.

## The failure should be visible

Someone should be told. A silent failure is a lost order or a lost record.

## Fix the failure path before you rely on the workflow

Speed is not the first test.

## Record the test

Date, what you broke, and what the workflow did.
""",
                ),
            ],
            quiz(
                5,
                'A Readable Workflow',
                'Four questions on documenting a workflow, naming an owner, and testing failure.',
                [
                    question(
                        'What should a workflow note name?',
                        [
                            'Only the tool',
                            'The trigger, the owner, and where the result appears',
                            'A private nickname',
                            'The hoped-for saving',
                        ],
                        1,
                    ),
                    question(
                        'Where should the note be stored?',
                        [
                            'In a private chat',
                            'Beside the tool, where the next person can find it',
                            'Nowhere, if the workflow works today',
                            'In a deleted email',
                        ],
                        1,
                    ),
                    question(
                        'What is a real test?',
                        [
                            'Running only the happy path',
                            'Running the workflow with a missing field or a failed step',
                            'Watching it once',
                            'Adding more steps',
                        ],
                        1,
                    ),
                    question(
                        'What should a failure do?',
                        [
                            'Stay silent',
                            'Become visible to the owner',
                            'Delete the record',
                            'Start a new workflow',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                'Document One Workflow',
                [
                    'The trigger, the owner, and where the result appears.',
                    'The steps in order, with the check and the stop.',
                    'Where the note is stored.',
                    'The failure test: what you broke, and what the workflow did.',
                    'The fix, if the failure was silent.',
                ],
            ),
        ),
        module(
            6,
            'Check the Output Before You Trust It',
            'Reviewing automated results and AI output before they reach a customer or a record.',
            [
                lesson(
                    'Automation Repeats Mistakes Quickly',
                    'Seeing why a wrong rule must be caught early.',
                    """
## A manual mistake affects one record

An automated mistake affects every record until someone notices.

## Check the first results by hand

Compare a sample with the source.

## Set a check for the first week

Daily at first, then less often if the results stay right.

## Stop if the sample is wrong

Do not wait for a customer to find the error.
""",
                ),
                lesson(
                    'AI Output Is a Draft',
                    'Treating generated text or numbers as something a person must check.',
                    """
## Module 2 covered using AI in a business

A fluent answer can still be wrong.

## Check facts, names, prices, and promises

Those are the errors that reach a customer.

## Do not paste unchecked output into a customer message

The customer receives your words, not the tool's.

## Do not put private customer data into a tool you have not checked

Where the data goes is a security question. Ask before you paste.
""",
                ),
                lesson(
                    'Keep a Person on the Promise',
                    'Leaving customer promises, refunds, and exceptions with a person.',
                    """
## Module 3 said know when not to automate

A refund, a complaint, or a changed promise needs a person.

## The tool can prepare the draft

The person decides and sends.

## Write which decisions stay human

The list protects the customer and the business.

## Review the list when the workflow changes

A new automation can quietly take a decision it should not take.
""",
                ),
            ],
            quiz(
                6,
                'Checking the Output',
                'Four questions on sampling automated results, checking AI drafts, and keeping human decisions.',
                [
                    question(
                        'Why check automated results early?',
                        [
                            'Because automation repeats a mistake quickly',
                            'Because manual work never errs',
                            'Because customers enjoy errors',
                            'Because samples are optional',
                        ],
                        0,
                    ),
                    question(
                        'What is AI output?',
                        [
                            'A final customer message',
                            'A draft a person must check',
                            'A legal opinion',
                            'A record that needs no source',
                        ],
                        1,
                    ),
                    question(
                        'Which details need a check before a customer sees them?',
                        [
                            'Only the greeting',
                            'Facts, names, prices, and promises',
                            'Only the font',
                            'Nothing, if the text is fluent',
                        ],
                        1,
                    ),
                    question(
                        'Which decisions should stay with a person?',
                        [
                            'Every routine copy',
                            'Refunds, complaints, and changed promises',
                            'File naming',
                            'The time of a reminder',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                'Check One Automated Output',
                [
                    'The sample you checked by hand, and what you compared it with.',
                    'Any error you found, and whether you stopped the automation.',
                    'One AI draft, with facts, names, prices, and promises checked.',
                    'Where that tool stores data, if you used customer information.',
                    'The decisions that stay with a person.',
                ],
            ),
        ),
        module(
            7,
            'Stop an Automation That Creates Work',
            'Removing or repairing a workflow that adds checking, errors, or duplicate records.',
            [
                lesson(
                    'Count the Hidden Work',
                    'Measuring the time spent fixing, checking, and explaining an automation.',
                    """
## Module 3 covered maintenance

An automation that needs constant repair is not saving time.

## Write the repair time for two weeks

Include checking, correcting, and answering people the automation confused.

## Compare that time with the original manual task

If repair time is higher, the automation is costing you.

## Do not keep it because it looks modern

The test is time and errors, not appearance.
""",
                ),
                lesson(
                    'Repair, Narrow, or Stop',
                    'Choosing one response when a workflow creates work.',
                    """
## Repair if the fault is small and clear

A missing check can be added.

## Narrow if only one step fails

Automate the reliable step and keep the rest manual.

## Stop if the workflow cannot be trusted

Return to the manual task and say so.

## Tell anyone who relied on it

A silent stop creates a second mess.
""",
                ),
                lesson(
                    'Remove Duplicate Records',
                    'Cleaning the copies an automation created.',
                    """
## Find the duplicates

Same customer, same order, or same message twice.

## Decide which record is the true one

Do not leave both and hope.

## Stop the cause

Cleaning without stopping the cause repeats the mess.

## Write the clean-up

What was duplicated, what you kept, and what you changed.
""",
                ),
            ],
            quiz(
                7,
                'Stopping a Bad Automation',
                'Four questions on hidden work, repairing or stopping a workflow, and cleaning duplicates.',
                [
                    question(
                        'When is an automation costing you?',
                        [
                            'When it looks simple',
                            'When repair, checking, and explaining take more time than the manual task',
                            'When it runs at night',
                            'When it has a modern name',
                        ],
                        1,
                    ),
                    question(
                        'What can you do if only one step fails?',
                        [
                            'Add five more tools',
                            'Narrow the automation to the reliable step',
                            'Hide the failures',
                            'Delete the manual process immediately',
                        ],
                        1,
                    ),
                    question(
                        'What should you do if a workflow cannot be trusted?',
                        [
                            'Let it run',
                            'Stop it, return to the manual task, and tell anyone who relied on it',
                            'Rename it',
                            'Ignore the errors',
                        ],
                        1,
                    ),
                    question(
                        'What should you do after cleaning duplicates?',
                        [
                            'Leave the cause running',
                            'Stop the cause',
                            'Create a second copy',
                            'Delete the true record',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                'Review One Costly Automation',
                [
                    'Two weeks of repair, checking, and explaining time.',
                    'That time compared with the original manual task.',
                    'The decision: repair, narrow, or stop.',
                    'Who you told, if others relied on the workflow.',
                    'Any duplicates found, which record you kept, and the cause you stopped.',
                ],
            ),
        ),
        module(
            8,
            'The Monthly Tool Review',
            'Reviewing automations, AI use, access, and whether each tool still earns its place.',
            [
                lesson(
                    'List the Tools and the Workflows',
                    'Making a short inventory of what runs without a person.',
                    """
## Module 3 said build capability sensibly

List each tool, what it does, and who owns it.

## Mark tools nobody owns

An unowned tool is a risk.

## Mark tools that duplicate each other

Two tools doing one job create two records.

## Keep the list short enough to review

A list nobody reads is not a review.
""",
                ),
                lesson(
                    'Check Access and Failures',
                    'Seeing who can change a workflow, and what failed this month.',
                    """
## Access should match the job

A person who has left should not still be able to change a workflow.

## List the failures

What failed, who noticed, and how long it took.

## A repeated failure needs a decision

Repair, narrow, or stop.

## Do not add a new tool to hide an old failure

Fix or stop the old one first.
""",
                ),
                lesson(
                    'Keep Only What Still Saves Time',
                    'Deciding which tools stay, and writing the monthly page.',
                    """
## One page

Tools, owners, failures, and the decision for each costly workflow.

## Cancel a tool that no longer earns its cost

A unused subscription is a leak.

## Date the next review

The list goes stale when a new workflow is added.

## Keep the habits

Map first, automate one slice, check the output, and stop what creates work.
""",
                ),
            ],
            quiz(
                8,
                'The Tool Review',
                'Four questions on listing tools, checking access and failures, and keeping only what saves time.',
                [
                    question(
                        'What should the inventory include?',
                        [
                            'Only the newest tool',
                            'Each tool, what it does, and who owns it',
                            'Only paid tools',
                            'Only failures',
                        ],
                        1,
                    ),
                    question(
                        'What should happen to access when someone leaves?',
                        [
                            'Leave it in place',
                            'Remove access that the job no longer needs',
                            'Share the password more widely',
                            'Ignore it until a failure',
                        ],
                        1,
                    ),
                    question(
                        'What should you do before adding a tool to hide a failure?',
                        [
                            'Add it immediately',
                            'Fix or stop the failing workflow first',
                            'Buy two tools',
                            'Delete the failure log',
                        ],
                        1,
                    ),
                    question(
                        'When should an unused subscription be cancelled?',
                        [
                            'Never',
                            'When it no longer earns its cost',
                            'Only after a year',
                            'Only if a customer asks',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                'Run the Monthly Tool Review',
                [
                    'The inventory: tool, job, and owner.',
                    'Unowned or duplicate tools.',
                    'Access that should be removed.',
                    'Failures this month, and the decision for each costly workflow.',
                    'Any subscription you will cancel, and the date of the next review.',
                ],
            ),
        ),
    ],
    "ENT-308": [
        module(
            4,
            'Write the Task Before You Hand It Over',
            'Defining the work, the result, and the limit before a contractor or remote helper starts.',
            [
                lesson(
                    'Name the Result, Not Only the Activity',
                    'Writing what done looks like.',
                    """
## Module 1 said know when to bring somebody in

Hand over a result: what will exist, by when, and how you will know it is done.

## An activity with no result drifts

Help with marketing is not a task. Three posts by Friday, in the agreed voice, is a task.

## Write what is out of scope

The helper should not have to guess the edge.

## Agree the result before the work starts

A changed result needs a new agreement.
""",
                ),
                lesson(
                    'Give the Access the Task Needs',
                    'Opening only the tools and files required for the work.',
                    """
## Access is not trust theatre

Give the minimum access that lets the work happen.

## Do not share a personal password

Use the tool's own access, so it can be removed later.

## List the files they may use

A helper who can see every customer record has more than the task needs.

## Write the access down

When the work ends, the list tells you what to remove.
""",
                ),
                lesson(
                    'Agree How Questions Will Be Asked',
                    'Setting the channel and the response time before the first question.',
                    """
## Module 3 covered communication

One channel for the work. Scattered messages lose decisions.

## Say when you will answer

A helper blocked for two days cannot keep the date.

## Decisions go in writing

A call can discuss. The decision is written afterwards.

## Do not manage by constant presence

The result and the check-in are the management. Watching every hour is not.
""",
                ),
            ],
            quiz(
                4,
                'Handing Over a Task',
                'Four questions on defining a result, limiting access, and agreeing how questions are asked.',
                [
                    question(
                        'What should be handed over?',
                        [
                            'A vague activity',
                            'A result, a date, and how you will know it is done',
                            'Every password',
                            'An open-ended favour',
                        ],
                        1,
                    ),
                    question(
                        'How much access should a helper receive?',
                        [
                            'Every tool the business uses',
                            'The minimum access the task needs',
                            'A shared personal password',
                            'Access with no list',
                        ],
                        1,
                    ),
                    question(
                        'Where should a decision be kept?',
                        [
                            'Only in a call',
                            'In writing, after the discussion',
                            'In memory',
                            'In an unsent draft',
                        ],
                        1,
                    ),
                    question(
                        'What is not remote management?',
                        [
                            'A clear result and a check-in',
                            'Watching every hour',
                            'A written decision',
                            'A named channel',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                'Hand Over One Task',
                [
                    'The result, the date, and how you will know it is done.',
                    'What is out of scope.',
                    'The access you gave, and the access you did not give.',
                    'The channel and the response time.',
                    'The written decision from the first question.',
                ],
            ),
        ),
        module(
            5,
            'One Place for the Work',
            'Keeping tasks, files, and decisions in one place the helper can find.',
            [
                lesson(
                    'Choose the Place and Use It',
                    'Naming where the current work lives.',
                    """
## Module 2 said write the procedure

The procedure should say where the current file lives.

## One place for current work

If files live in chat, email, and three folders, the helper will use the wrong one.

## Name the current version

Date or version in the file name.

## Old versions stay, clearly marked

Do not delete history. Do mark what is current.
""",
                ),
                lesson(
                    'Put Decisions Next to the Work',
                    'Recording why a choice was made, beside the task.',
                    """
## A decision in a chat scroll is lost

Write the decision, the date, and who made it.

## Link it to the task

The helper should not search a month of messages.

## If the decision changes, write the new one

Do not leave two live decisions.

## Keep customer promises in the same place

A promise made in chat should be copied to the work record.
""",
                ),
                lesson(
                    'Hand Over With the Place, Not With a Tour',
                    'Letting the written place carry the handover.',
                    """
## Module 2 covered handing over

The helper should be able to start from the written place.

## Walk through it once

Then let them use the written place, and fix what the writing missed.

## If they cannot find it, the place is not finished

Fix the place. Do not become the search engine.

## Review the place after the first week

Remove what nobody uses. Add what they had to ask.
""",
                ),
            ],
            quiz(
                5,
                'One Place for the Work',
                'Four questions on keeping files, decisions, and handovers in one place.',
                [
                    question(
                        'Where should current work live?',
                        [
                            'In chat, email, and several folders',
                            'In one named place, with the current version marked',
                            'Only on one laptop',
                            'In memory',
                        ],
                        1,
                    ),
                    question(
                        'What should happen to an old version?',
                        [
                            'Delete it immediately',
                            'Keep it, clearly marked as not current',
                            'Leave it unmarked beside the new one',
                            'Send it as the current file',
                        ],
                        1,
                    ),
                    question(
                        'Where should a decision be recorded?',
                        [
                            'Only in a chat scroll',
                            'Next to the work, with the date and who made it',
                            'In a private notebook',
                            'Nowhere, if the call went well',
                        ],
                        1,
                    ),
                    question(
                        'What should you do if the helper cannot find the work?',
                        [
                            'Become their search engine',
                            'Fix the written place',
                            'Move everything to chat',
                            'Start a second folder with no name',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                'Put One Piece of Work in One Place',
                [
                    'The place where current work lives, and how the current version is marked.',
                    'One decision recorded next to the task.',
                    'Any customer promise copied from chat into the work record.',
                    'What the helper could not find, and how you fixed the place.',
                    'The review after the first week.',
                ],
            ),
        ),
        module(
            6,
            'A Check-in That Is Not Surveillance',
            'Reviewing progress without watching every hour.',
            [
                lesson(
                    'Agree What Will Be Shown',
                    'Naming the result, the blocker, and the next step the check-in will cover.',
                    """
## A check-in is not a presence test

Ask what was finished, what is blocked, and what happens next.

## Do not ask for a diary of every hour

Hours can matter for pay. They are not the same as progress.

## Use the same three questions each time

A stable check-in is easier to prepare and easier to read.

## Keep it short

A long meeting that repeats the written update is waste.
""",
                ),
                lesson(
                    "Look at the Work, Not at the Person's Online Status",
                    'Judging the agreed result.',
                    """
## Online is not the same as done

The result is the evidence.

## If the result is late, ask what blocked it

The cause may be access, a missing decision, or the work itself.

## Do not punish a clear blocker you failed to remove

If they asked and you did not answer, that is your delay.

## Write the outcome of the check-in

Next date, next result, and any decision.
""",
                ),
                lesson(
                    'Keep Time Zones Honest',
                    "Setting check-in times that do not quietly demand someone's night.",
                    """
## Module 3 covered working across borders

Write the time in both zones if you work across zones.

## Rotate a difficult hour if the work allows

A standing meeting at someone's midnight is a cost.

## Use written updates when a live meeting is unfair

Not every check-in needs a call.

## Say the expected response window

Across zones, same-hour replies may be impossible. Say what is expected.
""",
                ),
            ],
            quiz(
                6,
                'A Fair Check-in',
                'Four questions on reviewing results, avoiding surveillance, and respecting time zones.',
                [
                    question(
                        'What should a check-in ask?',
                        [
                            'Whether the person looked busy',
                            'What was finished, what is blocked, and what happens next',
                            'For a diary of every hour',
                            'Nothing, if they are online',
                        ],
                        1,
                    ),
                    question(
                        'What is the evidence of progress?',
                        [
                            'Online status',
                            'The agreed result',
                            'The length of the meeting',
                            'The number of messages',
                        ],
                        1,
                    ),
                    question(
                        'What should you do if a blocker was asked and not answered?',
                        [
                            'Blame the helper',
                            'Treat the unanswered blocker as your delay',
                            'Add more surveillance',
                            'Cancel the result',
                        ],
                        1,
                    ),
                    question(
                        'How should a cross-zone check-in be set?',
                        [
                            'Always at your morning, whatever their night',
                            'With both time zones written, and a written update when a live call is unfair',
                            'Without a response window',
                            'Only by surprise calls',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                'Run One Fair Check-in',
                [
                    'The three questions you used: finished, blocked, and next.',
                    'The result you looked at.',
                    'Any blocker, and whose delay it was.',
                    'The written outcome: next date, next result, and any decision.',
                    'The time zones and the response window, if you work across zones.',
                ],
            ),
        ),
        module(
            7,
            'Access Ends When the Work Ends',
            'Removing access, collecting files, and closing a remote engagement cleanly.',
            [
                lesson(
                    'Know What They Can Still Open',
                    'Using the access list when the work ends.',
                    """
## Module 4 asked you to write the access down

Open that list on the last day.

## Remove access the same day

A finished engagement with live access is an open door.

## Change any shared secret they knew

If a password was shared despite the rule, change it.

## Confirm the removal

Try the old access, or check the tool's user list.
""",
                ),
                lesson(
                    'Collect the Files and the Decisions',
                    'Making sure the business holds the work, not only the helper.',
                    """
## The current files should already be in the shared place

If they are not, collect them before access ends.

## Ask for unfinished notes

A half-done task needs the notes, or the next person starts again.

## Save the decisions

The work record should not leave with the helper.

## Thank them and close the channel

A clean ending makes a later return possible.
""",
                ),
                lesson(
                    'Write What the Next Person Needs',
                    'Leaving a short handover if the work continues.',
                    """
## What is done, what is open, and where it lives

Three headings are enough.

## Name the next owner

Open work with no owner stops.

## Include the customer promises still outstanding

A promise does not end because the helper left.

## Keep the handover with the work

The next person should not need your memory.
""",
                ),
            ],
            quiz(
                7,
                'Ending Access',
                'Four questions on removing access, collecting files, and handing over unfinished work.',
                [
                    question(
                        'When should access be removed?',
                        [
                            'Whenever you remember',
                            'On the day the work ends',
                            'After a month',
                            'Only if there was a dispute',
                        ],
                        1,
                    ),
                    question(
                        'What should happen to a shared password they knew?',
                        [
                            'Leave it',
                            'Change it',
                            'Send it to the next helper unchanged',
                            'Post it in the channel',
                        ],
                        1,
                    ),
                    question(
                        'Where should the business hold the work?',
                        [
                            "Only on the helper's laptop",
                            'In the shared place the business can open',
                            'In a deleted chat',
                            'In memory',
                        ],
                        1,
                    ),
                    question(
                        'What should a handover name?',
                        [
                            'Only a thank-you',
                            'What is done, what is open, where it lives, and the next owner',
                            "The helper's private notes only",
                            'Nothing, if the work continues',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                'Close One Engagement',
                [
                    'The access list, and the date each access was removed.',
                    'Any shared secret that was changed.',
                    'Files and unfinished notes collected into the shared place.',
                    'The handover: done, open, location, next owner, and outstanding promises.',
                    'The confirmation that old access no longer works.',
                ],
            ),
        ),
        module(
            8,
            'The Remote Week Review',
            'Reviewing results, blockers, access, and whether the remote work is sustainable.',
            [
                lesson(
                    'Review the Results Against the Handover',
                    'Checking whether the agreed results arrived.',
                    """
## Module 3 said build a working team

Once a week, compare agreed results with what arrived.

## Write late results and the cause

Access, decision, scope, or the work itself.

## Do not average away a missed promise

A missed customer promise needs its own line.

## Choose one improvement

A clearer result, a faster answer, or a better place for the work.
""",
                ),
                lesson(
                    'Review the Load on You',
                    'Checking whether managing the remote work still fits your week.',
                    """
## Count the hours spent answering and checking

If management takes the hours the helper was meant to free, the handover is unfinished.

## Look for repeated questions

A repeated question means the written place is missing something.

## Fix the writing before you add meetings

Another meeting is not the first repair.

## Keep one block for decisions

Decisions scattered through the day break the week.
""",
                ),
                lesson(
                    'Keep the Week on One Page',
                    'Leaving a short record for the next week.',
                    """
## Results, blockers, access changes, and one improvement

That is the page.

## Date it

Next week starts from it.

## If contractor status or cross-border rules are unclear, ask

This course does not decide employment status or local rules.

## Keep the habits

Write the result, keep one place, check the work, and end access when the work ends.
""",
                ),
            ],
            quiz(
                8,
                'The Remote Week',
                'Four questions on reviewing results, management load, and keeping the weekly page.',
                [
                    question(
                        'What should the weekly review compare?',
                        [
                            'Online status with hours',
                            'Agreed results with what arrived',
                            'Only friendly messages',
                            'Only your own tasks',
                        ],
                        1,
                    ),
                    question(
                        'What does a repeated question usually mean?',
                        [
                            'The helper is careless',
                            'The written place is missing something',
                            'More meetings are required first',
                            'Access should be widened',
                        ],
                        1,
                    ),
                    question(
                        'What should you fix before adding meetings?',
                        [
                            'The logo',
                            'The written place',
                            'The time zone labels only',
                            'Nothing',
                        ],
                        1,
                    ),
                    question(
                        'What does this course not decide?',
                        [
                            'Whether a result arrived',
                            'Contractor status or cross-border rules that need advice',
                            'Whether access was removed',
                            'Whether a blocker was answered',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                'Run the Remote Week Review',
                [
                    'Agreed results compared with what arrived, with the cause of any miss.',
                    'Hours spent answering and checking.',
                    'Repeated questions, and the writing you fixed.',
                    'The one improvement for next week.',
                    'Any status or cross-border question you will take to a professional.',
                ],
            ),
        ),
    ],
    "ENT-309": [
        module(
            4,
            'The First Week After the Sale',
            'Making the first week after payment clear, so the customer can start.',
            [
                lesson(
                    'Say What Happens Next',
                    'Telling the customer the next step on the day they pay.',
                    """
## Module 1 covered onboarding

The first message should say what they bought, what happens next, and where to ask.

## Do not make them search

Links, dates, and the first action belong in that message.

## Send it the same day

A silent first day feels like a mistake.

## Keep the promise the same as the sale

The first message must not add a limit the customer did not see.
""",
                ),
                lesson(
                    'Make the First Use Easy',
                    'Removing the first obstacle a new customer meets.',
                    """
## Watch one real first use

Where did they stop? That stop is the work.

## Fix the stop before you add features

A clearer first step beats a new extra.

## Offer a human path

If they cannot start, they need a way to ask.

## Write the fix into the onboarding

The next customer should not meet the same stop.
""",
                ),
                lesson(
                    'Check In Before the First Week Ends',
                    'Asking whether the customer could start, and acting on the answer.',
                    """
## One short question

Were you able to start? If not, what stopped you?

## Reply to every answer

A question with no reply teaches the customer not to answer.

## Record the stops

The same stop from three customers is a process problem.

## Do not use the check-in only to sell more

The first week is for the promise they already bought.
""",
                ),
            ],
            quiz(
                4,
                'The First Week',
                'Four questions on the first message, the first use, and the first-week check-in.',
                [
                    question(
                        'What should the first message say?',
                        [
                            'Only a thank-you',
                            'What they bought, what happens next, and where to ask',
                            'A new limit not shown at the sale',
                            'Nothing until they ask',
                        ],
                        1,
                    ),
                    question(
                        'What should you fix first?',
                        [
                            'A new feature',
                            'The place a real customer stopped',
                            'The logo',
                            'The price, without watching',
                        ],
                        1,
                    ),
                    question(
                        'What should you do with a check-in answer?',
                        [
                            'Ignore it',
                            'Reply, and record the stop',
                            'Use it only to sell more',
                            'Delete it',
                        ],
                        1,
                    ),
                    question(
                        'When should the first message go?',
                        [
                            'Next week',
                            'The same day they pay',
                            'Only if they complain',
                            'After the refund window',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                'Run One First Week',
                [
                    'The first message: what they bought, what happens next, and where to ask.',
                    'One real first use, and where the customer stopped.',
                    'The fix you made.',
                    'The first-week question, the answers, and your replies.',
                    'Any stop that appeared more than once.',
                ],
            ),
        ),
        module(
            5,
            'A Problem With an Owner',
            'Giving every customer problem a named owner and a next update.',
            [
                lesson(
                    "Write the Problem in the Customer's Words",
                    'Recording what happened before explaining it away.',
                    """
## Module 2 covered handling a problem

Write what the customer said, the date, and the order or account.

## Do not rewrite the problem into a smaller one

A smaller story makes a smaller response.

## Separate fact from guess

What you know, and what you still need to check.

## Give the problem an owner

A problem with no owner waits.
""",
                ),
                lesson(
                    'Promise the Next Update',
                    'Telling the customer when they will hear from you again.',
                    """
## A next update is not always a finished fix

If you need time, say when you will update them.

## Keep the update time

A missed update is a second problem.

## Say what you have done so far

Progress is part of the update, even if the fix is unfinished.

## Do not disappear while you investigate

Silence is read as neglect.
""",
                ),
                lesson(
                    'Close the Problem Only When It Is Closed',
                    'Checking that the customer can use what they bought.',
                    """
## Fixed means the customer can continue

Your internal note is not the test.

## Ask if it is resolved

A short question prevents a quiet leftover.

## If it is not resolved, it stays open

Do not close it to tidy a list.

## Write the cause

The cause is what stops the next repeat.
""",
                ),
            ],
            quiz(
                5,
                'Owning a Problem',
                'Four questions on recording a problem, promising an update, and closing it properly.',
                [
                    question(
                        'What should the record use?',
                        [
                            'Your softer version',
                            "The customer's words, the date, and the order or account",
                            'Only your guess',
                            'No owner',
                        ],
                        1,
                    ),
                    question(
                        'What should you promise if the fix needs time?',
                        [
                            'Nothing until it is finished',
                            'When you will update them',
                            'A refund you have not decided',
                            'Silence',
                        ],
                        1,
                    ),
                    question(
                        'When is a problem closed?',
                        [
                            'When your internal note says so',
                            'When the customer can continue, and you have asked',
                            'When the list looks tidy',
                            'When a week has passed',
                        ],
                        1,
                    ),
                    question(
                        'Why write the cause?',
                        [
                            'To blame the customer',
                            'To stop the next repeat',
                            'To lengthen the record',
                            'To avoid an update',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                'Own One Customer Problem',
                [
                    "The problem in the customer's words, with date, order or account, and owner.",
                    'What you know, and what you still need to check.',
                    'The next update you promised, and whether you kept it.',
                    "The customer's answer on whether it is resolved.",
                    'The cause, and the change that should stop a repeat.',
                ],
            ),
        ),
        module(
            6,
            'A Refund Rule You Can Follow',
            'Writing a refund rule, checking the rights that apply, and following the rule.',
            [
                lesson(
                    'Write the Rule in Plain Words',
                    'Saying when a refund is given, how to ask, and how long it takes.',
                    """
## Module 2 covered refunds and consumer rights

The rule should say when a refund is available, how the customer asks, and when the money returns.

## Use the same rule on the page and in the reply

A hidden exception is a second rule.

## Do not promise a right you have not checked

Consumer rights differ by place. Check the rules that apply where you sell.

## If you are unsure, ask before you publish the rule

A wrong public rule is worse than a short delay to check.
""",
                ),
                lesson(
                    'Follow the Rule When Someone Asks',
                    'Applying the written rule without inventing a new one in the moment.',
                    """
## Read the rule before you reply

Memory is not the rule.

## If the rule gives the refund, give it

Do not add a new obstacle because the request is inconvenient.

## If the rule does not give it, say why and point to the rule

A no needs the written reason.

## Record the decision

Date, request, rule applied, and result.
""",
                ),
                lesson(
                    'Fix the Cause of Repeated Refunds',
                    'Using refund records to find the promise that failed.',
                    """
## Count refunds by reason

Late delivery, wrong item, and could not start are different problems.

## A repeated reason is an operations problem

ENT-306 and the first-week work may be the repair.

## Do not tighten the rule to hide a failed promise

A harsher rule does not repair the cause.

## Review the rule only after the cause is checked

Change the rule if it is unclear, not to avoid a fair request.
""",
                ),
            ],
            quiz(
                6,
                'The Refund Rule',
                'Four questions on writing a refund rule, following it, and fixing repeated causes.',
                [
                    question(
                        'What should the rule say?',
                        [
                            'Only that refunds are considered',
                            'When a refund is given, how to ask, and how long it takes',
                            'A different rule in each reply',
                            'That rights never apply',
                        ],
                        1,
                    ),
                    question(
                        'What should you do before relying on a public rule?',
                        [
                            "Copy another country's rule",
                            'Check the consumer rights that apply where you sell',
                            'Publish first and check later',
                            'Ask the customer to waive every right',
                        ],
                        1,
                    ),
                    question(
                        'What should you do if the written rule gives the refund?',
                        [
                            'Invent a new obstacle',
                            'Give the refund and record the decision',
                            'Ignore the request',
                            'Change the rule that day',
                        ],
                        1,
                    ),
                    question(
                        'What should you do with a repeated refund reason?',
                        [
                            'Tighten the rule to hide it',
                            'Find and fix the failed promise',
                            'Delete the records',
                            'Stop reading requests',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                'Write and Follow the Refund Rule',
                [
                    'The plain rule: when, how to ask, and how long.',
                    'Where you checked the consumer rights that apply.',
                    'One request, the rule you applied, and the result.',
                    'Refunds counted by reason.',
                    'The cause you will fix, rather than hiding it with a harsher rule.',
                ],
            ),
        ),
        module(
            7,
            'Ask Before They Leave',
            'Asking customers what is working, and acting before silence becomes a departure.',
            [
                lesson(
                    'Ask a Question You Can Act On',
                    'Choosing a short question whose answer can change the work.',
                    """
## Module 3 said ask and listen

Ask what nearly stopped them, or what they still cannot do.

## Do not ask a question you will ignore

An ignored survey teaches customers that asking is useless.

## Ask at a moment you can still help

After the first week, and after a problem, are useful moments.

## Keep the question short

One question gets more honest answers than a long form.
""",
                ),
                lesson(
                    'Notice a Customer Who Has Gone Quiet',
                    'Seeing silence as a signal, not as satisfaction.',
                    """
## Module 1 said stay in contact

A customer who stopped using what they bought may be stuck.

## Write who has gone quiet

Use the record, not a feeling.

## Send one useful note

Ask if something stopped them. Do not open with a new sale.

## If they do not answer, leave the door open

One useful note, then stop. Repeated chasing is not care.
""",
                ),
                lesson(
                    'Act on the Same Complaint Twice',
                    'Treating a repeated complaint as a process to change.',
                    """
## Write complaints in one list

Date, complaint, and what you changed.

## The second identical complaint is a process failure

The first repair did not hold.

## Change the process, not only the reply

A kinder reply with the same process produces the third complaint.

## Tell the customers who were affected, if the fix changes their result

A quiet fix they never hear about does not restore trust.
""",
                ),
            ],
            quiz(
                7,
                'Asking Before They Leave',
                'Four questions on useful questions, quiet customers, and repeated complaints.',
                [
                    question(
                        'What makes a question useful?',
                        [
                            'It is long',
                            'The answer can change the work',
                            'It cannot be acted on',
                            'It is sent and ignored',
                        ],
                        1,
                    ),
                    question(
                        'What can silence mean?',
                        [
                            'Always satisfaction',
                            'The customer may be stuck',
                            'That no record is needed',
                            'That a new sale should come first',
                        ],
                        1,
                    ),
                    question(
                        'How many useful notes should you send to a quiet customer?',
                        [
                            'As many as it takes',
                            'One useful note, then leave the door open',
                            'None',
                            'A daily chase',
                        ],
                        1,
                    ),
                    question(
                        'What should the second identical complaint change?',
                        [
                            'Only the tone of the reply',
                            'The process that produced it',
                            'Nothing',
                            "The customer's record only",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                'Ask and Act',
                [
                    'The question you asked, and the answers.',
                    'The change the answers caused.',
                    'Customers who went quiet, and the one useful note you sent.',
                    'The complaint list, with any complaint that appeared twice.',
                    'The process change, and who you told.',
                ],
            ),
        ),
        module(
            8,
            'The Monthly Customer Review',
            'Reviewing onboarding, problems, refunds, and repeated complaints once a month.',
            [
                lesson(
                    "Count the Month's Customer Facts",
                    'Writing first-week stops, open problems, refunds, and repeated complaints.',
                    """
## Module 3 said make it systematic

Four counts: customers who could not start, problems still open, refunds, and complaints that repeated.

## Use the records

Do not count from memory.

## Mark the oldest open problem

Age matters. An old problem is a promise still unmet.

## Keep the counts on one page

Next month needs the comparison.
""",
                ),
                lesson(
                    'Choose One Repair',
                    'Fixing the cause that affected the most customers.',
                    """
## Repair the largest repeated cause

One repair beats five intentions.

## Assign an owner and a date

A repair with no owner stays a count.

## Check the repair next month

The count should move. If it does not, the repair was the wrong one.

## Do not launch a new promise while the old one is failing

Fix the current promise first.
""",
                ),
                lesson(
                    'Keep Service as a Habit',
                    'Leaving the review dated, and knowing when a rights question needs advice.',
                    """
## Date the page

The habit is the monthly look.

## If a refund or rights question is unclear, ask

This course does not decide consumer law.

## Keep the first-week message and the problem owner

Those two habits prevent many later repairs.

## Service is the strategy Module 3 named

A customer who can start, and who is answered, is the work.
""",
                ),
            ],
            quiz(
                8,
                'The Customer Review',
                'Four questions on monthly counts, one repair, and knowing when to ask about rights.',
                [
                    question(
                        'Which counts belong on the monthly page?',
                        [
                            'Only sales',
                            'First-week stops, open problems, refunds, and repeated complaints',
                            'Only compliments',
                            'Only refunds',
                        ],
                        1,
                    ),
                    question(
                        'How many repairs should the review choose?',
                        [
                            'Five intentions',
                            'One repair, with an owner and a date',
                            'None',
                            'A new promise instead of a repair',
                        ],
                        1,
                    ),
                    question(
                        'What should next month check?',
                        [
                            'Whether the count moved',
                            'Whether the page was filed',
                            'Whether a new slogan was written',
                            'Whether complaints were deleted',
                        ],
                        0,
                    ),
                    question(
                        'What does this course not decide?',
                        [
                            'Whether a problem has an owner',
                            'A consumer-rights question that needs advice',
                            'Whether a first-week message was sent',
                            'Whether a complaint repeated',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                'Run the Monthly Customer Review',
                [
                    'The four counts, taken from the records.',
                    'The oldest open problem.',
                    'The one repair, with owner and date.',
                    'Any rights question you will take to a professional.',
                    'The dated page for next month.',
                ],
            ),
        ),
    ],
    "ENT-310": [
        module(
            4,
            'Count What Is Actually There',
            'Counting stock against the record, and correcting the record when they differ.',
            [
                lesson(
                    'Count on a Set Day',
                    'Choosing a regular count, not a count only when something is missing.',
                    """
## Module 1 said know what you have

A record that is never counted drifts.

## Count the items that sell or cost the most first

A full count can follow. The valuable items should not wait.

## Write the count beside the record

The difference is the fact.

## Do not change the record before you understand the difference

A forced match hides theft, damage, or a missed sale.
""",
                ),
                lesson(
                    'Find Why the Count Differed',
                    'Looking for the cause of a difference before adjusting the number.',
                    """
## Common causes

A sale not recorded, a delivery not recorded, damage, or a miscount.

## Recount once

A second count checks the first.

## Write the cause if you find it

The cause decides the repair.

## If you cannot find the cause, say so

An unexplained difference stays marked.
""",
                ),
                lesson(
                    'Correct the Record and the Habit',
                    'Updating the record after the cause is known, and fixing the step that failed.',
                    """
## Correct with a note

Date, old figure, new figure, and cause.

## Fix the step

If sales are missed, the sale record is the repair.

## Do not treat every difference as a crisis

A small explained difference is a correction. A repeated unexplained difference is a problem.

## Keep the count sheet

Next count starts from it.
""",
                ),
            ],
            quiz(
                4,
                'Counting Stock',
                'Four questions on counting stock, finding a difference, and correcting the record.',
                [
                    question(
                        'Why count on a set day?',
                        [
                            'Because a record that is never counted drifts',
                            'Because counts replace sales',
                            'Because records cannot be wrong',
                            'Because suppliers require a speech',
                        ],
                        0,
                    ),
                    question(
                        'What should you do before changing the record?',
                        [
                            'Force the numbers to match',
                            'Understand the difference',
                            'Delete the count',
                            'Ignore valuable items',
                        ],
                        1,
                    ),
                    question(
                        'What should a correction note include?',
                        [
                            'Only the new figure',
                            'Date, old figure, new figure, and cause',
                            'A guess',
                            'No date',
                        ],
                        1,
                    ),
                    question(
                        'What is a repeated unexplained difference?',
                        [
                            'A small correction',
                            'A problem to investigate',
                            'Proof the count is unnecessary',
                            'A reason to stop selling',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                'Count One Set of Stock',
                [
                    'The count day, and the items you counted.',
                    'The record figure beside the counted figure.',
                    'The recount, and the cause of any difference.',
                    'The correction note.',
                    'The step you will fix so the difference does not repeat.',
                ],
            ),
        ),
        module(
            5,
            'Reorder Before You Run Out',
            'Setting a reorder point from lead time and recent sales.',
            [
                lesson(
                    'Write the Lead Time You Actually See',
                    'Using the real time from order to usable stock.',
                    """
## Module 2 covered lead time

Use the time from recent orders, not the supplier's best promise.

## Include the time to check and shelve

Stock that has arrived but cannot be sold is not yet stock.

## If lead time varies, use the slower recent time

A reorder point built on the best day runs out.

## Update the lead time when it changes

An old lead time makes an old reorder point.
""",
                ),
                lesson(
                    'Set the Reorder Point',
                    'Choosing the stock level that triggers the next order.',
                    """
## Start from sales during the lead time

How many you sell while you wait, plus a small buffer if delays are common.

## Write the number

A reorder point in someone's head is not a reorder point.

## Check it against cash

ENT-304's cash page matters. A reorder you cannot pay for is not a plan.

## Do not reorder a variant that does not sell

The next module covers that.
""",
                ),
                lesson(
                    'Place the Order When the Point Is Reached',
                    'Acting on the reorder point instead of waiting for an empty shelf.',
                    """
## The point is a trigger

When stock reaches it, order.

## Record the order

Date, quantity, supplier, and expected arrival.

## If you delay the order, write why

A delayed order needs a new customer promise if stock will run out.

## Review the point after a stock-out

A stock-out means the point or the lead time was wrong.
""",
                ),
            ],
            quiz(
                5,
                'The Reorder Point',
                'Four questions on lead time, setting a reorder point, and ordering when it is reached.',
                [
                    question(
                        'Which lead time should you use?',
                        [
                            "The supplier's best promise",
                            'The slower recent real time, including checking and shelving',
                            'Zero',
                            'A guess',
                        ],
                        1,
                    ),
                    question(
                        'What should a reorder point be based on?',
                        [
                            'Hope',
                            'Sales during the lead time, plus a buffer if delays are common',
                            'The largest order the supplier offers',
                            "Last year's unused stock",
                        ],
                        1,
                    ),
                    question(
                        'When should you order?',
                        [
                            'When the shelf is empty',
                            'When stock reaches the reorder point',
                            'Only at year end',
                            'When a customer complains',
                        ],
                        1,
                    ),
                    question(
                        'What does a stock-out tell you?',
                        [
                            'That reorder points are useless',
                            'That the point or the lead time was wrong',
                            'That counts should stop',
                            'That price is the only problem',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                'Set One Reorder Point',
                [
                    'The real lead time from recent orders, including time to make stock usable.',
                    'Sales during that lead time, and any buffer.',
                    'The reorder point, checked against cash.',
                    'The order placed when the point was reached, or the reason it was delayed.',
                    'The review after any stock-out.',
                ],
            ),
        ),
        module(
            6,
            'Variants That Do Not Sell',
            'Seeing which variants tie up cash, and deciding whether to keep them.',
            [
                lesson(
                    'List Variants by Sales, Not by Hope',
                    'Ranking variants by what actually sold.',
                    """
## Module 2 covered range and variants

A wide range feels like choice. It can also be cash sitting still.

## For each variant, write stock, recent sales, and age

Three facts are enough to start.

## Mark variants with stock and no recent sales

Those are the candidates.

## Do not keep a variant only because it completes a set

A set that does not sell is still cash.
""",
                ),
                lesson(
                    'Decide Keep, Reduce, or Stop',
                    'Choosing what to do with a slow variant.',
                    """
## Keep if recent sales support the stock

Write the reason.

## Reduce the next order if sales are thin

A smaller order is a decision.

## Stop if the variant does not earn its place

Stopping is a decision, not a failure.

## Do not replace a stopped variant with three new ones

That recreates the problem.
""",
                ),
                lesson(
                    'Tell the Truth on the Page',
                    'Removing or marking variants the customer cannot actually buy.',
                    """
## A variant with no stock should not look available

The page is a promise.

## If you stop a variant, remove it

A stopped variant left on the page creates questions and false orders.

## If a variant is special order, say the time

Special order is not the same as in stock.

## Review the page after the decision

The decision is unfinished until the page matches.
""",
                ),
            ],
            quiz(
                6,
                'Slow Variants',
                'Four questions on ranking variants, deciding what to keep, and matching the page to the decision.',
                [
                    question(
                        'Which facts start the review?',
                        [
                            'Only the colour name',
                            'Stock, recent sales, and age',
                            'Only hope',
                            "Only the supplier's suggestion",
                        ],
                        1,
                    ),
                    question(
                        'What should you do with a variant that does not earn its place?',
                        [
                            'Order more to complete the set',
                            'Stop it',
                            'Hide the stock figure',
                            'Add three similar variants',
                        ],
                        1,
                    ),
                    question(
                        'What should the page show for a variant with no stock?',
                        [
                            'Available',
                            'Not available, or the special-order time',
                            'A false date',
                            'Nothing at all, while still taking payment',
                        ],
                        1,
                    ),
                    question(
                        'When is the decision finished?',
                        [
                            'When you think it',
                            'When the page matches the decision',
                            'When you add new variants',
                            'When the old stock is ignored',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                'Review the Slow Variants',
                [
                    'Each variant with stock, recent sales, and age.',
                    'The keep, reduce, or stop decision, with the reason.',
                    'The next order quantity for any reduced variant.',
                    'The page after the decision.',
                    'Any variant you did not replace with new slow variants.',
                ],
            ),
        ),
        module(
            7,
            'Clear Dead Stock on Purpose',
            'Clearing stock that does not sell, without pretending it is still an asset at full value.',
            [
                lesson(
                    'Name the Dead Stock',
                    'Listing stock that has not sold in the period you set.',
                    """
## Module 3 covered identifying and clearing

Write the period first. Stock older than that period is a candidate.

## List quantity and cash tied up

The cash figure is why the list matters.

## Separate damaged stock from slow stock

They may need different actions.

## Do not leave dead stock off the list because it is embarrassing

Unlisted stock still ties up cash.
""",
                ),
                lesson(
                    'Choose a Clearance That Tells the Truth',
                    'Selling, bundling, returning, or writing off, and recording the result.',
                    """
## A lower price is allowed if the page says so

Do not hide the reason if the customer needs it, such as damage.

## A bundle should not trap a good product behind a dead one without saying so

The customer should know what they are buying.

## A return to the supplier depends on the agreement

Check the agreement before you assume a return.

## A write-off is a record, not a disappearance

Write the quantity and the date.
""",
                ),
                lesson(
                    'Stop Buying the Same Dead Stock',
                    'Changing the next order so the clearance is not repeated.',
                    """
## Clearance without a buying change is a loop

Reduce or stop the next order.

## Tell whoever reorders

The decision must reach the person who places orders.

## Watch the next period

If the same item returns to the dead list, the buying rule failed.

## Keep the clearance record

Cash recovered, cash written off, and the buying change.
""",
                ),
            ],
            quiz(
                7,
                'Clearing Dead Stock',
                'Four questions on naming dead stock, clearing it honestly, and changing the next order.',
                [
                    question(
                        'What should the dead-stock list include?',
                        [
                            'Only cheap items',
                            'Quantity and cash tied up, including embarrassing stock',
                            'Only damaged items',
                            'Only items with no record',
                        ],
                        1,
                    ),
                    question(
                        'What should a clearance tell the customer?',
                        [
                            'Nothing',
                            'The truth, including damage if that is the reason',
                            'That old stock is new',
                            'A hidden bundle',
                        ],
                        1,
                    ),
                    question(
                        'What is a write-off?',
                        [
                            'A disappearance',
                            'A record of quantity and date',
                            'A reason to stop counting',
                            'A sale at full price',
                        ],
                        1,
                    ),
                    question(
                        'What must change after a clearance?',
                        [
                            'Nothing',
                            'The next order, so the same dead stock is not bought again',
                            'Only the page colour',
                            'The count day',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                'Clear One Set of Dead Stock',
                [
                    'The period you used, and the dead-stock list with quantity and cash.',
                    'Damaged stock separated from slow stock.',
                    'The clearance action, and the truth the customer was told.',
                    'Cash recovered and cash written off.',
                    'The buying change for the next order.',
                ],
            ),
        ),
        module(
            8,
            'The Monthly Stock Review',
            'Reviewing counts, reorder points, slow variants, and dead stock once a month.',
            [
                lesson(
                    'Put the Stock Facts on One Page',
                    'Counts, stock-outs, slow variants, and cash tied up.',
                    """
## Module 3 said measure and improve

The page holds the latest count differences, stock-outs, slow variants, and dead-stock cash.

## Compare with last month

A rising dead-stock figure is the warning.

## Mark any unexplained count difference

It stays visible until it is explained.

## Use the page before the next order

Ordering without the page repeats last month.
""",
                ),
                lesson(
                    'Choose One Stock Decision',
                    'Making one change: a reorder point, a stopped variant, or a clearance.',
                    """
## One decision is enough

Write it, with the reason from the page.

## Check cash before you order

Stock is cash. The order should fit the cash page.

## Update the customer page if the decision changes what can be bought

The review is unfinished until the promise matches.

## Date the next review

The habit is monthly.
""",
                ),
                lesson(
                    'Grow Without Drowning in Stock',
                    'Keeping growth from becoming a pile of unsold goods.',
                    """
## Module 3 named this risk

More sales can justify more stock. They do not justify uncounted stock.

## Add stock where sales support it

Do not add stock because growth feels exciting.

## Keep the count, the reorder point, and the dead-stock list

Those three stop growth from hiding cash.

## This course does not replace advice on tax or accounts

If stock figures will be used in a filing, ask a qualified adviser.
""",
                ),
            ],
            quiz(
                8,
                'The Stock Review',
                'Four questions on the monthly page, one decision, and growing without drowning in stock.',
                [
                    question(
                        'What belongs on the monthly page?',
                        [
                            'Only new orders',
                            'Count differences, stock-outs, slow variants, and dead-stock cash',
                            'Only the best seller',
                            'Only supplier names',
                        ],
                        1,
                    ),
                    question(
                        'When should the page be read?',
                        [
                            'After the next order',
                            'Before the next order',
                            'Once a year',
                            'Only after a stock-out',
                        ],
                        1,
                    ),
                    question(
                        'What should growth not justify?',
                        [
                            'Stock supported by sales',
                            'Uncounted stock',
                            'A reorder point',
                            'A monthly review',
                        ],
                        1,
                    ),
                    question(
                        'When should a stock figure used in a filing be checked?',
                        [
                            'Never',
                            'With a qualified adviser',
                            'Only by memory',
                            'After the filing',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                'Run the Monthly Stock Review',
                [
                    'The page: count differences, stock-outs, slow variants, and dead-stock cash.',
                    'The comparison with last month.',
                    'The one stock decision, and the cash check before any order.',
                    'The customer page updated if what can be bought changed.',
                    'The date of the next review.',
                ],
            ),
        ),
    ],
    "ENT-311": [
        module(
            4,
            'List the Risks You Can Name',
            'Writing the risks that could actually harm the business, before buying any cover.',
            [
                lesson(
                    'This Remains Education, Not Advice',
                    'Repeating that insurance and legal duties differ by place, and that this course does not choose a policy.',
                    """
## Module 1 said read this first

Insurance duties and policy wording differ by country and by trade. This lesson helps you list risks. It does not tell you which policy to buy.

## A list is not a recommendation

You can name what could go wrong. A qualified adviser or broker explains what a policy covers.

## Write the place where you trade

Cover and legal duties follow that place, and any other place where customers or workers are.

## Do not assume you are covered because a friend is

Their trade, place, and policy may be different.
""",
                ),
                lesson(
                    'Name Harm to People, Property, and Promises',
                    'Listing risks in three plain groups.',
                    """
## Module 1 said find your risks

People: a customer, a worker, or a visitor is hurt. Property: stock, equipment, or premises is damaged. Promises: you cannot deliver, or data is exposed.

## For each risk, write how it could happen here

A general risk with no local example is easy to ignore.

## Mark risks that could stop the business

Those need attention even if they feel unlikely.

## Keep the list short enough to review

A list of fifty vague fears will not be used.
""",
                ),
                lesson(
                    'Mark What You Already Do',
                    'Writing the precautions already in place, and the gaps.',
                    """
## A precaution is a habit, a rule, or a check

Locked storage, a written refund rule, or a backup are examples.

## A gap is a risk with no precaution

Write the gap. Do not hide it.

## Do not treat a hope as a precaution

Being careful is not a written check.

## Date the list

The next modules use this list.
""",
                ),
            ],
            quiz(
                4,
                'Naming Risks',
                'Four questions on listing risks, marking precautions, and not treating this course as advice.',
                [
                    question(
                        'What does this course decide?',
                        [
                            'Which policy you must buy',
                            'How to list risks and gaps before asking for advice',
                            "That a friend's policy covers you",
                            'That legal duties are the same everywhere',
                        ],
                        1,
                    ),
                    question(
                        'Which groups help a first risk list?',
                        [
                            'Only marketing risks',
                            'Harm to people, property, and promises',
                            'Only risks that already happened',
                            'Only risks with no local example',
                        ],
                        1,
                    ),
                    question(
                        'What is a gap?',
                        [
                            'A risk with no precaution',
                            'A policy you have not read',
                            'A hope that nothing will happen',
                            "A friend's cover",
                        ],
                        0,
                    ),
                    question(
                        'What should you write beside the list?',
                        [
                            'Nothing',
                            'The place where you trade, and the date',
                            'A guessed premium',
                            'A promise that nothing will go wrong',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                'List the Risks',
                [
                    'The note that this course is not insurance or legal advice.',
                    'The places where you trade, and where customers or workers are.',
                    'The risk list: people, property, and promises, each with a local example.',
                    'The precautions already in place, and the gaps.',
                    'The date of the list.',
                ],
            ),
        ),
        module(
            5,
            'Cover Is Not a Substitute for Care',
            'Reading what a policy is for, and keeping the precautions that reduce the risk.',
            [
                lesson(
                    'A Policy Does Not Remove the Risk',
                    'Seeing insurance as a way to carry a cost, not as permission to stop caring.',
                    """
## Module 3 said reduce risk without insurance

Cover may pay some costs after a loss. It does not stop the loss.

## Keep the precaution even if you buy cover

A lock, a backup, and a safety check still matter.

## A claim can be refused if the policy conditions were ignored

Read the conditions. If you cannot explain them, ask.

## Do not buy cover to avoid a precaution you could take

The cheaper first step is often the precaution.
""",
                ),
                lesson(
                    'Read the Conditions Before You Rely on Cover',
                    'Finding the duties, the exclusions, and the notice rules in the wording.',
                    """
## Module 2 said buy insurance well

Look for what is excluded, what you must do, and how quickly you must tell the insurer.

## Write those three in plain words

If the wording will not yield a plain sentence, ask before you rely on it.

## Check that the business activity matches the policy description

A policy for one activity may not cover another.

## Keep the wording with the risk list

The next review needs both.
""",
                ),
                lesson(
                    'Ask Before You Choose',
                    'Taking the risk list and the questions to a qualified adviser or broker.',
                    """
## Take the list, the place of trade, and the activities

An adviser cannot advise from a vague description.

## Ask what is excluded and what you must do

Those two questions matter more than the headline price.

## Ask what is legally required

Module 1 said some cover is required. Confirm what applies to you. Do not guess.

## Record the answer and the date

A spoken summary will be misremembered.
""",
                ),
            ],
            quiz(
                5,
                'Cover and Care',
                'Four questions on keeping precautions, reading conditions, and asking before choosing cover.',
                [
                    question(
                        'What does a policy not do?',
                        [
                            'Carry some costs after a loss',
                            'Remove the risk or replace a precaution',
                            'Set conditions',
                            'Require notice of a claim',
                        ],
                        1,
                    ),
                    question(
                        'What should you write from the wording?',
                        [
                            'Only the price',
                            'Exclusions, duties, and how quickly you must give notice',
                            'Only the logo',
                            "A friend's summary",
                        ],
                        1,
                    ),
                    question(
                        'What should you take to an adviser?',
                        [
                            'A vague description',
                            'The risk list, the place of trade, and the activities',
                            'Only the hoped-for premium',
                            'Nothing',
                        ],
                        1,
                    ),
                    question(
                        'What should you confirm rather than guess?',
                        [
                            'The colour of the folder',
                            'What cover is legally required for your work and place',
                            'That every policy covers every activity',
                            'That conditions can be ignored',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                'Read the Cover Against the Risks',
                [
                    'The precautions you will keep even if cover is bought.',
                    'For any policy you hold: exclusions, duties, and notice rules in plain words.',
                    'Whether the policy description matches the work you actually do.',
                    'The questions you asked, or will ask, a qualified adviser or broker.',
                    'The answers recorded, with the date.',
                ],
            ),
        ),
        module(
            6,
            'The First Hour After Something Happens',
            'Knowing what to do first when a risk becomes an event.',
            [
                lesson(
                    'Make People Safe First',
                    'Putting safety ahead of paperwork.',
                    """
## Module 3 said know what to do when something happens

If someone is hurt, get help. Paperwork comes after safety.

## Stop the harm continuing if you can do so safely

Do not take a risk with people to save stock.

## Write who calls for help

If that is you, say so.

## Do not admit legal fault in the first message

You can say you are sorry someone was hurt. A statement about fault needs advice.
""",
                ),
                lesson(
                    'Write the Facts While They Are Fresh',
                    'Recording what happened, when, who saw it, and what was damaged.',
                    """
## Facts, not theories

Time, place, people, and what you saw.

## Keep photos and names of witnesses

Memory changes. The record should not wait a week.

## Keep damaged items if it is safe

Do not throw away the evidence of the loss.

## Tell the insurer within the notice rule

If you hold cover, the wording said how quickly to tell them.
""",
                ),
                lesson(
                    'Do Not Repair the Story',
                    'Keeping the first record unchanged, and asking before a disputed statement.',
                    """
## Do not edit the first note to look better

Add a later note if you learn more.

## If someone asks you to sign a statement, read it

If you do not understand it, ask before you sign.

## Keep customer messages

They are part of the record.

## This course does not decide liability

It helps you keep facts. Advice decides the legal position.
""",
                ),
            ],
            quiz(
                6,
                'The First Hour',
                'Four questions on safety, recording facts, and not rewriting the first record.',
                [
                    question(
                        'What comes first if someone is hurt?',
                        [
                            'Paperwork',
                            'Getting help and making people safe',
                            'A public statement about fault',
                            'Throwing away damaged items',
                        ],
                        1,
                    ),
                    question(
                        'What should the first record contain?',
                        [
                            'Theories about blame',
                            'Time, place, people, and what you saw',
                            'A rewritten story a week later',
                            'Only the hoped-for claim amount',
                        ],
                        1,
                    ),
                    question(
                        'What should you do with the first note later?',
                        [
                            'Edit it to look better',
                            'Leave it unchanged and add a later note if you learn more',
                            'Delete it',
                            'Post it publicly',
                        ],
                        1,
                    ),
                    question(
                        'What should you do before signing a statement you do not understand?',
                        [
                            'Sign quickly',
                            'Ask before you sign',
                            'Ignore the request and the event',
                            'Admit fault to finish the conversation',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                'Write the First-Hour Plan',
                [
                    'Who gets help, and who records the facts.',
                    'The facts a first record must capture.',
                    'Where photos, witness names, and damaged items will be kept.',
                    'The notice rule from any policy you hold.',
                    'The note that this plan does not decide fault, and when you will ask for advice.',
                ],
            ),
        ),
        module(
            7,
            'Review Cover Against the Business',
            'Checking that the risk list and any cover still match the work you do now.',
            [
                lesson(
                    'Look for Work the Old List Does Not Mention',
                    'Finding new activities, places, people, or products.',
                    """
## The business changes

A new product, a new country, a helper, or a premises changes the risks.

## Compare today's work with the risk list

Anything new is unmarked until you add it.

## Compare today's work with the policy description

If the work has moved outside the description, ask before you rely on the policy.

## Write the change and the date

The review starts from that note.
""",
                ),
                lesson(
                    'Check Renewals Before They Arrive',
                    'Reading the renewal against the current risk list.',
                    """
## A renewal can change wording

Read it. Do not assume it is the same as last year.

## Check the activities, the places, and the exclusions

Those three decide whether the renewal still fits.

## Ask about any change you do not understand

A lower price with a new exclusion may not be a saving.

## Do not let a renewal pass unread

An unread renewal is an unknown.
""",
                ),
                lesson(
                    'Keep Cover Proportionate',
                    'Module 3 said keep it proportionate. Matching attention to the risks that could stop the business.',
                    """
## Not every risk needs a purchase

Some risks need a precaution. Some need advice. Some need cover.

## Write the decision for each serious risk

Precaution, advice, cover, or a mix.

## Do not buy cover you cannot explain

If you cannot say what it is for, you are not ready to rely on it.

## Review once a year, and when the work changes

A calendar date plus a change trigger.
""",
                ),
            ],
            quiz(
                7,
                'Reviewing Cover',
                'Four questions on new work, renewals, and proportionate decisions.',
                [
                    question(
                        'What should trigger a review besides the yearly date?',
                        [
                            'A new product, place, helper, or premises',
                            'A new logo',
                            'A quiet month',
                            "A friend's renewal",
                        ],
                        0,
                    ),
                    question(
                        'What should you do with a renewal?',
                        [
                            'Assume it is unchanged',
                            'Read the activities, places, and exclusions',
                            'File it unread',
                            'Cancel the precautions',
                        ],
                        1,
                    ),
                    question(
                        'What should each serious risk receive?',
                        [
                            'Only a purchase',
                            'A written decision: precaution, advice, cover, or a mix',
                            'No decision',
                            'A guess',
                        ],
                        1,
                    ),
                    question(
                        'When are you ready to rely on cover?',
                        [
                            'When you cannot explain what it is for',
                            'When you can say what it is for, and the wording has been read',
                            'When a friend bought something similar',
                            'When the price is low',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                "Review Cover Against Today's Work",
                [
                    'Changes in work, places, people, or products since the last list.',
                    'Whether any policy description still matches the work.',
                    'The renewal, read for activities, places, and exclusions.',
                    'The decision for each serious risk: precaution, advice, cover, or a mix.',
                    'The next review date, and the change that would trigger an earlier review.',
                ],
            ),
        ),
        module(
            8,
            'Take the Cover Questions to a Professional',
            'Preparing the risk list, the wording, and the questions for advice.',
            [
                lesson(
                    'Book the Meeting With the Papers',
                    'Taking the list, the policies, and the incidents.',
                    """
## Take the risk list and the gap list

Advice starts from the real work.

## Take the current wording and any renewal

The adviser needs the document, not a memory of it.

## Take any incident record

Facts matter more than a summary.

## Say what has changed since the last advice

A changed business needs a fresh look.
""",
                ),
                lesson(
                    'Ask What You Must Do and What Is Not Covered',
                    'Leaving with duties and exclusions you can repeat.',
                    """
## Ask what is legally required

Write the answer and the source they name.

## Ask what is excluded

An exclusion you cannot repeat is an exclusion you may breach.

## Ask what you must do to keep cover

Duties are part of the policy.

## Ask again if the answer is not plain

A plain answer is the point of the meeting.
""",
                ),
                lesson(
                    'Keep the Habits After the Meeting',
                    'List, precaution, record, review, and ask.',
                    """
## Write the answers the same day

Duties, exclusions, required cover, and the next date.

## Update the risk list

Advice may add a risk you had missed.

## Keep precautions in place

Cover does not retire the lock, the backup, or the check.

## This course still does not choose your policy

It prepares the questions. The professional answers them.
""",
                ),
            ],
            quiz(
                8,
                'The Cover Meeting',
                'Four questions on taking papers to an adviser, recording duties and exclusions, and keeping the habits.',
                [
                    question(
                        'What should you take to the meeting?',
                        [
                            'A memory of the policy',
                            'The risk list, the wording, any renewal, and any incident record',
                            'Only the premium',
                            'Nothing if no claim has happened',
                        ],
                        1,
                    ),
                    question(
                        'Which answers should you be able to repeat?',
                        [
                            'Only the price',
                            'What is required, what is excluded, and what you must do',
                            "Only the insurer's name",
                            'Only the renewal date',
                        ],
                        1,
                    ),
                    question(
                        'What should you do with the answers?',
                        [
                            'Keep them in memory',
                            'Write them the same day and update the risk list',
                            'Post them publicly',
                            'Ignore them if the price is acceptable',
                        ],
                        1,
                    ),
                    question(
                        'What does this course still not do?',
                        [
                            'Help you list risks',
                            'Choose the policy you must buy',
                            'Help you keep precautions',
                            'Help you record an incident',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                'Hold the Cover Advice Meeting',
                [
                    'The papers you took: risk list, gaps, wording, renewal, and any incident record.',
                    'What has changed since the last advice.',
                    'The answers: required cover, exclusions, and duties, in words you can repeat.',
                    'The updated risk list.',
                    'The habits you will keep: list, precaution, record, review, and ask.',
                ],
            ),
        ),
    ],
    "ENT-312": [
        module(
            4,
            'A Store a Stranger Can Buy From',
            'Checking that a first-time buyer can find the product, the price, and the way to pay.',
            [
                lesson(
                    'Walk the Store as a Stranger',
                    "Opening the store without the owner's knowledge, and writing every place a stranger would stop.",
                    """
## Module 1 said the store itself

A stranger does not know your product names, your shorthand, or where the checkout hides.

## Start from the page a customer is likely to land on

If the product is hard to find, the rest of the store is unused.

## Write what is missing: a clear name, a price, a photo that shows the thing, and a way to buy

A beautiful page that cannot be bought from is not a store.

## Do the walk on a phone

Many buyers will never see the desktop layout.
""",
                ),
                lesson(
                    'Make the Product Page Answer the First Questions',
                    'Putting the facts a buyer needs before they reach payment.',
                    """
## What is it, what does it cost, and when will it arrive

Those three questions stop more sales than a missing slogan.

## Say who it is for, and who it is not for

A buyer who is unsure leaves.

## Show the return rule before the buy button

Module 2 covered consumer rights. The page should not hide the rule.

## Remove claims you cannot support

A claim you cannot stand behind is a problem, not a sales line.
""",
                ),
                lesson(
                    'Test One Real Purchase',
                    'Buying as a customer, and writing every failure.',
                    """
## Use a real payment method you control

A test that never reaches payment has not tested the store.

## Write the time, the steps, and any error

A failed payment with no message is a lost sale.

## Check the confirmation

The buyer needs to know the order exists.

## Fix the failure before you add features

Module 3 said fix the obvious things first.
""",
                ),
            ],
            quiz(
                4,
                'A Buyable Store',
                'Four questions on walking the store, answering the first questions, and testing a real purchase.',
                [
                    question(
                        'Why walk the store as a stranger?',
                        [
                            'Because a stranger does not know your shorthand or where checkout hides',
                            'Because owners should never look at the store',
                            'Because photos replace prices',
                            'Because phones do not matter',
                        ],
                        0,
                    ),
                    question(
                        'Which questions should a product page answer first?',
                        [
                            'Only the brand story',
                            'What it is, what it costs, and when it will arrive',
                            "Only the founder's history",
                            'Only a slogan',
                        ],
                        1,
                    ),
                    question(
                        'When should the return rule appear?',
                        [
                            'After a complaint',
                            'Before the buy button',
                            'Only in a private email',
                            'Never',
                        ],
                        1,
                    ),
                    question(
                        'What should a purchase test include?',
                        [
                            'Only looking at the homepage',
                            'A real payment, any error, and the confirmation',
                            'A change of logo',
                            'A new product before the failure is fixed',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                'Walk the Store and Buy Once',
                [
                    'The landing page you started from, and whether you used a phone.',
                    'What a stranger could not find: name, price, photo, or a way to buy.',
                    'Whether the product page answers what it is, the price, delivery, and the return rule.',
                    'The result of one real purchase, including any error and the confirmation.',
                    'The one failure you will fix before adding a feature.',
                ],
            ),
        ),
        module(
            5,
            'Price, Delivery, and Return Before Checkout',
            'Putting the full cost and the rules where the buyer can see them before paying.',
            [
                lesson(
                    'Show the Full Price Before the Last Step',
                    'Including delivery and any required charge in the number the buyer sees.',
                    """
## A price that grows at checkout feels like a trick

Write every charge the buyer must pay.

## Module 2 covered tax and cross-border selling

If tax or a duty may apply, say what you know and what you do not. Do not invent a rate.

## If the final cost depends on place, say so before payment

A buyer should not discover a required charge after they have committed.

## This lesson is not tax advice

Confirm what you must show with a qualified adviser for the places you sell.
""",
                ),
                lesson(
                    'Say When It Will Arrive',
                    'Giving a delivery time you can meet, not a hope.',
                    """
## Use the time from recent orders

A promised day you usually miss becomes a complaint.

## Say what happens if the item is not in stock

Silence after payment is worse than a slower honest date.

## Write the delivery area

A buyer outside that area needs to know before paying.

## Keep the promise on the confirmation

The page and the confirmation should say the same thing.
""",
                ),
                lesson(
                    'Put the Return Rule in Plain Words',
                    'Stating how a buyer returns, how long they have, and what they pay.',
                    """
## Module 2 said consumer rights online

Rights differ by place. Write the rule you will follow, and confirm it where the law requires more.

## Say who pays return delivery

An unclear rule becomes an argument.

## Say what condition the item must be in

A rule the buyer cannot follow is not a rule.

## Keep the same rule in the policy and on the page

Two versions will be used against you.
""",
                ),
            ],
            quiz(
                5,
                'Before Checkout',
                'Four questions on the full price, delivery time, and a plain return rule.',
                [
                    question(
                        'What should the buyer see before the last step?',
                        [
                            'A price that grows later',
                            'Every charge they must pay',
                            'Only the product name',
                            'A hoped-for discount',
                        ],
                        1,
                    ),
                    question(
                        'What should you do if tax or a duty may apply?',
                        [
                            'Invent a rate',
                            'Say what you know, and confirm what you must show',
                            'Hide the charge until after payment',
                            "Copy another country's rate",
                        ],
                        1,
                    ),
                    question(
                        'Which delivery time should you promise?',
                        [
                            'The fastest day you have ever managed',
                            'A time from recent orders that you can usually meet',
                            'No time at all',
                            'A time that changes after payment',
                        ],
                        1,
                    ),
                    question(
                        'What should a return rule say?',
                        [
                            'Only that returns are welcome',
                            'How to return, how long the buyer has, and who pays',
                            'A different rule on the page and in the policy',
                            'Nothing until a complaint',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                'Publish Price, Delivery, and Return',
                [
                    'Every charge a buyer must pay, and where the full price is shown.',
                    'What you say when tax or a duty may depend on place, and the question you will confirm.',
                    'The delivery time, the delivery area, and what happens if the item is out of stock.',
                    'The return rule in plain words: how, how long, condition, and who pays.',
                    'Whether the page, the policy, and the confirmation say the same thing.',
                ],
            ),
        ),
        module(
            6,
            'Find Where Buyers Stop',
            'Watching the steps between the product page and a paid order.',
            [
                lesson(
                    'Name the Steps',
                    'Listing the pages a buyer must pass.',
                    """
## Module 3 said where people stop

Write the steps: find the product, read the page, add to the order, pay, and receive confirmation.

## A stop is a step where people leave

You cannot fix a stop you have not named.

## Count the steps on a phone

A step that works on a desktop can fail on a small screen.

## Keep the list short

Five or six steps are enough to start.
""",
                ),
                lesson(
                    'Look at One Stop With Evidence',
                    'Using orders, messages, and a walk-through, not a guess.',
                    """
## Compare started orders with paid orders

If many start and few pay, the stop is near payment.

## Read the last messages from people who did not buy

A repeated question is a missing fact.

## Walk the failing step yourself

An error you have not seen is still a guess.

## Write the stop and the evidence

A feeling is not a finding.
""",
                ),
                lesson(
                    'Do Not Change Everything at Once',
                    'Choosing the stop that loses the most buyers.',
                    """
## Fix the earliest serious stop first

A later improvement does not help a buyer who never reached it.

## Leave the other steps alone for now

If everything changes, you will not know what worked.

## Write what you expect the change to do

The next module measures that expectation.

## Keep a note of the date

The review needs a before and an after.
""",
                ),
            ],
            quiz(
                6,
                'Where Buyers Stop',
                'Four questions on naming steps, using evidence, and changing one stop.',
                [
                    question(
                        'What is a stop?',
                        [
                            'A step where buyers leave',
                            'A new product',
                            'A logo change',
                            'A paid order',
                        ],
                        0,
                    ),
                    question(
                        'What counts as evidence of a stop?',
                        [
                            'A guess',
                            'Started orders, paid orders, repeated questions, and a walk-through',
                            'A slogan',
                            "A competitor's homepage",
                        ],
                        1,
                    ),
                    question(
                        'Which stop should you fix first?',
                        [
                            'The last decorative detail',
                            'The earliest serious stop that loses buyers',
                            'Every step at once',
                            'A step nobody reaches',
                        ],
                        1,
                    ),
                    question(
                        'Why change one thing?',
                        [
                            'So you can tell what worked',
                            'So the store looks busy',
                            'So prices can be hidden',
                            'So the phone layout can be ignored',
                        ],
                        0,
                    ),
                ],
            ),
            assignment(
                6,
                'Name One Stop',
                [
                    'The steps from finding the product to receiving confirmation.',
                    'Whether you counted those steps on a phone.',
                    'The evidence: started orders, paid orders, and repeated questions.',
                    'The one stop you will fix, and why it comes first.',
                    'What you expect the change to do, and the date.',
                ],
            ),
        ),
        module(
            7,
            'One Change, Then Measure',
            'Making one store change and checking whether buyers got further.',
            [
                lesson(
                    'Write the Change Before You Make It',
                    'Stating the stop, the change, and the measure.',
                    """
## Module 3 said testing and improving

A test is one change with a measure, not a week of redesign.

## The measure should match the stop

If buyers left at payment, count paid orders, not likes.

## Write the number before the change

A memory of last week is not a baseline.

## Set a review date

A change with no review date is just a hope.
""",
                ),
                lesson(
                    'Keep the Rest of the Store Still',
                    'Leaving price, product, and other pages alone during the test.',
                    """
## A second change hides the first

If sales move, you will not know why.

## Tell anyone who edits the store

An unnoticed edit ruins the test.

## If something breaks, fix the break and note it

A broken checkout is not part of the test.

## Do not extend the test because the first day was quiet

One day is not the review.
""",
                ),
                lesson(
                    'Decide From the Measure',
                    'Keeping, reversing, or trying a different change.',
                    """
## Compare the measure with the baseline

Write both numbers.

## If buyers got further, keep the change

Write why you think it helped.

## If nothing moved, reverse it or choose a different stop

A change that did nothing should not stay because it was work.

## Record the decision

The monthly review starts from these notes.
""",
                ),
            ],
            quiz(
                7,
                'One Measured Change',
                'Four questions on writing a test, holding the store still, and deciding from the measure.',
                [
                    question(
                        'What makes a store test?',
                        [
                            'A week of redesign',
                            'One change with a measure and a baseline',
                            'A new slogan with no number',
                            'Changing everything at once',
                        ],
                        1,
                    ),
                    question(
                        'Which measure fits a stop at payment?',
                        [
                            'Likes',
                            'Paid orders',
                            "The founder's mood",
                            'The number of products',
                        ],
                        1,
                    ),
                    question(
                        'Why keep the rest of the store still?',
                        [
                            'So you can tell what worked',
                            'So prices can rise quietly',
                            'So the phone layout can break',
                            'So the review date can be skipped',
                        ],
                        0,
                    ),
                    question(
                        'What should you do if the measure did not move?',
                        [
                            'Keep the change because it was work',
                            'Reverse it or choose a different stop, and record the decision',
                            'Change five more things the same day',
                            'Delete the baseline',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                'Run One Store Test',
                [
                    'The stop, the one change, and the measure.',
                    'The baseline number, written before the change.',
                    'The review date, and confirmation that other pages stayed still.',
                    'The measure after the test, beside the baseline.',
                    'The decision: keep, reverse, or try a different stop.',
                ],
            ),
        ),
        module(
            8,
            'The Monthly Store Review',
            'Reviewing whether a stranger can buy, whether the rules are visible, and where buyers stop.',
            [
                lesson(
                    'Repeat the Stranger Walk',
                    'Checking the store again, on a phone, after a month of edits.',
                    """
## Stores drift

A new product, a new banner, or a broken link can hide the buy button.

## Walk the same path as last month

A different path will miss the old failure.

## Buy once if anything about payment changed

A payment change that was not tested is a risk.

## Write what failed

The review is a list of facts, not a mood.
""",
                ),
                lesson(
                    'Check Price, Delivery, and Returns Still Match',
                    'Comparing the page, the policy, and the last confirmations.',
                    """
## A changed delivery cost must appear before checkout

An old page with a new charge is a complaint waiting.

## Read one recent confirmation

It should match the promise on the page.

## Read one recent return request

If the rule was unclear, rewrite it.

## Confirm any legal point you are unsure of

Module 2 remains education. Ask when the rule is unclear.
""",
                ),
                lesson(
                    "Choose Next Month's One Change",
                    'Using the stop list and the last test.',
                    """
## Look at the last measured change

Did it stay, and did the measure hold?

## Name the current stop

It may be the same stop, or a new one.

## Choose one change

The monthly review should leave one action, not twelve.

## Set the next review date

A store without a review date drifts again.
""",
                ),
            ],
            quiz(
                8,
                'The Store Review',
                'Four questions on the monthly walk, matching promises, and choosing one change.',
                [
                    question(
                        'Why repeat the stranger walk?',
                        [
                            'Because stores drift after edits',
                            'Because walks replace orders',
                            'Because phones no longer matter',
                            'Because returns can be hidden',
                        ],
                        0,
                    ),
                    question(
                        'What should you compare?',
                        [
                            'Only the logo',
                            'The page, the policy, and a recent confirmation',
                            'Only a competitor',
                            "Only last year's prices",
                        ],
                        1,
                    ),
                    question(
                        'What should you do if a legal rule is unclear?',
                        [
                            'Guess',
                            'Ask a qualified adviser',
                            'Hide the rule',
                            "Copy another store's page",
                        ],
                        1,
                    ),
                    question(
                        'What should the review leave?',
                        [
                            'Twelve actions',
                            'One change, and the next review date',
                            'No record',
                            'A new platform every month',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                'Hold the Monthly Store Review',
                [
                    'The stranger walk, on a phone, and what failed.',
                    'Whether price, delivery, and the return rule still match the page, the policy, and a confirmation.',
                    'One recent return request, and whether the rule was clear.',
                    'The last measured change, and whether it stayed.',
                    "Next month's one change, and the next review date.",
                ],
            ),
        ),
    ],
    "ENT-313": [
        module(
            4,
            'Rules Before the Next Deal',
            'Checking the rules that apply before income or a new arrangement is accepted.',
            [
                lesson(
                    'This Remains Education, Not Advice',
                    'Repeating that the rules around name, image, and likeness income differ, and that this course does not decide them.',
                    """
## Module 1 said read this first

Rules for this kind of income differ by place, by school or league, and by the contract. This lesson helps you list questions. It does not clear a deal.

## A deal that looks ordinary can still break a rule

Ask before you agree, not after the money arrives.

## Write who must be asked

A school, a league, a parent or guardian, or a qualified adviser may need to see the arrangement. Confirm which applies to you.

## Do not rely on a friend's deal

Their place, status, and contract may be different.
""",
                ),
                lesson(
                    'Read the Arrangement Before You Say Yes',
                    'Finding the work, the payment, the use of your name, and the limits.',
                    """
## Write what you must do

A post, an appearance, a product, or a period of exclusivity.

## Write what you may not do

A limit you have not read is a limit you can break.

## Write how and when you are paid

A promise of exposure is not a payment term.

## If a sentence is unclear, do not sign

Take the document to someone qualified to read it.
""",
                ),
                lesson(
                    'Check the Rules That Apply to You',
                    'Listing the permissions and limits you must confirm before the next deal.',
                    """
## Module 1 said check the rules

Write the bodies whose rules may apply, and the question for each.

## Ask whether this deal is allowed

A yes in general is not a yes for this arrangement.

## Keep the answer

A spoken assurance will be misremembered when a question comes later.

## If you cannot get a clear answer, wait

An unanswered rule is a reason to pause.
""",
                ),
            ],
            quiz(
                4,
                'Rules Before a Deal',
                'Four questions on checking rules, reading an arrangement, and waiting when the answer is unclear.',
                [
                    question(
                        'What does this course decide?',
                        [
                            'Whether a deal is cleared',
                            'How to list questions and read an arrangement before asking',
                            "That a friend's deal is safe for you",
                            'That rules are the same everywhere',
                        ],
                        1,
                    ),
                    question(
                        'What should you write from the arrangement?',
                        [
                            'Only the headline fee',
                            'The work, the limits, and how and when you are paid',
                            'Only the brand name',
                            'Only a promise of exposure',
                        ],
                        1,
                    ),
                    question(
                        'What should you do if a sentence is unclear?',
                        [
                            'Sign and ask later',
                            'Do not sign, and take the document to someone qualified',
                            'Ignore the limit',
                            'Post about the deal first',
                        ],
                        1,
                    ),
                    question(
                        'What should you do if you cannot get a clear answer on the rules?',
                        [
                            'Accept the deal',
                            'Wait',
                            "Assume the friend's deal applies",
                            'Hide the arrangement',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                'Check the Rules Before the Next Deal',
                [
                    'The note that this course is not legal, tax, or eligibility advice.',
                    'Who you must ask before a deal, as far as you can currently tell.',
                    'The work, the limits, and the payment terms of the arrangement.',
                    'Any sentence you do not understand.',
                    'The answer you received, or the decision to wait.',
                ],
            ),
        ),
        module(
            5,
            'Records for Money That May Not Repeat',
            'Keeping a record of income that can stop, so later decisions use facts.',
            [
                lesson(
                    'Treat the Income as Temporary',
                    'Module 1 said the money is temporary. Recording each payment without assuming it will continue.',
                    """
## Write the source, the date, and the amount

A memory of a good month is not a record.

## Write when the arrangement ends

Income with an end date should not be treated as a salary.

## Do not spend against a hoped-for renewal

A renewal is not income until it is agreed and received.

## Keep the agreement with the payment record

The record should show why the money arrived.
""",
                ),
                lesson(
                    'Keep Tax and Cost Records From the First Payment',
                    'Saving the papers before a filing question arrives.',
                    """
## Module 2 said tax and records

This course does not say what you owe. It says keep the evidence.

## Keep invoices, agreements, and proof of payment

A missing paper becomes a hard question later.

## Write costs that belong to the work

Travel, fees, or production costs need a record, not a guess.

## Ask a qualified adviser what applies to you

Do not copy a rate or a rule from another person.
""",
                ),
                lesson(
                    'Separate the Record From the Spending Story',
                    'Seeing what arrived, what was kept, and what was spent.',
                    """
## A payment is not the same as money you can spend

Some of it may need to be set aside. Ask what applies.

## Write the set-aside rule you were advised to use

If you have no advice yet, write that, and do not invent a rate.

## Review the record monthly while income is arriving

Temporary money moves quickly.

## Keep the record after the income stops

Later questions often arrive after the good months.
""",
                ),
            ],
            quiz(
                5,
                'Temporary Income Records',
                'Four questions on recording temporary income, keeping papers, and not inventing a tax rate.',
                [
                    question(
                        'How should temporary income be recorded?',
                        [
                            'As a salary that will continue',
                            'Source, date, amount, and when the arrangement ends',
                            'Only in memory',
                            'Only after the money is spent',
                        ],
                        1,
                    ),
                    question(
                        'What should you not spend against?',
                        [
                            'Money already received and recorded',
                            'A hoped-for renewal',
                            'A written agreement',
                            'A payment proof',
                        ],
                        1,
                    ),
                    question(
                        'What should you do about tax?',
                        [
                            "Copy another person's rate",
                            'Keep the records and ask a qualified adviser what applies',
                            'Ignore papers until a letter arrives',
                            'Treat every cost as deductible without a record',
                        ],
                        1,
                    ),
                    question(
                        'What should you write if you have no set-aside advice yet?',
                        [
                            'An invented rate',
                            'That you have no advice yet, and you will ask',
                            'That none of the money needs care',
                            'Nothing',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                'Record One Period of Temporary Income',
                [
                    'Each payment: source, date, amount, and the end of the arrangement.',
                    'The agreements kept with the payments.',
                    'Invoices, proof of payment, and costs that belong to the work.',
                    'The set-aside rule you were advised to use, or the note that you still need that advice.',
                    'The monthly review date while the income is arriving.',
                ],
            ),
        ),
        module(
            6,
            'Separate the Income From Spending',
            'Keeping deal income apart from daily spending, and deciding with a written limit.',
            [
                lesson(
                    'Keep the Money Apart',
                    'Module 2 said structure and separation. Giving the income its own place.',
                    """
## A separate account or a clearly separated record

Mixed money is hard to explain later.

## Pay personal spending from a known amount

An unknown balance invites spending that cannot be repeated.

## Do not use the separated money for a casual purchase

If it moves, write why.

## Name who can see the record

A parent, a guardian, or an adviser may need access. Confirm what applies to you.
""",
                ),
                lesson(
                    'Write a Spending Limit Before a Large Purchase',
                    'Deciding from the record, not from the feeling of a good month.',
                    """
## Write the balance, the set-aside, and the commitments

What remains is the only money a purchase can use.

## Ask whether the purchase still makes sense if the income stops

A purchase that depends on the next deal is a risk.

## Wait a set number of days before a large purchase

A pause is a check, not a delay for its own sake.

## Write the decision

Bought, postponed, or declined, and why.
""",
                ),
                lesson(
                    'Do Not Let a Lifestyle Assume the Income Continues',
                    'Keeping regular costs inside money that can continue.',
                    """
## A new regular cost is harder to undo than a one-off purchase

Rent, a subscription, or a payment plan assumes future money.

## List regular costs

Mark any that only work while the deals continue.

## If a regular cost depends on temporary income, say so

That cost needs a plan for the month the income stops.

## Review the list when a deal ends

The end of income is the moment to check, not later.
""",
                ),
            ],
            quiz(
                6,
                'Separation and Limits',
                'Four questions on keeping income apart, setting a spending limit, and not assuming the income continues.',
                [
                    question(
                        'Why separate the income?',
                        [
                            'Because mixed money is hard to explain later',
                            'Because separation replaces records',
                            'Because spending needs no limit',
                            'Because advisers should not see records',
                        ],
                        0,
                    ),
                    question(
                        'What should a spending decision use?',
                        [
                            'The feeling of a good month',
                            'The balance, the set-aside, and the commitments',
                            'A hoped-for renewal',
                            "A friend's purchase",
                        ],
                        1,
                    ),
                    question(
                        'Why is a new regular cost harder than a one-off purchase?',
                        [
                            'Because it assumes future money and is harder to undo',
                            'Because one-off purchases need no decision',
                            'Because regular costs never matter',
                            'Because income always continues',
                        ],
                        0,
                    ),
                    question(
                        'When should the cost list be reviewed?',
                        [
                            'Only at the start',
                            'When a deal ends, and on a set review',
                            'Never',
                            'Only after the money is gone',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                'Separate the Money and Write a Limit',
                [
                    'Where the income is kept apart, and who can see the record.',
                    'The balance, the set-aside, and the commitments.',
                    'One spending decision, with the wait and the reason.',
                    'Regular costs, and any that only work while the deals continue.',
                    'The plan for a cost that depends on income that may stop.',
                ],
            ),
        ),
        module(
            7,
            'Build One Asset, Not a Lifestyle',
            'Using temporary income to build something that can last, with a written limit.',
            [
                lesson(
                    'Name the Asset Before the Purchase',
                    'Module 2 said assets, not liabilities. Choosing one thing that can still matter after the income stops.',
                    """
## An asset here means a skill, a tool, a record, or a small venture that can keep working

A purchase that only raises spending is not that.

## Write what the asset should do in a year

If you cannot say, you are not ready to fund it.

## Write the amount it may use

An open amount will grow.

## Ask if the asset creates a new regular cost

A tool with a monthly fee is also a commitment.
""",
                ),
                lesson(
                    'Deploy a Limited Amount',
                    'Module 3 said deploying the capital. Spending a written amount, and stopping.',
                    """
## Release the money in steps

The next step waits until the last step has a result.

## Keep the rest separated

A project should not empty the set-aside or the buffer.

## Write the result of each step

What was done, what it cost, and what changed.

## Stop if the result is not what you wrote

Continuing because money was already spent is how a temporary income disappears.
""",
                ),
                lesson(
                    'Do Not Build on a Rule You Have Not Checked',
                    'Checking that the new activity is allowed before it uses the money.',
                    """
## A new venture can raise the same rule questions as a deal

Ask before you trade, not after.

## Write the permissions you still need

An unchecked activity stays paused.

## Keep the records of the asset with the income records

Later questions will ask where the money went.

## Review after a set period

The review decides whether to continue, change, or stop.
""",
                ),
            ],
            quiz(
                7,
                'Building One Asset',
                'Four questions on naming an asset, limiting the amount, and checking the rules first.',
                [
                    question(
                        'What should you name before the purchase?',
                        [
                            'A lifestyle upgrade',
                            'One asset, what it should do, and the amount it may use',
                            'An open budget',
                            "A friend's project",
                        ],
                        1,
                    ),
                    question(
                        'When should the next step of money be released?',
                        [
                            'Immediately',
                            'After the last step has a written result',
                            'When the income feels high',
                            'When the set-aside is empty',
                        ],
                        1,
                    ),
                    question(
                        'What should you do if the result is not what you wrote?',
                        [
                            'Spend more because money was already used',
                            'Stop and review',
                            'Hide the record',
                            'Empty the buffer',
                        ],
                        1,
                    ),
                    question(
                        "What should happen if the new activity's rules are unchecked?",
                        [
                            'Start anyway',
                            'Pause until the permissions are confirmed',
                            'Assume a deal clearance covers it',
                            'Ignore the records',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                'Fund One Limited Asset',
                [
                    'The asset, what it should do in a year, and the amount it may use.',
                    'Any new regular cost the asset creates.',
                    'The steps, the result of each, and whether you stopped.',
                    'The permissions still needed, or the confirmation you received.',
                    'The review date, and the decision to continue, change, or stop.',
                ],
            ),
        ),
        module(
            8,
            'The Long View Review',
            'Reviewing rules, records, separation, and whether the income built anything that lasts.',
            [
                lesson(
                    'Review the Rules and the Deals',
                    'Checking that each arrangement was read and the rules were confirmed.',
                    """
## List the deals since the last review

For each, write whether the rules were checked before you agreed.

## Mark any deal that started before an answer

That is a gap, even if nothing went wrong.

## Write any limit you are still unsure of

An unsure limit needs advice, not a guess.

## Keep the papers together

The review should not depend on memory.
""",
                ),
                lesson(
                    'Review the Money',
                    'Checking records, set-aside, separation, and regular costs.',
                    """
## Does every payment have a record?

A missing payment is the first repair.

## Is the set-aside still intact?

If it was used, write why and what advice you had.

## Which regular costs depend on income that may stop?

Those need a plan.

## Ask the tax question you postponed

This review does not answer it. It puts the question in front of a qualified adviser.
""",
                ),
                lesson(
                    'Review What the Money Built',
                    'Module 3 said the long view. Deciding whether the asset is worth continuing.',
                    """
## Compare the asset with what you wrote it should do

A result, not a hope.

## Write what it cost, including new regular costs

A cheap start with a growing fee is not cheap.

## Decide: continue, change, or stop

A temporary income should not fund an unclear project forever.

## Write the next review date

The long view is a habit, not a single speech.
""",
                ),
            ],
            quiz(
                8,
                'The Long View',
                'Four questions on reviewing deals, money, and what the income built.',
                [
                    question(
                        'What should each deal in the review show?',
                        [
                            'Only the fee',
                            'Whether the rules were checked before you agreed',
                            'Only the brand',
                            'Nothing if the money arrived',
                        ],
                        1,
                    ),
                    question(
                        'What should you do with a tax question you postponed?',
                        [
                            'Invent the answer',
                            'Take it to a qualified adviser',
                            'Delete the records',
                            'Spend the set-aside',
                        ],
                        1,
                    ),
                    question(
                        'What should the asset be compared with?',
                        [
                            "A friend's result",
                            'What you wrote it should do',
                            'The best month of income',
                            'A hoped-for renewal',
                        ],
                        1,
                    ),
                    question(
                        'What should the review decide?',
                        [
                            'Nothing',
                            'Continue, change, or stop, and the next review date',
                            'That income will continue',
                            'That records can stop',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                'Hold the Long View Review',
                [
                    'The deals since the last review, and whether the rules were checked first.',
                    'Any limit you are still unsure of, and who you will ask.',
                    'Whether every payment has a record, and whether the set-aside is intact.',
                    'Regular costs that depend on income that may stop.',
                    'What the asset did, what it cost, the decision, and the next review date.',
                ],
            ),
        ),
    ],
    "ENT-314": [
        module(
            4,
            'Scope Before the Service',
            'Writing what the service is, what it is not, and which rules must be confirmed before anyone is seen.',
            [
                lesson(
                    'This Remains Education, Not Advice',
                    'Repeating that healthcare and wellness rules differ by place and by the service, and that this course does not clear a practice.',
                    """
## Module 1 said read this first

Rules for health and wellness work differ by country, by profession, and by the claim you make. This lesson helps you write the scope. It does not tell you that a service is lawful.

## A wellness label does not settle the question

Module 1 described the wellness boundary. A label you choose does not decide what the law calls the work.

## Write the place and the people you serve

Rules follow the place of the service and, sometimes, the place of the client.

## Do not copy another practice's scope

Their registration, training, and place may be different.
""",
                ),
                lesson(
                    'Write What You Will and Will Not Do',
                    'Stating the service, the limit, and when a client must be referred.',
                    """
## Write the service in plain words

What a client receives, and what they do not receive.

## Write the claims you will not make

A claim to treat, cure, or diagnose needs a confirmed right to make it. If you are unsure, do not make the claim.

## Write the referral point

When a client's need is outside the scope, the service stops and a referral is made.

## Show the scope to the client before the work starts

A limit that appears only after a problem is not a limit.
""",
                ),
                lesson(
                    'Confirm What Applies Before You Start',
                    'Listing the permissions, registrations, and advice you still need.',
                    """
## Module 1 said establish what applies

Write the bodies and the questions. Do not guess the answer.

## Ask whether this exact service is allowed

A permission for one activity is not a permission for another.

## Keep the written answer

A spoken assurance will be misremembered.

## If the answer is unclear, do not start

An open question about safety or permission is a reason to wait.
""",
                ),
            ],
            quiz(
                4,
                'Scope Before Service',
                'Four questions on writing scope, avoiding unsupported claims, and waiting when permission is unclear.',
                [
                    question(
                        'What does this course decide?',
                        [
                            'That a service is lawful',
                            'How to write scope and questions before asking',
                            'That a wellness label settles the law',
                            "That another practice's permission covers you",
                        ],
                        1,
                    ),
                    question(
                        'What should the scope include?',
                        [
                            'Only a brand name',
                            'What the client receives, what they do not, and when you refer',
                            'A claim to cure',
                            'A limit that appears only after a complaint',
                        ],
                        1,
                    ),
                    question(
                        'What should you do with a claim you are not sure you may make?',
                        [
                            'Make it anyway',
                            'Do not make it until the right is confirmed',
                            'Hide it in small print',
                            'Copy it from another practice',
                        ],
                        1,
                    ),
                    question(
                        'What should you do if permission is unclear?',
                        [
                            'Start quietly',
                            'Do not start',
                            'Ask a friend',
                            'Change only the label',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                'Write the Service Scope',
                [
                    'The note that this course is not clinical, legal, or regulatory advice.',
                    'The place of the service, and the people you serve.',
                    'What the service is, what it is not, and the claims you will not make.',
                    'The referral point.',
                    'The permissions you have confirmed, or the decision to wait.',
                ],
            ),
        ),
        module(
            5,
            'A Record That Protects the Client',
            'Keeping a record that is accurate, limited, and stored with care.',
            [
                lesson(
                    'Record What the Work Needs',
                    'Writing the facts of the service, not a story.',
                    """
## Module 2 said records and data

Record the date, the service given, the client's relevant information, and the next step.

## Do not record gossip

A record can be read later. Write what the care or the service requires.

## Write the client's words when they matter

A paraphrase can change the meaning.

## Date every entry

An undated record is hard to trust.
""",
                ),
                lesson(
                    'Limit Who Can See the Record',
                    'Giving access only to people who need it for the work.',
                    """
## List who can open the record

A shared login is not a list.

## Remove access when a person leaves

Old access is a risk.

## Do not send a record through a casual message

Use the channel you have decided is appropriate, and confirm what the rules require.

## This lesson does not decide the legal duty

Confirm the storage and sharing rules that apply to you.
""",
                ),
                lesson(
                    'Keep the Record Findable and Backed Up',
                    'Making sure the record can be retrieved, and is not only on one device.',
                    """
## A record that cannot be found does not protect the client

Write where records live.

## Keep a backup

A lost device should not erase the only copy.

## Test the backup

A backup you have never opened is a hope.

## Write how long you keep records

Confirm the period that applies. Do not invent it.
""",
                ),
            ],
            quiz(
                5,
                'Client Records',
                'Four questions on what to record, who may see it, and keeping a tested backup.',
                [
                    question(
                        'What should a service record contain?',
                        [
                            'Gossip',
                            'Date, service given, relevant information, and the next step',
                            'Only a feeling',
                            'Nothing if the client seemed well',
                        ],
                        1,
                    ),
                    question(
                        'What is a shared login?',
                        [
                            'A proper access list',
                            'Not a list of who can see the record',
                            'A backup',
                            'A referral',
                        ],
                        1,
                    ),
                    question(
                        'What should you do when a person leaves?',
                        [
                            'Leave their access',
                            'Remove their access',
                            'Send them the records casually',
                            'Delete every record',
                        ],
                        1,
                    ),
                    question(
                        'What should you do about how long records are kept?',
                        [
                            'Invent a period',
                            'Confirm the period that applies',
                            'Keep nothing',
                            'Keep everything on one unbacked device',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                'Set Up One Client Record',
                [
                    'The fields a record must contain.',
                    'Who can open records, and how access is removed.',
                    'Where records live, and the channel used to share them.',
                    'The backup, and the date you last opened it.',
                    'The retention period you confirmed, or the question you still need answered.',
                ],
            ),
        ),
        module(
            6,
            'A Complaint Has a Path',
            'Giving a complaint a named owner, a record, and a next step.',
            [
                lesson(
                    'Make It Easy to Complain',
                    'Telling clients how to raise a concern, and who will receive it.',
                    """
## Module 3 said complaints and inspection

A complaint that cannot find a path becomes a public problem.

## Write the path in plain words

How to complain, who reads it, and when the client will hear back.

## Do not require the client to complain to the person they are complaining about

Give another route where you can.

## Thank the client for the information

A defensive first reply makes the next step harder.
""",
                ),
                lesson(
                    'Record the Complaint and the Facts',
                    'Separating what the client said from what you have checked.',
                    """
## Write the complaint in the client's words

Then write what you found.

## Name the owner

A complaint with no owner waits.

## Set the next update

Silence is not a process.

## If the complaint suggests harm, pause the service and get advice

This course does not decide clinical or legal fault.
""",
                ),
                lesson(
                    'Close the Complaint With a Written Outcome',
                    'Telling the client what you did, and what you could not do.',
                    """
## Write the outcome

What changed, what was explained, and what remains open.

## Say how the client can take it further

Confirm any external route that applies. Do not invent one.

## Look for a repeated complaint

The same complaint twice is a process failure.

## Keep the record

An inspection or a later question will ask for it.
""",
                ),
            ],
            quiz(
                6,
                'Complaints',
                'Four questions on a complaint path, recording facts, and closing with a written outcome.',
                [
                    question(
                        'What should a complaint path say?',
                        [
                            'Nothing',
                            'How to complain, who reads it, and when the client will hear back',
                            'That complaints are unwelcome',
                            'That the client must only speak to the person complained about',
                        ],
                        1,
                    ),
                    question(
                        'What should the record separate?',
                        [
                            'Nothing',
                            'What the client said, and what you have checked',
                            'Only your defence',
                            "Only the client's mood",
                        ],
                        1,
                    ),
                    question(
                        'What should you do if a complaint suggests harm?',
                        [
                            'Ignore it',
                            'Pause and get advice',
                            'Argue in public',
                            'Delete the record',
                        ],
                        1,
                    ),
                    question(
                        'What does the same complaint twice suggest?',
                        [
                            'A process failure',
                            'That records should stop',
                            'That the path worked',
                            'That no owner is needed',
                        ],
                        0,
                    ),
                ],
            ),
            assignment(
                6,
                'Write the Complaint Path',
                [
                    'How a client complains, who owns the complaint, and when they hear back.',
                    'The other route, if the complaint is about the person who would normally receive it.',
                    "What the record captures: the client's words, the facts checked, and the next update.",
                    'When you will pause and get advice.',
                    'How a complaint is closed, and where the record is kept.',
                ],
            ),
        ),
        module(
            7,
            'The Business Inside the Constraint',
            'Running the money and the staffing without stepping outside the confirmed scope.',
            [
                lesson(
                    'Price the Service From the Real Cost',
                    'Module 3 said the economics. Counting time, premises, records, and insurance questions before setting a price.',
                    """
## Write the cost of one appointment or one service

Time, room, materials, and the share of fixed costs.

## Include the time for records and follow-up

Unpaid record time is still a cost.

## Do not price below cost to win a client you cannot serve well

A full diary at a loss is not a business.

## Confirm any rule about how the service may be priced or advertised

If you are unsure, ask before you publish the price.
""",
                ),
                lesson(
                    'Staff Only Within Confirmed Limits',
                    'Checking that each person does only the work they are allowed and trained to do.',
                    """
## Module 2 said staff and facilities

Write each person's role and the limit of that role.

## A busy week is not a reason to widen a role

Work outside a confirmed limit needs a new check.

## Keep training and permission records

A memory of a certificate is not the record.

## If a facility requirement is unclear, ask before clients arrive

Do not assume a room is suitable.
""",
                ),
                lesson(
                    'Do Not Grow Past the Constraint',
                    'Adding clients only when records, staff, and scope can hold them.',
                    """
## Write the number of clients the current setup can serve

Growth past that number needs a plan, not hope.

## A new service is a new scope check

Do not add it because a client asked.

## Review money and safety together

A profitable month with a broken record or a missed referral is not a success.

## Set the review date

The next module takes the open questions to a professional.
""",
                ),
            ],
            quiz(
                7,
                'Business Inside the Limit',
                'Four questions on costing a service, keeping staff within limits, and not growing past the setup.',
                [
                    question(
                        'What should a service price include?',
                        [
                            'Only the hoped-for margin',
                            'Time, room, materials, records, and fixed costs',
                            "Only a competitor's price",
                            'Nothing for follow-up',
                        ],
                        1,
                    ),
                    question(
                        'What should you not do in a busy week?',
                        [
                            'Keep the role limits',
                            "Widen a person's role without a new check",
                            'Keep training records',
                            'Ask about a facility requirement',
                        ],
                        1,
                    ),
                    question(
                        'When should a new service be added?',
                        [
                            'Because a client asked',
                            'After a new scope check',
                            'Before any permission question',
                            'When the diary is empty, without a check',
                        ],
                        1,
                    ),
                    question(
                        'What is not a success?',
                        [
                            'A month with sound records and referrals',
                            'A profitable month with a broken record or a missed referral',
                            'A price that covers cost',
                            'A written client limit',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                'Cost the Service and Hold the Limit',
                [
                    'The cost of one service, including record time and follow-up.',
                    'The price, and any pricing or advertising rule you still need to confirm.',
                    "Each person's role and limit, and where training records are kept.",
                    'The number of clients the current setup can serve.',
                    'Any new service that must wait for a scope check.',
                ],
            ),
        ),
        module(
            8,
            'Take the Practice Questions to a Professional',
            'Preparing scope, records, complaints, and open rule questions for advice.',
            [
                lesson(
                    'Take the Papers, Not a Summary',
                    'Bringing the scope, a sample record, the complaint path, and the open questions.',
                    """
## Take the written scope and the claims you make

Advice starts from the actual service.

## Take the list of permissions you have and those you lack

A missing permission should be visible.

## Take one complaint record if you have one

The path is easier to judge from a real case.

## Say what has changed since the last advice

A new service or a new place needs a fresh look.
""",
                ),
                lesson(
                    'Ask What You May Do and What You Must Not Claim',
                    'Leaving with limits you can repeat.',
                    """
## Ask whether the service, as written, is within what applies

Write the answer and the source named.

## Ask which claims you must not make

A claim you cannot repeat as forbidden is a claim you may still make by mistake.

## Ask what the record must contain and how long it must be kept

Those duties should not stay vague.

## Ask again if the answer is not plain

A plain answer is the point of the meeting.
""",
                ),
                lesson(
                    'Keep the Habits After the Meeting',
                    'Scope, record, complaint path, limit, and ask.',
                    """
## Write the answers the same day

Update the scope if the advice changes it.

## Stop any claim the advice does not support

A published claim should match the confirmed limit.

## Keep the complaint path and the backups

Advice does not replace the daily habits.

## This course still does not clear the practice

It prepares the questions. The professional answers them.
""",
                ),
            ],
            quiz(
                8,
                'The Practice Meeting',
                'Four questions on taking papers to an adviser, recording limits, and keeping the habits.',
                [
                    question(
                        'What should you take to the meeting?',
                        [
                            'A verbal summary only',
                            'The scope, permissions, a sample record, and the open questions',
                            'Only the prices',
                            'Nothing if no complaint has arrived',
                        ],
                        1,
                    ),
                    question(
                        'Which answers should you be able to repeat?',
                        [
                            'Only that the meeting happened',
                            'What you may do, what you must not claim, and what the record must contain',
                            "Only the adviser's name",
                            'Only the fee',
                        ],
                        1,
                    ),
                    question(
                        'What should you do with a claim the advice does not support?',
                        [
                            'Leave it published',
                            'Stop it',
                            'Make it louder',
                            'Hide it in a message',
                        ],
                        1,
                    ),
                    question(
                        'What does this course still not do?',
                        [
                            'Help you write a scope',
                            'Clear the practice',
                            'Help you keep records',
                            'Help you write a complaint path',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                'Hold the Practice Advice Meeting',
                [
                    'The papers you took: scope, claims, permissions, a sample record, and any complaint.',
                    'What has changed since the last advice.',
                    'The answers: what you may do, what you must not claim, and the record duties.',
                    'Any claim or service you stopped or changed.',
                    'The habits you will keep: scope, record, complaint path, limit, and ask.',
                ],
            ),
        ),
    ],
    "ENT-315": [
        module(
            4,
            'Buy the Tool That Already Does the Job',
            'Choosing an existing tool for a real need, before building anything.',
            [
                lesson(
                    'Write the Job Before the Tool',
                    'Naming the work the business must do, in one sentence.',
                    """
## Module 1 said buy before you build

A tool is useful only if the job is clear.

## Write who does the job now, and where it fails

A tool for a job nobody does is a distraction.

## Write what done looks like

If you cannot say, you cannot choose.

## Do not start with a product name

Start with the job.
""",
                ),
                lesson(
                    'Check Whether a Tool Already Does It',
                    'Looking for an existing product before any build.',
                    """
## Module 1 said what a small business actually needs

Most early needs are already served by a simple tool.

## Try the tool on the real job

A demo that does not use your data or your step is not a trial.

## Write what the tool cannot do

A gap is allowed. An unspoken gap becomes a later rebuild.

## Reject a tool you cannot leave

If your records cannot be exported, the tool owns the business.
""",
                ),
                lesson(
                    'Count the Cost of Owning It',
                    'Adding subscription, setup time, and the cost of switching later.',
                    """
## Module 1 said budget the stack

The monthly fee is not the whole cost.

## Include the hours to set it up and to train the person who will use it

An unused tool still costs money.

## Write the exit

How records leave, and how long that takes.

## Buy one tool for one job

A bundle of unused features is not a saving.
""",
                ),
            ],
            quiz(
                4,
                'Buy Before Building',
                'Four questions on naming the job, trialling an existing tool, and counting the real cost.',
                [
                    question(
                        'What should you write first?',
                        [
                            'A product name',
                            'The job, who does it now, and what done looks like',
                            'A build plan',
                            'A list of features you might want',
                        ],
                        1,
                    ),
                    question(
                        'What makes a real trial?',
                        [
                            'A demo that never touches the real job',
                            'Using the tool on the real job',
                            'Reading only the homepage',
                            'Buying a bundle',
                        ],
                        1,
                    ),
                    question(
                        'Why must records be exportable?',
                        [
                            'So the tool does not own the business',
                            'So the fee can be hidden',
                            'So backups are unnecessary',
                            'So the job can stay unclear',
                        ],
                        0,
                    ),
                    question(
                        'What is the cost of owning a tool?',
                        [
                            'Only the monthly fee',
                            'The fee, setup time, training, and the exit',
                            'Only the logo',
                            'Nothing if the tool is popular',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                'Choose One Tool for One Job',
                [
                    'The job, who does it now, where it fails, and what done looks like.',
                    'The existing tools you tried on the real job.',
                    'What the chosen tool cannot do.',
                    'Whether records can be exported.',
                    'The full cost: fee, setup, training, and exit.',
                ],
            ),
        ),
        module(
            5,
            'One Record, Not Five Copies',
            'Keeping each fact in one place, and stopping duplicate lists.',
            [
                lesson(
                    'Name the Records the Business Cannot Lose',
                    'Listing customers, orders, money, and the work in progress.',
                    """
## Module 2 covered data and the back end

Write the records, and the one place each should live.

## A copy in a chat, a sheet, and a notebook will drift

Choose the master copy.

## Write who updates the master

A record anyone edits without a rule will not stay clean.

## Mark records that contain personal data

Those need the care module 3 described.
""",
                ),
                lesson(
                    'Stop the Second Copy',
                    'Finding where the same fact is typed twice, and removing one path.',
                    """
## Follow one order or one customer

Write every place their details are copied.

## Keep the copy only if the master cannot do the job

Convenience is not enough if the copies disagree.

## When copies disagree, trust the master and fix the path

Do not invent a third version.

## Tell anyone who keeps a private list

A private list is a second copy.
""",
                ),
                lesson(
                    'Make the Master Easy to Use',
                    'A master copy that is slower than the private list will be abandoned.',
                    """
## The person doing the work must be able to update it

A record only the founder can open will be copied.

## Write the few fields that are required

A form with twenty unused fields invites a side list.

## Check one record a week

A wrong master spreads the error.

## Do not add a new tool until the copies are reduced

A new tool on top of five copies makes a sixth.
""",
                ),
            ],
            quiz(
                5,
                'One Master Record',
                'Four questions on choosing a master copy, stopping duplicates, and keeping the master usable.',
                [
                    question(
                        'What is a master copy?',
                        [
                            'Any chat message',
                            'The one place a fact should live',
                            'A private list',
                            'A fifth copy',
                        ],
                        1,
                    ),
                    question(
                        'What should you do when copies disagree?',
                        [
                            'Invent a third version',
                            'Trust the master and fix the path',
                            'Delete the master',
                            'Ignore the difference',
                        ],
                        1,
                    ),
                    question(
                        'Why must the person doing the work be able to update the master?',
                        [
                            'Otherwise they will keep a private copy',
                            'Because founders should never see records',
                            'Because fields should be unlimited',
                            'Because weekly checks replace updates',
                        ],
                        0,
                    ),
                    question(
                        'When should a new tool be added?',
                        [
                            'On top of five copies',
                            'After the copies are reduced',
                            'Before the records are named',
                            'Whenever a copy disagrees',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                'Name the Master Records',
                [
                    'The records the business cannot lose, and the master place for each.',
                    'Who updates each master.',
                    'One customer or order, and every place their details were copied.',
                    'The second copy you will stop.',
                    'The weekly check, and who does it.',
                ],
            ),
        ),
        module(
            6,
            'Access and Backups Before Growth',
            'Limiting who can open the tools, and proving the records can be restored.',
            [
                lesson(
                    'List Who Can Open Each Tool',
                    'Writing the people and the access they actually have.',
                    """
## Module 3 said security and data obligations

List each tool, each person, and what they can see or change.

## Remove access that is no longer needed

A former helper with a login is an open door.

## Do not share one password among several people

Shared access cannot be removed from one person.

## Confirm any duty you have about customer data

This lesson does not decide the legal rule. Ask if you are unsure.
""",
                ),
                lesson(
                    'Back Up the Master Records',
                    'Keeping a copy that is not only inside the tool.',
                    """
## Export or back up on a set day

A backup that depends on memory will be skipped.

## Keep the backup somewhere the daily tool failure cannot reach

A copy on the same broken account is not a backup.

## Write what is included

Customers, orders, money, and files.

## Limit who can open the backup

A backup is still a record.
""",
                ),
                lesson(
                    'Restore Once, Before You Need To',
                    'Proving the backup can be opened.',
                    """
## Open the backup

A file you have never opened may be empty.

## Restore one record into a safe place

The test should not overwrite the live master.

## Write how long the restore took

A restore that takes a week is a business risk.

## Fix a failed test before you add customers

Growth on an untested backup is a larger loss waiting.
""",
                ),
            ],
            quiz(
                6,
                'Access and Backups',
                'Four questions on listing access, backing up master records, and testing a restore.',
                [
                    question(
                        'What should an access list show?',
                        [
                            'Only the tool names',
                            'Each person, and what they can see or change',
                            'One shared password',
                            'Only current staff, with old logins left open',
                        ],
                        1,
                    ),
                    question(
                        'When should a backup run?',
                        [
                            'When someone remembers',
                            'On a set day',
                            'Only after a loss',
                            'Only on the same account as the live tool',
                        ],
                        1,
                    ),
                    question(
                        'Why open the backup?',
                        [
                            'Because a file never opened may be empty',
                            'Because opening replaces access control',
                            'Because restores should overwrite the live master',
                            'Because growth can wait for nothing',
                        ],
                        0,
                    ),
                    question(
                        'What should you do if the restore test fails?',
                        [
                            'Add customers anyway',
                            'Fix it before you grow',
                            'Delete the master',
                            'Share the password',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                'List Access and Test a Restore',
                [
                    'Each tool, each person, and what they can see or change.',
                    'Access you removed, and any shared password you replaced.',
                    'The backup day, what is included, and where the backup lives.',
                    'The restore test: what you opened, and how long it took.',
                    'Any data duty you still need to confirm.',
                ],
            ),
        ),
        module(
            7,
            'Maintain What You Already Run',
            'Keeping the current tools working before adding another.',
            [
                lesson(
                    'Write the Maintenance the Tools Need',
                    'Listing updates, renewals, and checks.',
                    """
## Module 3 said maintain what you built

A tool that is never updated or paid for will fail at a bad time.

## Write the renewal date and who pays

A missed payment can lock the records.

## Write the check

Can people still log in, can orders still arrive, and does the backup still run?

## Name the owner of maintenance

A tool with no owner is unmaintained.
""",
                ),
                lesson(
                    'Fix the Failure You Already Have',
                    'Repairing a known break before a new purchase.',
                    """
## List the breaks

A failed payment, a missed message, a duplicate record, or a login nobody can use.

## Fix the break that stops a customer or loses a record first

A cosmetic issue can wait.

## Write the repair

What failed, what you changed, and how you checked.

## Do not buy a new tool to avoid a repair

The new tool will inherit the same habit.
""",
                ),
                lesson(
                    'Retire a Tool That No Longer Earns Its Place',
                    'Removing a tool that duplicates another, or that nobody uses.',
                    """
## Compare the tool with the job

If the job is done elsewhere, the extra tool is a cost and a second copy.

## Export the records before you close it

A closed tool can take the only copy with it.

## Remove the access

An unused tool with live logins is still a risk.

## Tell the people who used it

A silent retirement creates a private copy.
""",
                ),
            ],
            quiz(
                7,
                'Maintenance',
                'Four questions on renewal dates, fixing known breaks, and retiring unused tools.',
                [
                    question(
                        'What should maintenance include?',
                        [
                            'Only new purchases',
                            'Renewal dates, a check, and a named owner',
                            'Only a logo',
                            'Nothing if the tool is popular',
                        ],
                        1,
                    ),
                    question(
                        'Which break should be fixed first?',
                        [
                            'A cosmetic issue',
                            'A break that stops a customer or loses a record',
                            'A break nobody has written down',
                            'A new feature request',
                        ],
                        1,
                    ),
                    question(
                        'What should you do before closing a tool?',
                        [
                            'Delete it immediately',
                            'Export the records',
                            'Leave the logins open',
                            'Tell nobody',
                        ],
                        1,
                    ),
                    question(
                        'Why not buy a new tool to avoid a repair?',
                        [
                            'Because the new tool will inherit the same habit',
                            'Because repairs are never needed',
                            'Because exports are unnecessary',
                            'Because owners are unnecessary',
                        ],
                        0,
                    ),
                ],
            ),
            assignment(
                7,
                'Maintain the Current Stack',
                [
                    'Each tool, its renewal date, its check, and its owner.',
                    'The known breaks, and the one you fixed first.',
                    'The repair note: what failed, what changed, and how you checked.',
                    'Any tool you retired, and the export you took first.',
                    'The access you removed after retirement.',
                ],
            ),
        ),
        module(
            8,
            'The Capstone Stack Review',
            'Reviewing the job, the master records, access, backups, and whether the stack still fits.',
            [
                lesson(
                    'Start From the Jobs, Not the Tools',
                    'Checking that each tool still serves a named job.',
                    """
## Module 3 ended with the capstone

List the jobs, then the tool for each.

## Mark a tool with no job

That tool is a candidate to retire.

## Mark a job with no working tool

That job is the next decision, and buying comes before building.

## Write the monthly cost of the whole stack

A stack that grew one tool at a time can become the largest cost.
""",
                ),
                lesson(
                    'Check the Records, the Access, and the Backup',
                    'Repeating the three checks that protect the business.',
                    """
## Is each master record still the only copy?

A new private list is a drift.

## Is the access list still true?

People join and leave.

## Did the last restore test work?

If it did not, that is the first repair.

## Are personal data duties still confirmed?

A new tool or a new country can change the question. Ask if unsure.
""",
                ),
                lesson(
                    'Choose One Change',
                    'Leaving the review with one action.',
                    """
## Choose the change that protects a record or unblocks a job

A decorative tool can wait.

## Write what you will buy, repair, or retire

One action.

## Do not build unless the buy option has failed on the real job

Module 1 still applies.

## Set the next review date

A stack without a review grows by accident.
""",
                ),
            ],
            quiz(
                8,
                'The Stack Review',
                'Four questions on matching tools to jobs, checking records and backups, and choosing one change.',
                [
                    question(
                        'What should the review start from?',
                        [
                            'The tool logos',
                            'The jobs, then the tool for each',
                            'A new build',
                            'The largest bundle',
                        ],
                        1,
                    ),
                    question(
                        'What should you do with a tool that has no job?',
                        [
                            'Keep it quietly',
                            'Treat it as a candidate to retire',
                            'Give it more access',
                            'Skip the backup',
                        ],
                        1,
                    ),
                    question(
                        'What is the first repair if the restore test failed?',
                        [
                            'A decorative change',
                            'The backup and restore',
                            'A new build',
                            'A second private list',
                        ],
                        1,
                    ),
                    question(
                        'When should you build?',
                        [
                            'Before trying an existing tool',
                            'Only after the buy option has failed on the real job',
                            'Whenever a tool has no job',
                            'Instead of a review',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                'Hold the Capstone Stack Review',
                [
                    'The jobs, the tool for each, and any tool with no job.',
                    'The monthly cost of the stack.',
                    'Whether master records, access, and the last restore test still hold.',
                    'Any data duty you need to confirm again.',
                    'The one change, and the next review date.',
                ],
            ),
        ),
    ],
    "ENT-401": [
        module(
            4,
            'The Cost Before the Offer',
            'Counting the full cost of a hire before an offer is made.',
            [
                lesson(
                    'This Remains Education, Not Advice',
                    'Repeating that employment rules differ by place, and that this course does not decide a hiring question.',
                    """
## Module 1 said read this first

Pay, tax, leave, and dismissal rules differ by country and sometimes by region. This lesson helps you count costs and list questions. It does not tell you what you must offer.

## A cost you have not counted is still a cost

An offer made on wages alone can surprise the business.

## Write the place where the person will work

The rules follow that place, and sometimes the place of the business.

## Do not copy another employer's offer

Their place, role, and advice may be different.
""",
                ),
                lesson(
                    'Count More Than the Wage',
                    'Listing pay, employer costs, equipment, time, and the cost of a hire that does not work.',
                    """
## Module 1 said the full cost

Write the wage, then the costs that sit on top of it. Confirm which costs apply. Do not invent a rate.

## Include equipment, software, and training time

A person cannot start with no tools and no hours from you.

## Include the weeks before the person is fully useful

Those weeks still cost money.

## Write the cost of ending the hire if it fails

Confirm what ending a hire requires. Do not guess.
""",
                ),
                lesson(
                    'Decide Whether the Business Can Carry the Cost',
                    'Comparing the full cost with cash the business can rely on.',
                    """
## Use cash you can see, not a hoped-for sale

A hire funded by a hope is a risk to the person and the business.

## Write how many months the cost can be carried

If the number is short, the hire waits.

## A contractor and an employee are not the same cost or the same rules

Confirm which arrangement you are actually making.

## If you cannot explain the cost, do not make the offer

The next modules assume the cost is known.
""",
                ),
            ],
            quiz(
                4,
                'The Full Cost',
                'Four questions on counting hire costs, not inventing rates, and waiting if the business cannot carry them.',
                [
                    question(
                        'What does this course decide?',
                        [
                            'What you must offer',
                            'How to count costs and list questions before advice',
                            "That another employer's offer is safe to copy",
                            'That employment rules are the same everywhere',
                        ],
                        1,
                    ),
                    question(
                        'What belongs in the full cost?',
                        [
                            'Only the wage',
                            'Pay, confirmed employer costs, equipment, training time, and the early weeks',
                            'Only a hoped-for sale',
                            'Only the job title',
                        ],
                        1,
                    ),
                    question(
                        'What should you do about employer cost rates?',
                        [
                            'Invent them',
                            'Confirm which costs apply',
                            'Ignore them',
                            'Copy a rate from another country',
                        ],
                        1,
                    ),
                    question(
                        'When should you make the offer?',
                        [
                            'When the wage alone looks affordable',
                            'When the full cost can be carried, and you can explain it',
                            'When a hoped-for sale might arrive',
                            'Before you know the place of work',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                'Count the Cost of One Hire',
                [
                    'The note that this course is not employment or tax advice.',
                    'The place where the person will work.',
                    'The full cost: pay, costs you confirmed, equipment, training time, and early weeks.',
                    'How many months the business can carry that cost from cash it can see.',
                    'Whether you are hiring an employee or engaging a contractor, and the question you still need confirmed.',
                ],
            ),
        ),
        module(
            5,
            'A Role Written Down',
            'Writing the work, the result, and the limit before anyone is interviewed.',
            [
                lesson(
                    'Write the Result, Not a List of Virtues',
                    'Describing what the person must achieve.',
                    """
## Module 1 said define the role

A role is the work and the result, not a wish for a perfect person.

## Write the result for the first three months

A result with no time is hard to judge.

## Write the tasks that produce that result

Keep the list to the work that matters.

## Write what the person will not decide alone

A limit protects the hire and the business.
""",
                ),
                lesson(
                    'Write the Hours, the Place, and the Pay Range',
                    'Putting the practical terms where a candidate can see them.',
                    """
## Say the hours and the place

A role that hides the hours wastes everyone's time.

## Write the pay range you counted in the last module

A range with no cost behind it is a guess.

## Say what equipment and support you will provide

A candidate should not discover missing tools after starting.

## Confirm any term you are legally required to state

If you are unsure, ask before you publish the role.
""",
                ),
                lesson(
                    'Use the Written Role in Every Conversation',
                    'Keeping interviews and offers tied to the same role.',
                    """
## Share the role before the interview

A candidate should know the work.

## Do not change the role during the interview to suit a liked candidate

A changed role needs a new written version.

## Keep the written role with the later offer

The offer should match the role.

## If the work changes, rewrite the role

An old role will be used to judge the wrong work.
""",
                ),
            ],
            quiz(
                5,
                'The Written Role',
                'Four questions on writing results, stating practical terms, and keeping the role stable.',
                [
                    question(
                        'What is a role?',
                        [
                            'A list of virtues',
                            'The work, the result, and the limit',
                            'A job title alone',
                            'A hope',
                        ],
                        1,
                    ),
                    question(
                        'What should the first three months include?',
                        [
                            'No result',
                            'A result with a time',
                            'Only a personality description',
                            'An unstated pay range',
                        ],
                        1,
                    ),
                    question(
                        'What should a candidate see before interview?',
                        [
                            'Hidden hours',
                            'The hours, the place, the pay range, and the support',
                            'Only the company slogan',
                            'A role that changes to suit them',
                        ],
                        1,
                    ),
                    question(
                        'What should you do if the work changes?',
                        [
                            'Keep judging against the old role',
                            'Rewrite the role',
                            'Hide the change',
                            'Skip the offer match',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                'Write One Role',
                [
                    'The result for the first three months.',
                    'The tasks, and what the person will not decide alone.',
                    'The hours, the place, the pay range, and the support.',
                    'Any term you still need to confirm before publishing.',
                    'Where the written role will be kept with the later offer.',
                ],
            ),
        ),
        module(
            6,
            'Interview Against the Role',
            'Asking every candidate about the same work, and deciding from evidence.',
            [
                lesson(
                    'Ask the Same Questions',
                    'Using the written role so candidates are compared fairly.',
                    """
## Module 3 said interviewing and deciding

Write questions that ask for examples of the work.

## Ask every candidate the same core questions

A different interview for each person cannot be compared.

## Write the answers

Memory after four interviews will mix people together.

## Do not ask about matters the role does not need

Confirm which questions you must not ask. If unsure, ask before you interview.
""",
                ),
                lesson(
                    'Look for Evidence, Not Ease',
                    'Separating a pleasant conversation from proof the person can do the work.',
                    """
## A likeable candidate is not yet a capable one

Ask for a past example, or a short task tied to the role.

## A short task must be fair and related to the work

Do not use a task to get free work.

## Write what good looks like before the interviews

A standard written afterwards will bend.

## Include a second reader if you can

One impression is easy to over-trust.
""",
                ),
                lesson(
                    'Decide Against the Written Standard',
                    'Choosing, or deciding not to hire, from the notes.',
                    """
## Compare each candidate with the role, not with each other only

The best of a weak set may still not meet the role.

## Write the reason

Why this person, or why nobody yet.

## Do not promise the job in the room

An offer follows the decision and the confirmed terms.

## Tell unsuccessful candidates

Silence is a poor ending to a fair process.
""",
                ),
            ],
            quiz(
                6,
                'Interviewing',
                'Four questions on the same questions, evidence, a written standard, and deciding against the role.',
                [
                    question(
                        'Why ask every candidate the same core questions?',
                        [
                            'So they can be compared',
                            'So notes are unnecessary',
                            'So the role can change in the room',
                            'So questions unrelated to the role can be added',
                        ],
                        0,
                    ),
                    question(
                        'What should you look for?',
                        [
                            'Only ease in conversation',
                            'Evidence the person can do the work',
                            'A free piece of work',
                            'A standard written after the interviews',
                        ],
                        1,
                    ),
                    question(
                        'What should you compare a candidate with?',
                        [
                            'Only the other candidates',
                            'The written role and the standard',
                            'A hoped-for personality',
                            'The wage alone',
                        ],
                        1,
                    ),
                    question(
                        'What should you not do in the interview room?',
                        [
                            'Take notes',
                            'Promise the job',
                            'Ask about the work',
                            'Use the written questions',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                'Interview One Role Fairly',
                [
                    'The core questions, tied to the written role.',
                    'Any question you confirmed you must not ask.',
                    'The standard for a good answer, written before the interviews.',
                    'Notes from the interviews, or the plan for taking them.',
                    'The decision rule: compare with the role, write the reason, and do not promise the job in the room.',
                ],
            ),
        ),
        module(
            7,
            'The First Month Has a Plan',
            'Giving a new hire a written first month, with access, tasks, and a check-in.',
            [
                lesson(
                    'Prepare Before the First Day',
                    'Having the terms, the tools, and the first tasks ready.',
                    """
## Module 2 said before they start

Confirm the steps that must happen before work begins. Do not guess.

## Prepare access, equipment, and the written role

A first day spent waiting is a poor start.

## Name who meets the person

A new hire should not arrive to an empty plan.

## Keep the signed papers

Module 2 said keep records. Store them where they can be found.
""",
                ),
                lesson(
                    'Write the First Month',
                    'Listing what the person should learn, do, and not do alone.',
                    """
## Module 3 said onboarding

Write the first week and the first month.

## Give one real task early

A month of only watching does not show whether the role fits.

## Say what they must not do alone yet

A limit is support, not distrust.

## Set the check-in dates

A check-in with no date will be skipped.
""",
                ),
                lesson(
                    'Check the Role Against the First Month',
                    'Seeing whether the written role matched the work.',
                    """
## Ask what was unclear

The answer repairs the role or the onboarding.

## Compare the work with the three-month result

Early signs matter, and so does patience.

## Write any gap in tools, access, or training

A gap you caused is not a failure of the hire.

## If the arrangement itself is in doubt, get advice

This course does not decide employment status or dismissal.
""",
                ),
            ],
            quiz(
                7,
                'The First Month',
                'Four questions on preparing the start, writing the first month, and checking the role against the work.',
                [
                    question(
                        'What should be ready before the first day?',
                        [
                            'An empty plan',
                            'Confirmed start steps, access, equipment, and the written role',
                            'Only a welcome message',
                            'Unstored papers',
                        ],
                        1,
                    ),
                    question(
                        'What should the first month include?',
                        [
                            'Only watching',
                            'What to learn, one real task, limits, and check-in dates',
                            'No check-in',
                            'Tasks outside the role with no note',
                        ],
                        1,
                    ),
                    question(
                        'What is a gap you caused?',
                        [
                            'A missing tool, access, or piece of training',
                            'Proof the hire failed',
                            'A reason to skip the check-in',
                            'A reason to change the role silently',
                        ],
                        0,
                    ),
                    question(
                        'What should you do if the arrangement itself is in doubt?',
                        [
                            'Guess',
                            'Get advice',
                            'Ignore the records',
                            'Decide the legal status from this course',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                'Write the First-Month Plan',
                [
                    'The start steps you confirmed, and the papers you will keep.',
                    'Access, equipment, and who meets the person.',
                    'The first week and the first month, including one real task and the limits.',
                    'The check-in dates.',
                    'How you will record gaps in tools, training, or the role.',
                ],
            ),
        ),
        module(
            8,
            'Take the Hiring Questions to a Professional',
            'Preparing the cost, the role, and the open employment questions for advice.',
            [
                lesson(
                    'Take the Cost and the Role',
                    'Bringing the numbers and the written job to the meeting.',
                    """
## Take the full cost

Advice about a hire starts from what the business will carry.

## Take the written role and the proposed terms

A vague role produces vague advice.

## Take the place of work

The rules follow that place.

## Say whether you are considering an employee or a contractor

The question changes the advice.
""",
                ),
                lesson(
                    'Ask What You Must Do Before and After the Start',
                    'Leaving with steps you can repeat.',
                    """
## Ask what must happen before the person starts

Write the answer.

## Ask what the offer must contain

A missing term can become a dispute.

## Ask what records you must keep

Module 2 said records matter. Confirm which ones.

## Ask again if the answer is not plain

A plain answer is the point of the meeting.
""",
                ),
                lesson(
                    'Keep the Habits After the Meeting',
                    'Cost, written role, fair interview, planned first month, and ask.',
                    """
## Write the answers the same day

Update the cost or the role if the advice changes them.

## Do not make the offer until the required steps are clear

Speed is not a substitute for a confirmed step.

## Keep the interview notes and the records

A later question will ask for them.

## This course still does not decide the hire

It prepares the questions. The professional answers them.
""",
                ),
            ],
            quiz(
                8,
                'The Hiring Meeting',
                'Four questions on taking the cost and role to an adviser, recording required steps, and keeping the habits.',
                [
                    question(
                        'What should you take to the meeting?',
                        [
                            'A vague idea of a helper',
                            'The full cost, the written role, the proposed terms, and the place of work',
                            'Only the wage',
                            'Nothing until after the offer',
                        ],
                        1,
                    ),
                    question(
                        'Which answers should you be able to repeat?',
                        [
                            'Only that hiring is allowed somewhere',
                            'What must happen before the start, what the offer must contain, and what records to keep',
                            "Only the adviser's name",
                            'Only the pay range',
                        ],
                        1,
                    ),
                    question(
                        'When should you make the offer?',
                        [
                            'Before the required steps are clear',
                            'After the required steps are clear and written',
                            'During the first interview',
                            'Before the cost is counted',
                        ],
                        1,
                    ),
                    question(
                        'What does this course still not do?',
                        [
                            'Help you count the cost',
                            'Decide the employment question',
                            'Help you write the role',
                            'Help you plan the first month',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                'Hold the Hiring Advice Meeting',
                [
                    'The papers you took: full cost, written role, proposed terms, and place of work.',
                    'Whether the question is an employee or a contractor.',
                    'The answers: steps before the start, what the offer must contain, and records to keep.',
                    'Any change to the cost or the role after advice.',
                    'The habits you will keep: cost, written role, fair interview, planned first month, and ask.',
                ],
            ),
        ),
    ],
    "ENT-402": [
        module(
            4,
            'Hand Over the Outcome, Not Only the Task',
            'Giving a person the result, the limit, and the check, instead of a stream of instructions.',
            [
                lesson(
                    'Write the Outcome',
                    'Saying what done looks like, and by when.',
                    """
## Module 1 said delegating properly

A task without an outcome leaves the person guessing.

## Write the result in one sentence

If you cannot, you are not ready to hand it over.

## Write the date

An outcome with no date drifts.

## Write how you will know it is done

A check you have not named will become a surprise.
""",
                ),
                lesson(
                    'Write the Limit',
                    'Saying what the person may decide, and what must come back to you.',
                    """
## Module 1 said clarity and expectations

A person who does not know the limit will either freeze or overreach.

## Name the decisions they can make

Spending, promises to customers, and changes to a published price are common limits.

## Name when they must ask

The ask should be early, not after the promise is made.

## Do not keep the limit only in your head

A spoken limit will be remembered differently.
""",
                ),
                lesson(
                    'Stay Available Without Taking the Work Back',
                    'Checking at agreed points, and not redoing the task in silence.',
                    """
## Agree the check-in

A mid-point and a finish are often enough.

## Ask what is blocked

A block you can remove is your job.

## Do not quietly redo the work

Redoing teaches the person that the handover was not real.

## If the outcome was unclear, repair the outcome

Blame the handover before you blame the person.
""",
                ),
            ],
            quiz(
                4,
                'Handing Over Outcomes',
                'Four questions on writing an outcome, setting a limit, and checking without taking the work back.',
                [
                    question(
                        'What should a handover include?',
                        [
                            'Only a task name',
                            'The outcome, the date, and how you will know it is done',
                            'A stream of instructions with no result',
                            'A limit kept only in your head',
                        ],
                        1,
                    ),
                    question(
                        'Why write the limit?',
                        [
                            'So the person knows what they may decide and when they must ask',
                            'So they never ask',
                            'So the outcome can stay vague',
                            'So you can redo the work quietly',
                        ],
                        0,
                    ),
                    question(
                        'What should you do at a check-in?',
                        [
                            'Redo the work',
                            'Ask what is blocked',
                            'Change the outcome without saying so',
                            'Skip the date',
                        ],
                        1,
                    ),
                    question(
                        'If the outcome was unclear, what should you repair first?',
                        [
                            "The person's character",
                            'The handover',
                            'The check-in by cancelling it',
                            'The limit by removing it',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                'Hand Over One Outcome',
                [
                    'The outcome, the date, and how you will know it is done.',
                    'The decisions the person may make, and when they must ask.',
                    'The check-in points.',
                    'One block you removed, or the kind of block you will remove.',
                    'What you will not take back and redo in silence.',
                ],
            ),
        ),
        module(
            5,
            'Feedback on the Work',
            'Talking about the work soon, with a specific example, and a clear next step.',
            [
                lesson(
                    'Give Feedback Close to the Work',
                    'Speaking while the example is still clear.',
                    """
## Module 2 said giving feedback

Feedback a month later is hard to use.

## Name the work, not the person's worth

A specific example can be acted on. A label cannot.

## Say what to keep, and what to change

Only correction leaves the person guessing what was already good.

## Choose a private moment for correction

A public correction is often heard as a verdict.
""",
                ),
                lesson(
                    'Ask for Their Account First',
                    'Hearing what they thought the outcome was, before you judge it.',
                    """
## Ask what they were trying to do

The gap may be the handover, not the effort.

## Listen before you explain

A prepared speech can miss the fact.

## Agree the next step

Feedback without a next step is only a mood.

## Write the next step if the work matters

A spoken next step is easy to remember differently.
""",
                ),
                lesson(
                    'Make Feedback a Habit, Not an Event',
                    'Using short, regular feedback so problems do not pile up.',
                    """
## A regular check-in is not surveillance

It is a short look at outcomes and blocks.

## Do not save every comment for a yearly review

A pile of old comments is hard to hear.

## Ask for feedback on your own handover

The manager's clarity is part of the work.

## Keep the tone on the work

Module 2 said culture. Culture is what happens in these ordinary conversations.
""",
                ),
            ],
            quiz(
                5,
                'Feedback',
                'Four questions on timely, specific feedback, hearing the other account, and making feedback regular.',
                [
                    question(
                        'When should feedback be given?',
                        [
                            'A month later',
                            'Close to the work, while the example is clear',
                            'Only at a yearly review',
                            'Only in public',
                        ],
                        1,
                    ),
                    question(
                        'What should feedback name?',
                        [
                            "The person's worth",
                            'The work, a specific example, what to keep, and what to change',
                            'Only a label',
                            'Only correction',
                        ],
                        1,
                    ),
                    question(
                        'Why ask for their account first?',
                        [
                            'Because the gap may be the handover',
                            'Because listening replaces the next step',
                            'Because notes are unnecessary',
                            'Because the outcome does not matter',
                        ],
                        0,
                    ),
                    question(
                        'What should a regular check-in look at?',
                        [
                            "Every hour of the person's day",
                            'Outcomes and blocks',
                            'Only old comments',
                            "Only the manager's mood",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                'Give Feedback on One Piece of Work',
                [
                    'The work, and the specific example.',
                    'What to keep, and what to change.',
                    'What they said they were trying to do.',
                    'The agreed next step.',
                    'The regular check-in, and the feedback you asked for on your own handover.',
                ],
            ),
        ),
        module(
            6,
            'A Problem Named Early',
            'Seeing a gap between the work and the role, and naming it before it hardens.',
            [
                lesson(
                    'Compare the Work With the Written Role',
                    'Using the role and the outcomes, not a mood.',
                    """
## Module 3 said diagnose the problem

Write what was expected, and what happened.

## Look for a pattern, not one hard day

One miss is a conversation. A pattern is a problem to name.

## Check whether the handover, the tools, or the training failed

Not every gap is a failure of effort.

## Do not wait for a perfect moment

An unnamed problem grows.
""",
                ),
                lesson(
                    'Name the Problem in a Private Conversation',
                    'Saying the gap plainly, and asking for their account.',
                    """
## Say the expected result and the actual result

A vague worry cannot be answered.

## Ask what got in the way

The answer may change the repair.

## Agree one change and a review date

A conversation with no next step is unfinished.

## Write a short note

Date, gap, agreed change, and review date.
""",
                ),
                lesson(
                    'Do Not Skip to a Formal Ending',
                    'Using the early conversation before a formal process, and getting advice when a formal step may be needed.',
                    """
## Module 3 said managing performance formally

A formal step has rules. Confirm what applies before you start one.

## An early naming is not a formal warning

Do not pretend a conversation was a legal step.

## If the problem continues, get advice before the next step

This course does not decide a dismissal.

## Keep the notes

A later process will ask what was said and when.
""",
                ),
            ],
            quiz(
                6,
                'Naming a Problem',
                'Four questions on comparing work with the role, naming a gap early, and not skipping to a formal ending.',
                [
                    question(
                        'What should you compare?',
                        [
                            'A mood',
                            'The expected result and what happened',
                            'Only one hard day',
                            'A personality label',
                        ],
                        1,
                    ),
                    question(
                        'What should an early conversation include?',
                        [
                            'A vague worry',
                            'The expected result, the actual result, one change, and a review date',
                            'A public verdict',
                            'A pretended legal warning',
                        ],
                        1,
                    ),
                    question(
                        'What should you check before blaming effort?',
                        [
                            'Whether the handover, tools, or training failed',
                            'Whether the problem can stay unnamed',
                            'Whether notes can be skipped',
                            'Whether advice is never needed',
                        ],
                        0,
                    ),
                    question(
                        'What should you do if a formal step may be needed?',
                        [
                            'Guess the rules',
                            'Get advice before you start it',
                            'Treat this course as the decision',
                            'Delete the notes',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                'Name One Gap Early',
                [
                    'The expected result, and what happened.',
                    'Whether it is one miss or a pattern.',
                    'Whether the handover, tools, or training contributed.',
                    'The private conversation: their account, the agreed change, and the review date.',
                    'The note you kept, and when you would get advice before a formal step.',
                ],
            ),
        ),
        module(
            7,
            'When the Role No Longer Fits',
            'Deciding what to do when the work, the person, or the business has changed.',
            [
                lesson(
                    'Say What Has Changed',
                    'Separating a changed business from a person who was never given a clear role.',
                    """
## The work may have outgrown the role

A role written last year may no longer be the job.

## The person may need a different role

A poor fit for one role is not a verdict on the person.

## Write the change

New work, removed work, or a result that is no longer needed.

## Do not leave the person on an old role in silence

Silence becomes a performance problem that you created.
""",
                ),
                lesson(
                    'Rewrite the Role or Agree a Different One',
                    'Putting the new work in writing, and checking the person can do it.',
                    """
## Rewrite the outcome, the limit, and the check

A changed role needs the same clarity as a new one.

## Ask whether training or time would close the gap

Not every mismatch is permanent.

## Set a review date

A new role needs a fair chance to be learned.

## Do not change pay, hours, or duties without confirming what the rules require

Get advice before a change that affects terms.
""",
                ),
                lesson(
                    'End a Role Cleanly When It Cannot Continue',
                    'Preparing an ending with records, advice, and respect.',
                    """
## Module 3 said endings

An ending needs advice on the steps. Do not invent them.

## Keep the notes of the earlier conversations

An ending should not be the first time the problem was named.

## Say the decision plainly, in private

A vague ending leaves the person unable to act.

## Collect access and hand over the work

The business still has to run the day after.
""",
                ),
            ],
            quiz(
                7,
                'A Role That No Longer Fits',
                'Four questions on naming a changed role, rewriting it, and ending cleanly with advice.',
                [
                    question(
                        'What should you do if the work has changed?',
                        [
                            'Leave the person on the old role in silence',
                            'Write the change and rewrite the role',
                            'Treat the change as a character fault',
                            'Skip the review date',
                        ],
                        1,
                    ),
                    question(
                        'What should a rewritten role include?',
                        [
                            'Only a new title',
                            'The outcome, the limit, the check, and a review date',
                            'A silent change of pay',
                            'No chance to learn',
                        ],
                        1,
                    ),
                    question(
                        'What should you do before changing terms?',
                        [
                            'Guess',
                            'Confirm what the rules require, and get advice',
                            'Change them in a public message',
                            'Ignore earlier notes',
                        ],
                        1,
                    ),
                    question(
                        'What should an ending include?',
                        [
                            'A vague public hint',
                            'Advice on the steps, a plain private decision, and a handover of work and access',
                            'No records',
                            'The first mention of the problem',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                'Review One Role That May No Longer Fit',
                [
                    'What has changed in the work, the person, or the business.',
                    'Whether the old role was left in place in silence.',
                    'The rewritten role, or the reason a different role is needed.',
                    'The review date, and any term change you will not make without advice.',
                    'If an ending is possible: the earlier notes, and the advice you will get before the steps.',
                ],
            ),
        ),
        module(
            8,
            'The Management Week Review',
            'Reviewing handovers, feedback, early problems, and roles once a week.',
            [
                lesson(
                    'Look at the Outcomes You Handed Over',
                    'Checking which outcomes are done, blocked, or unclear.',
                    """
## List the outcomes

For each, write done, blocked, or unclear.

## Repair an unclear outcome

Do not leave it for another week.

## Remove a block that is yours to remove

A waiting person is a management failure.

## Do not add a new handover on top of an unclear one

Clarity first.
""",
                ),
                lesson(
                    'Look at Feedback and Early Problems',
                    'Checking that feedback happened, and that gaps were named.',
                    """
## Did each person hear what to keep and what to change?

Silence is not feedback.

## Is any gap still unnamed?

Name it this week.

## Is a review date due?

Hold the review. Do not let the date pass.

## Are the notes stored?

A week with no notes will be remembered badly.
""",
                ),
                lesson(
                    'Look at Your Own Part',
                    'Checking whether you took work back, changed limits, or avoided a conversation.',
                    """
## Did you redo work you had handed over?

Write why, and what you will do instead.

## Did you change a limit without saying so?

Say it this week.

## Did you avoid a conversation because it was uncomfortable?

Book it.

## Choose one repair for next week

A review with no repair is a diary entry.
""",
                ),
            ],
            quiz(
                8,
                'The Management Week',
                "Four questions on reviewing outcomes, feedback, unnamed gaps, and the manager's own part.",
                [
                    question(
                        'What should each handed-over outcome be marked?',
                        [
                            'Only interesting',
                            'Done, blocked, or unclear',
                            'Ignored',
                            'Redone in silence',
                        ],
                        1,
                    ),
                    question(
                        'What should you do with an unnamed gap?',
                        [
                            'Leave it another week',
                            'Name it this week',
                            'Make it public first',
                            'Delete the role',
                        ],
                        1,
                    ),
                    question(
                        'What should you do if a review date is due?',
                        [
                            'Let it pass',
                            'Hold the review',
                            'Change the role silently',
                            'Skip the notes',
                        ],
                        1,
                    ),
                    question(
                        'What should the review leave?',
                        [
                            'No action',
                            'One repair for next week',
                            'A new handover on top of an unclear one',
                            'A list of moods',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                'Hold the Management Week Review',
                [
                    'Each outcome: done, blocked, or unclear.',
                    'The unclear outcome you repaired, and the block you removed.',
                    'Whether feedback happened, and any gap you named.',
                    'Any review date you held, and where the notes are stored.',
                    'Your own repair for next week.',
                ],
            ),
        ),
    ],
    "ENT-403": [
        module(
            4,
            'Decide Whether to Raise at All',
            'Checking whether outside money is needed, and what it would be for, before any conversation.',
            [
                lesson(
                    'Write What the Money Would Do',
                    'Naming the use of funds before talking about investors.',
                    """
## Module 1 said the honest starting point

Money is useful only if the use is clear.

## Write the job the money would pay for

Hiring, stock, a product, or a market. Not a vague wish to grow.

## Write what happens if the money does not arrive

A business that can continue without the raise is in a different conversation.

## Do not raise because other founders are raising

Their business, timing, and terms may be different.
""",
                ),
                lesson(
                    'Check Whether the Business Is Ready to Be Examined',
                    'Seeing whether records, customers, and the story can survive questions.',
                    """
## Module 1 said before you talk to anybody

An investor will ask for numbers, customers, and the use of funds.

## If the records are not ready, the raise waits

A conversation that exposes weak records is expensive.

## Write the questions you cannot yet answer

Those questions are the preparation.

## A raise does not repair a product nobody wants

Fix the offer before you sell a share of it.
""",
                ),
                lesson(
                    'Know What You Would Be Giving',
                    'Remembering that investment is a sale of part of the business, not a prize.',
                    """
## Module 1 said what you are actually selling

Outside money usually takes ownership, rights, or both.

## Write what you are not willing to give

Control, a veto, or a personal guarantee. Confirm the terms later with advice.

## Debt and investment are different

A loan is repaid. An investment usually is not. Do not treat them as the same.

## This course is not investment advice

It helps you prepare questions. It does not tell you to raise.
""",
                ),
            ],
            quiz(
                4,
                'Whether to Raise',
                'Four questions on the use of funds, readiness, and remembering that investment sells part of the business.',
                [
                    question(
                        'What should you write before a raise?',
                        [
                            'A vague wish to grow',
                            'The job the money would pay for, and what happens if it does not arrive',
                            "Only other founders' news",
                            'Only a hoped-for valuation',
                        ],
                        1,
                    ),
                    question(
                        'When should the raise wait?',
                        [
                            'When records cannot survive questions',
                            'When the use of funds is clear',
                            'When the product is wanted',
                            'When questions can be answered',
                        ],
                        0,
                    ),
                    question(
                        'What is outside investment usually?',
                        [
                            'A prize with no cost',
                            'A sale of ownership, rights, or both',
                            'The same as a loan',
                            'A repair for a product nobody wants',
                        ],
                        1,
                    ),
                    question(
                        'What does this course decide?',
                        [
                            'That you should raise',
                            'How to prepare the questions before advice',
                            'The valuation',
                            'The legal terms',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                'Decide Whether a Raise Is Needed',
                [
                    'The job the money would pay for.',
                    'What the business will do if the money does not arrive.',
                    'Whether records, customers, and the offer can survive questions.',
                    'The questions you cannot yet answer.',
                    'What you are not willing to give, and the note that this course is not investment advice.',
                ],
            ),
        ),
        module(
            5,
            'Dilution in Plain Numbers',
            'Writing how ownership changes when new shares are issued, without treating the example as a valuation.',
            [
                lesson(
                    'Start From Who Owns What Now',
                    'Writing the current owners and their shares before any new money.',
                    """
## Module 2 said dilution

Dilution means your share of the business falls when new shares are issued.

## Write the current owners and percentages

A conversation about dilution without the starting ownership is a guess.

## Include promises that may become shares

Options or promised shares can change the picture. Confirm what exists.

## Use a simple example with made-up numbers

The example is for understanding. It is not your valuation.
""",
                ),
                lesson(
                    'Show the Ownership After New Shares',
                    'Calculating a plain before-and-after on the example.',
                    """
## Write the new shares and the new total

The old percentage falls because the total grows.

## Write each owner's new percentage

Include yourself.

## Do the same example with a larger issue of shares

A larger issue dilutes more.

## Do not treat a high valuation as protection

The percentage still falls if new shares are issued.
""",
                ),
                lesson(
                    'Ask What Else Changes Besides the Percentage',
                    'Noticing rights, control, and future raises.',
                    """
## A smaller percentage can come with new rights for the investor

The percentage is not the whole deal.

## A future raise can dilute you again

Write that the first raise is not the last possible change.

## Do not agree a number you cannot explain

If you cannot show the before and after, you are not ready.

## Take the real numbers to a qualified adviser

This lesson does not value your business or draft terms.
""",
                ),
            ],
            quiz(
                5,
                'Dilution',
                'Four questions on current ownership, a before-and-after example, and rights beyond the percentage.',
                [
                    question(
                        'What is dilution?',
                        [
                            'A rise in your share when new shares are issued',
                            'A fall in your share when new shares are issued',
                            'A loan repayment',
                            'A prize',
                        ],
                        1,
                    ),
                    question(
                        'What should you write first?',
                        [
                            'A hoped-for valuation',
                            'The current owners and percentages',
                            "Only the investor's name",
                            'A promise with no numbers',
                        ],
                        1,
                    ),
                    question(
                        'What happens to a percentage when the total number of shares grows?',
                        [
                            'It always stays the same',
                            'It falls if you receive none of the new shares',
                            'It becomes a loan',
                            'It stops mattering',
                        ],
                        1,
                    ),
                    question(
                        'What should you do with the real numbers?',
                        [
                            'Agree them if the valuation sounds high',
                            'Take them to a qualified adviser, and do not agree a number you cannot explain',
                            'Ignore rights',
                            'Treat the classroom example as your valuation',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                'Show Dilution on a Plain Example',
                [
                    'The current owners and percentages, including any promised shares you know of.',
                    'A made-up example: ownership before new shares.',
                    "The same example after new shares, with each owner's new percentage.",
                    'The same example with a larger issue of shares.',
                    'The rights you would ask an adviser about, besides the percentage.',
                ],
            ),
        ),
        module(
            6,
            'Read the Term Sheet Before You Celebrate',
            'Reading a proposed deal for money, ownership, control, and obligations.',
            [
                lesson(
                    'Find the Money and the Ownership',
                    'Writing how much is offered, and what share or rights are asked in return.',
                    """
## Module 3 said read a term sheet

Write the amount, the ownership, and whether the money arrives at once or in stages.

## A term sheet is usually not the final agreement

Do not treat it as finished, and do not ignore it.

## Write any condition that must be met before the money arrives

A condition can stop the deal.

## If a sentence is unclear, mark it

Do not celebrate a sentence you cannot explain.
""",
                ),
                lesson(
                    'Find Control and Future Obligations',
                    'Looking for votes, vetoes, board seats, and promises you must keep.',
                    """
## Write who decides what after the deal

A small list of vetoes can matter more than the percentage.

## Write what you must report, and how often

An obligation you cannot meet is a future dispute.

## Write what happens in a sale, a further raise, or a failure

Those sentences decide the hard days.

## Do not assume a standard term is harmless

Standard for whom, and in which place?
""",
                ),
                lesson(
                    'Take the Sheet to a Qualified Adviser Before You Sign',
                    'Using the marked questions, and not signing to keep momentum.',
                    """
## Take the sheet, the ownership table, and your questions

Advice starts from the document.

## Ask what you are giving, and what you must do

Those two answers should be plain.

## Ask what is missing

A short sheet can leave a hard point for later.

## Do not sign because a deadline was announced

A deadline is a reason to read carefully, not a reason to skip advice.
""",
                ),
            ],
            quiz(
                6,
                'The Term Sheet',
                'Four questions on money and ownership, control and obligations, and taking the sheet to an adviser.',
                [
                    question(
                        'What should you write from a term sheet?',
                        [
                            'Only the celebration',
                            'The amount, the ownership, the conditions, and any unclear sentence',
                            "Only the investor's name",
                            'Nothing, because it is not final',
                        ],
                        1,
                    ),
                    question(
                        'What can matter more than the percentage?',
                        [
                            'The logo',
                            'Votes, vetoes, and what you must do',
                            'The hoped-for valuation alone',
                            'A verbal promise',
                        ],
                        1,
                    ),
                    question(
                        'What should you do with an unclear sentence?',
                        [
                            'Ignore it',
                            'Mark it and ask',
                            'Sign anyway',
                            'Assume it is standard and harmless',
                        ],
                        1,
                    ),
                    question(
                        'What should you do before signing?',
                        [
                            'Skip advice to keep momentum',
                            'Take the sheet and questions to a qualified adviser',
                            'Treat the sheet as the final agreement',
                            'Agree a number you cannot explain',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                'Read One Proposed Deal',
                [
                    'The amount, the ownership, and whether money arrives at once or in stages.',
                    'Any condition before the money arrives, and any unclear sentence.',
                    'Who decides what, and what you must report.',
                    'What happens in a sale, a further raise, or a failure.',
                    'The questions you will take to a qualified adviser before signing.',
                ],
            ),
        ),
        module(
            7,
            'Choose the Investor, Not Only the Money',
            'Judging the person and the terms, not only the amount.',
            [
                lesson(
                    'Write What You Need Besides Money',
                    'Naming help, patience, and behaviour you can live with.',
                    """
## Module 3 said choosing and being chosen

Money from the wrong partner can cost more than a smaller raise.

## Write the help you actually need

Customers, hiring, a market, or only the money.

## Write the behaviour you will not accept

Pressure to hide numbers, or decisions made around you.

## A famous name is not a working relationship

Ask how they behave when a plan slips.
""",
                ),
                lesson(
                    'Ask for Evidence of That Behaviour',
                    'Speaking to founders they have already funded, where you can.',
                    """
## Ask what happened when results were late

The hard month shows the relationship.

## Ask whether reporting stayed reasonable

A heavy reporting load can consume the founder.

## Ask whether they kept their promises

A promise made in the raise should be checked.

## Write what you heard

A warm introduction is not evidence.
""",
                ),
                lesson(
                    'Be Willing to Decline',
                    'Saying no to money that comes with terms or behaviour you cannot carry.',
                    """
## A decline is a decision, not a failure

The wrong deal can be worse than a slower path.

## Decline if you cannot explain the terms

Unread terms are not a reason to proceed.

## Decline if the use of funds is no longer true

Money for a job you no longer need is a burden.

## Write the reason

The next conversation should start from a clear no.
""",
                ),
            ],
            quiz(
                7,
                'Choosing an Investor',
                'Four questions on what you need besides money, checking behaviour, and being willing to decline.',
                [
                    question(
                        'What should you judge besides the amount?',
                        [
                            'Only the fame',
                            'The help, the patience, and the behaviour',
                            'Only the speed',
                            'Only the hoped-for valuation',
                        ],
                        1,
                    ),
                    question(
                        'When does the relationship show most clearly?',
                        [
                            'Only at the celebration',
                            'When results are late',
                            'Before any question is asked',
                            'In a warm introduction alone',
                        ],
                        1,
                    ),
                    question(
                        'What is a warm introduction?',
                        [
                            'Evidence of behaviour',
                            'Not yet evidence',
                            'A signed term sheet',
                            'A reason to skip advice',
                        ],
                        1,
                    ),
                    question(
                        'When should you decline?',
                        [
                            'Never, if money is offered',
                            'If you cannot explain the terms, or the money comes with behaviour you cannot carry',
                            'Only if the amount is small',
                            'Only if an adviser has not been avoided',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                'Judge One Investor Relationship',
                [
                    'The help you need besides money.',
                    'The behaviour you will not accept.',
                    'What you asked, or will ask, founders they have already funded.',
                    'What you heard, written down.',
                    'The conditions under which you would decline.',
                ],
            ),
        ),
        module(
            8,
            'The Raise Decision Review',
            'Reviewing the use of funds, dilution, terms, and whether to proceed.',
            [
                lesson(
                    'Review the Reason and the Readiness',
                    'Checking that the job for the money is still true, and the records are ready.',
                    """
## Is the use of funds still the real job?

A changed business needs a changed decision.

## Can the records survive questions?

If not, the raise still waits.

## What happens if the money does not arrive?

Write the path that does not depend on the raise.

## Are you raising because the business needs it?

A raise for appearance is a weak reason.
""",
                ),
                lesson(
                    'Review the Numbers and the Terms',
                    'Checking that you can explain dilution and the proposed rights.',
                    """
## Can you show ownership before and after?

If not, you are not ready to agree.

## Can you say who decides what after the deal?

Control should be plain.

## Have the unclear sentences been answered?

An unanswered sentence stays open.

## Has a qualified adviser read the terms?

This review does not replace that advice.
""",
                ),
                lesson(
                    'Make a Written Decision',
                    'Proceed, wait, or decline, with the reason.',
                    """
## Write the decision and the date

A mood is not a decision.

## If you proceed, write the next step and who advises

Do not skip the adviser because the review felt clear.

## If you wait, write what must become true

A wait with no condition becomes a drift.

## If you decline, write the reason

Then return to the business the money was meant to serve.
""",
                ),
            ],
            quiz(
                8,
                'The Raise Review',
                'Four questions on readiness, explaining terms, adviser review, and a written decision.',
                [
                    question(
                        'What should the review check first?',
                        [
                            'The celebration',
                            'Whether the use of funds is still true, and whether records can survive questions',
                            "Only other founders' raises",
                            'Only the famous name',
                        ],
                        1,
                    ),
                    question(
                        'When are you ready to agree numbers?',
                        [
                            'When the valuation sounds high',
                            'When you can show ownership before and after',
                            'When unclear sentences remain',
                            'When no adviser has read the terms',
                        ],
                        1,
                    ),
                    question(
                        'What should a wait include?',
                        [
                            'No condition',
                            'What must become true',
                            'A skipped adviser',
                            'A hidden decline',
                        ],
                        1,
                    ),
                    question(
                        'What should the review produce?',
                        [
                            'A mood',
                            'A written decision: proceed, wait, or decline',
                            'A signature without advice',
                            'A new valuation invented in the review',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                'Hold the Raise Decision Review',
                [
                    'Whether the use of funds is still true, and what happens if the money does not arrive.',
                    'Whether the records can survive questions.',
                    'Ownership before and after, and who decides what after the deal.',
                    'Whether a qualified adviser has read the terms, and which sentences remain open.',
                    'The written decision: proceed, wait, or decline, with the reason and the date.',
                ],
            ),
        ),
    ],
    "ENT-404": [
        module(
            4,
            'Prove the Unit Before You Copy It',
            'Checking that one unit of the business works before it is repeated.',
            [
                lesson(
                    'Define the Unit',
                    'Naming the smallest piece you would copy: a customer, a location, a product, or a team.',
                    """
## Module 1 said do you have a unit that works

Scale copies something. Write what that something is.

## Write the result the unit must produce

A sale, a delivery, a margin, or a retained customer.

## Write the cost of producing that result

A unit that works only because the founder absorbs the cost does not yet work.

## If you cannot describe the unit, you cannot copy it

A vague business cannot be scaled cleanly.
""",
                ),
                lesson(
                    "Measure the Unit Without the Founder's Hidden Work",
                    'Seeing whether the result survives when the founder is not doing every step.',
                    """
## Write the steps the founder still does

Hidden work is a subsidy.

## Run the unit for a set period with those steps handed over or written down

A good week caused by extra founder hours is not proof.

## Write the result and the cost

Include rework, refunds, and delays.

## If the unit fails without the founder, repair the unit

Copying a failure copies the failure.
""",
                ),
                lesson(
                    'Name the Constraint',
                    'Module 1 said the constraint. Finding what would break first if volume grew.',
                    """
## Ask what runs out first

People, stock, cash, quality, or the founder's time.

## Write the constraint in one sentence

Scale that ignores the constraint creates a larger failure.

## Repair the constraint before you copy

A second unit on a broken constraint is two problems.

## Do not scale to escape a unit that does not work

More volume will not fix a weak unit.
""",
                ),
            ],
            quiz(
                4,
                'The Working Unit',
                'Four questions on defining a unit, measuring it without hidden founder work, and naming the constraint.',
                [
                    question(
                        'What must you define before copying?',
                        [
                            'A slogan',
                            'The unit, the result, and the cost',
                            'Only the hoped-for number of locations',
                            'A vague wish to grow',
                        ],
                        1,
                    ),
                    question(
                        'What is hidden founder work?',
                        [
                            'A subsidy that can make a weak unit look healthy',
                            'Proof the unit works',
                            'A constraint that can be ignored',
                            'A reason to copy immediately',
                        ],
                        0,
                    ),
                    question(
                        'What should you do if the unit fails without the founder?',
                        [
                            'Copy it anyway',
                            'Repair the unit',
                            'Add volume to hide the failure',
                            'Ignore rework and refunds',
                        ],
                        1,
                    ),
                    question(
                        'What should you do with the constraint?',
                        [
                            'Ignore it',
                            'Repair it before you copy',
                            'Scale to escape it',
                            'Leave it unnamed',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                'Prove One Unit',
                [
                    'The unit, the result it must produce, and the cost.',
                    'The steps the founder still does.',
                    'The result and cost over a set period, including rework, refunds, and delays.',
                    'The constraint: what would break first if volume grew.',
                    'The repair you will make before copying.',
                ],
            ),
        ),
        module(
            5,
            'Standards That Travel',
            'Writing the standards a second unit must keep, and how you will know.',
            [
                lesson(
                    'Write the Few Standards That Matter',
                    'Choosing the results a customer would notice if they slipped.',
                    """
## Module 2 said keeping standards across units

A standard is a result, not a long manual nobody reads.

## Write the standards for quality, time, and the promise to the customer

Keep the list short.

## Write what is allowed to differ

A second place may need a local difference. Say which.

## A standard that cannot be checked will not travel

Name the check.
""",
                ),
                lesson(
                    'Teach the Standard With a Real Example',
                    'Showing the work, then watching it done.',
                    """
## A written standard without a demonstration is incomplete

Show one good example.

## Watch the other person do it

A nod is not proof.

## Correct against the standard, not against taste

Taste changes. The standard should not.

## Update the standard if the example revealed a gap

The second unit will find the gaps.
""",
                ),
                lesson(
                    'Check the Standard on a Set Day',
                    'Reviewing results from each unit, not only the first.',
                    """
## Use the same check in each unit

A different check hides a drift.

## Write the misses

A miss is information.

## Repair the cause

Retrain, change the tool, or change a standard that was wrong.

## Do not add a unit while the current units are missing the standard

A new unit will copy the miss.
""",
                ),
            ],
            quiz(
                5,
                'Standards',
                'Four questions on writing checkable standards, teaching with an example, and checking on a set day.',
                [
                    question(
                        'What is a useful standard?',
                        [
                            'A long unread manual',
                            'A result a customer would notice, with a check',
                            'A matter of taste',
                            'A standard that may differ without anyone saying so',
                        ],
                        1,
                    ),
                    question(
                        'What should follow a written standard?',
                        [
                            'Only a nod',
                            'A real example, and watching the work done',
                            'A different check in each unit',
                            'No correction',
                        ],
                        1,
                    ),
                    question(
                        'What should you do with a miss?',
                        [
                            'Hide it',
                            'Write it and repair the cause',
                            'Add a unit immediately',
                            'Change the standard to match the miss without a reason',
                        ],
                        1,
                    ),
                    question(
                        'When should you add a unit?',
                        [
                            'While current units are missing the standard',
                            'When the standards are being kept and checked',
                            'Before any standard is written',
                            'When the check cannot be done',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                'Write the Standards That Must Travel',
                [
                    'The few standards for quality, time, and the customer promise.',
                    'What may differ locally.',
                    'The check for each standard.',
                    'One example you showed, and what you saw when the other person did the work.',
                    'The set day for the check, and what you will do if a unit misses.',
                ],
            ),
        ),
        module(
            6,
            'A New Market Is a New Test',
            'Treating a new place or a new customer group as a test, not as a copy.',
            [
                lesson(
                    'Write What Is Different',
                    'Listing customers, rules, costs, and habits that may not travel.',
                    """
## Module 3 said choosing a market

A new market is not the old unit with a new name.

## Write who the customer is, and what they already use

An assumption from home is not research.

## Write the rules you must confirm

Selling, employing, or importing may differ. Ask. Do not guess.

## Write the costs that may change

Delivery, tax, premises, or payment. Confirm, do not invent rates.
""",
                ),
                lesson(
                    'Run a Small Test',
                    'Serving a limited number of customers before a full copy.',
                    """
## Set the limit

A number of customers, a period, or a budget.

## Use the standards, and note what broke

A break is the point of the test.

## Talk to the customers who stayed and those who left

The reason matters more than the count alone.

## Do not announce a full launch during the test

A public promise makes a failed test expensive.
""",
                ),
                lesson(
                    'Decide From the Test',
                    'Continuing, changing, or stopping.',
                    """
## Compare the result with the unit you proved at home

A weaker result needs a reason.

## If the difference can be repaired, repair and test again

One repair, then another limited test.

## If the market does not want the offer, stop

A larger copy will not create demand.

## Write the decision

The scale review will ask for it.
""",
                ),
            ],
            quiz(
                6,
                'A New Market',
                'Four questions on naming differences, running a small test, and deciding from the result.',
                [
                    question(
                        'What is a new market?',
                        [
                            'The old unit with a new name',
                            'A new test, with customers, rules, and costs that may differ',
                            'A full launch on day one',
                            'A place where rules can be guessed',
                        ],
                        1,
                    ),
                    question(
                        'What should a test have?',
                        [
                            'No limit',
                            'A limit of customers, time, or budget',
                            'A full public launch',
                            'No conversations with customers',
                        ],
                        1,
                    ),
                    question(
                        'What should you do if the market does not want the offer?',
                        [
                            'Copy it more widely',
                            'Stop',
                            'Invent a demand figure',
                            'Ignore customers who left',
                        ],
                        1,
                    ),
                    question(
                        'What should you do about rules and rates in the new market?',
                        [
                            'Guess',
                            'Confirm them',
                            'Copy the home rates',
                            'Skip the question until after launch',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                'Test One New Market',
                [
                    'What may be different: customers, rules, costs, and habits.',
                    'The rules and costs you will confirm, not guess.',
                    'The limit of the test.',
                    'What broke, and what customers said.',
                    'The decision: continue, repair and test again, or stop.',
                ],
            ),
        ),
        module(
            7,
            'The Organisation After Growth',
            'Changing roles, decisions, and information so growth does not depend on one person.',
            [
                lesson(
                    'Write Who Decides What',
                    'Naming decisions that can no longer wait for the founder.',
                    """
## Module 3 said scaling the organisation

Growth adds decisions. If all of them wait for one person, growth stalls.

## List the decisions that repeat

Refunds, hiring a shift, reordering stock, or promising a date.

## Name who decides, and the limit

A decision with no owner returns to the founder by default.

## Write what must still come back

Some decisions should stay central. Say which.
""",
                ),
                lesson(
                    'Make Information Reach the People Who Decide',
                    'Giving each owner the numbers and the standards they need.',
                    """
## A decision without the number is a guess

Say which record the owner uses.

## Do not keep the only copy in the founder's head

A second unit cannot read a memory.

## Set a short weekly look at the units

Results, misses, cash, and blocks.

## Fix a report nobody uses

A report that does not change a decision is noise.
""",
                ),
                lesson(
                    "Protect the Founder's Remaining Job",
                    'Keeping the founder on the work only they can do.',
                    """
## Write the founder's job after the change

If everything is still the founder's job, the organisation has not changed.

## Hand over one repeated decision

Prove the handover before the next unit.

## Check the handover after a set period

Did the decision stay made, and was the limit kept?

## Do not grow the organisation on speeches

Roles, limits, and records are the change.
""",
                ),
            ],
            quiz(
                7,
                'The Organisation',
                'Four questions on decision owners, information, and handing over repeated decisions.',
                [
                    question(
                        'What happens if every decision waits for the founder?',
                        [
                            'Growth stalls',
                            'Standards travel automatically',
                            'Reports become unnecessary',
                            'The unit proves itself',
                        ],
                        0,
                    ),
                    question(
                        'What does a decision owner need?',
                        [
                            'A guess',
                            'The record and the limit',
                            'Only a speech',
                            "The only copy kept in the founder's head",
                        ],
                        1,
                    ),
                    question(
                        'What should the founder write?',
                        [
                            'That everything is still their job',
                            'The job that remains after decisions are handed over',
                            'No limit',
                            'No weekly look',
                        ],
                        1,
                    ),
                    question(
                        'What proves the organisation has changed?',
                        [
                            'A speech',
                            'A repeated decision that stays handed over, within its limit',
                            'A new unit with no owner',
                            'A report nobody uses',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                'Name Who Decides After Growth',
                [
                    'The repeated decisions, the owner of each, and the limit.',
                    'The decisions that must still come back to the founder.',
                    'The record each owner uses.',
                    'The weekly look: results, misses, cash, and blocks.',
                    'One decision you handed over, and the date you will check it.',
                ],
            ),
        ),
        module(
            8,
            'The Scale Decision Review',
            'Reviewing the unit, the standards, the market test, and whether to copy.',
            [
                lesson(
                    'Review the Unit',
                    'Checking that the unit still works without hidden founder work.',
                    """
## Write the result and the cost

Use the latest period, not the best week.

## Write the founder steps that remain

A remaining subsidy is still a subsidy.

## Write the constraint

Has it moved?

## If the unit does not work, the decision is repair, not copy

A failed unit is repaired before it is copied.
""",
                ),
                lesson(
                    'Review Standards and the Market',
                    'Checking that standards are kept, and that any new market was tested.',
                    """
## Are the standards checked on the set day?

An unchecked standard has already started to drift.

## Are current units keeping them?

A miss blocks a new copy.

## If a new market was tested, what did the test decide?

Continue, repair, or stop.

## Are the rules and costs in that market confirmed?

An unconfirmed rule blocks the copy.
""",
                ),
                lesson(
                    'Write the Scale Decision',
                    'Copy, wait, or repair, with the reason.',
                    """
## Copy only if the unit, the standards, and the constraint allow it

One missing piece is enough to wait.

## If you wait, write what must become true

A wait needs a condition.

## If you repair, write the one repair

Do not open three repairs and a new unit.

## Set the next review date

Scale is a decision you revisit, not a mood you keep.
""",
                ),
            ],
            quiz(
                8,
                'The Scale Review',
                'Four questions on the latest unit result, standards, confirmed rules, and a written scale decision.',
                [
                    question(
                        'Which result should the review use?',
                        [
                            'The best week',
                            'The latest period, including cost',
                            'A hoped-for result',
                            'A result that ignores founder work',
                        ],
                        1,
                    ),
                    question(
                        'What blocks a new copy?',
                        [
                            'A unit that works and standards that are kept',
                            'Current units missing the standard',
                            'A confirmed rule',
                            'A repaired constraint',
                        ],
                        1,
                    ),
                    question(
                        'When may you copy?',
                        [
                            'When one piece is missing',
                            'When the unit, the standards, and the constraint allow it',
                            'When a market test was skipped',
                            'When rules are unconfirmed',
                        ],
                        1,
                    ),
                    question(
                        'What should a wait include?',
                        [
                            'No condition',
                            'What must become true, and the next review date',
                            'Three new units',
                            'A speech',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                'Hold the Scale Decision Review',
                [
                    'The latest unit result and cost, and the founder steps that remain.',
                    'The current constraint.',
                    'Whether standards are checked, and whether current units keep them.',
                    'The market test decision, and any rule or cost still unconfirmed.',
                    'The written decision: copy, wait, or repair, with the reason and the next review date.',
                ],
            ),
        ),
    ],
    "ENT-405": [
        module(
            4,
            'Write Why Both Sides Benefit',
            'Stating what each side gives and receives before a partnership starts.',
            [
                lesson(
                    'Write the Benefit for Each Side',
                    'Naming what you need, and what the other side needs.',
                    """
## Module 1 said mutual benefit

A partnership that helps only one side will not last.

## Write what you give

Customers, a product, a skill, a channel, or time.

## Write what you receive

And write what they receive.

## If you cannot write their benefit, you are not ready to approach them

A one-sided ask is a favour, not a partnership.
""",
                ),
                lesson(
                    'Notice the Asymmetry',
                    'Seeing where one side needs the other more.',
                    """
## Module 1 said the asymmetry

The side that needs the deal more has less room.

## Write who can walk away more easily

That fact should shape the terms, not be ignored.

## Do not pretend the sides are equal if they are not

A false equality produces a brittle agreement.

## Write what you will not do to win the deal

A limit keeps the smaller side from giving away the business.
""",
                ),
                lesson(
                    'Approach With a Clear Offer',
                    'Asking for a specific piece of work, not a vague alliance.',
                    """
## Module 1 said finding and approaching

Say what you propose, what you need from them, and what they receive.

## Ask for a small first piece

A limited start tests the benefit.

## Do not share more than the first piece requires

Trust is built on the work, not on an early disclosure of everything.

## Write their reply

A warm meeting with no written next step is not yet a partnership.
""",
                ),
            ],
            quiz(
                4,
                'Mutual Benefit',
                'Four questions on writing both benefits, noticing asymmetry, and approaching with a small clear offer.',
                [
                    question(
                        'What must a partnership state?',
                        [
                            'Only your need',
                            'What each side gives and receives',
                            'A vague alliance',
                            'A one-sided favour',
                        ],
                        1,
                    ),
                    question(
                        'What should you write about walking away?',
                        [
                            'Nothing',
                            'Who can walk away more easily',
                            'That both sides are always equal',
                            'That limits are unnecessary',
                        ],
                        1,
                    ),
                    question(
                        'What should a first approach ask for?',
                        [
                            'Everything at once',
                            'A small, specific first piece',
                            'A full disclosure of your plans',
                            'A verbal alliance with no next step',
                        ],
                        1,
                    ),
                    question(
                        'When are you not ready to approach?',
                        [
                            'When both benefits are written',
                            'When you cannot write their benefit',
                            'When the first piece is limited',
                            'When their reply will be recorded',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                'Write Both Sides of One Partnership',
                [
                    'What you give, and what you receive.',
                    'What the other side gives, and what they receive.',
                    'Who can walk away more easily.',
                    'What you will not give away to win the deal.',
                    'The small first piece, and their reply.',
                ],
            ),
        ),
        module(
            5,
            'Terms Before the Joint Work',
            'Agreeing the terms that matter before money, customers, or work are shared.',
            [
                lesson(
                    'Settle the Points That Cause Disputes',
                    'Writing money, customers, ownership of work, and decisions.',
                    """
## Module 2 said what the agreement must settle

Write who pays, who owns the result, who owns the customer, and who decides.

## Write how money is shared, and when

A vague split becomes an argument after the first success.

## Write what happens to work already done if the partnership stops

Unfinished work needs an owner.

## If a point is unclear, do not start the joint work

Starting creates facts that are hard to undo.
""",
                ),
                lesson(
                    'Choose a Structure You Can Explain',
                    'Knowing whether the arrangement is a contract, a referral, or a shared venture.',
                    """
## Module 2 said which structure

The structure changes the duties. Confirm it with advice. Do not guess.

## Write the structure in one sentence

If you cannot, you do not yet understand it.

## Do not use a handshake for a deal that shares customers or money

Memory will diverge.

## This course is not legal advice

It helps you list the points. An adviser settles the document.
""",
                ),
                lesson(
                    'Negotiate From What You Can Afford to Lose',
                    'Module 2 said negotiating from the smaller side. Knowing your walk-away point.',
                    """
## Write the terms you must have

Without them, you decline.

## Write the terms you can trade

Not every point is essential.

## Do not trade away the customer or the core work without a written limit

Those are hard to recover.

## Be willing to stop the negotiation

A bad agreement is worse than no agreement.
""",
                ),
            ],
            quiz(
                5,
                'Partnership Terms',
                'Four questions on settling dispute points, explaining the structure, and knowing a walk-away point.',
                [
                    question(
                        'Which points should be settled before joint work?',
                        [
                            'Only goodwill',
                            'Money, customers, ownership of work, and decisions',
                            'Only a handshake',
                            'Only the hoped-for upside',
                        ],
                        1,
                    ),
                    question(
                        'What should you do if the structure is unclear?',
                        [
                            'Guess',
                            'Confirm it with advice, and do not start',
                            'Use a handshake',
                            'Share customers first',
                        ],
                        1,
                    ),
                    question(
                        'What is a walk-away point?',
                        [
                            'A term you can always trade',
                            'A term you must have, without which you decline',
                            'A verbal hope',
                            'A reason to skip the document',
                        ],
                        1,
                    ),
                    question(
                        'What does this course not do?',
                        [
                            'Help you list the points',
                            'Settle the legal document',
                            'Help you write a walk-away point',
                            'Help you explain the structure in one sentence',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                'Write the Terms Before Joint Work',
                [
                    'Who pays, who owns the result, who owns the customer, and who decides.',
                    'How money is shared, and when.',
                    'The structure in one sentence, and the advice you will get.',
                    'The terms you must have, and the terms you can trade.',
                    'What happens to unfinished work if the partnership stops.',
                ],
            ),
        ),
        module(
            6,
            'Watch Dependency',
            'Seeing when the business depends too much on one partner.',
            [
                lesson(
                    'Measure the Dependence',
                    'Writing the share of customers, revenue, or delivery that comes through the partner.',
                    """
## Module 3 said dependency

A partnership that becomes the only channel is a risk.

## Write the share

If you cannot measure it, start measuring.

## Write what happens if the partner stops

A stop that ends the business is too much dependence.

## Review the share on a set day

Dependence grows quietly.
""",
                ),
                lesson(
                    'Keep a Second Path',
                    'Building a way to reach customers or deliver work without the partner.',
                    """
## A second path is a protection, not a betrayal

Write the path, even if it is small.

## Do not hide the second path if the agreement forbids it

Read the agreement. If it limits other channels, ask before you act.

## Keep your own customer record where the agreement allows

A customer you cannot contact is not yours to serve.

## Do not break a written exclusivity to build the path

If exclusivity exists, get advice before any other channel.
""",
                ),
                lesson(
                    'Talk Before Dependence Becomes a Crisis',
                    'Raising the dependence while the partnership still works.',
                    """
## Say the share and the risk

A calm conversation is easier before a stop.

## Ask what notice each side would give

A sudden stop is the expensive version.

## Write the answer

A verbal comfort is not a notice period.

## If the partner will not discuss a stop, treat that as information

Dependence plus silence is a warning.
""",
                ),
            ],
            quiz(
                6,
                'Dependency',
                'Four questions on measuring dependence, keeping a second path, and talking before a crisis.',
                [
                    question(
                        'What should you measure?',
                        [
                            'Only goodwill',
                            'The share of customers, revenue, or delivery that comes through the partner',
                            "Only the partner's logo",
                            'Nothing until the partner stops',
                        ],
                        1,
                    ),
                    question(
                        'What is a second path?',
                        [
                            'Always a betrayal',
                            'A way to reach customers or deliver work without the partner, within the agreement',
                            'A reason to break exclusivity',
                            'A hidden record you must never mention',
                        ],
                        1,
                    ),
                    question(
                        'What should you do if the agreement limits other channels?',
                        [
                            'Ignore it',
                            'Ask before you act',
                            'Break it quietly',
                            'Stop measuring',
                        ],
                        1,
                    ),
                    question(
                        'What is dependence plus silence?',
                        [
                            'A healthy partnership',
                            'A warning',
                            'A notice period',
                            'A second path',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                'Measure Dependence on One Partner',
                [
                    'The share of customers, revenue, or delivery that comes through the partner.',
                    'What happens if the partner stops.',
                    'The second path, and whether the agreement allows it.',
                    'Whether you can contact the customers, within the agreement.',
                    'The notice each side would give, or the warning if they will not discuss a stop.',
                ],
            ),
        ),
        module(
            7,
            'End a Partnership Cleanly',
            'Closing shared work so customers, money, and records are handed over.',
            [
                lesson(
                    'Read How the Agreement Says It Ends',
                    'Finding notice, unfinished work, and what survives the ending.',
                    """
## Module 3 said ending well

Write the notice period and the steps. If the agreement is silent, get advice before you announce an ending.

## Write what happens to customers, money owed, and work in progress

Those three cause the disputes.

## Write what must stay confidential after the end

An ending does not automatically free every piece of information.

## Do not announce the ending before you know the steps

A public ending can breach a duty you have not read.
""",
                ),
                lesson(
                    'Hand Over the Work',
                    'Listing open tasks, files, and promises to customers.',
                    """
## Write the open work

Each item needs an owner after the ending.

## Tell affected customers what will change

Silence leaves them in the middle.

## Settle money that is owed

An unpaid amount keeps the dispute alive.

## Collect access, files, and materials

An ending that leaves access open is unfinished.
""",
                ),
                lesson(
                    'Write the Ending Down',
                    'Keeping a short record of the decision, the handover, and the date.',
                    """
## Write why it ended

A later question will ask.

## Write what was handed over, and what remains open

An open item needs a date.

## Keep the agreement and the notices

The record is the protection.

## Review what you would settle earlier next time

The ending teaches the next terms.
""",
                ),
            ],
            quiz(
                7,
                'Ending a Partnership',
                'Four questions on reading the ending terms, handing over work, and writing the ending down.',
                [
                    question(
                        'What should you do before announcing an ending?',
                        [
                            'Announce it publicly first',
                            'Read the notice and steps, and get advice if the agreement is silent',
                            'Ignore customers',
                            'Leave access open',
                        ],
                        1,
                    ),
                    question(
                        'Which three things often cause disputes at the end?',
                        [
                            'Logos, slogans, and meetings',
                            'Customers, money owed, and work in progress',
                            'Only the announcement',
                            'Only the date',
                        ],
                        1,
                    ),
                    question(
                        'What should affected customers receive?',
                        [
                            'Silence',
                            'A clear statement of what will change',
                            'A private argument',
                            'No handover of open work',
                        ],
                        1,
                    ),
                    question(
                        'What should the ending record include?',
                        [
                            'Only a mood',
                            'Why it ended, what was handed over, what remains open, and the notices',
                            'Nothing',
                            'Only the hoped-for next partner',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                'Plan One Clean Ending',
                [
                    'The notice period and steps, or the advice you will get if the agreement is silent.',
                    'What happens to customers, money owed, and work in progress.',
                    'The open work, and the owner of each item after the ending.',
                    'Access, files, and materials to collect.',
                    'The ending record: reason, handover, open items, and date.',
                ],
            ),
        ),
        module(
            8,
            'The Partnership Review',
            'Reviewing benefit, terms, dependence, and whether the partnership should continue.',
            [
                lesson(
                    'Review the Benefit',
                    'Checking that both sides still receive what was written.',
                    """
## Write what each side gave and received since the last review

A partnership can drift into a one-sided habit.

## Ask the other side

Your view of their benefit may be wrong.

## Mark a benefit that has stopped

A stopped benefit needs a conversation, not a hope.

## If only one side still benefits, the partnership needs a change or an ending.

A one-sided habit is not a partnership.
""",
                ),
                lesson(
                    'Review the Terms and the Dependence',
                    'Checking that the written terms are being followed, and that dependence is still acceptable.',
                    """
## Are money, customers, and decisions following the agreement?

A quiet departure from the terms is still a departure.

## What is the current share of dependence?

Compare it with the last review.

## Is the second path still available?

A path that disappeared should be noticed.

## Is any exclusivity still being kept?

A breach, even a small one, needs advice.
""",
                ),
                lesson(
                    'Decide: Continue, Change, or End',
                    'Writing the decision and the next step.',
                    """
## Continue only if benefit, terms, and dependence still hold

A warm relationship does not replace those checks.

## If you change, write the new term and get it agreed

A changed partnership needs a written change.

## If you end, follow the ending plan

Do not improvise the ending in the review.

## Set the next review date

A partnership without a review drifts.
""",
                ),
            ],
            quiz(
                8,
                'The Partnership Review',
                'Four questions on mutual benefit, following the terms, dependence, and a written decision.',
                [
                    question(
                        'What should the review check?',
                        [
                            'Only whether the meetings feel warm',
                            'What each side gave and received',
                            'Only the logo',
                            'Only the hoped-for upside',
                        ],
                        1,
                    ),
                    question(
                        'What is a quiet departure from the terms?',
                        [
                            'Harmless',
                            'Still a departure',
                            'A second path',
                            'A review date',
                        ],
                        1,
                    ),
                    question(
                        'When may the partnership continue?',
                        [
                            'Whenever the relationship feels warm',
                            'When benefit, terms, and dependence still hold',
                            'When dependence is unmeasured',
                            'When exclusivity has been breached quietly',
                        ],
                        1,
                    ),
                    question(
                        'What should a changed partnership have?',
                        [
                            'A verbal hope',
                            'A written agreed change',
                            'An improvised ending',
                            'No next review date',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                'Hold the Partnership Review',
                [
                    'What each side gave and received, and what the other side said.',
                    'Whether money, customers, and decisions followed the agreement.',
                    'The current dependence, and whether the second path still exists.',
                    'Any exclusivity, and whether it was kept.',
                    'The decision: continue, change, or end, and the next review date.',
                ],
            ),
        ),
    ],
    "ENT-406": [
        module(
            4,
            'A Reserve and a Named Risk',
            'Keeping a cash reserve, and naming the risks that would use it.',
            [
                lesson(
                    'Write the Reserve You Can Actually Hold',
                    'Setting a reserve from real costs, not from a hoped-for number.',
                    """
## Module 1 said the reserve

A reserve is cash set aside for a shock, not cash waiting to be spent.

## Write the monthly costs the business must pay

Wages, rent, suppliers, and tax money that is not yours to spend.

## Write how many weeks those costs the reserve can cover

If the answer is none, the first job is to build a small reserve.

## Do not count unpaid invoices as reserve

An invoice is not cash until it arrives.
""",
                ),
                lesson(
                    'Name the Risks That Would Use the Reserve',
                    'Listing the shocks that could stop cash coming in.',
                    """
## Module 1 said know what could go wrong

A lost customer, a delayed payment, a broken tool, a supplier failure, or a sudden cost.

## Mark the risks that would stop the business

Those decide how large the reserve needs to be.

## Write the first action for each serious risk

Who calls whom, and what is paused.

## A named risk with no action is only a worry

The protocol starts here.
""",
                ),
                lesson(
                    'Write the Protocol Before the Shock',
                    'Deciding who decides, what is paused, and who is told.',
                    """
## Module 1 said the protocol

In a shock, people need a short written sequence.

## Name who can pause spending

If everyone can spend, the reserve will not last.

## Name who tells staff, customers, and suppliers

Silence fills with rumour.

## Keep the protocol where it can be found

A protocol in one person's memory fails when that person is unavailable.
""",
                ),
            ],
            quiz(
                4,
                'Reserve and Risk',
                'Four questions on a real reserve, named risks, and a written protocol.',
                [
                    question(
                        'What is a reserve?',
                        [
                            'Cash waiting to be spent',
                            'Cash set aside for a shock',
                            'An unpaid invoice',
                            'A hoped-for sale',
                        ],
                        1,
                    ),
                    question(
                        'What should not be counted as reserve?',
                        [
                            'Cash in the reserve account',
                            'Unpaid invoices',
                            'A written monthly cost',
                            'A named risk',
                        ],
                        1,
                    ),
                    question(
                        'What does a serious risk need?',
                        [
                            'Only a worry',
                            'A first action',
                            'A larger hoped-for sale',
                            'No owner',
                        ],
                        1,
                    ),
                    question(
                        'What should the protocol name?',
                        [
                            'Only a mood',
                            'Who can pause spending, and who tells staff, customers, and suppliers',
                            'Nothing that must be found later',
                            'A plan kept only in memory',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                'Write the Reserve and the Protocol',
                [
                    'The monthly costs, and how many weeks the reserve can cover.',
                    'The note that unpaid invoices are not reserve.',
                    'The serious risks, and the first action for each.',
                    'Who can pause spending, and who tells staff, customers, and suppliers.',
                    'Where the protocol is kept.',
                ],
            ),
        ),
        module(
            5,
            'See the Cash Gap Early',
            'Watching the weeks when cash will not cover the costs.',
            [
                lesson(
                    'Write the Next Eight Weeks of Cash',
                    'Listing expected cash in, and cash that must go out.',
                    """
## Module 2 said see it early

A gap seen eight weeks ahead can still be managed. A gap seen on the due day often cannot.

## Use cash you expect to receive, with the dates

A hoped-for sale with no date does not belong in the safe column.

## Write the payments that must go out

Wages, tax set-asides, rent, and suppliers.

## Mark any week where the balance goes below the reserve rule

That week is the gap.
""",
                ),
                lesson(
                    'Separate a Late Payment From a Lost Payment',
                    'Treating an overdue invoice differently from income that will not arrive.',
                    """
## Chase a late payment on a set day

A late payment with no chase becomes a lost one.

## Do not spend against a payment that is already late

Wait until it arrives.

## If a customer will not pay, write that

A hoped-for recovery is not cash.

## Ask early if you cannot pay a supplier

A surprise default is harder than an early conversation.
""",
                ),
                lesson(
                    'Choose the Levers Before the Gap Arrives',
                    'Module 2 said the levers. Deciding what can be delayed, reduced, or collected.',
                    """
## List costs that can be paused without stopping delivery

Pause those first.

## List collections you can bring forward

A deposit, an overdue invoice, or a staged payment.

## Do not take a costly loan without advice

A fast loan can make the next gap worse. Confirm the terms.

## Write the lever and the date you will pull it

A lever with no date is not a plan.
""",
                ),
            ],
            quiz(
                5,
                'The Cash Gap',
                'Four questions on an eight-week cash view, late payments, and choosing levers before the gap.',
                [
                    question(
                        'Why write eight weeks of cash?',
                        [
                            'Because a gap seen early can still be managed',
                            'Because hoped-for sales need no dates',
                            'Because the reserve can be ignored',
                            'Because late payments can be spent',
                        ],
                        0,
                    ),
                    question(
                        'What should you do with a late payment?',
                        [
                            'Spend against it',
                            'Chase it, and do not spend it until it arrives',
                            'Ignore it',
                            'Treat it as reserve',
                        ],
                        1,
                    ),
                    question(
                        'Which costs should be paused first?',
                        [
                            'Costs that stop delivery',
                            'Costs that can pause without stopping delivery',
                            'Wages with no advice',
                            'Tax set-asides that are not yours',
                        ],
                        1,
                    ),
                    question(
                        'What should you do before taking a fast loan?',
                        [
                            'Sign quickly',
                            'Get advice and confirm the terms',
                            'Hide the gap',
                            'Count unpaid invoices as cash',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                'Write the Eight-Week Cash View',
                [
                    'Expected cash in, with dates, for the next eight weeks.',
                    'Payments that must go out.',
                    'Any week the balance falls below the reserve rule.',
                    'Late payments, and the chase date.',
                    'The levers you would pull, and the date, including any loan you will not take without advice.',
                ],
            ),
        ),
        module(
            6,
            'Say What Happened, Once',
            'Telling the truth once, clearly, when a crisis is public or affects customers.',
            [
                lesson(
                    'Write the Facts Before the Message',
                    'Separating what is known from what is not yet known.',
                    """
## Module 3 said communicating in a crisis

Write what happened, what you know, and what you do not yet know.

## Do not guess a cause in the first message

A wrong cause is hard to withdraw.

## Say what you are doing now

Customers and staff need the next step, not a speech.

## Name who speaks

Several voices will contradict each other.
""",
                ),
                lesson(
                    'Tell the People Who Are Affected',
                    'Reaching staff, customers, and suppliers who need the fact.',
                    """
## Staff should not hear it first from outside

Tell them before, or at the same time as, a public note.

## Tell affected customers what changes for them

A general apology with no practical fact is incomplete.

## Tell suppliers if delivery or payment will change

They cannot plan from silence.

## Keep the message short

A long message hides the fact.
""",
                ),
                lesson(
                    'Do Not Keep Changing the Story',
                    'Updating only when a new fact is known.',
                    """
## One clear message, then updates when facts change

A changing story destroys trust.

## Correct a wrong fact quickly

A correction is better than a defence of the error.

## Do not argue in public

Move a dispute to a private channel, and get advice if the dispute is legal.

## Keep the messages

The record matters afterwards.
""",
                ),
            ],
            quiz(
                6,
                'Crisis Communication',
                'Four questions on writing facts, telling affected people, and not changing the story.',
                [
                    question(
                        'What should the first message contain?',
                        [
                            'A guessed cause',
                            'What is known, what is not yet known, and what you are doing now',
                            'Several different voices',
                            'A long speech with no next step',
                        ],
                        1,
                    ),
                    question(
                        'When should staff hear it?',
                        [
                            'After the public has heard a different version',
                            'Before, or at the same time as, a public note',
                            'Never',
                            'Only if they ask a supplier',
                        ],
                        1,
                    ),
                    question(
                        'When should the story be updated?',
                        [
                            'Every hour, with a new guess',
                            'When a new fact is known, or a wrong fact must be corrected',
                            'Never, even if the first fact was wrong',
                            'Only in a public argument',
                        ],
                        1,
                    ),
                    question(
                        'What should you do with a legal dispute?',
                        [
                            'Argue it in public',
                            'Move it to a private channel and get advice',
                            'Delete the messages',
                            'Guess the cause again',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                'Write One Crisis Message',
                [
                    'What happened, what is known, and what is not yet known.',
                    'What you are doing now, and who speaks.',
                    'Who must be told: staff, affected customers, and suppliers.',
                    'The short message.',
                    'When you will update, and where the messages will be kept.',
                ],
            ),
        ),
        module(
            7,
            'Recover the Operation',
            'Restarting delivery, cash, and trust after the immediate shock.',
            [
                lesson(
                    'Restore the Work That Customers Need',
                    'Getting the essential delivery running before the wider repair.',
                    """
## Module 3 said recovery

Write the essential service, and what must work for it to happen.

## Fix the break that stops that service

A wider improvement can wait.

## Tell customers when the service is actually back

A promise of recovery that fails does more harm.

## Keep a short daily note during recovery

What worked, what failed, and what is next.
""",
                ),
                lesson(
                    'Repair the Cash',
                    'Rebuilding the reserve and the eight-week view.',
                    """
## Update the cash view with the real costs of the crisis

Old numbers will mislead.

## Collect what can be collected

Do not assume the crisis paused every invoice.

## Keep paused costs paused until the reserve rule is met

An early return to old spending recreates the gap.

## If payments still cannot be made, get advice

Module 2 said when it cannot be paid. Do not invent the legal steps.
""",
                ),
                lesson(
                    'Repair Trust With Actions',
                    'Doing the things you said, and saying when they are done.',
                    """
## List the promises made during the crisis

Each promise needs a done or a revised date.

## Tell people when a promise is kept

Recovery is visible only if you say so.

## If a promise cannot be kept, say so early

A silent broken promise lasts longer.

## Ask what still feels unresolved

Staff and customers will tell you if you ask.
""",
                ),
            ],
            quiz(
                7,
                'Recovery',
                'Four questions on restoring essential delivery, repairing cash, and keeping promises.',
                [
                    question(
                        'What should recovery restore first?',
                        [
                            'A wider improvement',
                            'The essential service customers need',
                            'Old spending levels',
                            'A new public argument',
                        ],
                        1,
                    ),
                    question(
                        'When should you tell customers the service is back?',
                        [
                            'Before it is actually back',
                            'When it is actually back',
                            'Never',
                            'Only in a guessed cause',
                        ],
                        1,
                    ),
                    question(
                        'When may paused costs return?',
                        [
                            'Immediately',
                            'When the reserve rule is met',
                            'Before the cash view is updated',
                            'When invoices are assumed paid',
                        ],
                        1,
                    ),
                    question(
                        'What should you do if a promise cannot be kept?',
                        [
                            'Stay silent',
                            'Say so early',
                            'Make a larger promise',
                            'Delete the list',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                'Write the Recovery Plan',
                [
                    'The essential service, and the break that must be fixed first.',
                    'The updated cash view, including crisis costs.',
                    'Paused costs, and the reserve rule that must be met before they return.',
                    'The promises made, and the date each will be kept or revised.',
                    'When you will get advice if payments still cannot be made.',
                ],
            ),
        ),
        module(
            8,
            'The After-Action Review',
            'Reviewing the reserve, the gap, the message, and the recovery after a shock or a near miss.',
            [
                lesson(
                    'Write What Happened',
                    'A short timeline of facts, decisions, and messages.',
                    """
## Start with the first sign

When did someone see the problem?

## Write the decisions and who made them

A timeline shows where the protocol held.

## Write the messages

What was said, and when.

## Do not rewrite the timeline to look calmer

The review needs the real sequence.
""",
                ),
                lesson(
                    'Write What Worked and What Failed',
                    'Separating the reserve, the cash view, the protocol, and the recovery.',
                    """
## Did the reserve cover the weeks it was meant to cover?

If not, write the shortfall.

## Was the gap seen early?

If not, write which number was missing.

## Did the protocol name the right people?

If someone was unavailable, the protocol needs a deputy.

## Did recovery restore the essential service?

Write how long it took.
""",
                ),
                lesson(
                    'Change One Thing',
                    'Leaving the review with a repair to the reserve, the protocol, or the cash habit.',
                    """
## Choose the failure that would hurt most next time

Repair that first.

## Update the protocol

A review that does not change the document has not finished.

## Set the next cash and reserve check

A near miss is a reason to check, not a reason to relax.

## Module 3 said the founder in a crisis

Write what you will not decide alone next time, and who you will call.
""",
                ),
            ],
            quiz(
                8,
                'After the Crisis',
                'Four questions on a factual timeline, what failed, and changing the protocol.',
                [
                    question(
                        'What should the timeline include?',
                        [
                            'A calmer rewritten story',
                            'The first sign, the decisions, and the messages',
                            'Only the hoped-for recovery',
                            'No names',
                        ],
                        1,
                    ),
                    question(
                        'What should you write if the gap was not seen early?',
                        [
                            'Nothing',
                            'Which number was missing',
                            'A new guessed cause',
                            'A reason to skip the reserve',
                        ],
                        1,
                    ),
                    question(
                        'What should happen to the protocol after the review?',
                        [
                            'It can stay unchanged even if it failed',
                            'It should be updated',
                            'It should be kept only in memory',
                            'It should name no deputy',
                        ],
                        1,
                    ),
                    question(
                        'What should the review leave?',
                        [
                            'Several vague hopes',
                            'One repair, and the next cash and reserve check',
                            'A relaxed reserve',
                            'A decision to decide everything alone',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                'Hold the After-Action Review',
                [
                    'The timeline: first sign, decisions, and messages.',
                    'Whether the reserve covered the weeks, and whether the gap was seen early.',
                    'Whether the protocol named the right people, including a deputy.',
                    'How long recovery took to restore the essential service.',
                    'The one repair, the updated protocol, and the next check date.',
                ],
            ),
        ),
    ],
    "ENT-407": [
        module(
            4,
            'Clarity When the Week Is Loud',
            'Giving people a clear picture of what matters when the week is noisy.',
            [
                lesson(
                    'Name the Weather',
                    'Saying the real state of the business, without drama and without disguise.',
                    """
## Module 1 said the weather

People feel the mood of the leader. A hidden problem becomes a louder rumour.

## Say what is true in one or two sentences

A long speech can hide the fact.

## Say what is not yet known

Pretending to know creates a later contradiction.

## Do not perform calm you do not have

A steady voice can still tell the truth.
""",
                ),
                lesson(
                    'Say What Matters This Week',
                    'Choosing the few outcomes that matter, and dropping the rest for now.',
                    """
## Module 1 said clarity

A loud week with twelve priorities has no priority.

## Write the one or two outcomes

Tell people what done looks like.

## Say what can wait

People cannot drop work you have not released.

## Repeat the same priority

A new priority every day is noise.
""",
                ),
                lesson(
                    'Be Trusted in Small Things',
                    'Keeping promises, and correcting yourself when you are wrong.',
                    """
## Module 1 said honesty and being trusted

Trust is built when small promises are kept.

## If you cannot keep a promise, say so early

A silent miss costs more than a revised date.

## Correct a wrong statement

A leader who cannot be corrected teaches others to hide errors.

## Ask whether the priority was clear

If people heard something else, the clarity failed.
""",
                ),
            ],
            quiz(
                4,
                'Clarity',
                "Four questions on telling the truth, naming this week's outcomes, and keeping small promises.",
                [
                    question(
                        'What should a leader say in a loud week?',
                        [
                            'A disguised mood',
                            'What is true, and what is not yet known',
                            'Twelve priorities',
                            'A performed calm with no facts',
                        ],
                        1,
                    ),
                    question(
                        'How many outcomes should this week have?',
                        [
                            'Twelve',
                            'One or two, with what can wait',
                            'None',
                            'A new one every hour',
                        ],
                        1,
                    ),
                    question(
                        'What should you do if you cannot keep a promise?',
                        [
                            'Stay silent',
                            'Say so early',
                            'Blame the team',
                            'Change the priority without saying so',
                        ],
                        1,
                    ),
                    question(
                        'What does a hidden problem become?',
                        [
                            'Clarity',
                            'A louder rumour',
                            'Trust',
                            'A released priority',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                'Set One Clear Week',
                [
                    'The true state of the business, in one or two sentences.',
                    'What is not yet known.',
                    "This week's one or two outcomes, and what can wait.",
                    'A promise you kept, or a promise you revised early.',
                    'Whether people heard the same priority.',
                ],
            ),
        ),
        module(
            5,
            'A Disagreement You Are Inside',
            'Handling a disagreement you are part of, without turning it into a contest.',
            [
                lesson(
                    'Separate the Person From the Point',
                    'Hearing the disagreement as a difference about the work.',
                    """
## Module 2 said disagreement you are in

The other person may be right, or partly right.

## Write the point in their words

If you cannot, you have not yet heard it.

## Write your point in one sentence

A pile of old grievances is not a point.

## Do not recruit an audience

A disagreement performed for others becomes a contest.
""",
                ),
                lesson(
                    'Ask What Would Settle It',
                    'Looking for the fact, the decision, or the limit that would end the argument.',
                    """
## Ask what they need in order to move

The answer may be a fact you have not shared.

## Say what you need

A decision, a date, or a limit.

## If a fact is missing, get the fact before the next round

Arguing without the fact wastes the week.

## Agree who decides if you still disagree

An endless argument is also a decision.
""",
                ),
                lesson(
                    'Close the Disagreement',
                    'Recording the decision, and not reopening it in side conversations.',
                    """
## Say the decision plainly

Both people should be able to repeat it.

## Say what will happen next

A decision with no next step returns as the same argument.

## Do not reopen it with other people

Side conversations undo the close.

## If the disagreement is about harm or a right, get advice

This course does not decide a formal dispute.
""",
                ),
            ],
            quiz(
                5,
                'Disagreement',
                'Four questions on hearing the other point, finding what would settle it, and closing the decision.',
                [
                    question(
                        'What should you write first?',
                        [
                            'A pile of old grievances',
                            "The other person's point in their words",
                            'A speech for an audience',
                            'A label for the person',
                        ],
                        1,
                    ),
                    question(
                        'What should you ask?',
                        [
                            'Who can be recruited',
                            'What would settle it',
                            'How to avoid a decision',
                            'How to reopen it later',
                        ],
                        1,
                    ),
                    question(
                        'What should you do if a fact is missing?',
                        [
                            'Keep arguing',
                            'Get the fact before the next round',
                            'Guess',
                            'Move the argument to a public channel',
                        ],
                        1,
                    ),
                    question(
                        'What should happen after the decision?',
                        [
                            'Side conversations',
                            'A plain decision and a next step',
                            'An audience',
                            'A silent reopen',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                'Close One Disagreement',
                [
                    "The other person's point, in their words.",
                    'Your point, in one sentence.',
                    'What would settle it, and any missing fact.',
                    'Who decides if you still disagree.',
                    'The decision, the next step, and the agreement not to reopen it in side conversations.',
                ],
            ),
        ),
        module(
            6,
            'Tell the Bad News Early',
            'Saying difficult news while there is still time to act.',
            [
                lesson(
                    'Say It When You Know It',
                    'Not waiting for a better mood or a complete picture.',
                    """
## Module 3 said telling people

Bad news delayed becomes bad news plus a broken trust.

## Say what you know, and what you do not

You do not need every detail to start the truth.

## Tell the people who are affected

They should not hear it from a rumour.

## Choose a private, direct conversation where the news is personal

A personal ending is not a group announcement.
""",
                ),
                lesson(
                    'Say What It Means for the People Hearing It',
                    'Translating the news into the practical change.',
                    """
## Say what will change in their work

A vague warning leaves people to imagine worse.

## Say what will not change

A stable fact reduces panic.

## Say when the next update will come

A date is better than an open silence.

## Do not soften the news until it becomes unclear

Kindness is clarity, not disguise.
""",
                ),
                lesson(
                    'Stay for the Questions',
                    'Hearing the response, and not disappearing after the sentence.',
                    """
## Let people ask

The first silence is not the end of the conversation.

## Answer what you can

Say when you cannot answer yet.

## Do not promise a rescue you cannot deliver

A false comfort is a second piece of bad news.

## Write the questions you could not answer

The next update should cover them.
""",
                ),
            ],
            quiz(
                6,
                'Bad News',
                'Four questions on telling bad news early, saying what changes, and staying for questions.',
                [
                    question(
                        'When should bad news be told?',
                        [
                            'When the mood is perfect and every detail is known',
                            'When you know it, including what is not yet known',
                            'After the rumour has spread',
                            'Never, if it is uncomfortable',
                        ],
                        1,
                    ),
                    question(
                        'What should people hear?',
                        [
                            'A disguised version',
                            'What will change, what will not, and when the next update comes',
                            'Only a vague warning',
                            'A rescue you cannot deliver',
                        ],
                        1,
                    ),
                    question(
                        'Where should personal bad news be told?',
                        [
                            'In a group announcement first',
                            'In a private, direct conversation',
                            'Only in a rumour',
                            'In a public argument',
                        ],
                        1,
                    ),
                    question(
                        'What should you do after the sentence?',
                        [
                            'Disappear',
                            'Stay for questions',
                            'Promise a rescue',
                            'Refuse the next update',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                'Tell One Piece of Difficult News',
                [
                    'The news, what is known, and what is not yet known.',
                    'Who must hear it, and whether the conversation is private.',
                    'What will change, what will not, and the next update date.',
                    'The questions you could answer, and those you could not.',
                    'The promise you did not make because you could not keep it.',
                ],
            ),
        ),
        module(
            7,
            'Hold the Team Without Performing Calm',
            'Keeping people steady through bad news with truth, work, and presence.',
            [
                lesson(
                    'Give People Useful Work',
                    'Module 3 said holding a team together. Replacing rumour with a clear next task.',
                    """
## After bad news, people need to know what to do today

Write the work that still matters.

## Do not invent busywork

False work is another disguise.

## Protect the essential service

The team holds better when the work is real.

## Say who decides the daily questions

Uncertainty about authority adds to the noise.
""",
                ),
                lesson(
                    'Be Present Without Pretending',
                    'Showing up, telling the truth, and not performing an emotion you do not have.',
                    """
## Module 3 said the leader's own state

People do not need a performance. They need a leader who is there.

## Say when you do not know

A false certainty is a performance.

## Keep the regular check-in

A cancelled rhythm feels like abandonment.

## Do not ask the team to carry your private panic

Find a peer or an adviser for that.
""",
                ),
                lesson(
                    'Notice Someone in Difficulty',
                    'Seeing when a person needs a private conversation or other help.',
                    """
## Module 2 said somebody in difficulty

A change in work, silence, or absence can be a sign.

## Ask privately

A public question can shame.

## Listen

Do not rush to fix what you have not heard.

## Know the limit of your role

You are not their clinician. If someone may be in danger, get appropriate help. Do not handle that alone.
""",
                ),
            ],
            quiz(
                7,
                'Holding the Team',
                'Four questions on useful work, presence without pretence, and noticing someone in difficulty.',
                [
                    question(
                        'What do people need after bad news?',
                        [
                            'Busywork',
                            'A clear next task that still matters',
                            'A cancelled check-in',
                            'A performance of calm',
                        ],
                        1,
                    ),
                    question(
                        'What should a leader not do?',
                        [
                            'Say when they do not know',
                            'Perform a certainty they do not have',
                            'Keep the regular check-in',
                            'Tell the truth',
                        ],
                        1,
                    ),
                    question(
                        'How should you ask about someone in difficulty?',
                        [
                            'In public',
                            'Privately',
                            'By ignoring the change',
                            'By diagnosing them',
                        ],
                        1,
                    ),
                    question(
                        'What should you do if someone may be in danger?',
                        [
                            'Handle it alone',
                            'Get appropriate help',
                            'Ask the team to carry it',
                            'Diagnose from this course',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                'Hold the Team Through One Hard Week',
                [
                    'The work that still matters, and the busywork you will not invent.',
                    'Who decides the daily questions.',
                    'The check-in you will keep.',
                    'Where you will take your own strain, so the team does not have to carry it.',
                    'How you will ask privately if someone seems in difficulty, and when you will get other help.',
                ],
            ),
        ),
        module(
            8,
            "The Leader's Own Review",
            'Reviewing clarity, disagreements, bad news, and your own state.',
            [
                lesson(
                    "Review the Week's Clarity",
                    'Checking whether people heard the same priority, and whether the truth was told.',
                    """
## What was the priority?

Ask two people what they heard.

## Was bad news delayed?

If it was, write the cost.

## Was a promise missed in silence?

Repair it.

## Did you perform a calm you did not have?

Write what you will say instead.
""",
                ),
                lesson(
                    'Review Disagreements and People',
                    'Checking that disagreements were closed, and that difficulty was noticed.',
                    """
## Is any disagreement still open?

Close it, or name who decides.

## Were side conversations used?

Stop them.

## Did anyone seem in difficulty?

Write the private conversation, or the help you sought.

## Did you stay for questions?

A leader who leaves early leaves the rumour.
""",
                ),
                lesson(
                    'Review Your Own State',
                    'Writing what you carried, and what you will not carry alone.',
                    """
## Write the strain

A review that ignores the leader's state is incomplete.

## Write who you can talk to

A peer, a mentor, or a professional. Not the whole team.

## Write one habit for next week

A clearer priority, an earlier truth, or a kept check-in.

## Set the next review

Leadership is a weekly practice, not a speech.
""",
                ),
            ],
            quiz(
                8,
                "The Leader's Review",
                "Four questions on clarity, closed disagreements, noticing difficulty, and the leader's own state.",
                [
                    question(
                        'How can you check clarity?',
                        [
                            'Assume people heard you',
                            'Ask two people what priority they heard',
                            'Add twelve priorities',
                            'Hide the bad news',
                        ],
                        1,
                    ),
                    question(
                        'What should you do with an open disagreement?',
                        [
                            'Leave it',
                            'Close it, or name who decides',
                            'Reopen it in side conversations',
                            'Recruit an audience',
                        ],
                        1,
                    ),
                    question(
                        "Who should carry the leader's private strain?",
                        [
                            'The whole team',
                            'A peer, a mentor, or a professional',
                            'Nobody, in silence forever',
                            'A public performance',
                        ],
                        1,
                    ),
                    question(
                        'What should the review leave?',
                        [
                            'No habit',
                            'One habit for next week, and the next review',
                            'A delayed truth',
                            'A cancelled check-in',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                "Hold the Leader's Own Review",
                [
                    'The priority, and what two people said they heard.',
                    'Any bad news that was delayed, and any promise missed in silence.',
                    'Open disagreements, and whether they were closed.',
                    'Anyone in difficulty, and the private step you took.',
                    'Your own strain, who you will talk to, and one habit for next week.',
                ],
            ),
        ),
    ],
    "ENT-408": [
        module(
            4,
            'The Case Against Buying',
            'Writing the reasons not to buy a business, before the case for buying.',
            [
                lesson(
                    'Start With Why Most Deals Disappoint',
                    'Remembering that a purchase can destroy value.',
                    """
## Module 1 said most acquisitions fail

A deal can consume cash, attention, and people, and still not deliver the hoped-for business.

## Write the failure you are trying to avoid

Overpaying, buying a problem, or losing the customers after the purchase.

## Do not buy to escape a weak business of your own

A weak buyer plus a weak target is two problems.

## A purchase is not a strategy by itself

Write the job the purchase is supposed to do.
""",
                ),
                lesson(
                    'Write the Case Against This Target',
                    'Listing reasons this particular business may not be worth buying.',
                    """
## Customers may leave when the owner leaves

Ask how much of the revenue depends on one person.

## The numbers may not survive a check

If records are weak, the price is a guess.

## The work may not fit your business

A different customer, a different skill, or a different place can make integration fail.

## The price may assume a future you cannot produce

Write the assumption, and whether you can meet it.
""",
                ),
                lesson(
                    'Decide the Walk-Away Before the Excitement',
                    'Setting the conditions under which you will stop.',
                    """
## Write the highest price you can justify from your own numbers

A price set by the seller's hope is not your limit.

## Write the facts that would stop the deal

Missing records, a customer concentration, or a legal problem you cannot resolve.

## Tell anyone helping you what the walk-away is

A helper who does not know the limit will keep negotiating.

## Be willing to walk

A deal you cannot walk away from is a deal you cannot judge.
""",
                ),
            ],
            quiz(
                4,
                'The Case Against',
                'Four questions on why deals disappoint, reasons against a target, and a walk-away limit.',
                [
                    question(
                        'Why write the case against buying first?',
                        [
                            'Because a purchase always creates value',
                            'Because a deal can consume cash and attention and still disappoint',
                            'Because your own weak business is repaired by any purchase',
                            'Because walk-away points are unnecessary',
                        ],
                        1,
                    ),
                    question(
                        "What can make a target's revenue fragile?",
                        [
                            'Records that survive a check',
                            'Revenue that depends on one person who may leave',
                            'A price based on your own numbers',
                            'A business that fits your customers',
                        ],
                        1,
                    ),
                    question(
                        'What should set your highest price?',
                        [
                            "The seller's hope",
                            'Your own numbers',
                            'The excitement of the deal',
                            'A future you cannot produce',
                        ],
                        1,
                    ),
                    question(
                        'What should you be willing to do?',
                        [
                            'Keep negotiating past every limit',
                            'Walk away',
                            'Ignore missing records',
                            'Buy to escape a weak business',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                'Write the Case Against One Purchase',
                [
                    'The job the purchase is supposed to do.',
                    'The failure you are trying to avoid.',
                    'The reasons this target may not be worth buying.',
                    'The highest price your own numbers can justify.',
                    'The facts that would stop the deal, and the people who know that walk-away.',
                ],
            ),
        ),
        module(
            5,
            'Diligence Before the Price',
            'Checking the business before the price is treated as agreed.',
            [
                lesson(
                    'Check the Numbers Against Records',
                    'Comparing the claimed sales, costs, and cash with documents.',
                    """
## Module 2 said due diligence

A claimed profit with no record is not a fact.

## Ask for the records behind the last period

Bank records, invoices, and tax filings where they can be shared.

## Write every number you could not match

An unmatched number stays open.

## Do not treat a spreadsheet summary as the record

The summary is a claim.
""",
                ),
                lesson(
                    'Check Customers, People, and Promises',
                    'Seeing whether the business can continue after the owner leaves.',
                    """
## Module 1 said what you are actually buying

You are buying future cash, customers, people, and obligations.

## Write the largest customers and their share

A business that depends on one customer is a risk.

## Write the people who hold the work

If they leave, the business may leave with them.

## Write the promises already made

Contracts, warranties, refunds, and debts.
""",
                ),
                lesson(
                    'Check the Problems That Do Not Show in the Price',
                    'Looking for disputes, permissions, and liabilities.',
                    """
## Ask about disputes, complaints, and unpaid amounts

A quiet problem becomes yours after completion.

## Ask which permissions the business holds

A permission that does not transfer can stop the work. Confirm, do not assume.

## Write what you could not check

An unchecked area is not a clean area.

## Take the findings to a qualified adviser before the price is agreed

This course does not value the business or clear the legal risk.
""",
                ),
            ],
            quiz(
                5,
                'Due Diligence',
                'Four questions on matching numbers to records, checking customers and people, and not treating unchecked areas as clean.',
                [
                    question(
                        'What is a claimed profit with no record?',
                        [
                            'A fact',
                            'Not yet a fact',
                            'A completed diligence',
                            'A walk-away you can ignore',
                        ],
                        1,
                    ),
                    question(
                        'What should you write about customers?',
                        [
                            'Only the total',
                            'The largest customers and their share',
                            'Only the logo',
                            'Nothing about people who hold the work',
                        ],
                        1,
                    ),
                    question(
                        'What is an unchecked area?',
                        [
                            'A clean area',
                            'Still unchecked',
                            'A transferred permission',
                            'A matched number',
                        ],
                        1,
                    ),
                    question(
                        'When should an adviser see the findings?',
                        [
                            'After the price is treated as agreed',
                            'Before the price is agreed',
                            'Never',
                            'Only if the spreadsheet looks tidy',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                'Check One Target Before the Price',
                [
                    'The numbers you matched to records, and the numbers you could not match.',
                    'The largest customers and their share.',
                    'The people who hold the work.',
                    'Promises, disputes, and permissions you asked about.',
                    'What you could not check, and the adviser who will see the findings.',
                ],
            ),
        ),
        module(
            6,
            'What the Deal Actually Transfers',
            'Writing what you receive, what stays behind, and what you must do after completion.',
            [
                lesson(
                    'List What Transfers',
                    'Naming the assets, contracts, people, and records included.',
                    """
## A business name is not the whole business

Write the stock, the equipment, the contracts, the records, and the cash, if any.

## Write what does not transfer

A personal asset, a related company, or a contract that needs consent.

## Write which contracts need the other party's consent

A contract that does not transfer can remove the revenue you thought you bought.

## If the list is unclear, the deal is not ready

Do not complete against a vague list.
""",
                ),
                lesson(
                    'List What You Inherit',
                    'Seeing debts, claims, and unfinished work.',
                    """
## Module 2 said negotiating and completing

Write debts, disputes, warranties, and tax questions.

## A low price can hide a high inherited cost

Write the cost beside the price.

## Write unfinished customer work

Someone must still deliver it.

## Confirm inherited obligations with an adviser

Do not assume a liability stays with the seller.
""",
                ),
                lesson(
                    'Write the Handover',
                    'Deciding what the seller must do after completion.',
                    """
## Write the introductions to customers and suppliers

A silent handover loses relationships.

## Write the records and access you must receive

Passwords, files, and accounts.

## Write how long the seller will help, and what help means

A vague promise of help will not happen.

## Do not release the full price before the handover terms are written

Confirm the payment structure with advice.
""",
                ),
            ],
            quiz(
                6,
                'What Transfers',
                'Four questions on what transfers, what is inherited, and a written handover.',
                [
                    question(
                        'What should the transfer list include?',
                        [
                            'Only the business name',
                            'Assets, contracts, people, records, and what does not transfer',
                            'Only the hoped-for price',
                            'A vague promise',
                        ],
                        1,
                    ),
                    question(
                        'What can a contract that needs consent do?',
                        [
                            'Always transfer automatically',
                            'Fail to transfer and remove revenue you thought you bought',
                            'Remove the need for a list',
                            'Replace diligence',
                        ],
                        1,
                    ),
                    question(
                        'What should sit beside a low price?',
                        [
                            'Nothing',
                            'The inherited costs, debts, and unfinished work',
                            'Only the logo',
                            'A verbal promise',
                        ],
                        1,
                    ),
                    question(
                        'What should the handover say?',
                        [
                            'That help will somehow happen',
                            'Introductions, records, access, and how long the seller will help',
                            'That access can stay with the seller',
                            'That unfinished work can be ignored',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                'List What One Deal Transfers',
                [
                    'What transfers, and what does not.',
                    'Contracts that need consent.',
                    'Debts, claims, unfinished work, and other inherited obligations.',
                    "The handover: introductions, records, access, and the seller's help.",
                    'The questions you will confirm with an adviser before completion.',
                ],
            ),
        ),
        module(
            7,
            'The First Hundred Days Written Down',
            'Planning the first period after purchase, before the deal completes.',
            [
                lesson(
                    'Write the First Week',
                    'Deciding what must happen immediately: people, customers, cash, and access.',
                    """
## Module 3 said the first hundred days

The first week sets whether people stay.

## Tell staff what will change and what will not

Silence creates departures.

## Secure cash, records, and access

A purchase without access is not yet control.

## Contact the largest customers

They need to hear that delivery continues.
""",
                ),
                lesson(
                    'Do Not Change Everything at Once',
                    'Keeping what works, and changing only what the deal required.',
                    """
## Module 3 said people and culture

A sudden change of every habit loses the knowledge you bought.

## Write the changes that must happen in the first month

Keep the list short.

## Write what will stay the same

People need a stable fact.

## Listen before you redesign

The first month is for learning the real work.
""",
                ),
                lesson(
                    'Measure the Deal Against the Case',
                    'Checking whether the customers, people, and cash match what you bought.',
                    """
## Write the customers who stayed

A lost customer is part of the price.

## Write the people who stayed

A departure can remove the skill.

## Compare cash with the diligence

A gap needs a cause.

## Do not declare success in the first month

The hundred days are for evidence, not a speech.
""",
                ),
            ],
            quiz(
                7,
                'The First Hundred Days',
                'Four questions on the first week, limited change, and measuring customers, people, and cash.',
                [
                    question(
                        'What should the first week secure?',
                        [
                            'A redesign of every habit',
                            'People, customers, cash, records, and access',
                            'A declaration of success',
                            'Silence toward staff',
                        ],
                        1,
                    ),
                    question(
                        'Why not change everything at once?',
                        [
                            'Because a sudden change can lose the knowledge you bought',
                            'Because nothing should ever change',
                            'Because customers need no contact',
                            'Because access can wait',
                        ],
                        0,
                    ),
                    question(
                        'What should the first month measure?',
                        [
                            'Only the announcement',
                            'Customers who stayed, people who stayed, and cash against the diligence',
                            'Only the new logo',
                            'A speech of success',
                        ],
                        1,
                    ),
                    question(
                        'When should you declare the deal a success?',
                        [
                            'In the first month',
                            'Not in the first month; the hundred days are for evidence',
                            'Before access is secured',
                            'Before customers are contacted',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                'Write the First Hundred Days',
                [
                    'The first week: staff, customers, cash, records, and access.',
                    'What will change in the first month, and what will stay the same.',
                    'How you will listen before redesigning the work.',
                    'The measures: customers, people, and cash.',
                    'The date you will review those measures, without declaring success early.',
                ],
            ),
        ),
        module(
            8,
            'The Acquisition Review',
            'Reviewing the case against, the diligence, the transfer, and the first hundred days.',
            [
                lesson(
                    'Review the Decision',
                    'Checking whether the case against was written, and whether the walk-away held.',
                    """
## Was the case against written before the excitement?

If not, the decision was incomplete.

## Did the price stay inside your limit?

A price above the limit needs a written reason, or it was a failure of the process.

## Did you walk when a stop fact appeared?

A ignored stop fact is the review's first finding.

## Write the decision again, with hindsight

Buy, or do not buy, and why.
""",
                ),
                lesson(
                    'Review the Evidence',
                    'Checking diligence, transfer, and inherited obligations.',
                    """
## Which numbers were matched?

Unmatched numbers should have stayed open.

## Did the transfer list match what arrived?

A missing record or contract is a live problem.

## Which inherited obligations appeared?

Write them, and the advice you took.

## Did the handover happen?

Introductions, access, and the seller's help.
""",
                ),
                lesson(
                    'Review the Hundred Days',
                    'Module 3 said review it honestly. Writing what the purchase actually did.',
                    """
## Did customers and people stay?

Write the losses.

## Did cash match the case?

Write the gap and the cause.

## Did you change too much, too soon?

Write the change that cost knowledge.

## Decide the next repair

One repair, and the next review date.
""",
                ),
            ],
            quiz(
                8,
                'The Acquisition Review',
                'Four questions on the walk-away, the evidence, the handover, and an honest hundred-day review.',
                [
                    question(
                        'What should have been written before the excitement?',
                        [
                            'Only the hoped-for price',
                            'The case against, and the walk-away',
                            'A declaration of success',
                            'A vague list',
                        ],
                        1,
                    ),
                    question(
                        'What is a live problem after completion?',
                        [
                            'A matched number',
                            'A missing record or contract from the transfer list',
                            'A held walk-away',
                            'A completed handover',
                        ],
                        1,
                    ),
                    question(
                        'What should the hundred-day review write?',
                        [
                            'Only the announcement',
                            'Customers and people who left, and cash against the case',
                            'A speech of success',
                            'Nothing about changes',
                        ],
                        1,
                    ),
                    question(
                        'What should the review leave?',
                        [
                            'No repair',
                            'One repair, and the next review date',
                            'A raised price after the fact',
                            'An ignored stop fact',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                'Hold the Acquisition Review',
                [
                    'Whether the case against and the walk-away were written, and whether they held.',
                    'Numbers matched, and numbers left open.',
                    'Whether the transfer list matched what arrived, and which obligations were inherited.',
                    'Whether the handover happened.',
                    'Customers, people, and cash after the first period, the one repair, and the next review date.',
                ],
            ),
        ),
    ],
    "ENT-409": [
        module(
            4,
            'Make the Business Able to Run Without You',
            'Reducing the ways the business depends on the founder, so a buyer can see a business rather than a job.',
            [
                lesson(
                    'List What Stops If You Stop',
                    'Writing the decisions, relationships, and tasks that only you can do.',
                    """
## Module 1 said making it worth more

A buyer pays for a business that can continue.

## Write the decisions that wait for you

Prices, hiring, key customers, and supplier promises.

## Write the relationships that live only in your head

A customer who will speak only to you is a risk.

## Write the tasks only you know how to do

Unwritten work cannot be handed over.
""",
                ),
                lesson(
                    'Hand Over One Dependence',
                    'Moving one decision or relationship to a written process and another person.',
                    """
## Choose the dependence that would hurt a sale most

Usually a key customer or a daily decision.

## Write the process

What happens, who does it, and when you are asked.

## Introduce the other person

A handover the customer never sees is incomplete.

## Watch it run for a set period

A handover that collapses when you look away is not yet real.
""",
                ),
                lesson(
                    'Keep the Records a Buyer Would Ask For',
                    'Making the numbers, contracts, and processes findable.',
                    """
## A buyer will ask for records

If you cannot find them now, the sale will stall later.

## Keep contracts, accounts, and customer records in one known place

A search during a sale looks like a hidden problem.

## Write the monthly numbers

A business with no monthly picture is hard to value.

## Do not tidy the records only when a buyer appears

A late tidy is visible.
""",
                ),
            ],
            quiz(
                4,
                'A Business Without the Founder',
                'Four questions on listing dependences, handing one over, and keeping records findable.',
                [
                    question(
                        'What does a buyer pay for?',
                        [
                            'A job only the founder can do',
                            'A business that can continue',
                            "Relationships that live only in the founder's head",
                            'Unwritten tasks',
                        ],
                        1,
                    ),
                    question(
                        'What should a handover include?',
                        [
                            'A process the customer never sees',
                            'A written process, another person, and an introduction',
                            'A decision that still waits for the founder',
                            'No trial period',
                        ],
                        1,
                    ),
                    question(
                        'Why keep records findable now?',
                        [
                            'Because a late search during a sale looks like a hidden problem',
                            'Because records can be invented later',
                            'Because monthly numbers do not matter',
                            'Because contracts can stay in memory',
                        ],
                        0,
                    ),
                    question(
                        'When is a handover real?',
                        [
                            'When it collapses as soon as you look away',
                            'When it runs for a set period',
                            'When the process is unwritten',
                            'When the customer is not introduced',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                'Remove One Founder Dependence',
                [
                    'The decisions, relationships, and tasks that stop if you stop.',
                    'The dependence you chose to hand over.',
                    'The written process, the other person, and the introduction.',
                    'What happened when it ran for a set period.',
                    'Where contracts, accounts, and monthly numbers are kept.',
                ],
            ),
        ),
        module(
            5,
            'Know What a Buyer Will Ask',
            'Preparing answers to the questions a serious buyer asks.',
            [
                lesson(
                    'Expect Questions About the Money',
                    'Knowing sales, costs, cash, and debts.',
                    """
## Module 1 said knowing what it is worth

A buyer will ask how the money actually moves.

## Prepare the last periods of sales, costs, and cash

A story without numbers will not hold.

## Write the debts and the unpaid invoices

A hidden debt becomes a broken trust.

## If a number is weak, say so and show the record

A discovered surprise is worse than a stated weakness.
""",
                ),
                lesson(
                    'Expect Questions About Customers and People',
                    'Knowing who pays, who stays, and who does the work.',
                    """
## Write the largest customers and their share

Concentration is a question, not a secret.

## Write why customers stay

A buyer wants the reason, not only the list.

## Write who does the work, and who might leave

People are part of what is being bought.

## Write any dispute

A dispute you hide will be found, or it will become the buyer's problem and your dispute.
""",
                ),
                lesson(
                    'Do Not Invent an Answer',
                    'Saying when you do not know, and finding the record.',
                    """
## A guessed answer is a risk

Say that you will find the record.

## Keep the questions you could not answer

Those are the preparation list.

## Module 2 said brokers and advisers

A broker or adviser can help you prepare. Confirm their role and fee before you appoint them.

## This course does not value the business

It helps you prepare the facts.
""",
                ),
            ],
            quiz(
                5,
                'Buyer Questions',
                'Four questions on money, customers and people, and not inventing answers.',
                [
                    question(
                        'What will a buyer ask about?',
                        [
                            'Only the logo',
                            'How the money moves, who the customers are, and who does the work',
                            'Only the hoped-for price',
                            'Only a slogan',
                        ],
                        1,
                    ),
                    question(
                        'What should you do with a weak number?',
                        [
                            'Hide it',
                            'Say so and show the record',
                            'Guess a better number',
                            'Omit the debts',
                        ],
                        1,
                    ),
                    question(
                        'What should you do if you do not know an answer?',
                        [
                            'Invent one',
                            'Say you will find the record',
                            'Change the subject',
                            'Hide the dispute',
                        ],
                        1,
                    ),
                    question(
                        'What does this course decide?',
                        [
                            'The value of the business',
                            'How to prepare the facts a buyer will ask for',
                            "The broker's fee without confirming it",
                            'That concentration should stay secret',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                'Prepare Answers for a Buyer',
                [
                    'Sales, costs, cash, debts, and unpaid invoices for the recent periods.',
                    'The largest customers, their share, and why they stay.',
                    'Who does the work, and who might leave.',
                    'Any dispute, written down.',
                    'The questions you could not yet answer, and the record you will find.',
                ],
            ),
        ),
        module(
            6,
            'Prepare the Information Pack',
            'Gathering the documents a buyer needs, in one organised pack.',
            [
                lesson(
                    'List the Documents',
                    'Naming accounts, contracts, records, and permissions.',
                    """
## Module 2 said preparing the information

Write the documents, and mark which you have.

## Include accounts, tax filings, contracts, leases, and customer lists where they can be shared

Confirm what you may share, and with whom.

## Include the process notes from the earlier module

A buyer wants to see how the work runs.

## Mark missing documents

A gap is better than a scramble.
""",
                ),
                lesson(
                    'Put the Pack in One Place',
                    'Organising the documents so they can be found and shared carefully.',
                    """
## Use one folder or one room

Documents in many places will be missed.

## Name files plainly

A buyer should not need your memory.

## Control who can open the pack

Information shared too early can harm the business.

## Keep a list of who received what

You need to know where the information went.
""",
                ),
                lesson(
                    'Check the Pack Against the Questions',
                    "Making sure the documents answer the buyer's likely questions.",
                    """
## Take each buyer question and find the document

A question with no document stays open.

## Remove documents that are out of date, or mark them

An old contract presented as current is a problem.

## Ask an adviser what must not be shared yet

Some information needs a confidentiality agreement first. Confirm that.

## Update the pack monthly while a sale is possible

A stale pack wastes the first meeting.
""",
                ),
            ],
            quiz(
                6,
                'The Information Pack',
                'Four questions on listing documents, controlling access, and matching documents to buyer questions.',
                [
                    question(
                        'What should the pack include?',
                        [
                            'Only a summary',
                            'Accounts, contracts, records, and process notes, with gaps marked',
                            'Only the hoped-for price',
                            'Documents scattered with no list',
                        ],
                        1,
                    ),
                    question(
                        'Why control who can open the pack?',
                        [
                            'Because early sharing can harm the business',
                            'Because files should have no names',
                            'Because a list of recipients is unnecessary',
                            'Because gaps should be hidden',
                        ],
                        0,
                    ),
                    question(
                        'What should you do with a question that has no document?',
                        [
                            'Invent the answer',
                            'Leave it open and find the document',
                            'Present an old contract as current',
                            'Share everything with everyone',
                        ],
                        1,
                    ),
                    question(
                        'What should you confirm before sharing sensitive information?',
                        [
                            'Nothing',
                            'What you may share, and whether a confidentiality agreement is needed',
                            'That every document is current without checking',
                            'That the pack never needs an update',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                'Build the Information Pack',
                [
                    'The document list, with what you have and what is missing.',
                    'Where the pack is kept, and who can open it.',
                    'The list of who received what.',
                    'Buyer questions that still have no document.',
                    'What you confirmed about sharing and confidentiality.',
                ],
            ),
        ),
        module(
            7,
            'Hand Over Cleanly',
            'Planning the handover of customers, people, records, and unfinished work.',
            [
                lesson(
                    'Write the Handover Before Completion',
                    'Deciding what you will do after the sale, and for how long.',
                    """
## Module 3 said handing over

A sale without a handover plan loses customers and knowledge.

## Write the introductions

Customers, suppliers, and staff.

## Write the records and access you will transfer

Accounts, files, and passwords, through a controlled handover.

## Write how long you will help, and what help means

A vague promise becomes a dispute.
""",
                ),
                lesson(
                    'Tell People in the Right Order',
                    'Preparing staff and customers for the change.',
                    """
## Staff should not learn the sale from a rumour

Plan who tells them, and when.

## Customers need to hear that delivery continues

A silent change loses trust.

## Do not announce before the agreement allows it

Confirm the timing. A premature announcement can breach the deal.

## Keep the message short and factual

A long speech creates new questions.
""",
                ),
                lesson(
                    'Finish or List the Unfinished Work',
                    'Making sure open orders, complaints, and promises have an owner.',
                    """
## Write the open work

Each item needs an owner after the sale.

## Write the promises you made

A promise does not disappear because the owner changes.

## Settle what you agreed to settle

Confirm the money and the timing in the agreement.

## Keep a copy of the handover record

A later question will ask what was transferred.
""",
                ),
            ],
            quiz(
                7,
                'The Handover',
                'Four questions on writing the handover, telling people in order, and listing unfinished work.',
                [
                    question(
                        'What should a handover plan include?',
                        [
                            'A vague promise of help',
                            'Introductions, records, access, and how long you will help',
                            'A rumour',
                            'No list of open work',
                        ],
                        1,
                    ),
                    question(
                        'When should staff hear about the sale?',
                        [
                            'From a rumour',
                            'In the planned order, at the time the agreement allows',
                            'Before you have confirmed the timing',
                            'Never',
                        ],
                        1,
                    ),
                    question(
                        'What happens to an open promise after the sale?',
                        [
                            'It disappears',
                            'It needs an owner',
                            'It can stay unlisted',
                            'It should be announced early regardless of the agreement',
                        ],
                        1,
                    ),
                    question(
                        'Why keep a handover record?',
                        [
                            'Because a later question will ask what was transferred',
                            'Because access can stay informal',
                            'Because unfinished work needs no owner',
                            'Because the message should be long',
                        ],
                        0,
                    ),
                ],
            ),
            assignment(
                7,
                'Write the Handover Plan',
                [
                    'The introductions to customers, suppliers, and staff.',
                    'The records and access to transfer.',
                    'How long you will help, and what help means.',
                    'Who tells staff and customers, and the timing you confirmed.',
                    'The open work, the promises, and the owner of each after the sale.',
                ],
            ),
        ),
        module(
            8,
            'The Exit Readiness Review',
            'Reviewing dependence, buyer questions, the information pack, and the handover plan.',
            [
                lesson(
                    'Review Dependence and Records',
                    'Checking whether the business can run without you, and whether records are findable.',
                    """
## What still stops if you stop?

A remaining dependence is the first repair.

## Did the handed-over process keep running?

Write the result.

## Can you find the contracts, accounts, and monthly numbers?

If not, the pack is not ready.

## Are the numbers current?

A stale month weakens every answer.
""",
                ),
                lesson(
                    'Review the Questions and the Pack',
                    'Checking that weak points are stated, and documents are organised.',
                    """
## Can you answer the money, customer, and people questions?

Write any gap.

## Is the pack in one place, with controlled access?

A scattered pack is not ready.

## Have you confirmed what may be shared?

An unconfirmed share is a risk.

## Is a broker or adviser role clear, if you are using one?

Confirm the fee and the duty.
""",
                ),
                lesson(
                    'Decide Whether You Are Ready to Talk',
                    'Module 1 said deciding to sell. Writing ready, or not yet, with the reason.',
                    """
## Ready means the business can be explained and handed over

A hoped-for price is not readiness.

## If you are not ready, write the one repair

Do not start buyer conversations to avoid the repair.

## If you are ready, write who advises you

Do not negotiate the sale alone if the terms are beyond you.

## Set the next review date

Readiness changes as the business changes.
""",
                ),
            ],
            quiz(
                8,
                'Exit Readiness',
                'Four questions on remaining dependence, the information pack, adviser roles, and a readiness decision.',
                [
                    question(
                        'What is the first repair?',
                        [
                            'A hoped-for price',
                            'A remaining dependence on the founder',
                            'A scattered pack left scattered',
                            'A stale month ignored',
                        ],
                        1,
                    ),
                    question(
                        'What does readiness mean?',
                        [
                            'A hoped-for price',
                            'A business that can be explained and handed over',
                            'Buyer conversations that avoid repairs',
                            'Records that cannot be found',
                        ],
                        1,
                    ),
                    question(
                        'What should you confirm if you use a broker?',
                        [
                            'Nothing',
                            'Their role, fee, and duty',
                            'That you can share everything immediately',
                            'That weak numbers can stay hidden',
                        ],
                        1,
                    ),
                    question(
                        'What should a not-yet decision include?',
                        [
                            'A rushed buyer conversation',
                            'The one repair, and the next review date',
                            'An invented answer',
                            'No adviser',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                'Hold the Exit Readiness Review',
                [
                    'What still stops if you stop, and whether the handed-over process kept running.',
                    'Whether contracts, accounts, and monthly numbers can be found.',
                    'Buyer questions you still cannot answer.',
                    'Whether the pack is controlled, and what you confirmed about sharing.',
                    'The decision: ready, or not yet, with the one repair and the next review date.',
                ],
            ),
        ),
    ],
    "ENT-410": [
        module(
            4,
            'Separate Personal Money From the Business',
            'Keeping personal spending, business cash, and risk apart.',
            [
                lesson(
                    'This Remains Education, Not Advice',
                    'Repeating that wealth, tax, and protection rules differ, and that this course does not give personal financial advice.',
                    """
## Module 1 said what this course is and is not

Rules differ by place and by personal situation. This lesson helps you separate money and list questions. It does not tell you what to buy or how to arrange your affairs.

## A separation is a habit, not a product

You can see whether money is mixed. A qualified adviser answers what structure you should use.

## Write the accounts and the purposes

Business cash, personal cash, and money set aside for tax or a reserve.

## Do not copy a founder's arrangement

Their place, family, and advice may be different.
""",
                ),
                lesson(
                    'Stop Paying Personal Costs From Business Cash',
                    'Seeing mixed spending, and moving it to a known personal amount.',
                    """
## Module 1 said the foundations

Mixed money hides both the business result and the personal spending.

## Write the personal costs paid from the business last month

The list is the fact.

## Pay yourself a known amount

An unknown draw cannot be planned.

## If the business cannot pay that amount, say so

A draw the business cannot carry is a warning.
""",
                ),
                lesson(
                    'Keep a Personal Record',
                    'Knowing personal cash, personal debts, and the months the household can carry.',
                    """
## Write personal cash and personal debts

A business reserve does not automatically protect the household.

## Write the household's monthly cost

The business plan should not assume an unlimited personal buffer.

## Do not guarantee a business debt without advice

A personal guarantee can put personal money at risk. Confirm before you sign.

## Review the separation monthly

Mixed spending returns quietly.
""",
                ),
            ],
            quiz(
                4,
                'Separation',
                'Four questions on separating money, paying a known personal amount, and not giving a personal guarantee without advice.',
                [
                    question(
                        'What does this course decide?',
                        [
                            'What you should buy',
                            'How to separate money and list questions before advice',
                            "That another founder's arrangement fits you",
                            'That mixed money is harmless',
                        ],
                        1,
                    ),
                    question(
                        'Why stop mixed spending?',
                        [
                            'Because mixed money hides the business result and the personal spending',
                            'Because personal records are unnecessary',
                            'Because an unknown draw is easier to plan',
                            'Because guarantees need no advice',
                        ],
                        0,
                    ),
                    question(
                        'What should you pay yourself?',
                        [
                            'An unknown draw',
                            'A known amount the business can carry',
                            'Whatever the household wants, with no record',
                            'The tax set-aside',
                        ],
                        1,
                    ),
                    question(
                        'What should you do before signing a personal guarantee?',
                        [
                            'Sign to finish the deal',
                            'Get advice',
                            'Assume personal money is protected',
                            'Skip the personal record',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                'Separate the Money',
                [
                    'The note that this course is not personal financial, tax, or legal advice.',
                    'The accounts, and the purpose of each.',
                    'Personal costs paid from the business last month.',
                    'The known amount you will pay yourself, and whether the business can carry it.',
                    'Personal cash, personal debts, household cost, and any guarantee you will not sign without advice.',
                ],
            ),
        ),
        module(
            5,
            'Concentration Is a Risk',
            'Seeing when most of your wealth sits in one business, one customer, or one asset.',
            [
                lesson(
                    'Write Where the Wealth Actually Sits',
                    'Listing the business, cash, property, and other assets, and the share in each.',
                    """
## Module 1 said concentration

If most of the wealth is the business, one failure hits everything.

## Write the share, even if it is an estimate

Mark an estimate as an estimate.

## Include personal guarantees and loans

A risk that is not an asset can still concentrate the harm.

## Do not treat a hoped-for sale value as cash

A valuation is not money you can spend.
""",
                ),
                lesson(
                    'Write What One Failure Would Do',
                    'Testing the household and the business against a bad year.',
                    """
## If the business income stopped, how many months could the household carry?

Write the number.

## If the largest customer left, what would happen to the business?

Concentration inside the business is part of the same risk.

## Write the debts that would still be due

Debts do not pause because income paused.

## A plan that assumes the good year continues is not a plan

Write the bad year.
""",
                ),
                lesson(
                    'Do Not Add a Second Concentration',
                    'Avoiding a new risk that sits on the same failure.',
                    """
## A personal guarantee on more business debt adds concentration

Ask before you add it.

## A lifestyle that depends on the business income is a concentration

Write the costs that only work in a good year.

## Diversification is a later decision, and needs advice

This lesson only names the concentration.

## Review the shares once a year, and after a large change

A new loan or a new asset changes the picture.
""",
                ),
            ],
            quiz(
                5,
                'Concentration',
                'Four questions on where wealth sits, what one failure would do, and not adding a second concentration.',
                [
                    question(
                        'Why is concentration a risk?',
                        [
                            'Because one failure can hit everything',
                            'Because a hoped-for sale value is cash',
                            'Because estimates need no mark',
                            'Because debts pause when income pauses',
                        ],
                        0,
                    ),
                    question(
                        'What should you write about a hoped-for sale value?',
                        [
                            'That it is cash',
                            'That it is not cash you can spend',
                            'That it removes concentration',
                            'That it needs no review',
                        ],
                        1,
                    ),
                    question(
                        'What should the bad-year test include?',
                        [
                            'Only the good year',
                            'Household months, the largest customer, and debts that would still be due',
                            'Only the logo',
                            'A new guarantee',
                        ],
                        1,
                    ),
                    question(
                        'What should you do before adding a personal guarantee?',
                        [
                            'Add it to win the deal',
                            'Ask, because it can add concentration',
                            'Ignore household costs',
                            'Treat the business income as certain',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                'Map the Concentration',
                [
                    'Where the wealth sits, and the share in each place, with estimates marked.',
                    'Personal guarantees and loans.',
                    'How many months the household could carry if business income stopped.',
                    'What the loss of the largest customer would do, and which debts would still be due.',
                    'Costs or guarantees that would add a second concentration.',
                ],
            ),
        ),
        module(
            6,
            'A Liquidity Event Needs a Plan Before It Happens',
            'Preparing for a sale or a large payment before the money arrives.',
            [
                lesson(
                    'Write What a Liquidity Event Is',
                    'Naming a sale, a dividend, or another large payment that may not repeat.',
                    """
## Module 2 said the liquidity event

A large payment is not a salary. It may not come again.

## Write the event you think might happen

A sale, a buy-back, or a distribution.

## Write what you do not know

Tax, timing, and restrictions often decide what you can actually use. Do not invent them.

## Do not spend against an event that has not completed

A hoped-for sale is not cash.
""",
                ),
                lesson(
                    'Write the Questions Before the Money Arrives',
                    'Listing tax, restrictions, and who must advise you.',
                    """
## Ask what tax may apply

This course does not calculate it. A qualified adviser does.

## Ask whether any restriction limits the money

A sale agreement can restrict what you may do.

## Ask what must be paid or set aside

Do not assume the headline amount is yours to spend.

## Write the advisers you will use

A rushed decision on the day the money arrives is how a gain is lost.
""",
                ),
                lesson(
                    'Decide the First Uses Before the Arrival',
                    'Setting aside safety before any new spending.',
                    """
## Write the reserve and the debts that should be considered first

Safety before display.

## Write the spending you will not decide in the first weeks

A pause is a plan.

## Tell the people who will ask you for money that decisions wait

A prepared sentence protects the plan.

## Review the plan with an adviser before the event completes

The plan should exist before the pressure.
""",
                ),
            ],
            quiz(
                6,
                'A Liquidity Plan',
                'Four questions on not treating a hoped-for event as cash, listing questions, and pausing spending.',
                [
                    question(
                        'What is a liquidity event?',
                        [
                            'A salary that will repeat',
                            'A large payment that may not repeat',
                            'Cash you can spend before it completes',
                            'A reason to invent a tax figure',
                        ],
                        1,
                    ),
                    question(
                        'What should you do with the tax question?',
                        [
                            'Invent the figure',
                            'Take it to a qualified adviser',
                            'Assume the headline amount is yours',
                            'Spend against the hoped-for sale',
                        ],
                        1,
                    ),
                    question(
                        'What should come before display?',
                        [
                            'A new lifestyle cost',
                            'Safety, reserve, and debts considered with advice',
                            'Spending in the first weeks',
                            'A promise to everyone who asks',
                        ],
                        1,
                    ),
                    question(
                        'When should the plan exist?',
                        [
                            'After the money arrives and the pressure starts',
                            'Before the event completes',
                            'Never',
                            'Only after a restriction is ignored',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                'Write the Plan Before a Liquidity Event',
                [
                    'The event that might happen, and the note that it is not cash until it completes.',
                    'The questions: tax, restrictions, and what must be set aside.',
                    'The advisers you will use.',
                    'The first uses you will consider, and the spending you will not decide in the first weeks.',
                    'The sentence you will use when someone asks you for money.',
                ],
            ),
        ),
        module(
            7,
            'Do Not Spend the Gain Twice',
            'Stopping lifestyle creep and double promises against money that has not safely arrived.',
            [
                lesson(
                    'See Lifestyle Creep',
                    'Module 2 said lifestyle creep. Writing costs that rose because income rose.',
                    """
## List costs from before the good year and now

The difference is the fact.

## Mark costs that are hard to reverse

A new regular cost is harder than a one-off purchase.

## Ask whether the cost still works if income falls

A cost that needs the good year is a risk.

## Do not treat a higher income as a permanent salary

Business income can fall.
""",
                ),
                lesson(
                    'Do Not Promise the Same Money Twice',
                    'Seeing when a future gain is already spent in conversation.',
                    """
## Write the promises

A house, a gift, a hire, or a lifestyle change.

## Mark any promise that depends on a sale or a payment that has not completed

That promise is early.

## Do not make a new promise to cover an old one

That is spending the gain twice.

## Say that decisions wait until the money is real and advised

A clear no is safer than a vague yes.
""",
                ),
                lesson(
                    'Set a Rule for New Regular Costs',
                    'Requiring a written check before a cost that repeats.',
                    """
## Write the rule

A new regular cost needs the cash view, the reserve, and a pause.

## Include personal and business costs

Lifestyle creep crosses the boundary you tried to separate.

## Review new costs each quarter

Creep is visible only when someone looks.

## Ask before a large irreversible purchase

This course does not approve the purchase. It requires the pause and the advice.
""",
                ),
            ],
            quiz(
                7,
                'Not Spending Twice',
                'Four questions on lifestyle creep, early promises, and a rule for new regular costs.',
                [
                    question(
                        'What is lifestyle creep?',
                        [
                            'A cost that falls when income rises',
                            'A cost that rises because income rose',
                            'A reserve',
                            'A completed sale',
                        ],
                        1,
                    ),
                    question(
                        'What is an early promise?',
                        [
                            'A promise backed by cash already received and advised',
                            'A promise that depends on money that has not completed',
                            'A written rule',
                            'A quarterly review',
                        ],
                        1,
                    ),
                    question(
                        'What is spending the gain twice?',
                        [
                            'Making a new promise to cover an old one against the same future money',
                            'Keeping a reserve',
                            'Pausing a decision',
                            'Listing costs',
                        ],
                        0,
                    ),
                    question(
                        'What should a new regular cost require?',
                        [
                            'An immediate yes',
                            'The cash view, the reserve, and a pause',
                            'No review',
                            'A promise made in conversation',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                'Write the Rule Against Spending Twice',
                [
                    'Costs before the good year, and costs now.',
                    'Regular costs that would not survive a fall in income.',
                    'Promises that depend on money that has not completed.',
                    'The rule for a new regular cost.',
                    'The sentence you will use when asked to promise money that is not yet real.',
                ],
            ),
        ),
        module(
            8,
            'Take the Wealth Questions to a Professional',
            'Preparing the separation, the concentration, and the liquidity questions for advice.',
            [
                lesson(
                    'Take the Picture, Not a Hope',
                    'Bringing accounts, debts, guarantees, and the concentration map.',
                    """
## Module 3 said structure and protection

Advice starts from the real picture.

## Take the separation record

Mixed money should be visible, not hidden.

## Take the guarantees and the debts

A risk left out of the meeting is a risk left unadvised.

## Say what event you think might happen

A possible sale changes the questions.
""",
                ),
                lesson(
                    'Ask What You Must Not Do Alone',
                    'Leaving with the decisions that need advice.',
                    """
## Ask what a liquidity event would require you to set aside

Write the answer. Do not invent it.

## Ask which protections or structures are worth considering

This course does not choose them.

## Ask what a personal guarantee would put at risk

The answer should be plain.

## Module 3 said being targeted

Ask how to recognise a request that should not be trusted. Do not send money because a message is urgent.
""",
                ),
                lesson(
                    'Keep the Habits After the Meeting',
                    'Separation, concentration review, a plan before a gain, and no double spending.',
                    """
## Write the answers the same day

A spoken plan will be misremembered.

## Keep personal and business money separate

The habit is the protection you control.

## Do not spend a gain before the advised set-aside

The meeting is wasted if the first week ignores it.

## This course still does not manage your wealth

It prepares the questions. The professional answers them.
""",
                ),
            ],
            quiz(
                8,
                'The Wealth Meeting',
                'Four questions on taking the real picture to an adviser, recording set-asides, and keeping the habits.',
                [
                    question(
                        'What should you take to the meeting?',
                        [
                            'A hoped-for sale value only',
                            'Accounts, debts, guarantees, and the concentration map',
                            'Nothing about mixed money',
                            'Only the lifestyle costs',
                        ],
                        1,
                    ),
                    question(
                        'What should you not invent?',
                        [
                            'The questions',
                            'What a liquidity event requires you to set aside',
                            'The list of guarantees',
                            'The date of the meeting',
                        ],
                        1,
                    ),
                    question(
                        'What should you do with an urgent request to send money?',
                        [
                            'Send it because it is urgent',
                            'Treat urgency as a reason to pause and check',
                            'Ignore the adviser',
                            'Spend the gain first',
                        ],
                        1,
                    ),
                    question(
                        'What does this course still not do?',
                        [
                            'Help you separate money',
                            'Manage your wealth or choose your structures',
                            'Help you map concentration',
                            'Help you pause a promise',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                'Hold the Wealth Advice Meeting',
                [
                    'The papers you took: accounts, debts, guarantees, and the concentration map.',
                    'The possible liquidity event, and the questions about tax, restrictions, and set-aside.',
                    'The answers, written the same day.',
                    'Any decision you will not make alone.',
                    'The habits you will keep: separation, concentration review, a plan before a gain, and no double spending.',
                ],
            ),
        ),
    ],
    "ENT-411": [
        module(
            4,
            'Name the Purpose Before the Gift',
            'Writing why you want to give, and what change the gift is meant to make.',
            [
                lesson(
                    'Write the Honest Reason',
                    'Separating a wish to help from a wish to be seen.',
                    """
## Module 1 said the honest reason

A gift made only to be seen often serves the giver more than the purpose.

## Write the reason in one sentence

If the sentence is only about your reputation, say so and reconsider.

## Write who the gift is for

A named group, a named problem, or a named organisation.

## A vague wish to do good is not yet a purpose

The next steps need a purpose you can check.
""",
                ),
                lesson(
                    'Write the Change, Not Only the Activity',
                    'Saying what should be different if the gift works.',
                    """
## An activity is a class, a meal, a grant, or a volunteer day

The change is what is different afterwards.

## Write the change in plain words

If you cannot, you cannot tell later whether it worked.

## Do not promise a change you cannot influence

A small honest aim is better than a large slogan.

## Ask the people close to the problem what change they would recognise

A purpose written only by the giver can miss the need.
""",
                ),
                lesson(
                    'Choose What Not to Support',
                    'Setting a limit so the purpose stays clear.',
                    """
## Module 1 said choosing what to support

A limit is part of the purpose.

## Write causes you will not fund

A gift with no limit gets pulled in every direction.

## Do not support a cause you have not understood

A short visit is not understanding.

## Write the amount or the time you can give without harming the business or the household

A gift that creates a cash crisis is not sustainable.
""",
                ),
            ],
            quiz(
                4,
                'Purpose Before Giving',
                'Four questions on the honest reason, the change, and a limit on what you will support.',
                [
                    question(
                        'What should the purpose include?',
                        [
                            'Only a wish to be seen',
                            'The honest reason, who it is for, and the change',
                            'A vague wish to do good',
                            'A slogan you cannot check',
                        ],
                        1,
                    ),
                    question(
                        'What is the difference between an activity and a change?',
                        [
                            'There is none',
                            'An activity is what you do; a change is what is different afterwards',
                            'A change is a slogan',
                            'An activity needs no check',
                        ],
                        1,
                    ),
                    question(
                        'Why ask people close to the problem?',
                        [
                            'Because a purpose written only by the giver can miss the need',
                            'Because their view should be ignored',
                            'Because limits are unnecessary',
                            'Because understanding is optional',
                        ],
                        0,
                    ),
                    question(
                        'What should limit the gift?',
                        [
                            'No limit',
                            'What you can give without harming the business or the household',
                            'Every cause that asks',
                            'A cause you have not understood',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                'Write the Purpose of One Gift',
                [
                    'The honest reason, in one sentence.',
                    'Who the gift is for.',
                    'The change that should be visible if the gift works.',
                    'What you asked people close to the problem.',
                    'The causes you will not fund, and the amount or time you can give.',
                ],
            ),
        ),
        module(
            5,
            'Give Through a Structure You Understand',
            'Knowing how the gift will be held, decided, and recorded.',
            [
                lesson(
                    'Name the Way You Will Give',
                    'Choosing a direct gift, a grant, a partnership, or time, and saying why.',
                    """
## Module 2 said how to give

The way you give changes who decides and who is responsible.

## Write the way in one sentence

If you cannot, you do not yet understand it.

## Ask what the receiving organisation must do with the gift

A gift with no record is hard to account for.

## Confirm any tax or legal point with a qualified adviser

This course does not say what a gift allows you to claim.
""",
                ),
                lesson(
                    'Know Who Decides',
                    'Writing who chooses the use, and who checks it.',
                    """
## Module 2 said being a trustee or director

If you take a formal role, you take duties. Confirm those duties before you accept.

## Do not accept a role you cannot explain

A title is not an understanding.

## Write how a conflict is handled

A gift to an organisation you control needs a clear rule.

## Keep the decision record

Who decided, what was decided, and why.
""",
                ),
                lesson(
                    'Keep the Gift Separate From the Business Story',
                    'Recording the gift without turning it into a sales claim.',
                    """
## Write the amount, the date, the recipient, and the purpose

A gift with no record cannot be reviewed.

## Do not mix the gift with ordinary marketing spend unless that is what it truly is

Say which it is.

## Module 2 said purpose inside the business

If the business itself has a social purpose, write how that purpose is kept when money is tight.

## Ask before you announce

An announcement can create a promise you have not funded.
""",
                ),
            ],
            quiz(
                5,
                'Structures for Giving',
                'Four questions on naming how you give, knowing who decides, and recording the gift.',
                [
                    question(
                        'What should you write about the way you give?',
                        [
                            'Nothing',
                            'The way, in one sentence, and who decides',
                            'Only the announcement',
                            'A tax claim invented by this course',
                        ],
                        1,
                    ),
                    question(
                        'What should you do before accepting a formal role?',
                        [
                            'Accept for the title',
                            'Confirm the duties',
                            'Skip the conflict rule',
                            'Avoid keeping a decision record',
                        ],
                        1,
                    ),
                    question(
                        'What should the gift record contain?',
                        [
                            'Only a slogan',
                            'Amount, date, recipient, and purpose',
                            'A mixed marketing claim with no note',
                            'Nothing',
                        ],
                        1,
                    ),
                    question(
                        'What should you do before announcing a gift?',
                        [
                            'Announce first',
                            'Confirm the gift is funded and the record is clear',
                            'Mix it with sales without saying so',
                            "Ignore the recipient's duties",
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                'Choose and Record One Way of Giving',
                [
                    'The way you will give, in one sentence.',
                    'Who decides, and who checks.',
                    'Any formal role, and the duties you confirmed.',
                    'The gift record: amount, date, recipient, and purpose.',
                    'Whether the gift is separate from marketing, and whether any announcement must wait.',
                ],
            ),
        ),
        module(
            6,
            'Measure Whether It Helped',
            'Checking the change, not only the activity.',
            [
                lesson(
                    'Write the Measure Before the Gift',
                    'Choosing a sign that the change happened.',
                    """
## Module 3 said knowing whether it works

A measure written afterwards will bend to the hope.

## The measure should match the purpose

If the purpose is a change, count the change, not only the activity.

## Write who will collect the measure

A measure with no owner will not be collected.

## Keep the measure small enough to do

A perfect study you will not run is not a measure.
""",
                ),
                lesson(
                    'Ask the People Affected',
                    'Hearing whether the gift helped, from the people it was for.',
                    """
## A report from the giver is not enough

Ask the recipient or the people served.

## Ask what did not help

A polite thank-you can hide a miss.

## Write what you heard

Memory will soften a hard answer.

## Do not punish an honest answer

If honesty is punished, the next answer will be polite and useless.
""",
                ),
                lesson(
                    'Decide From the Measure',
                    'Continuing, changing, or stopping.',
                    """
## Compare the measure with the purpose

Write both.

## If the activity happened and the change did not, change the activity

More of the same is not a repair.

## If the gift did not help, stop or redesign

A gift that continues only because it was announced is serving the announcement.

## Write the decision

The review will ask for it.
""",
                ),
            ],
            quiz(
                6,
                'Measuring Help',
                'Four questions on writing a measure first, asking the people affected, and deciding from the result.',
                [
                    question(
                        'When should the measure be written?',
                        [
                            'After the result is known',
                            'Before the gift',
                            'Never',
                            'Only as a slogan',
                        ],
                        1,
                    ),
                    question(
                        'What should the measure match?',
                        [
                            'Only the activity',
                            'The purpose',
                            'The announcement',
                            "The giver's hope",
                        ],
                        1,
                    ),
                    question(
                        'Whose account matters?',
                        [
                            "Only the giver's",
                            'The people affected',
                            'Only a polite thank-you',
                            'Only the announcement',
                        ],
                        1,
                    ),
                    question(
                        'What should you do if the activity happened and the change did not?',
                        [
                            'Do more of the same',
                            'Change the activity, or stop',
                            'Punish the honest answer',
                            'Ignore the measure',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                'Measure One Gift',
                [
                    'The purpose, and the measure written before the gift.',
                    'Who collects the measure.',
                    'What the people affected said, including what did not help.',
                    'The comparison between the measure and the purpose.',
                    'The decision: continue, change, or stop.',
                ],
            ),
        ),
        module(
            7,
            'Talk About It Without Using People',
            'Describing the work honestly, without turning recipients into a display.',
            [
                lesson(
                    'Tell the Truth About the Gift',
                    'Saying what was given, and what changed, without exaggeration.',
                    """
## Module 3 said talking about it

A true account can be simple.

## Do not claim a change you have not measured

A hoped-for change is not a result.

## Say what you do not yet know

An honest limit is better than a large claim.

## Match the public words to the record

A larger public story than the record is a problem.
""",
                ),
                lesson(
                    'Do Not Use People as Proof',
                    'Asking before a story, a photo, or a name is used.',
                    """
## A recipient is not a prop

Ask, and accept no.

## Do not make help depend on publicity

A gift that requires a public thank-you is a trade.

## Protect children and vulnerable people

If you are unsure whether a story may be told, do not tell it. Get advice.

## Let the organisation speak for its own work where that is the agreement

Do not take their story without asking.
""",
                ),
                lesson(
                    'Keep the Private Purpose Ahead of the Public Story',
                    'Checking that the talking does not replace the work.',
                    """
## Write the time spent on the story and the time spent on the work

If the story takes more, the purpose has drifted.

## Do not start a new gift only because a story performed well

The purpose decides, not the attention.

## Correct a public claim that was too large

A correction protects the people and the purpose.

## Talk less often than you check

The measure comes before the next announcement.
""",
                ),
            ],
            quiz(
                7,
                'Talking About the Work',
                'Four questions on honest claims, consent, and not letting the story replace the work.',
                [
                    question(
                        'What may you claim?',
                        [
                            'A change you have not measured',
                            'What was given, and what the measure showed',
                            'A larger story than the record',
                            'A hoped-for result as if it happened',
                        ],
                        1,
                    ),
                    question(
                        "What should you do before using a person's story or photo?",
                        [
                            'Use it as proof',
                            'Ask, and accept no',
                            'Make help depend on publicity',
                            'Tell the story if you are unsure',
                        ],
                        1,
                    ),
                    question(
                        'What should you do if a public claim was too large?',
                        [
                            'Leave it',
                            'Correct it',
                            'Make a larger claim',
                            'Stop measuring',
                        ],
                        1,
                    ),
                    question(
                        'What should come before the next announcement?',
                        [
                            'More attention',
                            'The measure',
                            'A new gift chosen for performance',
                            'A story that uses people without asking',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                'Write One Honest Account',
                [
                    'What was given, and what the measure showed.',
                    'What you do not yet know.',
                    "Whether anyone's story, photo, or name will be used, and the consent.",
                    'The time spent on the story, and the time spent on the work.',
                    'Any public claim you need to correct.',
                ],
            ),
        ),
        module(
            8,
            'The Impact Review',
            'Reviewing purpose, structure, measures, and whether the giving should continue.',
            [
                lesson(
                    'Review the Purpose and the Limit',
                    'Checking that the reason, the change, and the limit still hold.',
                    """
## Is the reason still honest?

A purpose that became a display needs a correction.

## Is the change still the right change?

The people affected may have told you otherwise.

## Did you stay inside the limit?

A gift that harmed the business or the household is not sustainable.

## Did you fund a cause you had said you would not?

A broken limit needs a decision.
""",
                ),
                lesson(
                    'Review the Structure and the Measure',
                    'Checking who decided, what was recorded, and what the measure showed.',
                    """
## Can you explain the way you gave?

If not, stop and understand it before the next gift.

## Is the record complete?

Amount, date, recipient, and purpose.

## What did the measure show?

Write it, including a miss.

## Did talking stay honest and consented?

A breach of consent is a repair, not a footnote.
""",
                ),
                lesson(
                    'Decide the Next Period',
                    'Module 3 said sustaining it. Continuing, changing, or stopping, with a written reason.',
                    """
## Continue only if the purpose, the measure, and the limit hold

An announcement is not a reason to continue.

## If you change, write the new activity and the new measure

A change with no measure cannot be reviewed.

## If you stop, say so to the recipient

A silent stop leaves them without a plan.

## Set the next review date

Giving without a review drifts into habit or display.
""",
                ),
            ],
            quiz(
                8,
                'The Impact Review',
                'Four questions on purpose, records, measures, and a written decision for the next period.',
                [
                    question(
                        'What should the review check first?',
                        [
                            'Only the announcement',
                            'Whether the reason, the change, and the limit still hold',
                            'Only the attention received',
                            'Only the amount',
                        ],
                        1,
                    ),
                    question(
                        'What should you do if you cannot explain the way you gave?',
                        [
                            'Give again immediately',
                            'Stop and understand it before the next gift',
                            'Skip the record',
                            'Claim a larger change',
                        ],
                        1,
                    ),
                    question(
                        'When may the giving continue?',
                        [
                            'Whenever the announcement performed well',
                            'When the purpose, the measure, and the limit hold',
                            'When consent was breached and ignored',
                            'When the measure was never written',
                        ],
                        1,
                    ),
                    question(
                        'What should a stop include?',
                        [
                            'Silence',
                            'Telling the recipient, and a written reason',
                            'A new unmeasured gift',
                            'A larger public claim',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                'Hold the Impact Review',
                [
                    'Whether the reason, the change, and the limit still hold.',
                    'Whether the gift stayed inside the limit.',
                    'The record, and what the measure showed.',
                    'Whether any story was told with consent, and any claim that needs correcting.',
                    'The decision: continue, change, or stop, and the next review date.',
                ],
            ),
        ),
    ],
    "ENT-412": [
        module(
            4,
            'What the Second Venture Does Not Inherit',
            'Seeing what experience does not automatically carry into the next business.',
            [
                lesson(
                    'The Last Success Is Not a Transferable Asset',
                    'Separating skills from luck, timing, and a market that may not repeat.',
                    """
## Module 1 said the second-venture illusion

A success can come from timing, a partner, or a market that has moved.

## Write what you actually did

Decisions, not the story you tell afterwards.

## Write what you did not control

A tailwind is not a skill.

## Do not assume the next customers will behave like the last

A new venture needs its own evidence.
""",
                ),
                lesson(
                    'Write What Does Transfer',
                    'Naming habits that still help: records, a clear offer, and a willingness to test.',
                    """
## Some habits do transfer

Keeping records, talking to customers, and stopping a weak offer.

## Write the habits, not the slogans

A habit is something you did repeatedly.

## Write the habits you dropped when the last venture became busy

Those are the first repairs.

## Experience is useful when it produces a question, not a certainty

Certainty is the illusion.
""",
                ),
                lesson(
                    'Start the Next Venture With a Fresh Test',
                    'Treating the new offer as unproven, even if the last one worked.',
                    """
## Write the assumption the new venture depends on

Customers, price, cost, or a channel.

## Design a small test

A limited offer, a limited time, and a measure.

## Do not spend the reputation of the last venture as if it were proof

A name can open a door. It does not prove the offer.

## Keep the last venture's money separate from the test

A test should have a written limit.
""",
                ),
            ],
            quiz(
                4,
                'What Does Not Transfer',
                'Four questions on separating skill from luck, naming transferable habits, and testing a new offer.',
                [
                    question(
                        'What does a past success not automatically prove?',
                        [
                            'That some habits may still help',
                            'That the next venture will work',
                            'That records matter',
                            'That a small test is useful',
                        ],
                        1,
                    ),
                    question(
                        'What should you write about the last success?',
                        [
                            'Only the story',
                            'What you did, and what you did not control',
                            'Only the reputation',
                            'Only the hoped-for next result',
                        ],
                        1,
                    ),
                    question(
                        'What is a transferable habit?',
                        [
                            'A slogan',
                            'Something you did repeatedly, such as keeping records or testing an offer',
                            'A certainty',
                            'A market tailwind',
                        ],
                        1,
                    ),
                    question(
                        'How should a new offer be treated?',
                        [
                            'As proven by the last success',
                            'As unproven, with a small test and a written limit',
                            'As a reason to skip customer evidence',
                            'As funded without a limit',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                4,
                'Separate Skill From the Last Success',
                [
                    'What you did in the last success, and what you did not control.',
                    'The habits that still help, and the habits you dropped.',
                    'The assumption the new venture depends on.',
                    'The small test, the measure, and the spending limit.',
                    'The note that reputation is not proof.',
                ],
            ),
        ),
        module(
            5,
            'Do Not Start From Memory Alone',
            'Checking the new market with fresh evidence, not with remembered customers.',
            [
                lesson(
                    'Write What You Think You Know',
                    'Listing the remembered beliefs before you test them.',
                    """
## Module 2 said starting fresh

Memory edits the last venture.

## Write the customer, the price, and the channel you remember

Then mark each as untested.

## Write what has changed since then

Costs, competitors, rules, or the customer's alternatives.

## A remembered price is not a current price

Ask current buyers.
""",
                ),
                lesson(
                    'Talk to Current Buyers',
                    'Collecting fresh conversations, not relying on old praise.',
                    """
## Speak to people who would have to buy now

Old customers may be polite and out of date.

## Ask what they use today, and what they pay

The alternative is the real comparison.

## Write the words they use

Your old language may no longer be theirs.

## Do not pitch first

A pitch collects compliments. A question collects evidence.
""",
                ),
                lesson(
                    'Update the Offer or Stop',
                    'Changing the assumption when the fresh evidence disagrees.',
                    """
## Compare the evidence with the remembered belief

Write the difference.

## If buyers will not pay the remembered price, change the offer or the cost

Do not argue with the evidence.

## If the need has gone, stop

A second venture can fail by solving yesterday's problem.

## Keep the fresh notes

The next decision should not fall back on memory.
""",
                ),
            ],
            quiz(
                5,
                'Fresh Evidence',
                'Four questions on marking remembered beliefs, talking to current buyers, and updating the offer.',
                [
                    question(
                        'What should you do with a remembered belief?',
                        [
                            'Treat it as tested',
                            'Mark it as untested and check it',
                            'Pitch it first',
                            'Ignore what has changed',
                        ],
                        1,
                    ),
                    question(
                        'Who should you talk to?',
                        [
                            'Only old customers who praised you',
                            'People who would have to buy now',
                            'Only yourself',
                            'Only people who already agreed',
                        ],
                        1,
                    ),
                    question(
                        'Why not pitch first?',
                        [
                            'Because a pitch collects compliments rather than evidence',
                            'Because current prices do not matter',
                            'Because notes are unnecessary',
                            'Because memory is enough',
                        ],
                        0,
                    ),
                    question(
                        'What should you do if the need has gone?',
                        [
                            "Solve yesterday's problem anyway",
                            'Stop',
                            'Keep the old price',
                            'Discard the fresh notes',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                5,
                'Test the Remembered Beliefs',
                [
                    'The customer, price, and channel you remembered, each marked untested.',
                    'What has changed since the last venture.',
                    'What current buyers use, and what they pay.',
                    'The difference between the evidence and the memory.',
                    'The decision: update the offer, or stop.',
                ],
            ),
        ),
        module(
            6,
            'Stop When the Evidence Says Stop',
            'Setting the stop rule before the next venture spends more time and money.',
            [
                lesson(
                    'Write the Stop Rule Before You Start',
                    'Naming the result that means the venture should stop or change.',
                    """
## Module 2 said knowing when to stop

A stop rule written afterwards will be moved.

## Write the measure, the date, and the result that means stop

For example, too few buyers at the tested price.

## Write the spending limit

Money spent past the limit needs a new decision, not a drift.

## Tell anyone funding or helping you what the stop rule is

A shared rule is harder to ignore.
""",
                ),
                lesson(
                    'Watch the Evidence, Not the Effort',
                    'Judging the venture by the result, not by how hard it has been.',
                    """
## Effort is not evidence

A hard month can still be a failed offer.

## Count the measure on the date

Do not wait for a better week without a new written rule.

## Separate a fixable mistake from a failed assumption

A broken payment page can be fixed. A buyer who does not want the offer is a different fact.

## Write which one you are looking at

The repair depends on the difference.
""",
                ),
                lesson(
                    'Stop Cleanly',
                    'Closing the test without pretending it is still running.',
                    """
## Say that it stopped

To yourself, and to anyone who was helping.

## Write what the evidence showed

Module 1 said learning from failure. The lesson is the record.

## Pay what is owed, and close what is open

A half-closed venture keeps costing money.

## Do not start the next idea the same day to avoid the stop

A pause is part of learning.
""",
                ),
            ],
            quiz(
                6,
                'Stopping',
                'Four questions on a stop rule written in advance, judging evidence, and closing cleanly.',
                [
                    question(
                        'When should the stop rule be written?',
                        [
                            'After the result is disappointing',
                            'Before you start',
                            'Never',
                            'Only if the effort was small',
                        ],
                        1,
                    ),
                    question(
                        'What should the venture be judged by?',
                        [
                            'How hard it was',
                            'The measure on the date',
                            'A better week with no new rule',
                            'The reputation of the last venture',
                        ],
                        1,
                    ),
                    question(
                        'What is a failed assumption?',
                        [
                            'A broken payment page',
                            'A buyer who does not want the offer',
                            'A missing note',
                            'A hard month by itself',
                        ],
                        1,
                    ),
                    question(
                        'What should you not do on the day you stop?',
                        [
                            'Write what the evidence showed',
                            'Start the next idea the same day to avoid the stop',
                            'Pay what is owed',
                            'Say that it stopped',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                6,
                'Write and Use a Stop Rule',
                [
                    'The measure, the date, and the result that means stop.',
                    'The spending limit.',
                    'Who knows the stop rule.',
                    'The result on the date, and whether it was a fixable mistake or a failed assumption.',
                    'If you stopped: what the evidence showed, what you closed, and the pause before the next idea.',
                ],
            ),
        ),
        module(
            7,
            'Use the Network Without Spending It',
            'Asking for help in a way that leaves the relationship intact.',
            [
                lesson(
                    'Ask for a Specific Help',
                    'Making a request a person can answer.',
                    """
## Module 3 said using the network

A vague request for help is hard to grant and easy to resent.

## Ask for one introduction, one fact, or one hour

A specific ask respects the other person's time.

## Say why you are asking them

A request sent to everyone is not a relationship.

## Make it easy to decline

A network spent by pressure is a network lost.
""",
                ),
                lesson(
                    'Give Before You Need',
                    'Being useful without keeping a hidden account.',
                    """
## Module 3 said being useful

Help that is only a future invoice will be felt.

## Offer a specific help you can actually give

An empty offer is another ask.

## Do not keep score in the conversation

A relationship is not a ledger read aloud.

## Remember who helped, and thank them

A silent receipt spends trust.
""",
                ),
                lesson(
                    "Do Not Spend Other People's Names",
                    'Asking before you use a name, a quote, or an introduction.',
                    """
## A name used without permission is a cost to that person

Ask first.

## Do not imply an endorsement

An introduction is not a recommendation of the offer.

## Close the loop

Tell the person what happened after the introduction.

## If the venture stops, say so

Leaving helpers inside a dead story spends the network.
""",
                ),
            ],
            quiz(
                7,
                'The Network',
                "Four questions on specific asks, useful help, and not using other people's names without permission.",
                [
                    question(
                        'What makes a request easier to answer?',
                        [
                            'A vague ask for help',
                            'One specific introduction, fact, or hour',
                            'A request sent to everyone',
                            'Pressure that cannot be declined',
                        ],
                        1,
                    ),
                    question(
                        'What spends a network?',
                        [
                            'A specific ask that can be declined',
                            'Pressure, and using a name without permission',
                            'A thank-you',
                            'Closing the loop',
                        ],
                        1,
                    ),
                    question(
                        'What is an introduction not?',
                        [
                            'A chance to talk',
                            'An endorsement of the offer',
                            'A reason to ask first',
                            'A relationship',
                        ],
                        1,
                    ),
                    question(
                        'What should you do if the venture stops?',
                        [
                            'Leave helpers inside the old story',
                            'Tell them',
                            'Imply they endorsed it',
                            'Skip the thank-you',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                7,
                'Make One Network Request Properly',
                [
                    'The specific help you asked for, and why you asked that person.',
                    'How you made it easy to decline.',
                    'A specific help you offered without keeping score.',
                    'Any name you wanted to use, and the permission.',
                    'How you closed the loop, or how you will tell helpers if the venture stops.',
                ],
            ),
        ),
        module(
            8,
            'The Next Venture Review',
            'Reviewing what transferred, the fresh evidence, the stop rule, and the network.',
            [
                lesson(
                    'Review What You Assumed Would Transfer',
                    'Checking skill, luck, and habit against the new evidence.',
                    """
## Which remembered belief failed?

Write it.

## Which habit actually helped?

Records, customer conversations, or a clear offer.

## Did reputation get treated as proof?

If it did, write the cost.

## Is the new venture still being judged by the last one?

The review should use the new evidence.
""",
                ),
                lesson(
                    'Review the Test and the Stop Rule',
                    'Checking that the measure was counted, and that the limit held.',
                    """
## Was the measure counted on the date?

A skipped count is a skipped decision.

## Did spending stay inside the limit?

A broken limit needs a written reason, or it was drift.

## If the evidence said stop, did you stop?

A continued venture against the rule is the finding.

## If you stopped, was the lesson written?

A stop with no record will be repeated.
""",
                ),
                lesson(
                    'Review the Network and the Next Step',
                    'Module 3 said the long game. Deciding the next step without spending trust.',
                    """
## Did you ask specifically, and thank people?

Write any repair.

## Did you use a name without permission?

Repair that before the next ask.

## Write the next step: continue the test, stop, or wait

A mood is not a next step.

## Set the next review date

A serial path is a series of reviewed decisions, not a series of starts.
""",
                ),
            ],
            quiz(
                8,
                'The Next Venture',
                'Four questions on failed beliefs, the stop rule, the network, and a written next step.',
                [
                    question(
                        'What should the review use?',
                        [
                            "Only the last venture's reputation",
                            'The new evidence',
                            'A skipped measure',
                            'A remembered price with no check',
                        ],
                        1,
                    ),
                    question(
                        'What is a finding?',
                        [
                            'A measure counted on the date',
                            'Continuing after the evidence said stop',
                            'A spending limit that held',
                            'A written lesson',
                        ],
                        1,
                    ),
                    question(
                        'What should you repair before the next ask?',
                        [
                            'A specific thank-you',
                            'A name used without permission',
                            'A closed loop',
                            'A stop rule',
                        ],
                        1,
                    ),
                    question(
                        'What should the review leave?',
                        [
                            'A mood',
                            'A written next step, and the next review date',
                            'A new start the same day as an ignored stop',
                            'No record',
                        ],
                        1,
                    ),
                ],
            ),
            assignment(
                8,
                'Hold the Next Venture Review',
                [
                    'The remembered belief that failed, and the habit that helped.',
                    'Whether reputation was treated as proof.',
                    'Whether the measure was counted, and whether spending stayed inside the limit.',
                    'Whether you stopped when the evidence said stop, and whether the lesson was written.',
                    'Any network repair, the written next step, and the next review date.',
                ],
            ),
        ),
    ],
}


class Command(BaseCommand):
    help = (
        "Adds modules 4-8 to ENT-303 through ENT-315 and ENT-401 through ENT-412. "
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
                f"Remaining entrepreneur modules ready. Created {created_modules}, updated {updated_modules}."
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
        expected = [f"ENT-{n}" for n in range(303, 316)] + [f"ENT-{n}" for n in range(401, 413)]
        if sorted(COURSE_MODULES) != sorted(expected):
            raise CommandError(
                "COURSE_MODULES must cover ENT-303 through ENT-315 and ENT-401 through ENT-412."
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
